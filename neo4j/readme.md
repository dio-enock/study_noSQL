# Portfólio GraphRAG Pessoal — Neo4j + LangChain

Chatbot que responde perguntas de recrutadores sobre meu perfil profissional usando
**GraphRAG**: a fonte de verdade é um grafo Neo4j com projetos, experiências,
habilidades, certificações e publicações. Cada resposta é **rastreável a nós e
relacionamentos** do grafo — a LLM não alucina porque só pode citar o que existe.

![Demonstração]([neo4j/docs/05_graph.png](https://github.com/dio-enock/study_noSQL/blob/main/neo4j/docs/05_graph.png))

---

## 1. Problema de negócio

Currículos são estáticos: não respondem "quais projetos usaram Neo4j e qual foi o
impacto?", "como essa pessoa agrega numa vaga de engenharia de dados?" ou "há
evidência de que ela sabe modelar grafos?". Recrutadores não têm tempo de abrir
dezenas de links (LinkedIn, GitHub, blog) e correlacionar informações.

Este chatbot resolve essa dor entregando **respostas curtas, citadas e verificáveis**
em segundos, com link para a evidência no grafo.

## 2. Justificativa técnica: por que um grafo?

| Pergunta do recrutador                                                                    | SQL resolveria?       | Vetor store resolveria?       | Grafo resolve bem?       |
| ----------------------------------------------------------------------------------------- | --------------------- | ----------------------------- | ------------------------ |
| "Quais certificações validam a habilidade X?"                                             | Sim, com JOINs longos | Não (relação não é semântica) | ✅ 2 hops                |
| "Qual o caminho entre minha experiência na empresa Y e as habilidades pedidas na vaga Z?" | Muito custoso         | Não                           | ✅ `shortestPath`        |
| "Quais habilidades aparecem em posts **e** foram aplicadas em projetos?"                  | JOIN triplo           | Não garante interseção        | ✅ padrão de caminho     |
| "Projetos com ≥2 habilidades da categoria 'Banco de Dados'"                               | Possível, verboso     | Não                           | ✅ agregação por caminho |

O grafo é a **fonte única de verdade estruturada**; o índice vetorial entra **apenas**
para achar o _ponto de entrada_ semântico (ex.: "você fez algo com LLM?" → encontra
`Projeto: Chatbot RAG`). A partir do nó encontrado, a travessia de grafo fornece
contexto determinístico — é isso que impede a alucinação.

## 3. Arquitetura

```mermaid
flowchart LR
    A[CSVs / JSON do portfólio] -->|LOAD CSV| B[(Neo4j<br/>Grafo + Índice Vetorial)]
    B --> C{Recuperação Híbrida}
    U[Pergunta do recrutador] --> C
    C -->|Busca vetorial<br/>top-k nós| D[Contexto estruturado<br/>com IDs]
    C -->|Cypher gerado<br/>+ validação| D
    D --> E[LLM gera resposta<br/>com citações obrigatórias]
    E --> F{Validador<br/>citações existem?}
    F -->|sim| G[Resposta ao usuário<br/>+ evidências]
    F -->|não| H["Não tenho evidência<br/>no grafo para isso"]
```

## 4. Modelo do Grafo

```
(Pessoa)-[:REALIZOU]->(Projeto)-[:UTILIZA]->(Habilidade)
(Pessoa)-[:POSSUI]->(Habilidade)
(Pessoa)-[:TRABALHOU_EM]->(Experiencia)-[:GEROU]->(Projeto)
(Pessoa)-[:OBTEVE]->(Certificacao)-[:VALIDA]->(Habilidade)
(Pessoa)-[:FORMADO_EM]->(Educacao)
(Publicacao)-[:ABORDA]->(Habilidade)
(Publicacao)-[:SOBRE]->(Projeto)
```

## 5. Dataset e scripts de carga

- `neo4j/data/*.csv` — nós e relacionamentos
- `neo4j/infra/docker-compose.yml` — orquestração do banco via Docker
- `neo4j/scripts/01_constraints.cypher` — constraints e índices
- `neo4j/scripts/02_load_nodes.cypher` — carga de nós (MERGE)
- `neo4j/scripts/03_load_relationships.cypher` — carga de arestas
- `neo4j/scripts/04_vector_index.cypher` — índice vetorial para busca semântica
- `neo4j/scripts/05_embeddings.py` — gera embeddings de `Projeto.descricao` e `Habilidade.descricao`

Execução: ver seção 7.

## 7. Como executar

```bash
# 1. Subir o Neo4j local via Docker
cd neo4j/infra
docker compose up -d

# 2. Variáveis de ambiente (na raiz do projeto)
cp .env.example .env  # preencher NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, OPENAI_API_KEY

# 3. Dependências
pip install -r requirements.txt

# 4. Carga (pode ser feito via Neo4j Browser ou extensão do VS Code)
# Rode os arquivos em ordem: neo4j/scripts/01_constraints.cypher
#                           neo4j/scripts/02_load_nodes.cypher
#                           neo4j/scripts/03_load_relationships.cypher
# Depois, gere os embeddings vetoriais:
python neo4j/scripts/05_embeddings.py

# 5. Chatbot
streamlit run app/main.py
```

## 8. Troubleshooting (cicatrizes reais)

### 8.1 `LOAD CSV` não encontra o arquivo

**Sintoma:** `Couldn't load the external resource at: file:/projetos.csv`.
**Causa:** o caminho `file:///` no Neo4j aponta para a pasta `import/`, não para o
diretório local.
**Solução:** garantir o mapeamento de volumes no `docker-compose.yml` (`../data:/var/lib/neo4j/import`) e usar `LOAD CSV WITH HEADERS FROM 'file:///projetos.csv' AS row`.

### 8.2 Nós duplicados após reexecutar a carga

**Sintoma:** `Projeto` aparecia 2×, 3× por execução.
**Causa:** uso inicial de `CREATE`.
**Solução:** `MERGE` em cima de uma chave de negócio + constraint `UNIQUE`:

```cypher
CREATE CONSTRAINT projeto_nome_unique IF NOT EXISTS
FOR (p:Projeto) REQUIRE p.nome IS UNIQUE;
```

### 8.3 LLM inventava projetos que não existem

**Sintoma:** ao perguntar "quais projetos de IA?", a LLM citava "Projeto X" inexistente.
**Causa:** contexto recuperado era vago e a LLM "completava" com conhecimento de mundo.
**Solução:** (a) contexto passou a conter **IDs de nó e relacionamento**; (b) prompt
obriga citação no formato `[node:<id>]`; (c) validador pós-geração verifica cada ID
via `MATCH (n) WHERE elementId(n) = $id RETURN n` — se um ID não existe, a resposta é
descartada e retorna fallback de "sem evidência".

### 8.4 Busca vetorial retornava o nó errado

**Sintoma:** pergunta "experiência com grafos" retornava o projeto "Grafo de amizades"
em vez do projeto profissional de Neo4j.
**Causa:** embeddings só do `descricao` curto não distinguiam contexto.
**Solução:** concatenar `nome + descricao + categoria` no texto embedado e adicionar
filtro de metadados (`tipo: profissional|pessoal`).

### 8.5 Porta 7687 em branco no navegador

**Sintoma:** Ao tentar acessar `http://localhost:7687` o navegador retorna uma página em branco ou erro de conexão.
**Causa:** A porta `7687` usa o protocolo binário Bolt (para drivers Python/JS e extensões de IDE), não o protocolo HTTP. O navegador não consegue renderizar esse tráfego.
**Solução:** Para acessar a interface web (Neo4j Browser), deve-se usar a porta `7474` (`http://localhost:7474`). A porta Bolt (`7687`) deve ser usada apenas na string de conexão do Python (`bolt://localhost:7687`).