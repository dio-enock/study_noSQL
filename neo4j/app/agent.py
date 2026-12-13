import os
import re
from typing import List, Dict, Any
from dotenv import load_dotenv
from neo4j import GraphDatabase
from neo4j.exceptions import Neo4jError
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from openai import OpenAI

load_dotenv()

# --- Configuração ---
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USER")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

llm = ChatOpenAI(
    model=os.getenv("OPENROUTER_MODEL", "google/gemini-2.5-flash:free"),
    base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
    api_key=os.getenv("OPENROUTER_API_KEY"),
    temperature=0.0,
    max_tokens=1000,
)

embed_client = OpenAI(
    base_url=os.getenv("OPENROUTER_BASE_URL"),
    api_key=os.getenv("OPENROUTER_API_KEY")
)
EMBEDDING_MODEL = os.getenv("OPENROUTER_EMBEDDING_MODEL", "nvidia/nemotron-3.5-embed-1b:free")

driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

# --- Prompt do sistema (anti-alucinação) ---
SYSTEM_PROMPT = """Você é o assistente do portfólio do Bernardo Enock.
Sua tarefa é responder à pergunta do recrutador usando EXCLUSIVAMENTE as evidências fornecidas.

REGRAS OBRIGATÓRIAS:
1. Se a resposta não estiver nas evidências, responda EXATAMENTE: "Não tenho evidência no grafo para responder a essa pergunta."
2. Para cada afirmação que você fizer, você DEVE incluir o ID da evidência no final da frase.
3. O formato do ID é ESTRITAMENTE [node:ID]. Exemplo: [node:proj-001].
4. Não invente IDs. Use apenas os IDs listados nas evidências.
5. Seja direto e responda em português.
"""

USER_PROMPT_TEMPLATE = """EVIDÊNCIAS (nós do grafo):
{contexto}

PERGUNTA:
{pergunta}

Resposta (lembre-se de usar [node:ID]):"""

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    ("user", USER_PROMPT_TEMPLATE),
])

chain = prompt | llm | StrOutputParser()

def buscar_vetorial(pergunta: str, top_k: int = 5) -> List[Dict]:
    try:
        response = embed_client.embeddings.create(model=EMBEDDING_MODEL, input=[pergunta])
        emb = response.data[0].embedding
        query = """
        CALL db.index.vector.queryNodes('projeto_embedding', $k, $emb) YIELD node, score
        RETURN node.id AS id, node.nome AS nome, 'Projeto' AS label, node.descricao AS descricao, score
        UNION ALL
        CALL db.index.vector.queryNodes('habilidade_embedding', $k, $emb) YIELD node, score
        RETURN node.id AS id, node.nome AS nome, 'Habilidade' AS label, node.descricao AS descricao, score
        """
        with driver.session() as s:
            result = s.run(query, k=top_k, emb=emb)
            return [dict(r) for r in result]
    except Exception as e:
        print(f"Erro na busca vetorial: {e}")
        return []

def buscar_cypher(pergunta: str) -> List[Dict]:
    cypher_prompt = f"""Você é um especialista em Neo4j. Gere APENAS uma query Cypher válida para responder à pergunta abaixo.
O grafo tem os nós: Pessoa, Projeto, Habilidade, Experiencia, Educacao, Certificacao, Publicacao.
Relações: REALIZOU, POSSUI, TRABALHOU_EM, GEROU, UTILIZA, VALIDA, ABORDA, SOBRE, FORMADO_EM.
Sempre retorne propriedades como `id`, `nome`, `descricao` no RETURN.
Use sempre LIMIT 10.
Pergunta: "{pergunta}"
Query Cypher:"""
    try:
        cypher = llm.invoke(cypher_prompt).content.strip()
        cypher = re.sub(r"```cypher|```", "", cypher).strip()
        if any(p in cypher.upper() for p in ["CREATE", "DELETE", "SET", "MERGE", "REMOVE", "DROP"]):
            return []
        with driver.session() as s:
            result = s.run(cypher)
            return [dict(r) for r in result]
    except Exception as e:
        print(f"Erro na query Cypher: {e}")
        return []

def validar_citacoes(resposta: str) -> bool:
    ids = re.findall(r"\[node:([^\]]+)\]", resposta)
    if not ids:
        print("⚠️ Validação falhou: A IA não incluiu nenhuma citação [node:...]")
        return False
    with driver.session() as s:
        for node_id in ids:
            r = s.run("MATCH (n) WHERE n.id = $id RETURN n LIMIT 1", id=node_id).single()
            if not r:
                print(f"⚠️ Validação falhou: O ID '{node_id}' citado pela IA não existe no grafo.")
                return False
    return True

def responder(pergunta: str) -> Dict[str, Any]:
    evidencias_vetoriais = buscar_vetorial(pergunta, top_k=5)
    evidencias_cypher = buscar_cypher(pergunta)

    todas = evidencias_vetoriais + evidencias_cypher
    vistos = set()
    contexto_linhas = []
    
    for e in todas:
        node_id = e.get("id")
        if not node_id or node_id in vistos:
            continue
        vistos.add(node_id)
        
        label = e.get("label", "Nó")
        nome = e.get("nome") or e.get("titulo") or node_id
        desc = e.get("descricao") or ""
        
        contexto_linhas.append(f"[node:{node_id}] {label}: {nome} — {desc}")

    contexto = "\n".join(contexto_linhas) if contexto_linhas else "Nenhuma evidência encontrada no grafo."

    # Gera a resposta
    resposta_bruta = chain.invoke({"contexto": contexto, "pergunta": pergunta})
    
    # --- DEBUG ---
    print("\n" + "="*50)
    print("RESPOSTA BRUTA DA IA:")
    print(resposta_bruta)
    print("="*50 + "\n")
    # -------------

    if not validar_citacoes(resposta_bruta):
        return {
            "resposta": "Não tenho evidência no grafo para responder a essa pergunta com segurança.",
            "citacoes_validas": False,
            "contexto_usado": contexto
        }

    return {
        "resposta": resposta_bruta,
        "citacoes_validas": True,
        "contexto_usado": contexto
    }