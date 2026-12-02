import os
from pathlib import Path

# Override the broken HF env vars and keep the model cache inside the project
CACHE = Path(__file__).parent / "model_cache"
CACHE.mkdir(exist_ok=True)
os.environ["HF_HOME"] = str(CACHE)
os.environ["HF_XET_CACHE"] = str(CACHE / "xet")
os.environ["HF_HUB_DISABLE_XET"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"


import os
from dotenv import load_dotenv
import chromadb
from fastembed import TextEmbedding
from groq import Groq

load_dotenv()

EMBED_MODEL = "BAAI/bge-small-en-v1.5"   # small, fast, runs locally on CPU (no API needed)
DB_PATH = os.path.join(os.path.dirname(__file__), "chroma_db")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

embedder = TextEmbedding(model_name=EMBED_MODEL, cache_dir=str(CACHE))
client = chromadb.PersistentClient(path=DB_PATH)
collection = client.get_or_create_collection("schemes", metadata={"hnsw:space": "cosine"})
llm = Groq(api_key=os.getenv("GROQ_API_KEY"))

SYSTEM_PROMPT = """You are a helpful assistant that explains Indian government schemes in simple language.
Answer ONLY using the numbered context passages provided. Cite the passages you used like [1], [2].
If the context does not contain the answer, say you could not find it in the available scheme documents
and suggest checking the official scheme website. Never invent eligibility rules, amounts, dates or URLs.
Keep answers short and clear; use bullet points for eligibility or documents lists."""


def embed_docs(texts):
    return [v.tolist() for v in embedder.embed(texts)]


def embed_query(text):
    return next(embedder.query_embed(text)).tolist()


def retrieve(question, k=8, min_score=0.45, keep=5):
    res = collection.query(query_embeddings=[embed_query(question)], n_results=k)
    hits = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        score = round(1 - dist, 3)
        if score >= min_score:
            hits.append({"text": doc, "source": meta["source"], "page": meta.get("page"), "score": score})
    return hits[:keep]





def answer(question, history=None):
    hits = retrieve(standalone(question, history))
    if not hits:
     return {"answer": "I couldn't find this in the scheme documents I have.", "sources": []}
    context = "\n\n".join(f"[{i+1}] (source: {h['source']}, p.{h['page']})\n{h['text']}" for i, h in enumerate(hits))
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in (history or [])[-6:]:
        messages.append({"role": m["role"], "content": m["content"]})
    messages.append({"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"})
    resp = llm.chat.completions.create( model=GROQ_MODEL, messages=messages, temperature=0.2,max_completion_tokens=1500,extra_body={"reasoning_effort": "low"})
    return {"answer": resp.choices[0].message.content, "sources": hits}

def standalone(question, history):
    if not history:
        return question
    convo = "\n".join(f"{m['role']}: {m['content'][:300]}" for m in history[-4:])
    r = llm.chat.completions.create(
        model=GROQ_MODEL, temperature=0, max_completion_tokens=200,
        extra_body={"reasoning_effort": "low"},
        messages=[{"role": "user", "content":
            f"Rewrite the last question as a standalone question. Output only the question.\n\n{convo}\nuser: {question}"}])
    return (r.choices[0].message.content or question).strip()