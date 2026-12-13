// Unicidade
CREATE CONSTRAINT pessoa_id_unique IF NOT EXISTS
FOR (n:Pessoa)
REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT projeto_id_unique IF NOT EXISTS
FOR (n:Projeto)
REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT habilidade_id_unique IF NOT EXISTS
FOR (n:Habilidade)
REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT experiencia_id_unique IF NOT EXISTS
FOR (n:Experiencia)
REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT educacao_id_unique IF NOT EXISTS
FOR (n:Educacao)
REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT certificacao_id_unique IF NOT EXISTS
FOR (n:Certificacao)
REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT publicacao_id_unique IF NOT EXISTS
FOR (n:Publicacao)
REQUIRE n.id IS UNIQUE;

// Índices de busca
CREATE INDEX habilidade_nome IF NOT EXISTS
FOR (h:Habilidade)
ON (h.nome);
CREATE INDEX projeto_tipo IF NOT EXISTS
FOR (p:Projeto)
ON (p.tipo);