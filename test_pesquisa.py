import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parent


def obra(titulo, editora, *, livro="João", tipo="Comentário", url="https://example.org/obra"):
    return {
        "titulo": titulo, "editora": editora, "tipo": tipo,
        "livros": [livro], "url": url,
    }


class PesquisaCliTest(unittest.TestCase):
    def executar(self, dados, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", *args],
            input=json.dumps(dados, ensure_ascii=False).encode("utf-8"),
            capture_output=True, check=False, timeout=10,
        )

    def test_filtra_titulo_ou_editora_apos_livro_e_tipo(self):
        dados = {
            "livro": "João",
            "tipo": "comentario",
            "pesquisa": "  GRACA  ",
            "obras": [
                obra("História", "Editora Graça", livro="*"),
                obra("Graça e verdade", "Outra editora"),
                obra("Graça em Gênesis", "Outra editora", livro="Gênesis"),
                obra("Graça para estudos", "Outra editora", tipo="Guia"),
                obra("Sem resultado", "Outra editora"),
            ],
        }
        resultado = self.executar(dados)
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        saida = json.loads(resultado.stdout)
        self.assertEqual(saida["quantidade"], 2)
        self.assertEqual([item["titulo"] for item in saida["obras"]], ["Graça e verdade", "História"])

    def test_csv_preserva_cabecalho_sem_resultado(self):
        dados = {"livro": "João", "pesquisa": "ausente", "obras": [obra("Graça", "Editora A")]}
        resultado = self.executar(dados, "--csv")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        linhas = list(csv.reader(io.StringIO(resultado.stdout.decode("utf-8")), delimiter=";"))
        self.assertEqual(len(linhas), 1)
        self.assertIn("titulo", linhas[0])

    def test_rejeita_termo_invalido_sem_saida_parcial(self):
        for termo in ("  ", 2, "\u0301"):
            with self.subTest(termo=termo):
                dados = {"livro": "João", "pesquisa": termo, "obras": [obra("Graça", "Editora A")]}
                resultado = self.executar(dados)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(b"pesquisa", resultado.stderr)

    def test_pesquisa_nao_oculta_erros_das_obras_do_mesmo_livro_e_tipo(self):
        dados = {
            "livro": "João", "pesquisa": "ausente",
            "obras": [obra("Graça", "Editora A", url="sem-url")],
        }
        resultado = self.executar(dados)
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertIn(b"HTTPS", resultado.stderr)
