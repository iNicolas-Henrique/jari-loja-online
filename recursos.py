from datetime import date
from io import BytesIO
from pathlib import Path

from PIL import Image

QR_PIX = Path(__file__).resolve().parent / 'assets' / 'pix_demo.png'


def carregar_qr_pix(arquivo=QR_PIX):
    # Confere a imagem antes de exibi-la. O pagamento funciona mesmo sem o QR Code e também por conta de ser um QR code simulado.
    try:
        with Path(arquivo).open('rb') as f:
            dados = f.read(2_000_001)
        if len(dados) > 2_000_000:
            return None
        with Image.open(BytesIO(dados)) as imagem:
            if imagem.format != 'PNG' or max(imagem.size) > 2048:
                return None
            imagem.verify()
        with Image.open(BytesIO(dados)) as imagem:
            imagem.load()
        return dados
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None


# Apenas números de teste são aceitos, pois a loja não realiza cobranças, pois como eu disse, são simulados.
def validar_cartao(titular, numero, validade, cvv, hoje=None):
    erros = {}
    if not titular.strip():
        erros['titular'] = 'Informe o nome do titular.'
    numero = numero.replace(' ', '').replace('-', '')
    if numero not in ('4242424242424242', '5555555555554444'):
        erros['numero'] = 'Use um dos números de teste indicados acima.'
    partes = validade.strip().split('/')
    hoje = hoje or date.today()
    if (len(partes) != 2 or any(len(p) != 2 or not p.isascii() or not p.isdigit() for p in partes)):
        erros['validade'] = 'Informe a validade no formato MM/AA.'
    else:
        mes, ano = map(int, partes)
        if not 1 <= mes <= 12:
            erros['validade'] = 'Informe um mês entre 01 e 12.'
        elif (2000 + ano, mes) < (hoje.year, hoje.month):
            erros['validade'] = 'A validade não pode estar vencida.'
    if len(cvv) != 3 or not cvv.isascii() or not cvv.isdigit():
        erros['cvv'] = 'Informe os três dígitos do código de segurança.'
    return erros
