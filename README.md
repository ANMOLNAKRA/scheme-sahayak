# Scheme Sahayak: RAG over Indian public-scheme documents

Stack: Python (FastAPI) · Groq LLM API · fastembed (local embeddings) · ChromaDB · React (Vite)

## 1. Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # paste your GROQ_API_KEY
# put scheme PDFs / .txt files into backend/data/
python ingest.py
uvicorn app:app --reload --port 8000
```

## 2. Frontend
```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
```

## 3. Deploy
- Backend: Render / Railway (start: `uvicorn app:app --host 0.0.0.0 --port $PORT`, env: GROQ_API_KEY). Commit `backend/chroma_db` or run `python ingest.py` in the build step.
- Frontend: Vercel / Netlify, set `VITE_API_URL` to the backend URL.

## How it works
ingest.py → extract text per page → ~220-word overlapping chunks → bge-small embeddings → ChromaDB.
/chat → embed question → top-5 chunks → Groq Llama 3.3 70B answers only from them, citing [1], [2].
