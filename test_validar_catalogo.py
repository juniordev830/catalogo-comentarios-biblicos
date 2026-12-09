import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

APP = Path(__file__).with_name("app.py")
OBRA = dict(titulo="Título fictício", editora="Selo inventado", tipo="Guia",
            livros=["Livro A"], url="https://example.org/amostra")


class ValidarCatalogoCliTest(unittest.TestCase):
    def executar(self, dados, *flags):
        if isinstance(dados, dict):
            dados = json.dumps(dados).encode("ascii")
        return subprocess.run(
            [sys.executable, str(APP), "-", *flags], input=dados,
            capture_output=True, timeout=5,
        )

    def test_valida_todas_e_nao_exige_livro_ou_exibe_obras(self):
        for obras in ([], [OBRA, dict(OBRA, livros=["Livro B"]), OBRA]):
            with self.subTest(total=len(obras)):
                resultado = self.executar(dict(obras=obras), "--validar")
                self.assertEqual(resultado.returncode, 0, resultado.stderr)
                self.assertEqual(resultado.stderr, b"")
                self.assertEqual(json.loads(resultado.stdout), {"obras_validadas": len(obras)})

    def test_arquivo_nao_muda_e_filtros_do_json_sao_ignorados(self):
        dados = dict(obras=[OBRA, dict(OBRA, livros=["Livro B"])],
                     livro="Livro Z", pesquisa="sem correspondência", tipo="Outro")
        conteudo = json.dumps(dados).encode("utf-8")
        with TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "catalogo.json"
            arquivo.write_bytes(conteudo)
            resultado = subprocess.run(
                [sys.executable, str(APP), str(arquivo), "--validar"],
                capture_output=True, timeout=5,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertEqual(json.loads(resultado.stdout), {"obras_validadas": 2})
            self.assertEqual(arquivo.read_bytes(), conteudo)

    def test_obra_incompleta_fora_da_consulta(self):
        incompleta = dict(OBRA, livros=["Livro B"])
        del incompleta["editora"]
        dados = dict(livro="Livro A", obras=[OBRA, incompleta])
        consulta = self.executar(dados)
        self.assertEqual(consulta.returncode, 0, consulta.stderr)
        self.assertEqual(json.loads(consulta.stdout)["quantidade"], 1)

        resultado = self.executar(dados, "--validar")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertIn(b"Obra 2", resultado.stderr)
        self.assertIn(b"editora", resultado.stderr)

    def test_diagnostico_nao_imprime_valores(self):
        for campo, valor in (("url", "VALOR-DA-FICHA"), ("livros", "VALOR-DA-FICHA"),
                             ("titulo", None), ("tipo", [])):
            with self.subTest(campo=campo):
                resultado = self.executar(dict(obras=[OBRA, dict(OBRA, **{campo: valor})]), "--validar")
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(b"Obra 2", resultado.stderr)
                self.assertIn(campo.encode(), resultado.stderr)
                self.assertNotIn(b"VALOR-DA-FICHA", resultado.stderr)
                self.assertNotIn(b"Traceback", resultado.stderr)

    def test_transmite_erros_json_sem_reproduzir_chaves_de_entrada(self):
        resultado = self.executar(b'{"obras": [], "CHAVE-FICTICIA": 1, "CHAVE-FICTICIA": 2}', "--validar")
        self.assertEqual(resultado.returncode, 2)
        self.assertEqual(resultado.stdout, b"")
        self.assertIn(b"Campo JSON repetido", resultado.stderr)
        self.assertNotIn(b"CHAVE-FICTICIA", resultado.stderr)

    def test_rejeita_flags_de_consulta(self):
        for flags in (("--csv",), ("--livro", "Livro A"), ("--tipo", "Guia"),
                      ("--pesquisa", "Selo")):
            with self.subTest(flags=flags):
                resultado = self.executar(dict(obras=[OBRA]), "--validar", *flags)
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn("não combine".encode(), resultado.stderr)

    def test_detecta_cobertura_que_desaparece_ao_normalizar(self):
        for livros in (["\u0301"], ["Livro B", "\u0301\u0300"]):
            with self.subTest(total=len(livros)):
                dados = dict(livro="Livro A", obras=[OBRA, dict(OBRA, livros=livros)])
                consulta = self.executar(dados)
                self.assertEqual(consulta.returncode, 0, consulta.stderr)
                self.assertEqual(json.loads(consulta.stdout)["quantidade"], 1)
                resultado = self.executar(dados, "--validar")
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(b"Obra 2: campo livros", resultado.stderr)
                self.assertNotIn("\u0301".encode(), resultado.stderr)
                self.assertNotIn(b"Livro B", resultado.stderr)

    def test_aceita_cobertura_geral_vazia_e_nomes_com_acentos(self):
        obras = [dict(OBRA, livros=livros) for livros in (["*"], [], ["Lívro A"])]
        resultado = self.executar(dict(obras=obras), "--validar")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertEqual(json.loads(resultado.stdout), {"obras_validadas": 3})
