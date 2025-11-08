# backend/chat_retrieval.py
from __future__ import annotations
import os, json
import numpy as np
from typing import List, Dict, Any, Tuple
from sentence_transformers import SentenceTransformer

class LogMemory:
    """
    Simple per-session vector store for log lines/chunks.
    Saves/loads from uploads/<session_id>/.
    """
    def __init__(self, session_dir: str):
        self.session_dir = session_dir
        os.makedirs(session_dir, exist_ok=True)
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.vec_path = os.path.join(session_dir, "vectors.npy")
        self.txt_path = os.path.join(session_dir, "chunks.json")

        self.embeddings = None
        self.chunks = None

    def build_from_events(self, events: List[Dict[str, Any]], chunk_size: int = 50):
      
        lines = [f'{e.get("ts_raw","")}\t[{e.get("level","")}] {e.get("message","")}' for e in events]
        chunks = []
        for i in range(0, len(lines), chunk_size):
            piece = "\n".join(lines[i:i+chunk_size])
            chunks.append(piece)

        embs = self.model.encode(chunks, normalize_embeddings=True)
        np.save(self.vec_path, embs.astype(np.float32))
        with open(self.txt_path, "w") as f:
            json.dump(chunks, f)

        self.embeddings = embs
        self.chunks = chunks

    def _ensure_loaded(self):
        if self.embeddings is None:
            if os.path.exists(self.vec_path):
                self.embeddings = np.load(self.vec_path)
            if os.path.exists(self.txt_path):
                with open(self.txt_path) as f:
                    self.chunks = json.load(f)

    def retrieve(self, query: str, k: int = 3) -> List[str]:
        self._ensure_loaded()
        if self.embeddings is None or self.chunks is None or len(self.chunks) == 0:
            return []
        q = self.model.encode([query], normalize_embeddings=True)[0]
 
        sims = self.embeddings @ q
        idx = np.argsort(-sims)[:k]
        return [self.chunks[i] for i in idx]
