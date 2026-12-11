import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

from banco import Banco, moeda, PRODUTOS, NOVOS_PRODUTOS, MAX_PRECO, MAX_TOTAL


class TesteBanco(unittest.TestCase):
    def setUp(self):
        # Cada teste usa um banco separado, sem alterar os dados da loja.
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.arquivo = Path(self.pasta.name) / 'teste.db'
        self.banco = Banco(self.arquivo)
        self.p = self.banco.listar()[0]
        self.codigo = self.p['id']

    def preparar(self, quantidade=1):
        itens = self.banco.alterar_carrinho(self.codigo, quantidade)
        return itens, 'Cliente teste', 'Pix', {self.codigo: self.p['preco']}, str(uuid4())

    def test_catalogo_completo(self):
        produtos = self.banco.listar()
        nomes = {p['nome'] for p in produtos}
        self.assertEqual(len(produtos), 20)
        self.assertEqual(nomes, {p[0] for p in PRODUTOS + NOVOS_PRODUTOS})
        self.assertTrue(all(p['estoque'] > 0 and p['preco'] > 0 for p in produtos))

    def test_atualiza_catalogo_sem_repor_estoque(self):
        # Reproduz um banco antigo, sem os novos produtos, mas com uma compra registrada.
        pedido = self.banco.finalizar(*self.preparar(2))
        with self.banco.conectar() as con:
            con.executemany('DELETE FROM produtos WHERE nome=?', [(p[0],) for p in NOVOS_PRODUTOS])
        novo = Banco(self.arquivo)
        self.assertEqual(len(novo.listar()), 20)
        self.assertEqual(novo.produto(self.codigo)['estoque'], self.p['estoque'] - 2)
        self.assertEqual(novo.pedidos()[0]['id'], pedido)
        self.assertEqual(len(Banco(self.arquivo).listar()), 20)

    def test_produto_novo_nao_duplica_nem_reabastece(self):
        novo = next(p for p in self.banco.listar() if p['nome'] == NOVOS_PRODUTOS[0][0])
        itens = self.banco.alterar_carrinho(novo['id'], 1)
        self.banco.finalizar(itens, 'Cliente', 'Pix', {novo['id']: novo['preco']}, str(uuid4()))
        reaberto = Banco(self.arquivo)
        self.assertEqual(len(reaberto.listar()), 20)
        self.assertEqual(reaberto.produto(novo['id'])['estoque'], novo['estoque'] - 1)

    def test_retirada_produto_antigo_do_carrinho(self):
        with self.banco.conectar() as con:
            codigo = con.execute(
                'INSERT INTO produtos (nome, categoria, descricao, preco, estoque, foto) VALUES (?, ?, ?, ?, ?, ?)',
                ('Mousepad de tecido', 'Acessórios', 'Base de tecido', 1990, 24, 'Mousepad de tecido')
            ).lastrowid
        self.banco.alterar_carrinho(codigo, 1)
        novo = Banco(self.arquivo)
        self.assertEqual(len(novo.listar()), 20)
        self.assertEqual(novo.ler_carrinho(), {})
        with novo.conectar() as con:
            self.assertIsNone(con.execute('SELECT id FROM produtos WHERE id=?', (codigo,)).fetchone())

    def test_retirada_preserva_pedido_antigo(self):
        with self.banco.conectar() as con:
            codigo = con.execute(
                'INSERT INTO produtos (nome, categoria, descricao, preco, estoque, foto) VALUES (?, ?, ?, ?, ?, ?)',
                ('Mousepad de tecido', 'Acessórios', 'Base de tecido', 1990, 24, 'Mousepad de tecido')
            ).lastrowid
        itens = self.banco.alterar_carrinho(codigo, 1)
        pedido = self.banco.finalizar(itens, 'Cliente', 'Pix', {codigo: 1990}, str(uuid4()))
        self.banco.alterar_carrinho(codigo, 1)
        novo = Banco(self.arquivo)
        self.assertEqual(len(novo.listar()), 20)
        self.assertEqual(novo.ler_carrinho(), {})
        self.assertIsNone(novo.produto(codigo))
        self.assertEqual(novo.itens(pedido)[0]['nome'], 'Mousepad de tecido')
        self.assertEqual(novo.pedidos()[0]['total'], 1990)
        with novo.conectar() as con:
            self.assertEqual(con.execute('PRAGMA foreign_key_check').fetchall(), [])

    def test_pedido_persistencia_historico(self):
        codigo = self.banco.finalizar(*self.preparar(2))
        novo = Banco(self.arquivo)
        self.assertEqual(novo.pedidos()[0]['total'], self.p['preco'] * 2)
        self.assertEqual(novo.produto(self.codigo)['estoque'], self.p['estoque'] - 2)
        self.assertEqual(novo.ler_carrinho(), {})
        with novo.conectar() as con:
            con.execute('UPDATE produtos SET ativo=0 WHERE id=?', (self.codigo,))
        self.assertEqual(novo.itens(codigo)[0]['nome'], self.p['nome'])

    def test_estoque_insuficiente(self):
        with self.assertRaises(ValueError):
            self.preparar(self.p['estoque'] + 1)
        self.assertEqual(self.banco.ler_carrinho(), {})
        self.assertEqual(self.banco.produto(self.codigo)['estoque'], self.p['estoque'])

    def test_formatacao_moeda(self):
        self.assertEqual(moeda(3990), 'R$ 39,90')
        self.assertEqual(moeda(123456), 'R$ 1.234,56')
        self.assertEqual(moeda(0), 'R$ 0,00')

    def test_nome_obrigatorio(self):
        itens, _, pagamento, precos, ref = self.preparar()
        for nome in ('', '   '):
            with self.assertRaisesRegex(ValueError, 'nome'):
                self.banco.finalizar(itens, nome, pagamento, precos, ref)
        self.assertEqual(self.banco.pedidos(), [])
        self.assertEqual(self.banco.ler_carrinho(), itens)

    def test_carrinho_persistente(self):
        self.preparar(3)
        novo = Banco(self.arquivo)
        self.assertEqual(novo.ler_carrinho(), {self.codigo: 3})
        self.assertEqual(novo.alterar_carrinho(self.codigo, -1), {self.codigo: 2})
        self.assertEqual(novo.alterar_carrinho(self.codigo, remover=True), {})

    def test_pedido_duplicado(self):
        dados = self.preparar(2)
        with ThreadPoolExecutor(max_workers=2) as executor:
            resultados = list(executor.map(lambda _: self.banco.finalizar(*dados), range(2)))
        self.assertEqual(resultados[0], resultados[1])
        self.assertEqual(len(self.banco.pedidos()), 1)
        self.assertEqual(self.banco.produto(self.codigo)['estoque'], self.p['estoque'] - 2)

    def test_preco_alterado(self):
        dados = self.preparar()
        with self.banco.conectar() as con:
            con.execute('UPDATE produtos SET preco=? WHERE id=?', (9990, self.codigo))
        with self.assertRaisesRegex(ValueError, 'preço'):
            self.banco.finalizar(*dados)
        self.assertEqual(self.banco.pedidos(), [])
        self.assertEqual(self.banco.ler_carrinho(), {self.codigo: 1})

    def test_carrinho_alterado(self):
        dados = self.preparar()
        self.banco.alterar_carrinho(self.codigo, 1)
        with self.assertRaisesRegex(ValueError, 'carrinho foi alterado'):
            self.banco.finalizar(*dados)
        self.assertEqual(self.banco.pedidos(), [])

    def test_estoque_alterado(self):
        dados = self.preparar(2)
        with self.banco.conectar() as con:
            con.execute('UPDATE produtos SET estoque=? WHERE id=?', (1, self.codigo))
        with self.assertRaises(ValueError):
            self.banco.finalizar(*dados)
        self.assertEqual(self.banco.pedidos(), [])
        self.assertEqual(self.banco.ler_carrinho(), {self.codigo: 2})

    def test_produto_inativo_no_carrinho(self):
        dados = self.preparar()
        # Bancos antigos podem conter um produto que já não está disponível.
        with self.banco.conectar() as con:
            con.execute('UPDATE produtos SET ativo=0 WHERE id=?', (self.codigo,))
        with self.assertRaises(ValueError):
            self.banco.finalizar(*dados)
        self.assertEqual(self.banco.alterar_carrinho(self.codigo, remover=True), {})
        self.assertEqual(self.banco.pedidos(), [])

    def test_transacao_revertida(self):
        dados = self.preparar()
        # Força uma falha após criar o pedido para verificar se toda a venda é desfeita.
        with self.banco.conectar() as con:
            con.execute("CREATE TRIGGER erro_teste BEFORE INSERT ON itens_pedido BEGIN SELECT RAISE(ABORT, 'teste'); END")
        with self.assertRaises(sqlite3.Error):
            self.banco.finalizar(*dados)
        self.assertEqual(self.banco.pedidos(), [])
        self.assertEqual(self.banco.ler_carrinho(), {self.codigo: 1})
        self.assertEqual(self.banco.produto(self.codigo)['estoque'], self.p['estoque'])


    def test_cartao_credito_debito(self):
        for modalidade in ('Crédito', 'Débito'):
            itens, cliente, _, precos, ref = self.preparar()
            self.banco.finalizar(itens, cliente, 'Cartão', precos, ref, modalidade)
            pedido = self.banco.pedidos()[0]
            self.assertEqual((pedido['detalhes'], pedido['situacao']), (modalidade, 'Pedido registrado'))

    def test_boleto(self):
        itens, cliente, _, precos, ref = self.preparar()
        self.banco.finalizar(itens, cliente, 'Boleto', precos, ref)
        self.assertEqual(self.banco.pedidos()[0]['pagamento'], 'Boleto')
        self.assertEqual(self.banco.pedidos()[0]['situacao'], 'Pedido registrado')

    def test_dinheiro_nao_disponivel(self):
        itens, cliente, _, precos, ref = self.preparar()
        with self.assertRaises(ValueError):
            self.banco.finalizar(itens, cliente, 'Dinheiro', precos, ref)
        self.assertEqual(self.banco.pedidos(), [])
        self.assertEqual(self.banco.ler_carrinho(), itens)
        self.assertEqual(self.banco.produto(self.codigo)['estoque'], self.p['estoque'])

    def test_modalidade_invalida(self):
        itens, cliente, _, precos, ref = self.preparar()
        for pagamento in ('Cartão', 'Dinheiro', 'Outro'):
            with self.subTest(pagamento=pagamento), self.assertRaises(ValueError):
                self.banco.finalizar(itens, cliente, pagamento, precos, ref, 'Inválido')
        self.assertEqual(self.banco.pedidos(), [])

    def test_padroniza_pagamento_antigo(self):
        self.banco.finalizar(*self.preparar())
        with self.banco.conectar() as con:
            con.execute("UPDATE pedidos SET pagamento='Dinheiro (simulado)', situacao='Pagamento simulado'")
        novo = Banco(self.arquivo)
        pedido = novo.pedidos()[0]
        self.assertEqual(pedido['pagamento'], 'Dinheiro')
        self.assertEqual(pedido['situacao'], 'Pedido registrado')
        self.assertEqual(pedido['total'], self.p['preco'])

    def test_atualiza_banco_antigo(self):
        # Simula a tabela de pedidos anterior, sem as duas colunas novas.
        self.banco.finalizar(*self.preparar())
        with self.banco.conectar() as con:
            con.execute('ALTER TABLE pedidos DROP COLUMN detalhes')
            con.execute('ALTER TABLE pedidos DROP COLUMN situacao')
        novo = Banco(self.arquivo)
        self.assertEqual(len(novo.pedidos()), 1)
        self.assertEqual(novo.pedidos()[0]['situacao'], 'Pedido anterior')
        self.assertEqual(novo.pedidos()[0]['detalhes'], '')


    def test_conferencia_preco_antes_do_pagamento(self):
        itens, _, _, precos, _ = self.preparar()
        with self.banco.conectar() as con:
            con.execute('UPDATE produtos SET preco=? WHERE id=?', (9990, self.codigo))
        with self.assertRaisesRegex(ValueError, 'preço'):
            self.banco.conferir_carrinho(itens, precos)
        self.assertEqual(self.banco.pedidos(), [])
        self.assertEqual(self.banco.ler_carrinho(), itens)

    def test_limite_inteiro_sqlite(self):
        quantidade = MAX_TOTAL // MAX_PRECO + 1
        with self.banco.conectar() as con:
            con.execute('UPDATE produtos SET preco=?, estoque=? WHERE id=?', (MAX_PRECO, quantidade, self.codigo))
        itens = self.banco.alterar_carrinho(self.codigo, quantidade)
        with self.assertRaisesRegex(ValueError, 'limite'):
            self.banco.finalizar(itens, 'Cliente', 'Pix', {self.codigo: MAX_PRECO}, str(uuid4()))
        self.assertEqual(self.banco.pedidos(), [])
        self.assertEqual(self.banco.ler_carrinho(), itens)

    def test_variacao_fracionaria_carrinho(self):
        for variacao in (0.5, True, '2'):
            with self.assertRaises(ValueError):
                self.banco.alterar_carrinho(self.codigo, variacao)
        self.assertEqual(self.banco.ler_carrinho(), {})

    def test_sql_rejeita_valores_fracionarios(self):
        # Em bancos novos, o próprio SQLite também rejeita valores fracionários.
        with self.banco.conectar() as con:
            for campo in ('estoque', 'preco'):
                with self.subTest(campo=campo), self.assertRaises(sqlite3.IntegrityError):
                    con.execute(f'UPDATE produtos SET {campo}=? WHERE id=?', (1.5, self.codigo))
            with self.assertRaises(sqlite3.IntegrityError):
                con.execute('INSERT INTO carrinho VALUES (?, ?)', (self.codigo, 1.5))
        self.assertEqual(self.banco.produto(self.codigo)['estoque'], self.p['estoque'])

    def test_historico_agrupado(self):
        primeiro = self.banco.finalizar(*self.preparar())
        segundo = self.banco.finalizar(*self.preparar(2))
        pedidos, itens = self.banco.historico_com_itens()
        self.assertEqual([p['id'] for p in pedidos], [segundo, primeiro])
        self.assertEqual(itens[primeiro][0]['quantidade'], 1)
        self.assertEqual(itens[segundo][0]['quantidade'], 2)


if __name__ == '__main__':
    unittest.main()
