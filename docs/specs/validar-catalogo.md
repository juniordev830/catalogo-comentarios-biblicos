# Conferir todas as fichas do catálogo

- `python app.py entrada.json --validar` (ou `-` por stdin) valida a lista
  `obras` inteira usando as mesmas regras dos campos da consulta, sem
  fazer buscas, acessar URLs, imprimir fichas ou modificar a entrada.
- Não exige `livro` nem usa os filtros do JSON. Não se combina com as
  opções de filtro da CLI nem com `--csv`.
- Sucesso: JSON só com `obras_validadas`, incluindo cada ficha da lista
  mesmo se houver repetidas. Lista vazia vale zero.
- Erro: código 2, stdout vazio. Erro de ficha identifica a posição
  (começando em 1) e o campo conhecido, sem reproduzir valores.
- Uma entrada individual de `livros` não pode ficar vazia após a mesma
  normalização usada pela consulta. A lista vazia e o marcador `*`
  continuam válidos.
- A consulta normal mantém filtragem, validações, ordenação e formatos.
