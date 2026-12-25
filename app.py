'Encontre edições e obras de referência por livro bíblico e tipo de material.'


from re import search
from unicodedata import combining, normalize, category, bidirectional


def texto(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Use texto não vazio.")
    if search(r"[\ud800-\udfff]", value):
        raise ValueError("O texto contém um caractere Unicode incompleto.")
    return value.strip()


def textos(items):
    if not isinstance(items, list):
        raise ValueError("Use uma lista de textos.")
    return [texto(item) for item in items]


def chave(value):
    return "".join(c for c in normalize("NFKD", texto(value).casefold()) if not combining(c))


from urllib.parse import urlsplit


def url_editora(value):
    endereco = texto(value)
    try:
        url = urlsplit(endereco)
        url.port  # A leitura da porta valida o formato e o intervalo.
    except ValueError:
        raise ValueError("Use a URL HTTPS pública da editora.") from None
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.password is not None or any(
                char.isspace() or category(char) in {"Cc", "Zl", "Zp"}
                or char in "\u061c\u200e\u200f"
                or bidirectional(char) in {"LRE","RLE","LRO","RLO","PDF","LRI","RLI","FSI","PDI"}
                for char in endereco)):
        raise ValueError("Use a URL HTTPS pública da editora.")
    return endereco


def campo_da_obra(item, campo, validar, *, numero=None):
    try:
        return validar(item[campo])
    except (KeyError, ValueError):
        if numero is None:
            raise
        raise ValueError(f"Obra {numero}: campo {campo} ausente ou inválido.") from None


def registro_da_obra(item, *, numero=None):
    registro = {
        campo: campo_da_obra(item, campo, texto, numero=numero)
        for campo in ("titulo", "editora", "tipo")
    }
    registro["url"] = campo_da_obra(item, "url", url_editora, numero=numero)
    return registro


