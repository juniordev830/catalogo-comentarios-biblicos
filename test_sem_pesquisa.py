import json
from pathlib import Path
import subprocess
import sys
import unittest

APP = Path(__file__).with_name("app.py")


class SemPesquisaTest(unittest.TestCase):
    def consultar(self, *flags):
        obra = {"editora": "Exemplo", "url": "https://example.org",
                "livros": ["João"], "tipo": "comentario"}
        dados = {"livro": "João", "pesquisa": "Luz", "obras": [
            dict(obra, titulo="Luz"),
            dict(obra, titulo="Caminho"),
            dict(obra, titulo="Porta", editora="Outra"),
        ]}
        return subprocess.run([sys.executable, str(APP), "-", *flags],
                              input=json.dumps(dados), capture_output=True, encoding="utf-8")

    def test_ignora_apenas_pesquisa_do_json(self):
        for flags, total in [((), 1), (("--sem-pesquisa",), 3),
                             (("--sem-pesquisa", "--editora", "Exemplo"), 2)]:
            with self.subTest(flags=flags):
                r = self.consultar("--contagem", *flags)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(json.loads(r.stdout), {"quantidade": total})

    def test_rejeita_flags_conflitantes_sem_emitir_relatorio(self):
        for flags in (("--pesquisa", "Luz"), ("--validar",)):
            with self.subTest(flags=flags):
                r = self.consultar("--sem-pesquisa", *flags)
                self.assertEqual(r.returncode, 2)
                self.assertEqual(r.stdout, "")
                self.assertIn("--sem-pesquisa", r.stderr)
