import csv
import io
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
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

    def test_cli_altera_livro_e_termo_sem_editar_catalogo(self):
        dados = {
            "livro": "João", "pesquisa": "sem correspondência",
            "obras": [
                obra("Graça no ensino", "Editora A", livro="Filipenses"),
                obra("Graça em João", "Editora B"),
                obra("Outro tema", "Editora C", livro="Filipenses"),
            ],
        }
        with TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "acervo.json"
            original = json.dumps(dados, ensure_ascii=False).encode("utf-8")
            arquivo.write_bytes(original)
            resultado = subprocess.run(
                [sys.executable, str(ROOT / "app.py"), str(arquivo),
                 "--livro", "filipenses", "--pesquisa", "GRACA", "--csv"],
                capture_output=True, check=False, timeout=10,
            )
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            csv_texto = resultado.stdout.decode("utf-8")
            self.assertIn("Graça no ensino", csv_texto)
            self.assertNotIn("Graça em João", csv_texto)
            self.assertNotIn("Outro tema", csv_texto)
            self.assertEqual(arquivo.read_bytes(), original)

    def test_cli_aceita_livro_ausente_no_json_quando_passado_por_argumento(self):
        resultado = self.executar(
            {"obras": [obra("Panorama", "Editora A", livro="*")]},
            "--livro", "Filipenses",
        )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        dados = json.loads(resultado.stdout)
        self.assertEqual(dados["livro"], "Filipenses")
        self.assertEqual(dados["quantidade"], 1)

    def test_tipo_cli_substitui_o_json_e_combina_filtros(self):
        dados = {
            "livro": "João", "tipo": "Guia", "pesquisa": "graca",
            "obras": [
                obra("Graça em João", "Editora A"),
                obra("Graça em guia", "Editora B", tipo="Guia"),
                obra("Graça em Gênesis", "Editora A", livro="Gênesis"),
                obra("Outro tema", "Editora A"),
            ],
        }
        padrao = self.executar(dados)
        self.assertEqual(padrao.returncode, 0, padrao.stderr)
        self.assertEqual([i["titulo"] for i in json.loads(padrao.stdout)["obras"]], ["Graça em guia"])

        filtrado = self.executar(dados, "--tipo", " COMENTARIO ")
        self.assertEqual(filtrado.returncode, 0, filtrado.stderr)
        self.assertEqual([i["titulo"] for i in json.loads(filtrado.stdout)["obras"]], ["Graça em João"])

        csv_filtrado = self.executar(dados, "--tipo", "comentario", "--csv")
        self.assertEqual(csv_filtrado.returncode, 0, csv_filtrado.stderr)
        linhas = list(csv.reader(io.StringIO(csv_filtrado.stdout.decode("utf-8")), delimiter=";"))
        self.assertEqual([linha[0] for linha in linhas], ["titulo", "Graça em João"])

    def test_tipo_cli_rejeita_valor_sem_texto(self):
        for valor in ("", "  ", "\u0301"):
            with self.subTest(valor=valor):
                saida = self.executar({"livro": "João", "obras": []}, "--tipo", valor)
                self.assertEqual(saida.returncode, 2)
                self.assertEqual(saida.stdout, b"")
                self.assertIn(b"--tipo", saida.stderr)

    def test_cli_valida_opcoes_em_branco(self):
        dados = {"livro": "João", "obras": [obra("Graça", "Editora A")]}
        for opcao in ("--livro", "--pesquisa"):
            with self.subTest(opcao=opcao):
                resultado = self.executar(dados, opcao, "  ")
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn("não vazio".encode(), resultado.stderr)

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


    def test_livro_sem_letra_nao_corresponde_a_obra_geral(self):
        dados = {"livro": "João", "obras": [obra("Panorama", "Editora A", livro="*")]}
        for dados_entrada, flags in (
            ({**dados, "livro": "\u0301"}, ()),
            (dados, ("--livro", "\u0301", "--csv")),
        ):
            with self.subTest(flags=flags):
                resultado = self.executar(dados_entrada, *flags)
                self.assertEqual(resultado.returncode, 2, resultado.stderr)
                self.assertEqual(resultado.stdout, b"")
                self.assertIn(b"livro", resultado.stderr)

    def test_tipo_json_tem_mesma_validacao_do_filtro_cli(self):
        dados = {"livro": "João", "obras": [obra("Panorama", "Editora A", livro="*")]}
        invalido = self.executar({**dados, "tipo": "\u0301"})
        self.assertEqual(invalido.returncode, 2, invalido.stderr)
        self.assertEqual(invalido.stdout, b"")
        self.assertIn(b"tipo", invalido.stderr)

        for tipo in ("", None):
            with self.subTest(tipo=tipo):
                sem_filtro = self.executar({**dados, "tipo": tipo})
                self.assertEqual(sem_filtro.returncode, 0, sem_filtro.stderr)
                self.assertEqual(json.loads(sem_filtro.stdout)["quantidade"], 1)
