"""Run once (and again whenever you add documents):  python ingest.py"""
import os, re, hashlib
from pypdf import PdfReader
from rag import collection, embed_docs

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
CHUNK_WORDS, OVERLAP = 220, 40


def chunk(text):
    words = text.split()
    step = CHUNK_WORDS - OVERLAP
    for i in range(0, len(words), step):
        piece = " ".join(words[i:i + CHUNK_WORDS])
        if len(piece.split()) > 30:
            yield piece


def pages_of(path):
    if path.lower().endswith(".pdf"):
        for n, page in enumerate(PdfReader(path).pages, start=1):
            yield n, re.sub(r"\s+", " ", page.extract_text() or "")
    else:
        with open(path, encoding="utf-8") as f:
            yield 1, re.sub(r"\s+", " ", f.read())


def main():
    files = [f for f in os.listdir(DATA_DIR) if f.lower().endswith((".pdf", ".txt", ".md"))]
    if not files:
        print("No documents found. Put scheme PDFs/.txt files in backend/data/")
        return
    for fname in files:
        ids, docs, embed_texts, metas = [], [], [], []
        label = re.sub(r"[-_]+", " ", os.path.splitext(fname)[0])

        for page_no, text in pages_of(os.path.join(DATA_DIR, fname)):
            for c in chunk(text):
                ids.append(hashlib.md5(f"{fname}{page_no}{c[:60]}".encode()).hexdigest())
                docs.append(c)
                embed_texts.append(f"{label}: {c}")
                metas.append({"source": fname, "page": page_no})
        for i in range(0, len(docs), 64):
            collection.upsert(ids=ids[i:i+64], documents=docs[i:i+64],
                              embeddings=embed_docs(embed_texts[i:i+64]), metadatas=metas[i:i+64])
        print(f"Indexed {fname}: {len(docs)} chunks")

    print("Total chunks in DB:", collection.count())


if __name__ == "__main__":
    main()
