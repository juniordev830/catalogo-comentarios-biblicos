# Unificar linhas idênticas na consulta

Ao combinar cadastros, a mesma edição pode estar cadastrada como obra geral e
também como obra de um livro. Se ambas corresponderem à consulta, mostrar a
mesma linha duas vezes torna a contagem e a planilha imprecisas.

## Aceitação

- Após filtrar e validar os registros, uma mesma combinação visível de título,
  editora, tipo e URL aparece só uma vez. Usa os valores já aparados pela
  validação; não confunde títulos parecidos nem URLs diferentes.
- Cobertura geral e específica continuam valendo; a consulta não muda o
  cadastro nem tenta identificar edições bibliográficas além dos quatro campos.
- A ordenação e a estrutura usuais permanecem. JSON e CSV têm os mesmos
  registros, e a quantidade no JSON conta as linhas distintas.

Verificação: `python -m unittest -v test_obras_identicas`.
