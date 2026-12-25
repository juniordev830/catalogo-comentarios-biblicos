import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

APP = Path(__file__).with_name("app.py")
OBRA = dict(titulo="Título fictício", editora="Selo fictício", tipo="Guia",
            livros=["Livro A"], url="https://example.test/amostra")


def executar(path, *flags, payload=None):
    return subprocess.run([sys.executable, str(APP), str(path), *flags],
                          input=payload, capture_output=True, timeout=3)


class EntradaSeguraTest(unittest.TestCase):
    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO POSIX")
    def test_fifo_is_rejected_without_blocking(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fifo.json"
            os.mkfifo(path)
            resultado = executar(path)
            self.assertEqual(resultado.returncode, 2)
            self.assertEqual(resultado.stdout, b"")

    def test_private_path_and_duplicate_key_omitted(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "NOME-PRIVADO.json"
            for flags in ((), ("--contagem",), ("--validar",)):
                resultado = executar(path, *flags)
                self.assertEqual(resultado.returncode, 2)
                self.assertNotIn(b"NOME-PRIVADO", resultado.stderr)
                resultado = executar("-", *flags, payload=b'{"CHAVE-PRIVADA":0,"CHAVE-PRIVADA":1}')
                self.assertEqual(resultado.returncode, 2)
                self.assertNotIn(b"CHAVE-PRIVADA", resultado.stderr)

    def test_controls_in_https_url_rejected(self):
        for char in ("\x00", "\x1b", "\x9b", "\u202e"):
            with self.subTest(char=repr(char)):
                dados = dict(livro="Livro A", obras=[dict(OBRA, url="https://example.test/a"+char)])
                resultado = executar("-", "--csv", payload=json.dumps(dados).encode())
                self.assertEqual(resultado.returncode, 2)
                self.assertEqual(resultado.stdout, b"")

    def test_regular_file_symlink_and_exact_size(self):
        payload = json.dumps(dict(livro="Livro A", obras=[OBRA])).encode().ljust(1_000_000,b" ")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.json"
            path.write_bytes(payload)
            link = Path(tmp) / "link.json"
            try:
                link.symlink_to(path)
            except OSError:
                self.skipTest("symlink unavailable")
            resultado = executar(link)
            self.assertEqual(resultado.returncode, 0, resultado.stderr)
            self.assertEqual(json.loads(resultado.stdout)["quantidade"],1)
            self.assertEqual(path.read_bytes(),payload)
