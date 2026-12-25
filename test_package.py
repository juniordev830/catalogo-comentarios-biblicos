import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile
from tools.package_release import FILES, build


class PackageTest(unittest.TestCase):
    def test_reproducible_and_extracted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first, second = root / "first.zip", root / "second.zip"
            build(first)
            build(second)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with self.assertRaises(FileExistsError):
                build(first)
            extracted = root / "source"
            with zipfile.ZipFile(first) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(archive.namelist(), sorted((*FILES, "SHA256SUMS")))
                archive.extractall(extracted)
            for line in (extracted / "SHA256SUMS").read_text().splitlines():
                digest, name = line.split("  ", 1)
                self.assertEqual(hashlib.sha256((extracted / name).read_bytes()).hexdigest(), digest)
            def run(*args):
                return subprocess.check_output([sys.executable, "app.py", *args],
                                               cwd=extracted, timeout=5)
            self.assertIn(b"0.1.0", run("--version"))
            original = (extracted / "exemplo.json").read_bytes()
            self.assertEqual(json.loads(run("exemplo.json", "--validar")), {"obras_validadas": 2})
            self.assertEqual(json.loads(run("exemplo.json", "--contagem")), {"quantidade": 2})
            self.assertEqual(json.loads(run("exemplo.json", "--resumo-tipos"))["quantidade"], 2)
            self.assertIn(b'"titulo";"editora";"tipo";"url"', run("exemplo.json","--csv"))
            self.assertEqual((extracted / "exemplo.json").read_bytes(), original)
