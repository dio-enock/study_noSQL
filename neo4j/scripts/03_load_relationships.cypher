// Pessoa -> Projeto
LOAD CSV WITH HEADERS FROM 'file:///rel_pessoa_projeto.csv' AS row
MATCH (pes:Pessoa {id: row.pessoa_id})
MATCH (pr:Projeto {id: row.projeto_id})
MERGE (pes)-[:REALIZOU]->(pr);

// Pessoa -> Habilidade
LOAD CSV WITH HEADERS FROM 'file:///rel_pessoa_habilidade.csv' AS row
MATCH (pes:Pessoa {id: row.pessoa_id})
MATCH (h:Habilidade {id: row.habilidade_id})
MERGE (pes)-[:POSSUI]->(h);

// Pessoa -> Experiencia
LOAD CSV WITH HEADERS FROM 'file:///rel_pessoa_experiencia.csv' AS row
MATCH (pes:Pessoa {id: row.pessoa_id})
MATCH (e:Experiencia {id: row.experiencia_id})
MERGE (pes)-[:TRABALHOU_EM]->(e);

// Experiencia -> Projeto
LOAD CSV WITH HEADERS FROM 'file:///rel_experiencia_projeto.csv' AS row
MATCH (e:Experiencia {id: row.experiencia_id})
MATCH (pr:Projeto {id: row.projeto_id})
MERGE (e)-[:GEROU]->(pr);

// Projeto -> Habilidade
LOAD CSV WITH HEADERS FROM 'file:///rel_projeto_habilidade.csv' AS row
MATCH (pr:Projeto {id: row.projeto_id})
MATCH (h:Habilidade {id: row.habilidade_id})
MERGE (pr)-[:UTILIZA]->(h);

// Certificacao -> Habilidade
LOAD CSV WITH HEADERS FROM 'file:///rel_certificacao_habilidade.csv' AS row
MATCH (c:Certificacao {id: row.certificacao_id})
MATCH (h:Habilidade {id: row.habilidade_id})
MERGE (c)-[:VALIDA]->(h);

// Publicacao -> Habilidade
LOAD CSV WITH HEADERS FROM 'file:///rel_publicacao_habilidade.csv' AS row
MATCH (pub:Publicacao {id: row.publicacao_id})
MATCH (h:Habilidade {id: row.habilidade_id})
MERGE (pub)-[:ABORDA]->(h);

// Publicacao -> Projeto
LOAD CSV WITH HEADERS FROM 'file:///rel_publicacao_projeto.csv' AS row
MATCH (pub:Publicacao {id: row.publicacao_id})
MATCH (pr:Projeto {id: row.projeto_id})
MERGE (pub)-[:SOBRE]->(pr);