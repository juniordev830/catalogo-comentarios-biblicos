# Catálogo de comentários bíblicos

**Navegação** · [Rodar](#rodar) · [Uso](#uso) · [Fontes e exemplos](#fontes-e-exemplos) · [Código e estudo](docs/ENGENHARIA_REVERSA.md)

Versão local 0.1.0, sem dependências externas. Encontre edições e obras de referência por livro bíblico e tipo de material.

## Rodar

Python 3.10 ou mais recente. Cada execução lê um JSON local e imprime outro JSON no terminal.

```bash
python app.py exemplo.json
python -m unittest -v
```

## Como o catálogo funciona

```mermaid
flowchart TD
    subgraph entrada["Entrada local"]
        arquivo("Arquivo regular limitado a 1 MB<br/>ou stdin explícito")
    end
    subgraph interface["Leitura e opções"]
        cli("Comando local<br/>app.py · main")
    end
    subgraph regras["Regras do catálogo"]
        validar("Validação integral<br/>app.py · validar_catalogo")
        consultar("Filtros e deduplicação<br/>app.py · run")
    end
    subgraph saidas["Saídas no terminal"]
        json("Diagnóstico, totais ou lista<br/>app.py · JSON")
        csv("Exportação de fichas<br/>relatorio_csv.py · escrever_csv")
    end
    arquivo -->|fornece dados| cli
    cli -->|modo validar| validar
    cli -->|modo consulta| consultar
    validar -->|informa total validado| json
    consultar -->|retorna totais ou lista| json
    consultar -.->|entrega fichas quando solicitado| csv

    classDef dados fill:#DCECFB,stroke:#587B9A,color:#172C42
    classDef comando fill:#DDF2E6,stroke:#498467,color:#193B2C
    classDef dominio fill:#FBE8D7,stroke:#A07146,color:#462D1A
    classDef resultado fill:#F7DFE8,stroke:#9B6280,color:#43243A
    class arquivo dados
    class cli comando
    class validar,consultar dominio
    class json,csv resultado
    style entrada fill:#F0F7FD,stroke:#587B9A,color:#172C42,rx:12,ry:12
    style interface fill:#EFF8F2,stroke:#498467,color:#193B2C,rx:12,ry:12
    style regras fill:#FFF4E8,stroke:#A07146,color:#462D1A,rx:12,ry:12
    style saidas fill:#FDF1F5,stroke:#9B6280,color:#43243A,rx:12,ry:12
```

O [programa](app.py) lê a entrada sem alterar o arquivo nem consultar a internet.
A validação é independente dos filtros da consulta. As contagens usam a seleção
já filtrada e sem fichas idênticas; a paginação só se aplica à listagem.
O [exportador CSV](relatorio_csv.py) recebe essa mesma listagem.

## Uso

Mantenha a cobertura editorial no JSON e indique o livro procurado. Use `*` em uma obra que cobre todos os livros do seu escopo, informe os livros individualmente para coberturas parciais e use URLs das editoras. Use `--livro-explicito` para listar apenas obras que mencionam o livro na cobertura, em JSON ou CSV. Uma obra indicada só com `*` fica de fora; se ela também listar o livro, continua no resultado. Sem a opção, a cobertura geral continua valendo.

Para refinar os resultados já selecionados por livro e tipo, adicione
`"pesquisa": "graça"` ao objeto JSON. O termo pode aparecer em qualquer
parte do título ou da editora e é comparado sem distinguir acentos e
maiúsculas. O filtro funciona com as saídas JSON e CSV. Omita o campo ou
use `null` para manter a busca original.

Você também pode reaproveitar o mesmo arquivo para várias consultas sem
editá-lo. As opções da linha de comando prevalecem sobre os campos do JSON:

```bash
python app.py exemplo.json --livro Filipenses --tipo comentario --pesquisa Pentecostal --csv
```

Para ignorar apenas a pesquisa gravada no JSON, use
`python app.py exemplo.json --sem-pesquisa`. Os demais filtros continuam
valendo, e o arquivo não é alterado. Use `--pesquisa TERMO` para buscar por
outro termo, em vez de combinar as duas opções.

Sem essas opções, o catálogo usa os campos do JSON normalmente. Se ele já
indica um tipo, use `--todos-os-tipos` para consultar todos nesta execução,
sem editar o arquivo. Os demais filtros continuam valendo em JSON e CSV.
A opção não pode ser usada junto com `--tipo` nem `--validar`.

```bash
python app.py exemplo.json --todos-os-tipos --livro Filipenses --csv
```

Para listar obras de **uma única editora**, use `--editora NOME` com o
nome completo, sem distinção entre acentos e maiúsculas. Ao contrário de
`--pesquisa`, o filtro não procura no título nem aceita partes do nome.
Ele combina com livro, tipo e pesquisa, tanto em JSON quanto em CSV.

```bash
python app.py exemplo.json --editora CPAD --csv
```

Os resultados são ordenados por título. Em JSON ou em CSV, use
`--ordenar editora` para reunir lado a lado as obras da mesma editora;
o título desempata. A comparação ignora acentos e maiúsculas, sem mudar
os nomes exibidos nem o catálogo de origem. Exemplo:

```bash
python app.py exemplo.json --ordenar editora --csv
```

Quando cadastros com coberturas diferentes retornam o mesmo título, editora,
tipo e URL, a obra aparece uma vez na consulta e na planilha. Cadastros com
URLs ou outros campos diferentes continuam separados, e o arquivo não é
alterado. Veja o [contrato das linhas idênticas](docs/specs/obras-identicas.md).

Filtros de livro e tipo precisam manter texto depois de ignorar os acentos;
por exemplo, informar apenas um acento não é um filtro válido. O tipo no
JSON continua opcional: omita o campo ou passe `null` ou `""` para
consultar todos os tipos.

## Fontes e exemplos

Os exemplos incluem referências bíblicas, perguntas e anotações de demonstração. Consulte o texto e o contexto em uma [tradução publicada pela Sociedade Bíblica do Brasil](https://www.sbb.org.br/traducoes-da-biblia). Para aprofundar, o catálogo da [Nova Bíblia de Estudo Almeida](https://www.sbb.org.br/nova-almeida/biblias-de-estudo/biblia-de-estudo-almeida) e o do [Comentário Bíblico Pentecostal do Novo Testamento, CPAD](https://www.cpad.com.br/comentario-biblico-pentecostal-novo-testamento-/p) ajudam a identificar edições. Registre as páginas verificadas na sua própria consulta.

## Contar resultados sem exibir as fichas

Use `--pagina 2 --limite 20` para obter a segunda página em JSON ou CSV.
A paginação vem depois dos filtros, da remoção de duplicatas e da ordenação.
Ao paginar, o JSON informa em `quantidade` apenas o tamanho da página; para
o total da seleção, use `--contagem` em uma consulta separada. Ao informar só
`--pagina`, o limite é 50; ao informar só `--limite`, a página é a primeira.

Use `python app.py exemplo.json --livro João --contagem` para obter apenas
`{"quantidade": N}` em JSON, sem título, editora, tipo ou URL. A contagem vem
depois dos filtros e da remoção de obras idênticas; se nenhuma corresponder,
o resultado é zero. Não combine `--contagem` com `--csv` ou `--validar`.

## Resumir obras por tipo

```bash
python app.py exemplo.json --todos-os-tipos --resumo-tipos
```

No exemplo, a saída equivale a
`{"quantidade": 2, "por_tipo": {"biblia de estudo": 1, "comentario": 1}}`.
O resumo aplica os filtros e remove fichas idênticas antes de contar. Os tipos
são agrupados sem distinção entre maiúsculas e acentos; o relatório não exibe
títulos, editoras ou URLs e não altera o catálogo. Sem resultados, retorna
`{"quantidade": 0, "por_tipo": {}}`. Use `--todos-os-tipos` para ignorar o
tipo padrão da entrada. Não combine com `--csv`, `--contagem`, `--validar`,
`--pagina` ou `--limite`.

## Exportação para planilha

Use `python app.py exemplo.json --csv > relatorio.csv` para exportar o catálogo de obras por livro. O CSV usa ponto e vírgula, conserva a ordem do relatório e inclui o cabeçalho mesmo quando a seleção está vazia. O JSON continua sendo a saída padrão.

Também é possível encadear a ferramenta com outro comando usando `-` como entrada. Exemplo em um terminal Bash:

```bash
cat exemplo.json | python app.py -
```

## Código e roteiro de estudo

Como indexar uma obra que cobre vários livros sem repeti-la nos resultados? O [guia de engenharia reversa](docs/ENGENHARIA_REVERSA.md) reúne o mapa dos módulos e uma pergunta técnica baseada no projeto.

Mantido por [João Junior](https://github.com/juniordev830).


## Validar o catálogo inteiro

Execute `python app.py catalogo.json --validar` para conferir as fichas antes de
fazer consultas. O comando ignora os filtros do JSON e aceita um arquivo só
com a lista `obras`. Em caso de sucesso, imprime apenas `obras_validadas`, sem
mostrar as fichas. Em caso de erro, informa a posição da primeira ficha inválida
e o campo, quando aplicável, sem imprimir seu valor. A validação não altera o
arquivo nem consulta as URLs e não se combina com filtros da CLI, `--ordenar` ou `--csv`.

## Segurança e distribuição local

A leitura por caminho exige descritor de arquivo regular; links para arquivos
regulares são aceitos. Em POSIX, um FIFO é recusado sem aguardar escritor.
Use `-` explicitamente se a entrada vier de um pipeline. O limite de 1 MB
vale em ambas as entradas. Erros de leitura e de chaves JSON repetidas não
expõem caminhos ou chaves; URLs não são visitadas e controles de terminal ou
direcionamento explícito não são permitidos nelas. O CSV protege células com
prefixos de fórmula; nenhuma planilha externa foi testada. Use o catálogo a
partir de uma cópia estável: não há snapshot transacional se outro programa
alterar o arquivo durante a leitura.

```bash
python app.py --version
python -m unittest discover -v
python tools/package_release.py catalogo-0.1.0.zip
```

O ZIP é um pacote privado de validação, com lista explícita de fontes,
testes, exemplo bibliográfico e SHA256SUMS, sem dependências ou arquivos
pessoais. O teste compara dois ZIPs da mesma revisão, extrai e executa
validação, contagem, resumo e CSV, sem modificar o exemplo. Para retornar,
extraia a versão anterior em outro diretório: não há estado a migrar.
O repositório não declara licença autoral. O exemplo contém somente
metadados bibliográficos e links, não o conteúdo dos comentários ou Bíblias.
Nenhum direito de redistribuição comercial é presumido; mantenha o pacote
privado até definição do proprietário. O catálogo não certifica a cobertura
editorial, aquisição ou disponibilidade das obras.
