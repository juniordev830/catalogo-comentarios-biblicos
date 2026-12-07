import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")


def obra(titulo="Notas de estudo", editora="Editora de Exemplo", tipo="Comentário",
         url="https://example.org/obra-1", livros=("João",)):
    return {"titulo": titulo, "editora": editora, "tipo": tipo,
            "url": url, "livros": list(livros)}


def executar(obras, *flags):
    return subprocess.run(
        [sys.executable, str(APP), "-", *flags],
        input=json.dumps({"livro": "João", "obras": obras}),
        encoding="utf-8", capture_output=True, check=False, timeout=10,
    )


class ObrasIdenticasTest(unittest.TestCase):
    def test_coberturas_sobrepostas_nao_repetem_registro_no_json_ou_csv(self):
        obras = [
            obra(titulo=" Notas de estudo ", livros=("*",)),
            obra(),
            obra(livros=("Gênesis",)),
            obra(titulo="Caderno de pesquisa", url="https://example.org/caderno"),
        ]
        saida = executar(obras)
        self.assertEqual(saida.returncode, 0, saida.stderr)
        resultado = json.loads(saida.stdout)
        self.assertEqual(resultado["quantidade"], 2)
        self.assertEqual([item["titulo"] for item in resultado["obras"]],
                         ["Caderno de pesquisa", "Notas de estudo"])
        planilha = executar(obras, "--csv")
        self.assertEqual(planilha.returncode, 0, planilha.stderr)
        linhas = list(csv.DictReader(io.StringIO(planilha.stdout), delimiter=";"))
        self.assertEqual(linhas, resultado["obras"])

    def test_preserva_urls_e_registros_distintos_mesmo_com_busca_normalizada(self):
        obras = [
            obra(titulo="Graça", url="https://example.org/1"),
            obra(titulo="Graça", url="https://example.org/1", livros=("*",)),
            obra(titulo="Graça", url="https://example.org/2"),
            obra(titulo="Graça", editora="Editora B", url="https://example.org/1"),
            obra(titulo="Graça", tipo="Guia", url="https://example.org/1"),
            obra(titulo="Graca", url="https://example.org/1"),
        ]
        saida = executar(obras, "--pesquisa", "GRACA")
        self.assertEqual(saida.returncode, 0, saida.stderr)
        encontrados = json.loads(saida.stdout)
        self.assertEqual(encontrados["quantidade"], 5)
        self.assertEqual(
            [(i["titulo"], i["editora"], i["tipo"], i["url"]) for i in encontrados["obras"]],
            [
                ("Graça", "Editora de Exemplo", "Comentário", "https://example.org/1"),
                ("Graça", "Editora de Exemplo", "Comentário", "https://example.org/2"),
                ("Graça", "Editora B", "Comentário", "https://example.org/1"),
                ("Graça", "Editora de Exemplo", "Guia", "https://example.org/1"),
                ("Graca", "Editora de Exemplo", "Comentário", "https://example.org/1"),
            ],
        )
