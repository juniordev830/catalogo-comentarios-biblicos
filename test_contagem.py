import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).with_name("app.py")
OBRA = dict(titulo="Obra reservada", editora="Édição teste",
            tipo="comentário", livros=["João"], url="https://example.com/reservada")
CATALOGO = dict(livro="João", obras=[
    OBRA, OBRA, dict(OBRA, titulo="Outra obra", livros=["*"]),
    dict(OBRA, titulo="Terceira obra", editora="Outra editora"),
])


class ContagemCliTest(unittest.TestCase):
    def cli(self, *flags):
        return subprocess.run(
            [sys.executable, str(APP), "-", *flags], input=json.dumps(CATALOGO),
            capture_output=True, encoding="utf-8", timeout=5,
        )

    def test_conta_apos_filtrar_e_remover_duplicatas_sem_expor_fichas(self):
        resultado = self.cli("--contagem", "--livro-explicito", "--editora", "edicao teste")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {"quantidade": 1})

    def test_exibe_zero_para_consulta_vazia(self):
        resultado = self.cli("--contagem", "--pesquisa", "inexistente")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {"quantidade": 0})

    def test_rejeita_modos_incompativeis_sem_saida(self):
        for modo in ("--csv", "--validar"):
            with self.subTest(modo=modo):
                resultado = self.cli("--contagem", modo)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, "")
                self.assertIn("--contagem", resultado.stderr)
                self.assertIn(modo, resultado.stderr)
