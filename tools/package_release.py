"""Prepare a reproducible private source ZIP, no installed dependencies."""
from argparse import ArgumentParser
import hashlib
from io import BytesIO
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    ".github/workflows/testes.yml", ".gitignore", "README.md", "CHANGELOG.md",
    "app.py", "relatorio_csv.py", "exemplo.json",
    "docs/ENGENHARIA_REVERSA.md", "docs/specs/obras-identicas.md",
    "docs/specs/unicode-incompleto.md", "docs/specs/validar-catalogo.md",
    "test_app.py", "test_contagem.py", "test_filtro_editora.py",
    "test_json_size_limit.py", "test_obras_identicas.py", "test_ordenacao.py",
    "test_pesquisa.py", "test_resumo_tipos.py", "test_saida_csv.py",
    "test_sem_pesquisa.py", "test_stdin.py", "test_unicode_cli.py",
    "test_validar_catalogo.py", "test_validation.py", "test_entrada_segura.py",
    "test_package.py", "tools/package_release.py",
)


def build(output: Path):
    files = {}
    for name in FILES:
        source = ROOT / name
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"Missing or linked source: {name}")
        files[name] = source.read_bytes()
    files["SHA256SUMS"] = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, data in sorted(files.items())
    ).encode()
    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    with output.open("xb") as stream:
        stream.write(buffer.getbuffer())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.output)
