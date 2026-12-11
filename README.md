# Jari Loja Online

Projeto da disciplina de Linguagem de Programação III, do curso de ADS do IFAP, campus Laranjal do Jari. O projeto consiste em uma loja online de produtos de informática, utilizando Python, Flet e SQLite.

## Funcionamento

Ao abrir o aplicativo, o catálogo já está disponível, com 20 produtos na primeira execução. É possível pesquisar pelo nome, filtrar por categoria, ordenar por preço e consultar a disponibilidade em estoque.

Após adicionar um produto ao carrinho, basta conferir a quantidade, escolher uma das formas de pagamento, informar o nome e confirmar o pedido. O estoque é atualizado automaticamente após a compra. Os pedidos e o carrinho ficam salvos no banco de dados local, inclusive após fechar o programa.

## Formas de pagamento

- Pix: exibição de um QR Code local.
- Cartão: opção de crédito ou débito, com campos para o nome do titular, número, validade e código de segurança, é simulado logo fica só como demonstração e isso vale para os outross.
- Boleto: apresentação de uma referência do pedido.

Os pagamentos não realizam cobranças. Para testar o cartão, utilize dados fictícios e um dos números informados na tela, como `4242 4242 4242 4242`. Informe uma validade futura e três dígitos no código de segurança. O banco registra apenas a modalidade (crédito ou débito), sem guardar os dados do cartão.

## Modelagem do sistema

### Arquitetura do aplicativo

O `loja.py` contém a interface e os eventos do Flet, o `banco.py` realiza as operações no SQLite e o `recursos.py` verifica a imagem do Pix e os campos do cartão.

[![Arquitetura do aplicativo](docs/arquitetura.svg)](docs/arquitetura.svg)

### Diagrama entidade-relacionamento (DER)

O banco possui quatro tabelas: produtos, carrinho, pedidos e itens_pedido. Os preços são armazenados em centavos para evitar erros nos cálculos.

[![Diagrama entidade-relacionamento](docs/der.svg)](docs/der.svg)

## Como executar

É necessário ter Python 3.10 ou superior. Abra o CMD ou o terminal do VS Code na pasta do projeto e execute os comandos abaixo, um por vez:

```cmd
python -m pip install -r requirements.txt
python loja.py
```

O arquivo `loja.db` é criado automaticamente. Se estiver utilizando uma versão anterior, mantenha uma cópia do banco de dados para preservar seus pedidos. Os novos produtos são adicionados sem alterar o estoque existente.

As fotografias dependem de conexão com a internet. Quando uma foto não está disponível, o aplicativo exibe uma indicação no lugar da imagem. O QR Code fica na pasta `assets`.

Os testes ficam na pasta `tests` e servem para verificar o banco de dados, o QR Code e os campos do cartão. Não é necessário executá-los para utilizar a loja. Caso queira verificar essas funções, execute:

```cmd
python -m unittest discover -s tests -v
```

## Referências

- Documentação do Flet: https://flet.dev/docs/
- Controles de interface: https://flet.dev/docs/controls/column/ e https://flet.dev/docs/controls/row/
- Campos de texto e botões: https://flet.dev/docs/controls/textfield/ e https://flet.dev/docs/controls/button/
- Layout responsivo: https://flet.dev/docs/controls/responsiverow/
- Caixa de seleção: https://flet.dev/docs/controls/dropdown/
- Imagens: https://flet.dev/docs/controls/image/
- SQLite: https://docs.python.org/pt-br/3/library/sqlite3.html
- Material de aula de Linguagem de Programação III, professor Léo Serrão Barbosa, aulas 04 a 08.

## Créditos das fotografias

As fotografias são do Wikimedia Commons. Algumas variações do mesmo tipo de produto utilizam a mesma foto. As marcas e os modelos das imagens podem ser diferentes dos itens cadastrados. Os créditos e as licenças abaixo são referentes às fotografias.

| Produto | Fotografia e autor | Licença |
|---|---|---|
| Mouse | [PantheraLeo1359531](https://commons.wikimedia.org/wiki/File:Computerhardware_und_Peripherie_20240203_HOF07048_RAW-Export.png) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Teclado | [LupisSM](https://commons.wikimedia.org/wiki/File:TecladoUSB.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Headset | [PantheraLeo1359531](https://commons.wikimedia.org/wiki/File:Computerhardware_und_Peripherie_20240203_HOF07007_RAW-Export.png) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| SSD | [Contributers2020](https://commons.wikimedia.org/wiki/File:A_SATA_SSD.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Pendrive | [Dmitry Makeev](https://commons.wikimedia.org/wiki/File:Kingston_Technology_DataTraveler_G4_USB_flash_drive_USB_3.0_32_Gb.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| microSD | [Bautsch](https://commons.wikimedia.org/wiki/File:MicroSDXC.64GB.P1127590.jpg) | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Hub USB | [Maksym Kozlenko](https://commons.wikimedia.org/wiki/File:4-port_USB_hub.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Suporte | [Solijon Solayev](https://commons.wikimedia.org/wiki/File:Laptop_stand.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| HDMI | [Hama GmbH & Co KG](https://commons.wikimedia.org/wiki/File:HDMI-Kabel.jpg) | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| Webcam | [Pmwiki1](https://commons.wikimedia.org/wiki/File:Webcam_01.jpg) | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Cabo USB-C | [Flanoz](https://commons.wikimedia.org/wiki/File:USB_Type-C.jpg) | [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
