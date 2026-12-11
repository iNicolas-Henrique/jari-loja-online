from datetime import date
import tempfile
import unittest
from io import BytesIO
from pathlib import Path

from PIL import Image
from recursos import carregar_qr_pix, validar_cartao


class TestRecursos(unittest.TestCase):
    def test_qr_pix_local(self):
        with Image.open(BytesIO(carregar_qr_pix())) as imagem:
            self.assertEqual(imagem.format, 'PNG')
            imagem.verify()

    def test_qr_pix_ausente(self):
        with tempfile.TemporaryDirectory() as pasta:
            self.assertIsNone(carregar_qr_pix(Path(pasta) / 'ausente.png'))

    def test_qr_pix_corrompido(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / 'invalido.png'
            arquivo.write_bytes(b'arquivo invalido')
            self.assertIsNone(carregar_qr_pix(arquivo))


class TestCartao(unittest.TestCase):
    def validar(self, titular='Cliente Teste', numero='4242 4242 4242 4242', validade='12/30', cvv='123'):
        return validar_cartao(titular, numero, validade, cvv, hoje=date(2026, 12, 1))

    def test_dados_validos(self):
        self.assertEqual(self.validar(), {})
        self.assertEqual(self.validar(numero='5555555555554444'), {})

    def test_campos_vazios(self):
        self.assertEqual(set(self.validar('', '', '', '')), {'titular', 'numero', 'validade', 'cvv'})

    def test_numero_fora_dos_testes(self):
        self.assertIn('numero', self.validar(numero='1234567890123456'))

    def test_validade(self):
        for validade in ('13/30', '00/30', '11/26', '2/30', 'ab/cd'):
            self.assertIn('validade', self.validar(validade=validade))
        self.assertEqual(self.validar(validade='12/26'), {})

    def test_cvv(self):
        for cvv in ('12', '1234', 'abc', '１２３'):
            self.assertIn('cvv', self.validar(cvv=cvv))


if __name__ == '__main__':
    unittest.main()
