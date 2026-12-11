import sqlite3
from functools import wraps
from threading import RLock
from uuid import uuid4
import flet as ft
from banco import Banco, CATEGORIAS, PAGAMENTOS, moeda
from recursos import carregar_qr_pix, validar_cartao

FUNDO = '#F5F5F5'
BRANCO = '#FFFFFF'
ESCURO = '#242424'
DESTAQUE = '#245B85'
CINZA = '#666666'
BORDA = '#E1E1E1'

# Fotografias de exemplo do Wikimedia Commons. Créditos no README.
BASE_IMAGENS = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/'
IMAGENS = {'Mouse óptico USB': '5/58/Computerhardware_und_Peripherie_20240203_HOF07048_RAW-Export.png/330px-Computerhardware_und_Peripherie_20240203_HOF07048_RAW-Export.png',
    'Teclado compacto': 'e/e7/TecladoUSB.jpg/330px-TecladoUSB.jpg',
    'Headset P2': '3/39/Computerhardware_und_Peripherie_20240203_HOF07007_RAW-Export.png/500px-Computerhardware_und_Peripherie_20240203_HOF07007_RAW-Export.png',
    'SSD SATA 480 GB': '3/3e/A_SATA_SSD.jpg/330px-A_SATA_SSD.jpg',
    'Pendrive 32 GB': '6/6f/Kingston_Technology_DataTraveler_G4_USB_flash_drive_USB_3.0_32_Gb.jpg/330px-Kingston_Technology_DataTraveler_G4_USB_flash_drive_USB_3.0_32_Gb.jpg',
    'Cartão microSD 64 GB': '6/6d/MicroSDXC.64GB.P1127590.jpg/330px-MicroSDXC.64GB.P1127590.jpg',
    'Hub USB 4 portas': 'f/f0/4-port_USB_hub.jpg/330px-4-port_USB_hub.jpg',
    'Suporte para notebook': '4/43/Laptop_stand.jpg/250px-Laptop_stand.jpg',
    'Cabo HDMI 2 m': 'b/b0/HDMI-Kabel.jpg/500px-HDMI-Kabel.jpg',
    'Webcam USB HD': '5/55/Webcam_01.jpg/330px-Webcam_01.jpg',
    'Cabo USB-C 1 m': 'f/f6/USB_Type-C.jpg/250px-USB_Type-C.jpg',
}

# As fotos das variações ilustram o tipo de produto, não o modelo exato.
for nome, original in {
    'Mouse óptico USB 1600 DPI': 'Mouse óptico USB',
    'Teclado compacto ABNT2': 'Teclado compacto',
    'Headset P2 acolchoado': 'Headset P2',
    'SSD SATA 240 GB': 'SSD SATA 480 GB',
    'SSD SATA 960 GB': 'SSD SATA 480 GB',
    'Pendrive 64 GB': 'Pendrive 32 GB',
    'Cartão microSD 128 GB': 'Cartão microSD 64 GB',
    'Hub USB 4 portas com cabo': 'Hub USB 4 portas',
    'Cabo HDMI 3 m': 'Cabo HDMI 2 m',
}.items():
    IMAGENS[nome] = IMAGENS[original]


# Os eventos podem chegar juntos, o bloqueio mantém a interface e o carrinho em ordem.
def evento(funcao):
    @wraps(funcao)
    def executar(self, *args, **kwargs):
        with self.bloqueio:
            try:
                return funcao(self, *args, **kwargs)
            except sqlite3.Error:
                self.mensagem('Não foi possível acessar o banco. Tente novamente.', True)
    return executar


