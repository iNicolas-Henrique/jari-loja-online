import sqlite3
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

ARQUIVO = Path(__file__).with_name('loja.db')
CATEGORIAS = ('Periféricos', 'Armazenamento', 'Acessórios')
PAGAMENTOS = ('Pix', 'Cartão', 'Boleto')
MAX_PRECO = 999999900  # Centavos.
MAX_TOTAL = 2**63 - 1  # Limite de INTEGER no SQLite,no inicio eu me confudi todo mexendo nisso.
PRODUTOS = [
    ('Mouse óptico USB', 'Periféricos', 'Mouse com fio para uso diário.', 3990, 15),
    ('Teclado compacto', 'Periféricos', 'Teclado USB de tamanho reduzido.', 7990, 12),
    ('Headset P2', 'Periféricos', 'Fone de ouvido com microfone.', 8990, 10),
    ('SSD SATA 480 GB', 'Armazenamento', 'Unidade de armazenamento de 2,5 polegadas.', 22990, 8),
    ('Pendrive 32 GB', 'Armazenamento', 'Memória portátil USB.', 2990, 20),
    ('Cartão microSD 64 GB', 'Armazenamento', 'Cartão de memória para dispositivos compatíveis.', 4990, 14),
    ('Hub USB 4 portas', 'Acessórios', 'Expansão de portas USB.', 5990, 9),
    ('Suporte para notebook', 'Acessórios', 'Suporte para elevar o notebook.', 6990, 8),
    ('Cabo HDMI 2 m', 'Acessórios', 'Cabo para transmissão de áudio e vídeo.', 2490, 18),
]

NOVOS_PRODUTOS = [
    ('Mouse óptico USB 1600 DPI', 'Periféricos', 'Mouse com fio e resolução de 1600 DPI.', 4990, 18),
    ('Teclado compacto ABNT2', 'Periféricos', 'Teclado USB com layout brasileiro.', 9990, 12),
    ('Headset P2 acolchoado', 'Periféricos', 'Fone com microfone e almofadas nas conchas.', 11990, 10),
    ('SSD SATA 240 GB', 'Armazenamento', 'SSD de 2,5 polegadas para computadores e notebooks.', 14990, 15),
    ('SSD SATA 960 GB', 'Armazenamento', 'SSD de alta capacidade com interface SATA.', 39990, 8),
    ('Pendrive 64 GB', 'Armazenamento', 'Memória USB para transportar arquivos.', 4490, 20),
    ('Cartão microSD 128 GB', 'Armazenamento', 'Cartão de memória para aparelhos compatíveis.', 7990, 14),
    ('Hub USB 4 portas com cabo', 'Acessórios', 'Hub com cabo para conectar até quatro dispositivos.', 6990, 12),
    ('Cabo HDMI 3 m', 'Acessórios', 'Cabo de três metros para áudio e vídeo.', 3990, 20),
    ('Webcam USB HD', 'Periféricos', 'Câmera USB para videochamadas e aulas online.', 12990, 9),
    ('Cabo USB-C 1 m', 'Acessórios', 'Cabo para carregamento e transferência de dados.', 3490, 25),
]



def moeda(centavos):
    return 'R$ ' + f'{Decimal(centavos)/100:,.2f}'.replace(',', '_').replace('.', ',').replace('_', '.')


def dados_pagamento(pagamento, modalidade=''):
    # O pedido registra apenas a modalidade do cartão, sem os dados preenchidos.
    if pagamento == 'Cartão':
        if modalidade not in ('Crédito', 'Débito'):
            raise ValueError('Escolha crédito ou débito.')
        return modalidade, 'Pedido registrado'
    if pagamento in ('Pix', 'Boleto'):
        return '', 'Pedido registrado'
    raise ValueError('Selecione a forma de pagamento.')


