// =========================================================================
// Criação dos índices vetoriais no Neo4j para o GraphRAG.
// O modelo configurado (nvidia/nemotron-3.5-embed-1b:free via OpenRouter)
// gera vetores de 2048 dimensões.
// =========================================================================
// 1. Índice para os Projetos
CREATE VECTOR INDEX projeto_embedding IF NOT EXISTS
FOR (p:Projeto)
ON p.embedding
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 2048,
    `vector.similarity_function`: 'cosine'
  }
};

// 2. Índice para as Habilidades
CREATE VECTOR INDEX habilidade_embedding IF NOT EXISTS
FOR (h:Habilidade)
ON h.embedding
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 2048,
    `vector.similarity_function`: 'cosine'
  }
};

// =========================================================================
// NOTA DE MANUTENÇÃO:
// Se no futuro você trocar o modelo de embeddings no arquivo .env
// (por exemplo, para um modelo da OpenAI que usa 1536 dimensões),
// você precisará deletar estes índices e recriá-los com a nova dimensão.
// Para deletar, rode os comandos abaixo:
// DROP INDEX projeto_embedding IF EXISTS;
// DROP INDEX habilidade_embedding IF EXISTS;
// =========================================================================