class Loja:
    def __init__(self, page):
        self.page = page
        self.banco = Banco()
        self.bloqueio = RLock()
        self.carrinho = self.banco.ler_carrinho()
        self.botoes_produtos = {}
        self.referencia = None
        self.pagamento_aberto = None
        self.catalogo_atual = None
        self.aba = 'Catálogo'
        self.menu_atual = None
        self.categoria = 'Todos'
        self.busca = ''
        self.cliente = ''
        self.ordem = 'Padrão'
        self.so_disponiveis = False
        self.pagina_montada = False
        self.botao_carrinho = None
        page.title = 'Jari Loja Online'
        page.bgcolor = FUNDO
        page.padding = 0
        page.theme_mode = ft.ThemeMode.LIGHT
        page.theme = ft.Theme(color_scheme_seed=DESTAQUE)
        self.menu = ft.Row(wrap=True, spacing=6)
        self.area = ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=24, vertical=16))
        self.aviso = ft.Text('', color=DESTAQUE, size=13)
        marca = ft.Row([
            ft.Icon(ft.Icons.STORE, color=BRANCO, size=25),
            ft.Text('Jari Loja Online', color=BRANCO, size=24, weight=ft.FontWeight.BOLD),
        ], spacing=8)
        self.tela = ft.Column([
            ft.Container(bgcolor='#202020', padding=ft.Padding.symmetric(horizontal=24, vertical=9),
                         content=marca),
            ft.Container(content=self.menu, padding=ft.Padding.symmetric(horizontal=24, vertical=5),
                         bgcolor='#2B2B2B', border=ft.Border(bottom=ft.BorderSide(1, '#454545'))),
            self.area,
            ft.Container(content=self.aviso, padding=ft.Padding.symmetric(horizontal=24, vertical=6),
                         bgcolor=BRANCO)
        ], expand=True, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.renderizar('Catálogo')

    def mostrar_tela(self, controles):
        # O cabeçalho e o menu permanecem na página; só muda o conteúdo da loja.
        self.area.content = ft.Column(controls=controles, expand=True,
                                      scroll=ft.ScrollMode.AUTO, spacing=14,
                                      horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.aviso.value = ''
        self.atualizar_menu()
        if not self.pagina_montada:
            self.page.add(self.tela)
            self.pagina_montada = True
        else:
            self.page.update()

    # Mantém a mesma aparência dos botões, inclusive durante o clique.
    def estilo_botao(self, principal=False, selecionado=False):
        return ft.ButtonStyle(
            bgcolor={ft.ControlState.DEFAULT: DESTAQUE if principal else ('#555555' if selecionado else '#333333'),
                     ft.ControlState.DISABLED: '#E5E7EB'},
            color={ft.ControlState.DEFAULT: BRANCO if principal else '#F5F5F5',
                   ft.ControlState.DISABLED: '#777777'},
            overlay_color={ft.ControlState.PRESSED: '#779DC0' if principal else '#707070',
                           ft.ControlState.HOVERED: '#487FA8' if principal else '#484848',
                           ft.ControlState.FOCUSED: '#487FA8' if principal else '#484848'},
            animation_duration=150,
            shape=ft.RoundedRectangleBorder(radius=6),
        )

    def botao(self, texto, acao, icone=None, ativo=True):
        return ft.Button(content=texto, icon=icone, on_click=acao, disabled=not ativo,
                         style=self.estilo_botao(principal=True))

    def painel(self, controles, **kwargs):
        return ft.Container(bgcolor=BRANCO, border_radius=5, border=ft.Border.all(1, BORDA), padding=16,
                            content=ft.Column(controles, spacing=10), **kwargs)

    def titulo(self, nome, subtitulo):
        return ft.Column([ft.Text(nome, size=26, weight=ft.FontWeight.BOLD, color=ESCURO),
                          ft.Text(subtitulo, color=CINZA)], spacing=3)

    @evento
    def navegar(self, aba):
        if aba in ('Catálogo', 'Carrinho', 'Meus pedidos'):
            self.renderizar(aba)

    def mensagem(self, texto, erro=False):
        self.aviso.value = texto
        self.aviso.color = '#B3261E' if erro else DESTAQUE
        self.page.update()

    def atualizar_menu(self):
        # Os cliques do menu anterior deixam de valer quando a tela é atualizada.
        sessao = object()
        self.menu_atual = sessao
        icones = {'Catálogo': ft.Icons.STORE, 'Carrinho': ft.Icons.SHOPPING_CART,
                  'Meus pedidos': ft.Icons.RECEIPT_LONG}

        def selecionar(aba):
            with self.bloqueio:
                if self.menu_atual is sessao:
                    self.navegar(aba)

        total = sum(self.carrinho.values())
        # Cada botão tem um evento de clique próprio e não depende da posição no menu.
        def acao_menu(nome):
            def clicar(e):
                selecionar(nome)
            return clicar

        self.botao_carrinho = None
        botoes = []
        for nome in ('Catálogo', 'Carrinho', 'Meus pedidos'):
            botao = ft.TextButton(content=f'Carrinho ({total})' if nome == 'Carrinho' else nome,
                                 icon=icones[nome], style=self.estilo_botao(selecionado=nome == self.aba),
                                 on_click=acao_menu(nome))
            if nome == 'Carrinho':
                self.botao_carrinho = botao
            botoes.append(botao)
        self.menu.controls = botoes

    def renderizar(self, aba=None):
        destino = aba or self.aba
        if destino not in ('Catálogo', 'Carrinho', 'Meus pedidos'):
            return
        # Lê o carrinho do banco antes de abrir a próxima tela.
        carrinho_anterior = self.carrinho
        self.carrinho = self.banco.ler_carrinho()
        telas = {'Catálogo': self.catalogo, 'Carrinho': self.tela_carrinho,
                 'Meus pedidos': self.historico}
        referencia_anterior = self.referencia
        try:
            controles = telas[destino]()
        except sqlite3.Error:
            self.carrinho = carrinho_anterior
            self.referencia = referencia_anterior
            raise
        self.pagamento_aberto = None
        if destino != 'Catálogo':
            self.catalogo_atual = None
            self.botoes_produtos.clear()
        self.aba = destino
        self.mostrar_tela(controles)

    # Monta o catálogo e refaz a lista quando o filtro muda.
    def catalogo(self):
        sessao = object()
        grade = ft.ResponsiveRow(spacing=10, run_spacing=10)
        filtros = ft.Row(wrap=True, spacing=5)
        resultado = ft.Text(color=CINZA, size=12)
        titulo = ft.Text('Todos os produtos', size=25, weight=ft.FontWeight.BOLD)

        def atualizar():
            todos = self.banco.listar()
            produtos = []
            busca = self.busca.strip().casefold()
            for p in todos:
                if self.categoria != 'Todos' and p['categoria'] != self.categoria:
                    continue
                if busca not in (p['nome'] + ' ' + p['descricao']).casefold():
                    continue
                if self.so_disponiveis and p['estoque'] == 0:
                    continue
                produtos.append(p)
            # A ordenação é feita depois de aplicar os filtros.
            if self.ordem == 'Menor preço':
                produtos.sort(key=lambda p: p['preco'])
            elif self.ordem == 'Maior preço':
                produtos.sort(key=lambda p: p['preco'], reverse=True)
            elif self.ordem == 'Nome A–Z':
                produtos.sort(key=lambda p: p['nome'].casefold())
            self.botoes_produtos.clear()
            grade.controls = [self.cartao(p, sessao) for p in produtos]
            resultado.value = f'{len(produtos)} produtos'
            titulo.value = 'Todos os produtos' if self.categoria == 'Todos' else self.categoria
            if not produtos:
                mensagem = ('Nenhum produto corresponde aos filtros.' if todos
                            else 'Nenhum produto disponível no catálogo.')
                grade.controls = [ft.Container(ft.Text(mensagem), padding=18, col=12)]
            filtros.controls = []
            for c in ('Todos', *CATEGORIAS):
                selecionado = c == self.categoria
                quantidade = sum(c == 'Todos' or p['categoria'] == c for p in todos)
                filtros.controls.append(ft.TextButton(
                    content=f'{c} ({quantidade})',
                    style=self.estilo_botao(selecionado=selecionado),
                    on_click=lambda e, cat=c: selecionar(cat)))

        def filtrar(acao):
            with self.bloqueio:
                if self.aba != 'Catálogo' or self.catalogo_atual is not sessao:
                    return
                try:
                    acao()
                    atualizar()
                    self.page.update()
                except sqlite3.Error:
                    self.mensagem('Não foi possível carregar os produtos.', True)

        def selecionar(cat):
            filtrar(lambda: setattr(self, 'categoria', cat))

        def pesquisar(e):
            filtrar(lambda: setattr(self, 'busca', e.control.value or ''))

        def ordenar(e):
            filtrar(lambda: setattr(self, 'ordem', e.control.value or 'Padrão'))

        def disponibilidade(e):
            filtrar(lambda: setattr(self, 'so_disponiveis', bool(e.control.value)))

        def limpar_filtros(e):
            with self.bloqueio:
                if self.catalogo_atual is not sessao or self.aba != 'Catálogo':
                    return
                self.categoria = 'Todos'
                self.busca = ''
                self.ordem = 'Padrão'
                self.so_disponiveis = False
                self.navegar('Catálogo')

        busca = ft.TextField(value=self.busca, hint_text='Buscar na loja', prefix_icon=ft.Icons.SEARCH,
                             bgcolor=BRANCO, on_change=pesquisar, border_radius=5, dense=True, expand=True)
        ordem = ft.Dropdown(value=self.ordem, width=170, dense=True, label='Ordenar por',
            options=[ft.DropdownOption(key=x, text=x) for x in ('Padrão', 'Menor preço', 'Maior preço', 'Nome A–Z')],
            on_select=ordenar)
        atualizar()
        self.catalogo_atual = sessao
        return [ft.Row([titulo, ft.Container(expand=True, height=1), resultado]),
                ft.Row([busca, ordem]),
                self.painel([ft.Text('Categorias', weight=ft.FontWeight.BOLD), filtros,
                    ft.Row([ft.Checkbox(label='Em estoque', value=self.so_disponiveis,
                                       on_change=disponibilidade),
                            ft.TextButton('Limpar filtros', on_click=limpar_filtros)], wrap=True)]),
                grade]

    def foto(self, p, altura=125):
        # Alguns modelos usam a mesma fotografia ilustrativa da categoria.
        nome = IMAGENS.get(p.get('foto'))
        if nome:
            return ft.Image(src=BASE_IMAGENS + nome, height=altura, fit=ft.BoxFit.CONTAIN,
                            error_content=ft.Text('Imagem indisponível', size=12, color=CINZA))
        return ft.Container(height=altura, alignment=ft.Alignment.CENTER,
                            content=ft.Column([ft.Icon(ft.Icons.INVENTORY_2, size=38, color='#9CA3AF'),
                                               ft.Text('Sem fotografia', size=12, color=CINZA)],
                                              horizontal_alignment=ft.CrossAxisAlignment.CENTER, tight=True))

    def cartao(self, p, sessao):
        # Considera também as unidades que já estão no carrinho.
        disponivel = p['estoque'] > self.carrinho.get(p['id'], 0)
        botao = self.botao('Adicionar ao carrinho' if disponivel else ('Esgotado' if not p['estoque'] else 'Limite no carrinho'), lambda e: self.adicionar(p['id'], origem=sessao), ativo=disponivel)
        self.botoes_produtos[p['id']] = botao
        return ft.Container(col={'xs': 12, 'sm': 6, 'md': 4, 'xl': 3},
            bgcolor=BRANCO, border_radius=5, border=ft.Border.all(1, BORDA), padding=12,
            content=ft.Column([
                ft.Container(content=self.foto(p), alignment=ft.Alignment.CENTER, height=130),
                ft.Text(p['categoria'], color=CINZA, size=11),
                ft.Container(height=36, content=ft.Text(p['nome'], size=15,
                    weight=ft.FontWeight.W_500, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS)),
                ft.Container(height=32, content=ft.Text(p['descricao'], size=11, color=CINZA,
                    max_lines=2, overflow=ft.TextOverflow.ELLIPSIS)),
                ft.Text(moeda(p['preco']), color=ESCURO, size=23, weight=ft.FontWeight.BOLD),
                ft.Text(f"{p['estoque']} unidades disponíveis" if p['estoque'] else 'Esgotado',
                        size=11, color='#3B6B44' if p['estoque'] else '#9C3030'),
                botao,
            ], spacing=5, horizontal_alignment=ft.CrossAxisAlignment.STRETCH))

    @evento
    def adicionar(self, codigo, origem=None, referencia=None):
        if self.aba not in ('Catálogo', 'Carrinho'):
            return
        if origem is not None and (self.aba != 'Catálogo' or self.catalogo_atual is not origem):
            return
        if referencia is not None and (self.aba != 'Carrinho' or self.referencia != referencia):
            return
        if self.pagamento_aberto:
            return
        try:
            self.carrinho = self.banco.alterar_carrinho(codigo, 1)
        except ValueError as erro:
            self.mensagem(str(erro), True)
            return
        if self.aba == 'Catálogo':
            # Atualiza somente o botão e o contador, sem perder a posição da página.
            p = self.banco.produto(codigo)
            botao = self.botoes_produtos.get(codigo)
            if botao:
                limite = not p or self.carrinho.get(codigo, 0) >= p['estoque']
                botao.disabled = limite
                if not p or not p['estoque']:
                    botao.content = 'Esgotado'
                elif limite:
                    botao.content = 'Limite no carrinho'
                else:
                    botao.content = 'Adicionar ao carrinho'
            if self.botao_carrinho is not None:
                self.botao_carrinho.content = f'Carrinho ({sum(self.carrinho.values())})'
        else:
            self.renderizar()
        self.mensagem('Produto adicionado ao carrinho.')

    @evento
    def diminuir(self, codigo, tudo=False, referencia=None):
        if self.aba != 'Carrinho' or self.referencia != referencia or self.pagamento_aberto:
            return
        self.carrinho = self.banco.alterar_carrinho(codigo, -1, tudo)
        self.renderizar()

    # Calcula os subtotais com os preços atuais do banco.
    def tela_carrinho(self):
        produtos = {p['id']: p for p in self.banco.listar()}
        self.referencia = None
        if not self.carrinho:
            return [self.titulo('Carrinho', 'Confira os produtos antes de finalizar.'),
                    self.painel([ft.Text('Seu carrinho está vazio.'), self.botao('Ver catálogo', lambda e: self.navegar('Catálogo'))])]
        # Cada montagem do carrinho recebe uma nova referência.
        referencia = str(uuid4())
        linhas = []
        total = 0
        valido = True
        precos = {}
        for codigo, qtd in self.carrinho.items():
            p = produtos.get(codigo)
            if p:
                total += p['preco'] * qtd
                precos[codigo] = p['preco']
            valido = valido and bool(p and qtd <= p['estoque'])
            linhas.append(self.painel([
                ft.Row([ft.Column([ft.Text(p['nome'] if p else 'Produto removido', weight=ft.FontWeight.BOLD),
                                   ft.Text(moeda(p['preco'] * qtd) if p else 'Indisponível', color=DESTAQUE),
                                   ft.Text(f"Estoque: {p['estoque']} unidades" if p else 'Produto indisponível',
                                           color=CINZA if p and qtd <= p['estoque'] else '#B3261E', size=12)], expand=True),
                        ft.IconButton(icon=ft.Icons.REMOVE, tooltip='Diminuir', on_click=lambda e, c=codigo: self.diminuir(c, referencia=referencia)),
                        ft.Text(str(qtd)),
                        ft.IconButton(icon=ft.Icons.ADD, tooltip='Aumentar', disabled=not p or qtd >= p['estoque'], on_click=lambda e, c=codigo: self.adicionar(c, referencia=referencia)),
                        ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, tooltip='Remover', on_click=lambda e, c=codigo: self.diminuir(c, True, referencia))])
            ]))
        self.referencia = referencia
        itens = self.carrinho.copy()

        # Cada botão abre o pagamento correspondente, sem depender de outra seleção.
        def pix(e):
            self.iniciar_pagamento(itens, precos, referencia, 'Pix')

        def cartao(e):
            self.iniciar_pagamento(itens, precos, referencia, 'Cartão')

        def boleto(e):
            self.iniciar_pagamento(itens, precos, referencia, 'Boleto')

        botoes = ft.Row([
            ft.Button('Pix', on_click=pix, disabled=not valido),
            ft.Button('Cartão', on_click=cartao, disabled=not valido),
            ft.Button('Boleto', on_click=boleto, disabled=not valido),
        ], wrap=True)
        resumo = self.painel([ft.Text('Resumo do pedido', size=18, weight=ft.FontWeight.BOLD),
                             ft.Text(f'{sum(itens.values())} unidade(s)'),
                             ft.Text(moeda(total), size=28, color=DESTAQUE, weight=ft.FontWeight.BOLD),
                             ft.Text('Forma de pagamento'), botoes,
                             *([] if valido else [ft.Text('Ajuste as quantidades para continuar.', color='#B3261E')])])
        resumo.col = {'xs': 12, 'lg': 4}
        return [self.titulo('Meu carrinho', f'{sum(itens.values())} itens na compra'),
                ft.ResponsiveRow([ft.Column(linhas, col={'xs': 12, 'lg': 8}), resumo],
                                 vertical_alignment=ft.CrossAxisAlignment.START, spacing=16)]

    @evento
    def iniciar_pagamento(self, itens, precos, referencia, pagamento):
        if self.aba != 'Carrinho' or referencia != self.referencia or self.pagamento_aberto:
            return
        if pagamento not in PAGAMENTOS:
            self.mensagem('Forma de pagamento inválida.', True)
            return
        try:
            self.banco.conferir_carrinho(itens, precos)
        except ValueError as erro:
            self.renderizar('Carrinho')
            self.mensagem(str(erro), True)
            return
        self.abrir_pagamento(itens, precos, referencia, pagamento)

    def abrir_pagamento(self, itens, precos, referencia, pagamento):
        total = sum(precos[codigo] * qtd for codigo, qtd in itens.items())
        tentativa = object()
        cliente = ft.TextField(label='Nome do cliente', value=self.cliente)
        aviso_nome = ft.Text('Informe o nome do cliente para confirmar o pedido.',
                             color='#B3261E', size=15, weight=ft.FontWeight.BOLD, visible=False)
        aviso = ft.Text('', color='#B3261E', size=13)
        modalidade = None
        campos_cartao = {}
        avisos_cartao = {}

        # O QR Code é um arquivo local. Não há comunicação com bancos mesmo.
        if pagamento == 'Pix':
            imagem = carregar_qr_pix()
            foto = (ft.Image(src=imagem, width=170, height=170, fit=ft.BoxFit.CONTAIN,
                            error_content=ft.Text('QR Code indisponível.'))
                    if imagem else ft.Text('QR Code indisponível.'))
            campos = [ft.Text('QR Code'), foto]
        elif pagamento == 'Cartão':
            modalidade = ft.RadioGroup(value='Crédito', content=ft.Row([
                ft.Radio(value='Crédito', label='Crédito'),
                ft.Radio(value='Débito', label='Débito')], wrap=True))
            campos_cartao = {
                'titular': ft.TextField(label='Nome do titular', hint_text='Nome impresso no cartão', max_length=100),
                'numero': ft.TextField(label='Número do cartão', hint_text='0000 0000 0000 0000', max_length=23),
                'validade': ft.TextField(label='Validade', hint_text='MM/AA', max_length=5),
                'cvv': ft.TextField(label='Código de segurança (CVV)', password=True, max_length=3),
            }
            campos = [ft.Text('Tipo de cartão'), modalidade,
                      ft.Text('Dados do cartão', size=18, weight=ft.FontWeight.BOLD),
                      ft.Text('Use dados fictícios. Números de teste: 4242 4242 4242 4242 ou 5555 5555 5555 4444.',
                              color=CINZA, size=12, selectable=True)]
            for chave, campo in campos_cartao.items():
                aviso_campo = ft.Text('', color='#B3261E', size=13, visible=False)
                avisos_cartao[chave] = aviso_campo
                campos.extend([campo, aviso_campo])
        else:
            # Esta referência é interna, não uma linha digitável de boleto bancário.
            campos = [ft.Text('Referência do boleto'),
                      ft.Text(f'BOLETO-{referencia[:8].upper()}', selectable=True)]

        # O aviso fica abaixo do campo e desaparece quando o nome é preenchido.
        def validar_nome(e=None):
            with self.bloqueio:
                if self.pagamento_aberto is not tentativa:
                    return
                if aviso_nome.visible and (cliente.value or '').strip():
                    aviso_nome.visible = False
                    cliente.border_color = None
                    cliente.focused_border_color = None
                    self.page.update()

        cliente.on_change = validar_nome

        # Cada campo mostra o próprio erro, sem guardar os dados do cartão no banco.
        def conferir_cartao():
            erros = validar_cartao(**{chave: campo.value or '' for chave, campo in campos_cartao.items()})
            for chave, campo in campos_cartao.items():
                aviso_campo = avisos_cartao[chave]
                aviso_campo.value = erros.get(chave, '')
                aviso_campo.visible = chave in erros
                campo.border_color = '#B3261E' if chave in erros else None
                campo.focused_border_color = campo.border_color
            return not erros

        def limpar_cartao():
            for campo in campos_cartao.values():
                campo.value = ''

        # Só mostra os erros durante a edição se o usuário já tentou confirmar.
        def editar_cartao(e):
            with self.bloqueio:
                if self.pagamento_aberto is tentativa and any(a.visible for a in avisos_cartao.values()):
                    conferir_cartao()
                    self.page.update()

        for campo in campos_cartao.values():
            campo.on_change = editar_cartao

        # Mantém o nome ao voltar, mas descarta os dados do cartão.
        def voltar(e):
            with self.bloqueio:
                if self.pagamento_aberto is not tentativa:
                    return
                self.cliente = cliente.value or ''
                try:
                    self.renderizar('Carrinho')
                    limpar_cartao()
                except sqlite3.Error:
                    aviso.value = 'Não foi possível voltar. Tente novamente.'
                    self.page.update()

        def pagar(e):
            with self.bloqueio:
                if self.pagamento_aberto is not tentativa or confirmar.disabled:
                    return
                self.cliente = (cliente.value or '').strip()
                aviso_nome.visible = not bool(self.cliente)
                cliente.border_color = '#B3261E' if aviso_nome.visible else None
                cliente.focused_border_color = cliente.border_color
                cartao_valido = conferir_cartao() if campos_cartao else True
                if aviso_nome.visible or not cartao_valido:
                    aviso.value = ''
                    self.page.update()
                    return
                opcao = modalidade.value if modalidade is not None else ''
                # O banco confere os itens novamente antes de registrar a venda.
                # Desabilita os botões enquanto o pedido é registrado.
                confirmar.disabled = cancelar.disabled = True
                aviso.value = ''
                try:
                    pedido = self.banco.finalizar(itens, self.cliente, pagamento, precos, referencia, opcao)
                except ValueError as erro:
                    confirmar.disabled = cancelar.disabled = False
                    aviso.value = str(erro)
                    self.page.update()
                    return
                except sqlite3.Error:
                    confirmar.disabled = cancelar.disabled = False
                    aviso.value = 'Não foi possível registrar o pedido. Tente novamente.'
                    self.page.update()
                    return
                limpar_cartao()
                self.pagamento_aberto = None
                self.concluir_pedido(pedido)

        cancelar = ft.TextButton('Voltar ao carrinho', on_click=voltar)
        confirmar = ft.Button('Confirmar pedido', on_click=pagar)
        painel = self.painel([
            ft.Text(moeda(total), size=28, weight=ft.FontWeight.BOLD, color=DESTAQUE),
            cliente, aviso_nome, *campos, aviso,
            ft.Row([confirmar, cancelar], wrap=True),
            ft.Text('Sem cobrança real.', color=CINZA, size=12),
        ], width=460)
        self.pagamento_aberto = tentativa
        self.mostrar_tela([self.titulo('Pagamento', pagamento), painel])

    def concluir_pedido(self, pedido):
        # A compra já foi gravada. Não depende de uma nova consulta para exibir a confirmação.
        self.referencia = None
        self.carrinho.clear()
        self.cliente = ''
        self.aba = 'Compra concluída'
        self.mostrar_tela([self.titulo('Pedido registrado', f'Pedido #{pedido:04d}'),
            self.painel([ft.Text('Seu pedido foi registrado com sucesso.', size=18),
                ft.Row([self.botao('Continuar comprando', lambda e: self.navegar('Catálogo')),
                        ft.TextButton('Ver meus pedidos', on_click=lambda e: self.navegar('Meus pedidos'))], wrap=True)])])

    def historico(self):
        # A loja é local e não possui cadastro de contas.
        pedidos, por_pedido = self.banco.historico_com_itens()
        telas = [self.titulo('Meus pedidos', 'Compras registradas neste dispositivo.')]
        for p in pedidos:
            itens = por_pedido[p['id']]
            telas.append(self.painel([ft.Text(f"Pedido #{p['id']:04d} • {p['data']}", weight=ft.FontWeight.BOLD),
                ft.Text(f"{p['cliente']} | {p['pagamento']}", color=CINZA),
                ft.Text(p['situacao'], color=CINZA, size=12),
                *([ft.Text(p['detalhes'], size=12)] if p['detalhes'] else []),
                *[ft.Text(f"{i['quantidade']} x {i['nome']} — {moeda(i['quantidade'] * i['preco'])}") for i in itens],
                ft.Text(moeda(p['total']), color=DESTAQUE, size=19, weight=ft.FontWeight.BOLD)]))
        if not pedidos:
            telas.append(self.painel([ft.Text('Nenhum pedido registrado.')]))
        return telas



def main(page: ft.Page):
    try:
        Loja(page)
    except sqlite3.Error:
        page.add(ft.Text('Não foi possível abrir o banco de dados. Verifique se a pasta do programa permite gravação.'))


if __name__ == '__main__':
    ft.run(main)
