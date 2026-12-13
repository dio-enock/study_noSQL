import os
from dotenv import load_dotenv
from neo4j import GraphDatabase
from openai import OpenAI

load_dotenv()

# Cliente OpenRouter
client = OpenAI(
    base_url=os.getenv("OPENROUTER_BASE_URL"),
    api_key=os.getenv("OPENROUTER_API_KEY")
)
EMBEDDING_MODEL = os.getenv("OPENROUTER_EMBEDDING_MODEL")

driver = GraphDatabase.driver(
    os.getenv("NEO4J_URI"), 
    auth=(os.getenv("NEO4J_USER"), os.getenv("NEO4J_PASSWORD"))
)

def setup_vector_index(label: str, dimension: int):
    """Cria ou recria o índice vetorial com a dimensão correta."""
    index_name = f"{label.lower()}_embedding"
    with driver.session() as s:
        # Apaga o índice antigo se existir (para evitar conflito de dimensão)
        s.run(f"DROP INDEX {index_name} IF EXISTS")
        # Cria o novo índice
        s.run(f"""
            CREATE VECTOR INDEX {index_name} IF NOT EXISTS
            FOR (n:{label}) ON n.embedding
            OPTIONS {{ indexConfig: {{ `vector.dimensions`: {dimension}, `vector.similarity_function`: 'cosine' }} }}
        """)
        print(f"Índice '{index_name}' configurado com {dimension} dimensões.")

def gerar_e_salvar(label: str):
    with driver.session() as s:
        rows = s.run(f"MATCH (n:{label}) RETURN n.id AS id, n.nome + ' | ' + coalesce(n.descricao,'') AS txt").data()
        if not rows:
            print(f"Nenhum nó encontrado para {label}.")
            return

        print(f"Gerando embeddings para {len(rows)} nós do tipo {label}...")
        textos = [r["txt"] for r in rows]
        
        try:
            response = client.embeddings.create(
                model=EMBEDDING_MODEL,
                input=textos
            )
        except Exception as e:
            print(f"Erro ao chamar OpenRouter: {e}")
            return

        vetores = [d.embedding for d in response.data]
        dimensao = len(vetores[0])
        
        # Configura o índice com a dimensão retornada pela API
        setup_vector_index(label, dimensao)

        # Limpa embeddings antigos (se houver) e salva os novos
        s.run(f"MATCH (n:{label}) REMOVE n.embedding")
        s.run(f"""
            UNWIND $rows AS row
            MATCH (n:{label} {{id: row.id}})
            CALL db.create.setNodeVectorProperty(n, 'embedding', row.vec)
        """, rows=[{"id": r["id"], "vec": v} for r, v in zip(rows, vetores)])
        
        print(f"Sucesso: {len(rows)} embeddings salvos para {label} ({dimensao} dimensões).")

gerar_e_salvar("Projeto")
gerar_e_salvar("Habilidade")
driver.close()
print("Concluído!")