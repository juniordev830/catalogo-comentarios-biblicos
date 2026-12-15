import csv
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parent


class OrdenacaoCliTest(unittest.TestCase):
    def consultar(self, *argumentos):
        def obra(titulo, editora, slug):
            return {
                "titulo": titulo, "editora": editora, "tipo": "comentário",
                "livros": ["João"], "url": "https://example.org/" + slug,
            }

        obras = [
            obra("Zelo", "Álfa", "zelo"),
            obra("Amor", "Beta", "amor"),
            obra("Graça", "alfa", "graca"),
            obra("Graça", "alfa", "graca"),
        ]
        return subprocess.run(
            [sys.executable, str(ROOT / "app.py"), "-", *argumentos],
            input=json.dumps({"livro": "João", "obras": obras}),
            capture_output=True, encoding="utf-8",
        )

    def test_ordem_padrao_continua_por_titulo(self):
        for args in [(), ("--ordenar", "titulo")]:
            with self.subTest(args=args):
                result = self.consultar(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                obras = json.loads(result.stdout)["obras"]
                self.assertEqual([obra["titulo"] for obra in obras], ["Amor", "Graça", "Zelo"])

    def test_ordem_por_editora_normaliza_nome_e_desempata_por_titulo_no_json_e_csv(self):
        for csv_flag in [(), ("--csv",)]:
            with self.subTest(csv_flag=csv_flag):
                result = self.consultar("--ordenar", "editora", "--tipo", "comentario", *csv_flag)
                self.assertEqual(result.returncode, 0, result.stderr)
                if csv_flag:
                    obras = list(csv.DictReader(StringIO(result.stdout), delimiter=";"))
                else:
                    obras = json.loads(result.stdout)["obras"]
                self.assertEqual(
                    [(obra["editora"], obra["titulo"]) for obra in obras],
                    [("alfa", "Graça"), ("Álfa", "Zelo"), ("Beta", "Amor")],
                )

    def test_pagina_depois_de_ordenar_e_remover_duplicatas(self):
        options = ("--ordenar", "editora", "--limite", "1", "--pagina", "2")
        result = self.consultar(*options)
        self.assertEqual(result.returncode, 0, result.stderr)
        parsed = json.loads(result.stdout)
        self.assertEqual(parsed["quantidade"], 1)
        self.assertEqual([row["titulo"] for row in parsed["obras"]], ["Zelo"])

        csv_result = self.consultar(*options, "--csv")
        self.assertEqual(csv_result.returncode, 0, csv_result.stderr)
        self.assertEqual([row["titulo"] for row in csv.DictReader(StringIO(csv_result.stdout), delimiter=";")], ["Zelo"])
        empty = self.consultar("--pagina", "10", "--limite", "1")
        self.assertEqual(json.loads(empty.stdout), {"livro": "João", "obras": [], "quantidade": 0})

    def test_rejeita_paginacao_fora_dos_limites_ou_em_consulta_agregada(self):
        for args in [
            ("--limite", "0"), ("--limite", "1001"), ("--pagina", "0"),
            ("--pagina", "100001"), ("--contagem", "--pagina", "1"),
            ("--validar", "--limite", "2"),
        ]:
            with self.subTest(args=args):
                result = self.consultar(*args)
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertTrue("--pagina" in result.stderr or "--limite" in result.stderr)

    def test_ordem_invalida_ou_com_validacao_falha_sem_saida(self):
        for args in [("--ordenar", "url"), ("--ordenar", "editora", "--validar")]:
            with self.subTest(args=args):
                result = self.consultar(*args)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn("--ordenar", result.stderr)
