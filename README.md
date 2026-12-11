# Jari Loja Online

Projeto da disciplina de Linguagem de Programação III, do curso de ADS do IFAP, campus Laranjal do Jari. O projeto consiste em uma loja online de produtos de informática, utilizando Python, Flet e SQLite.

## Funcionamento

A loja possui 20 produtos, com opções de pesquisa, filtro por categoria, ordenação por preço e consulta de estoque.

O usuário pode adicionar produtos ao carrinho, alterar as quantidades, escolher a forma de pagamento e finalizar o pedido. O carrinho e os pedidos são armazenados no SQLite, e o estoque é atualizado após cada compra.

## Formas de pagamento

- Pix: pagamento por QR Code.
- Cartão: crédito ou débito, com preenchimento dos dados do cartão.
- Boleto: geração de uma referência para o pedido.

Todas as formas de pagamento são demonstrativas, sem cobranças reais. Para testar o cartão, utilize apenas dados fictícios.

## Modelagem do sistema

### Arquitetura do aplicativo

[![Arquitetura do aplicativo](docs/arquitetura.svg)](docs/arquitetura.svg)

### Diagrama entidade-relacionamento (DER)

[![Diagrama entidade-relacionamento](docs/der.svg)](docs/der.svg)

## Como executar

Com o Python 3.10 ou superior instalado, abra o terminal na pasta do projeto e execute:

```cmd
python -m pip install -r requirements.txt
python loja.py
```

O banco de dados `loja.db` é criado automaticamente na primeira execução. As fotografias dos produtos dependem de conexão com a internet.

## Testes

Os testes do banco de dados e dos recursos do aplicativo estão na pasta `tests`.

```cmd
python -m unittest discover -s tests -v
```

## Referências

- [Documentação oficial do Flet](https://flet.dev/docs/)
- [Documentação do SQLite em Python](https://docs.python.org/pt-br/3/library/sqlite3.html)
- Material de aula de Linguagem de Programação III, professor Léo Serrão Barbosa, aulas 04 a 08 e dos slides também.

## Créditos das fotografias

As fotografias são do Wikimedia Commons e possuem caráter ilustrativo.

| Produto | Autor e fotografia | Licença |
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
