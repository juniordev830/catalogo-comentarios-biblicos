import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")


class UnicodeCliTest(unittest.TestCase):
    def rodar(self, titulo, *opcoes):
        dados = {
            "livro": "Rute",
            "obras": [
                {"titulo": "Catálogo de teste", "editora": "Editora Fictícia",
                 "tipo": "comentario", "livros": ["Rute"], "url": "https://example.test/a"},
                {"titulo": titulo, "editora": "Editora Fictícia",
                 "tipo": "comentario", "livros": ["Rute"], "url": "https://example.test/b"},
            ],
        }
        return subprocess.run([sys.executable, str(APP), "-", *opcoes],
                              input=json.dumps(dados).encode(), capture_output=True)

    def test_texto_incompleto_falha_sem_relatorio_parcial(self):
        for formato in ((), ("--csv",)):
            with self.subTest(formato=formato):
                resultado = self.rodar("Zeta " + chr(0xD800), *formato)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn("caractere Unicode incompleto", resultado.stderr.decode())
                self.assertNotIn(b"Traceback", resultado.stderr)

    def test_unicode_completo_continua_na_saida(self):
        titulo = "Édição fictícia " + chr(0x1F4D8)
        resultado = self.rodar(titulo)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn(titulo, [item["titulo"] for item in json.loads(resultado.stdout)["obras"]])
        csv = self.rodar(titulo, "--csv")
        self.assertEqual(csv.returncode, 0, csv.stderr)
        self.assertIn(titulo, csv.stdout.decode())