class Banco:
    def __init__(self, arquivo=ARQUIVO):
        self.arquivo = arquivo
        self.criar_tabelas()

    @contextmanager
    def conectar(self):
        conexao = sqlite3.connect(self.arquivo, timeout=10)
        conexao.row_factory = sqlite3.Row
        try:
            conexao.execute('PRAGMA foreign_keys = ON')
            with conexao:
                yield conexao
        finally:
            conexao.close()

    def criar_tabelas(self):
        with self.conectar() as con:
            con.executescript('''
                CREATE TABLE IF NOT EXISTS produtos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    categoria TEXT NOT NULL,
                    descricao TEXT NOT NULL,
                    preco INTEGER NOT NULL CHECK(typeof(preco) = 'integer' AND preco > 0),
                    estoque INTEGER NOT NULL CHECK(typeof(estoque) = 'integer' AND estoque >= 0),
                    ativo INTEGER NOT NULL DEFAULT 1 CHECK(ativo IN (0,1)),
                    foto TEXT
                );
                CREATE TABLE IF NOT EXISTS pedidos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cliente TEXT NOT NULL,
                    pagamento TEXT NOT NULL,
                    data TEXT NOT NULL DEFAULT (strftime('%d/%m/%Y %H:%M', 'now', 'localtime')),
                    total INTEGER NOT NULL CHECK(typeof(total) = 'integer' AND total > 0),
                    referencia TEXT,
                    detalhes TEXT NOT NULL DEFAULT '',
                    situacao TEXT NOT NULL DEFAULT 'Pedido anterior'
                );
                CREATE TABLE IF NOT EXISTS itens_pedido (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    pedido_id INTEGER NOT NULL REFERENCES pedidos(id),
                    produto_id INTEGER NOT NULL REFERENCES produtos(id),
                    nome TEXT NOT NULL,
                    preco INTEGER NOT NULL CHECK(typeof(preco) = 'integer' AND preco > 0),
                    quantidade INTEGER NOT NULL CHECK(typeof(quantidade) = 'integer' AND quantidade > 0)
                );
                CREATE TABLE IF NOT EXISTS carrinho (
                    produto_id INTEGER PRIMARY KEY REFERENCES produtos(id),
                    quantidade INTEGER NOT NULL CHECK(typeof(quantidade) = 'integer' AND quantidade > 0)
                );
            ''')
            con.execute('BEGIN IMMEDIATE')
            # Acrescenta as colunas que faltam em bancos de versões anteriores.
            colunas = {c['name'] for c in con.execute('PRAGMA table_info(produtos)')}
            if 'foto' not in colunas:
                con.execute('ALTER TABLE produtos ADD COLUMN foto TEXT')
                con.executemany('UPDATE produtos SET foto=? WHERE nome=?',
                                [(p[0], p[0]) for p in PRODUTOS])
            colunas = {c['name'] for c in con.execute('PRAGMA table_info(pedidos)')}
            if 'referencia' not in colunas:
                con.execute('ALTER TABLE pedidos ADD COLUMN referencia TEXT')
            if 'detalhes' not in colunas:
                con.execute("ALTER TABLE pedidos ADD COLUMN detalhes TEXT NOT NULL DEFAULT ''")
            if 'situacao' not in colunas:
                con.execute("ALTER TABLE pedidos ADD COLUMN situacao TEXT NOT NULL DEFAULT 'Pedido anterior'")
            # Padroniza os textos de pedidos antigos sem alterar valores ou estoque.
            for forma in (*PAGAMENTOS, 'Dinheiro'):
                con.execute('UPDATE pedidos SET pagamento=? WHERE pagamento=?',
                            (forma, forma + ' (simulado)'))
            con.execute("UPDATE pedidos SET situacao='Pedido registrado' WHERE situacao='Pagamento simulado'")
            con.execute("UPDATE pedidos SET situacao='Pedido anterior' WHERE situacao='Simulação anterior'")
            con.execute('CREATE UNIQUE INDEX IF NOT EXISTS pedido_referencia ON pedidos(referencia)')
            # Na primeira execução, cadastra os produtos originais.
            if not con.execute('SELECT 1 FROM produtos LIMIT 1').fetchone():
                con.executemany('INSERT INTO produtos (nome, categoria, descricao, preco, estoque, foto) VALUES (?, ?, ?, ?, ?, ?)',
                                [(*p, p[0]) for p in PRODUTOS])
            # Em bancos antigos, acrescenta somente os novos produtos que ainda não existem.
            for produto in NOVOS_PRODUTOS:
                nome = produto[0]
                if not con.execute('SELECT 1 FROM produtos WHERE nome=? OR foto=?', (nome, nome)).fetchone():
                    con.execute('INSERT INTO produtos (nome, categoria, descricao, preco, estoque, foto) VALUES (?, ?, ?, ?, ?, ?)',
                                (*produto, nome))

            # Retira o produto do catálogo antigo, sem apagar compras já registradas.
            removido = 'Mousepad de tecido'
            ids = con.execute('SELECT id FROM produtos WHERE nome=? OR foto=?',
                              (removido, removido)).fetchall()
            for linha in ids:
                codigo = linha['id']
                con.execute('DELETE FROM carrinho WHERE produto_id=?', (codigo,))
                if con.execute('SELECT 1 FROM itens_pedido WHERE produto_id=?', (codigo,)).fetchone():
                    con.execute('UPDATE produtos SET ativo=0, estoque=0, foto=NULL WHERE id=?', (codigo,))
                else:
                    con.execute('DELETE FROM produtos WHERE id=?', (codigo,))

    def listar(self):
        with self.conectar() as con:
            return [dict(p) for p in con.execute('SELECT * FROM produtos WHERE ativo = 1 ORDER BY id')]

    def produto(self, codigo):
        with self.conectar() as con:
            linha = con.execute('SELECT * FROM produtos WHERE id=? AND ativo=1', (codigo,)).fetchone()
            return dict(linha) if linha else None

    def ler_carrinho(self):
        with self.conectar() as con:
            return {p['produto_id']: p['quantidade'] for p in con.execute('SELECT * FROM carrinho')}

    def alterar_carrinho(self, codigo, variacao=0, remover=False):
        # Confere o estoque antes de acrescentar unidades ao carrinho.
        if type(variacao) is not int:
            raise ValueError('A quantidade deve ser inteira.')
        with self.conectar() as con:
            con.execute('BEGIN IMMEDIATE')
            linha = con.execute('SELECT quantidade FROM carrinho WHERE produto_id=?', (codigo,)).fetchone()
            quantidade = linha['quantidade'] if linha else 0
            nova = 0 if remover else max(0, quantidade + variacao)
            if variacao > 0 and not remover:
                p = con.execute('SELECT estoque FROM produtos WHERE id=? AND ativo=1', (codigo,)).fetchone()
                if not p or nova > p['estoque']:
                    raise ValueError('Quantidade indisponível em estoque.')
            if nova == 0:
                con.execute('DELETE FROM carrinho WHERE produto_id=?', (codigo,))
            else:
                con.execute('INSERT INTO carrinho VALUES (?, ?) ON CONFLICT(produto_id) DO UPDATE SET quantidade=excluded.quantidade', (codigo, nova))
            return {p['produto_id']: p['quantidade'] for p in con.execute('SELECT * FROM carrinho')}

    def conferir_carrinho(self, carrinho, precos):
        with self.conectar() as con:
            con.execute('BEGIN')
            return self._conferir_itens(con, carrinho, precos)

    def _conferir_itens(self, con, carrinho, precos):
        # A conferência é repetida dentro da transação que registra a venda.
        if not carrinho:
            raise ValueError('O carrinho está vazio.')
        atual = {p['produto_id']: p['quantidade'] for p in con.execute('SELECT * FROM carrinho')}
        if atual != carrinho:
            raise ValueError('O carrinho foi alterado. Confira os itens novamente.')
        # Guarda o preço e o nome da venda para manter o valor original no histórico.
        itens = []
        total = 0
        for codigo, quantidade in carrinho.items():
            produto = con.execute('SELECT * FROM produtos WHERE id=? AND ativo=1', (codigo,)).fetchone()
            if (type(quantidade) is not int or quantidade <= 0 or not produto
                    or type(produto['estoque']) is not int or quantidade > produto['estoque']):
                raise ValueError('Verifique a disponibilidade dos produtos no carrinho.')
            if type(produto['preco']) is not int or not 0 < produto['preco'] <= MAX_PRECO:
                raise ValueError('Preço inválido. Confira o catálogo.')
            if precos.get(codigo) != produto['preco']:
                raise ValueError('O preço de um produto mudou. Confira o novo total antes de finalizar.')
            itens.append((codigo, produto['nome'], produto['preco'], quantidade))
            total += produto['preco'] * quantidade
        if total > MAX_TOTAL:
            raise ValueError('O total do pedido ultrapassa o limite permitido.')
        return itens, total

    def finalizar(self, carrinho, cliente, pagamento, precos, referencia, modalidade=''):
        cliente = cliente.strip()
        if not cliente:
            raise ValueError('Informe o nome do cliente.')
        if pagamento not in PAGAMENTOS:
            raise ValueError('Selecione a forma de pagamento.')
        if not carrinho:
            raise ValueError('O carrinho está vazio.')
        if not referencia:
            raise ValueError('Referência do pedido ausente.')
        with self.conectar() as con:
            # A venda e a baixa do estoque fazem parte da mesma transação.
            con.execute('BEGIN IMMEDIATE')
            # A referência identifica a tentativa de compra e evita registrar a mesma venda duas vezes.
            anterior = con.execute('SELECT id FROM pedidos WHERE referencia=?', (referencia,)).fetchone()
            if anterior:
                return anterior['id']
            itens, total = self._conferir_itens(con, carrinho, precos)
            detalhes, situacao = dados_pagamento(pagamento, modalidade)
            pedido = con.execute('''INSERT INTO pedidos
                (cliente, pagamento, total, referencia, detalhes, situacao)
                VALUES (?, ?, ?, ?, ?, ?)''',
                (cliente, pagamento, total, referencia, detalhes, situacao)).lastrowid
            for codigo, nome, preco, quantidade in itens:
                con.execute('INSERT INTO itens_pedido (pedido_id, produto_id, nome, preco, quantidade) VALUES (?, ?, ?, ?, ?)', (pedido, codigo, nome, preco, quantidade))
                con.execute('UPDATE produtos SET estoque=estoque-? WHERE id=?', (quantidade, codigo))
            con.execute('DELETE FROM carrinho')
            return pedido

    def pedidos(self):
        with self.conectar() as con:
            return [dict(p) for p in con.execute('SELECT * FROM pedidos ORDER BY id DESC')]

    def historico_com_itens(self):
        # Agrupa os itens por pedido para montar o histórico sem consultar cada venda separadamente.
        with self.conectar() as con:
            con.execute('BEGIN')
            pedidos = [dict(p) for p in con.execute('SELECT * FROM pedidos ORDER BY id DESC')]
            por_pedido = {p['id']: [] for p in pedidos}
            for item in con.execute('SELECT * FROM itens_pedido ORDER BY id'):
                por_pedido[item['pedido_id']].append(dict(item))
            return pedidos, por_pedido

    def itens(self, pedido):
        with self.conectar() as con:
            return [dict(i) for i in con.execute('SELECT * FROM itens_pedido WHERE pedido_id=? ORDER BY id', (pedido,))]