def validar_catalogo(data):
    obras = data.get("obras")
    if not isinstance(obras, list):
        raise ValueError("O campo obras deve ser uma lista de objetos.")
    for numero, item in enumerate(obras, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Obra {numero}: a ficha deve ser um objeto.")
        livros = campo_da_obra(item, "livros", textos, numero=numero)
        if any(not chave(nome) for nome in livros):
            raise ValueError(f"Obra {numero}: campo livros contém nome vazio após normalização.")
        registro_da_obra(item, numero=numero)
    return {"obras_validadas": len(obras)}


def run(data, *, ordenar="titulo", editora=None, livro_explicito=False):
    if not isinstance(data, dict):
        raise ValueError("A entrada deve ser um objeto JSON.")
    if not isinstance(data["obras"], list) or any(not isinstance(item, dict) for item in data["obras"]):
        raise ValueError("O campo obras deve ser uma lista de objetos.")
    livro = chave(data["livro"])
    if not livro:
        raise ValueError("O campo livro deve ser um texto não vazio após normalização.")
    if livro_explicito and livro == "*":
        raise ValueError("--livro-explicito exige o nome de um livro, não o coringa *.")
    tipo_informado = data.get("tipo")
    tipo = None if tipo_informado in (None, "") else chave(tipo_informado)
    if tipo == "":
        raise ValueError("O campo tipo deve ser um texto não vazio após normalização.")
    pesquisa = data.get("pesquisa")
    termo = None
    if pesquisa is not None:
        if not isinstance(pesquisa, str) or not pesquisa.strip():
            raise ValueError("O campo pesquisa deve ser um texto não vazio.")
        termo = chave(pesquisa)
        if not termo:
            raise ValueError("O campo pesquisa deve ser um texto não vazio.")
    editora_alvo = None
    if editora is not None:
        try:
            editora_alvo = chave(editora)
        except ValueError:
            editora_alvo = ""
        if not editora_alvo:
            raise ValueError("O argumento --editora deve ser um texto não vazio.")
    obras = []
    vistas = set()
    for item in data["obras"]:
        livros = {chave(nome) for nome in campo_da_obra(item, "livros", textos)}
        if livro not in livros and (livro_explicito or "*" not in livros):
            continue
        if tipo is not None and tipo != chave(item["tipo"]):
            continue
        registro = registro_da_obra(item)
        if editora_alvo is not None and chave(registro["editora"]) != editora_alvo:
            continue
        if termo is not None and not any(
            termo in chave(registro[campo]) for campo in ("titulo", "editora")
        ):
            continue
        identidade = tuple(registro[campo] for campo in ("titulo", "editora", "tipo", "url"))
        if identidade in vistas:
            continue
        vistas.add(identidade)
        obras.append(registro)
    if ordenar == "editora":
        obras.sort(key=lambda item: (chave(item["editora"]), chave(item["titulo"])))
    else:
        obras.sort(key=lambda item: chave(item["titulo"]))
    return {"livro": texto(data["livro"]), "obras": obras, "quantidade": len(obras)}


import argparse
from collections import Counter
from contextlib import nullcontext
import sys
import os
import stat
from relatorio_csv import escrever_csv
import json


def objeto_sem_campos_repetidos(pares, *, exibir_chave=False):
    objeto = {}
    for chave, valor in pares:
        if chave in objeto:
            detalhe = f": {chave!r}" if exibir_chave else ""
            raise ValueError(f"Campo JSON repetido{detalhe}.")
        objeto[chave] = valor
    return objeto


def rejeitar_constante_json(constante):
    raise ValueError(f"Constante numérica inválida em JSON: {constante}.")


MAX_JSON_BYTES = 1_000_000


def abrir_entrada(caminho):
    if caminho == "-":
        return nullcontext(sys.stdin.buffer)
    descriptor = os.open(caminho, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
                         | getattr(os, "O_BINARY", 0))
    try:
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("A entrada por caminho deve ser um arquivo regular.")
        return os.fdopen(descriptor, "rb")
    except BaseException:
        os.close(descriptor)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="Catálogo 0.1.0")
    parser.add_argument("entrada", help="Arquivo JSON com os dados ou - para a entrada padrão")
    parser.add_argument("--csv", action="store_true", help="Exportar o catálogo de obras por livro em CSV")
    parser.add_argument("--livro", help="Usar este livro bíblico no lugar do campo livro do JSON")
    parser.add_argument("--livro-explicito", action="store_true",
                        help="Exigir que a obra liste o livro; não incluir apenas pela cobertura *")
    tipos = parser.add_mutually_exclusive_group()
    tipos.add_argument("--tipo", help="Filtrar pelo tipo de material, priorizando este valor sobre o JSON")
    tipos.add_argument("--todos-os-tipos", action="store_true", help="Ignorar o filtro tipo do JSON nesta consulta")
    pesquisas = parser.add_mutually_exclusive_group()
    pesquisas.add_argument("--sem-pesquisa", action="store_true",
                            help="Ignorar a pesquisa gravada no JSON nesta consulta")
    pesquisas.add_argument("--pesquisa", help="Buscar no título ou na editora, priorizando este termo sobre o JSON")
    parser.add_argument("--editora", help="Selecionar uma editora pelo nome completo")
    parser.add_argument("--ordenar", choices=("titulo", "editora"),
                        help="Ordenar os resultados por título (padrão) ou por editora")
    parser.add_argument("--pagina", type=int, help="Página da consulta, a partir de 1")
    parser.add_argument("--limite", type=int, help="Obras por página, de 1 a 1000 (padrão: 50 ao paginar)")
    parser.add_argument("--contagem", action="store_true", help="Exibir somente a quantidade de obras encontradas")
    parser.add_argument("--resumo-tipos", action="store_true",
                        help="Contar as obras encontradas por tipo, sem exibir as fichas")
    parser.add_argument("--validar", action="store_true", help="Validar todas as obras, sem exibir fichas")
    args = parser.parse_args()
    paginar = args.pagina is not None or args.limite is not None
    pagina = 1 if args.pagina is None else args.pagina
    limite = 50 if args.limite is None else args.limite
    if not 1 <= pagina <= 100_000 or not 1 <= limite <= 1000:
        parser.error("Use --pagina de 1 a 100000 e --limite de 1 a 1000.")
    if paginar and (args.contagem or args.validar):
        parser.error("Não use --pagina ou --limite com --contagem ou --validar.")
    if args.resumo_tipos and (paginar or args.csv or args.contagem or args.validar):
        parser.error("Não combine --resumo-tipos com paginação, --csv, --contagem ou --validar.")
    if args.contagem and (args.csv or args.validar):
        parser.error("Não combine --contagem com --csv ou --validar.")
    if args.validar and args.ordenar is not None:
        parser.error("Com --validar, não use --ordenar.")
    if args.validar and args.sem_pesquisa:
        parser.error("Não combine --validar com --sem-pesquisa.")
    if args.validar and (args.csv or args.todos_os_tipos or args.livro_explicito
                         or any(filtro is not None for filtro in (args.livro, args.tipo, args.pesquisa, args.editora))):
        parser.error("Com --validar, não combine filtros da CLI ou --csv.")

    try:
        entrada = abrir_entrada(args.entrada)
        with entrada as source:
            raw = source.read(MAX_JSON_BYTES + 1)
        if len(raw) > MAX_JSON_BYTES:
            raise ValueError("JSON excede o limite de 1 MB.")
        data = json.loads(
            raw.decode("utf-8-sig"),
                object_pairs_hook=objeto_sem_campos_repetidos,
                parse_constant=rejeitar_constante_json,
            )
        if not isinstance(data, dict):
            raise ValueError("A entrada deve ser um objeto JSON.")
        if args.livro is not None:
            data["livro"] = args.livro
        if args.tipo is not None:
            if not args.tipo.strip() or not chave(args.tipo):
                raise ValueError("O argumento --tipo deve ser um texto não vazio.")
            data["tipo"] = args.tipo
        elif args.todos_os_tipos:
            data["tipo"] = None
        if args.pesquisa is not None:
            data["pesquisa"] = args.pesquisa
        elif args.sem_pesquisa:
            data.pop("pesquisa", None)
        result = validar_catalogo(data) if args.validar else run(
            data, ordenar=args.ordenar or "titulo", editora=args.editora,
            livro_explicito=args.livro_explicito,
        )
    except RecursionError:
        parser.exit(2, "O JSON tem níveis de aninhamento demais.\n")
    except (UnicodeError, OSError):
        parser.exit(2, "Não foi possível ler a entrada como UTF-8.\n")
    except (KeyError, TypeError, ValueError) as exc:
        parser.exit(2, f"Erro nos dados ou na execução: {exc}\n")

    if paginar:
        inicio = (pagina - 1) * limite
        result["obras"] = result["obras"][inicio:inicio + limite]
        result["quantidade"] = len(result["obras"])
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    if args.csv:
        escrever_csv(result, sys.stdout)
    else:
        if args.contagem:
            result = {"quantidade": result["quantidade"]}
        elif args.resumo_tipos:
            contagens = Counter(chave(obra["tipo"]) or obra["tipo"] for obra in result["obras"])
            result = {"quantidade": result["quantidade"], "por_tipo": dict(sorted(contagens.items()))}
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()

