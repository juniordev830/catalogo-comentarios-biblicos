import json
from pathlib import Path
import subprocess
import sys
import unittest

APP = Path(__file__).with_name("app.py")


class ResumoTiposTest(unittest.TestCase):
    def consulta(self, *args):
        obra = {"titulo": "Ficha fictícia", "editora": "Exemplo",
                "url": "https://example.org", "tipo": "Coméntario", "livros": ["*"]}
        dados = {"livro": "João", "tipo": "comentario", "obras": [
            obra, dict(obra, livros=["João"]),
            dict(obra, titulo="Outra ficha", tipo="COMENTARIO"),
            dict(obra, titulo="Ficha de estudo", tipo="Estudo"),
            dict(obra, titulo="Não cobre João", tipo="Guia", livros=["Rute"]),
        ]}
        return subprocess.run([sys.executable, str(APP), "-", "--resumo-tipos", *args],
                              input=json.dumps(dados), capture_output=True, encoding="utf-8")

    def test_resume_apos_filtros_e_deduplicacao(self):
        r = self.consulta("--todos-os-tipos")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout), {"quantidade": 3, "por_tipo": {"comentario": 2, "estudo": 1}})
        self.assertNotIn("Ficha", r.stdout)
        self.assertEqual(json.loads(self.consulta().stdout), {"quantidade": 2, "por_tipo": {"comentario": 2}})

    def test_vazio_e_opcoes_incompativeis(self):
        self.assertEqual(json.loads(self.consulta("--editora", "Outra").stdout), {"quantidade": 0, "por_tipo": {}})
        for args in (("--csv",), ("--contagem",), ("--validar",), ("--pagina", "1"), ("--limite", "2")):
            with self.subTest(args=args):
                r = self.consulta(*args)
                self.assertEqual(r.returncode, 2)
                self.assertEqual(r.stdout, "")
                self.assertIn("--resumo-tipos", r.stderr)
