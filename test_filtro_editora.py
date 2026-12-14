import csv
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import unittest


APP = Path(__file__).resolve().with_name("app.py")


class FiltroEditoraCliTest(unittest.TestCase):
    def consultar(self, *opcoes, tipo=None):
        registros = [
            ("Graça em João", "Álfa", "comentário", "João"),
            ("Graça em Atos", "ALFA", "comentário", "Atos"),
            ("Graça em todas as cartas", "alfa", "comentário", "*"),
            ("Introdução", "Alfa Estudos", "comentário", "João"),
            ("História", "ALFA", "atlas", "João"),
        ]
        obras = [
            dict(titulo=titulo, editora=editora, tipo=tipo, livros=[livro],
                 url=f"https://example.org/{i}")
            for i, (titulo, editora, tipo, livro) in enumerate(registros)
        ]
        return subprocess.run(
            [sys.executable, str(APP), "-", *opcoes],
            input=json.dumps({"livro": "João", "tipo": tipo, "obras": obras}),
            capture_output=True, encoding="utf-8",
        )

    def test_filtro_exato_combina_com_livro_tipo_pesquisa_e_csv(self):
        opcoes = ("--editora", " alfa ", "--tipo", "comentario", "--pesquisa", "graca")
        for formato in [(), ("--csv",)]:
            with self.subTest(formato=formato):
                result = self.consultar(*opcoes, *formato)
                self.assertEqual(result.returncode, 0, result.stderr)
                if formato:
                    obras = list(csv.DictReader(StringIO(result.stdout), delimiter=";"))
                else:
                    data = json.loads(result.stdout)
                    self.assertEqual(data["quantidade"], 2)
                    obras = data["obras"]
                self.assertEqual([obj["editora"] for obj in obras], ["Álfa", "alfa"])

    def test_filtro_nao_casa_editora_parcial_e_nao_muda_consulta_padrao(self):
        result = self.consultar("--editora", "Al")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["obras"], [])
        padrao = self.consultar()
        self.assertEqual(padrao.returncode, 0, padrao.stderr)
        self.assertEqual(json.loads(padrao.stdout)["quantidade"], 4)

    def test_filtro_invalido_e_com_validacao_falham_sem_saida(self):
        for opcoes in [("--editora", " "), ("--editora", "\u0301"), ("--validar", "--editora", "Alfa")]:
            with self.subTest(opcoes=opcoes):
                result = self.consultar(*opcoes)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("Traceback", result.stderr)
                self.assertIn("--editora" if len(opcoes) == 2 else "--validar", result.stderr)

    def test_todos_os_tipos_ignora_o_tipo_fixado_sem_ignorar_editora_ou_livro(self):
        opcoes = ("--editora", "alfa")
        padrao = self.consultar(*opcoes, tipo="comentario")
        self.assertEqual(padrao.returncode, 0, padrao.stderr)
        self.assertEqual(json.loads(padrao.stdout)["quantidade"], 2)
        for formato in [(), ("--csv",)]:
            with self.subTest(formato=formato):
                result = self.consultar(*opcoes, "--todos-os-tipos", *formato, tipo="comentario")
                self.assertEqual(result.returncode, 0, result.stderr)
                obras = (list(csv.DictReader(StringIO(result.stdout), delimiter=";"))
                         if formato else json.loads(result.stdout)["obras"])
                self.assertEqual([obj["titulo"] for obj in obras],
                                 ["Graça em João", "Graça em todas as cartas", "História"])

    def test_todos_os_tipos_nao_combina_com_tipo_nem_validacao(self):
        for opcoes in (("--tipo", "atlas"), ("--validar",)):
            with self.subTest(opcoes=opcoes):
                result = self.consultar("--todos-os-tipos", *opcoes)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")
                self.assertIn(opcoes[0], result.stderr)

    def test_exige_livro_explicito_sem_incluir_apenas_coringa(self):
        opcoes = ("--editora", "alfa", "--tipo", "comentario", "--livro-explicito")
        for formato in [(), ("--csv",)]:
            with self.subTest(formato=formato):
                result = self.consultar(*opcoes, *formato)
                self.assertEqual(result.returncode, 0, result.stderr)
                obras = (list(csv.DictReader(StringIO(result.stdout), delimiter=";"))
                         if formato else json.loads(result.stdout)["obras"])
                self.assertEqual([obra["titulo"] for obra in obras], ["Graça em João"])
        conflict = self.consultar("--validar", "--livro-explicito")
        self.assertEqual(conflict.returncode, 2)
        self.assertIn("--validar", conflict.stderr)
        self.assertEqual(conflict.stdout, "")

    def test_livro_explicitamente_listado_conta_ainda_que_tenha_coringa(self):
        base = dict(editora="Editora Fictícia", tipo="comentário")
        data = {"livro": "João", "obras": [
            dict(base, titulo="Ambos", livros=["*", "JOAO"], url="https://example.org/a"),
            dict(base, titulo="Geral", livros=["*"], url="https://example.org/b"),
        ]}
        result = subprocess.run(
            [sys.executable, str(APP), "-", "--livro-explicito"],
            input=json.dumps(data), capture_output=True, encoding="utf-8", timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([obra["titulo"] for obra in json.loads(result.stdout)["obras"]], ["Ambos"])

    def test_coringa_na_consulta_nao_conta_como_livro_explicito(self):
        default = self.consultar("--livro", "*")
        self.assertEqual(default.returncode, 0, default.stderr)
        self.assertEqual(json.loads(default.stdout)["quantidade"], 1)
        explicit = self.consultar("--livro", "*", "--livro-explicito")
        self.assertEqual(explicit.returncode, 2)
        self.assertEqual(explicit.stdout, "")
        self.assertIn("--livro-explicito", explicit.stderr)
