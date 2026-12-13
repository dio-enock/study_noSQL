// Pessoa
LOAD CSV WITH HEADERS FROM 'file:///pessoa.csv' AS row
MERGE (p:Pessoa {id: row.id})
SET
  p.nome = row.nome,
  p.titulo = row.titulo,
  p.resumo = row.resumo,
  p.localizacao = row.localizacao,
  p.email = row.email,
  p.linkedin = row.linkedin,
  p.github = row.github,
  p.portfolio = row.portfolio;

// Projetos
LOAD CSV WITH HEADERS FROM 'file:///projetos.csv' AS row
MERGE (p:Projeto {id: row.id})
SET
  p.nome = row.nome,
  p.descricao = row.descricao,
  p.ano = toInteger(row.ano),
  p.status = row.status,
  p.tipo = row.tipo,
  p.link_repositorio = row.link_repositorio,
  p.link_demo = row.link_demo;

// Habilidades
LOAD CSV WITH HEADERS FROM 'file:///habilidades.csv' AS row
MERGE (h:Habilidade {id: row.id})
SET
  h.nome = row.nome,
  h.categoria = row.categoria,
  h.nivel = row.nivel,
  h.descricao = row.descricao;

// Experiências
LOAD CSV WITH HEADERS FROM 'file:///experiencias.csv' AS row
MERGE (e:Experiencia {id: row.id})
SET
  e.empresa = row.empresa,
  e.cargo = row.cargo,
  e.periodo_inicio = date(row.periodo_inicio),
  e.periodo_fim =
    CASE
      WHEN row.periodo_fim IS NULL OR row.periodo_fim = '' THEN null
      ELSE date(row.periodo_fim)
    END,
  e.descricao = row.descricao;

// Educação
LOAD CSV WITH HEADERS FROM 'file:///educacao.csv' AS row
MERGE (ed:Educacao {id: row.id})
SET
  ed.instituicao = row.instituicao,
  ed.curso = row.curso,
  ed.grau = row.grau,
  ed.periodo_inicio = date(row.periodo_inicio),
  ed.periodo_fim = date(row.periodo_fim);

// Certificações
LOAD CSV WITH HEADERS FROM 'file:///certificacoes.csv' AS row
MERGE (c:Certificacao {id: row.id})
SET
  c.nome = row.nome,
  c.emissor = row.emissor,
  c.ano = toInteger(row.ano),
  c.link = row.link;

// Publicações
LOAD CSV WITH HEADERS FROM 'file:///publicacoes.csv' AS row
MERGE (pub:Publicacao {id: row.id})
SET
  pub.titulo = row.titulo,
  pub.plataforma = row.plataforma,
  pub.data = date(row.data),
  pub.url = row.url,
  pub.resumo = row.resumo;