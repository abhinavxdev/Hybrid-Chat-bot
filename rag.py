import hashlib
import io
import json
import re
from pathlib import Path

import faiss
import numpy as np

import config

ALLOWED = {".pdf", ".txt", ".md"}
MAX_CHUNK_CHARS = 1200

MD_HEADING = re.compile(r"^(#{1,6})\s+(.*)")
TXT_HEADING = re.compile(
    r"^(Q\s*\d*\s*[:.)]\s*.+|\d+(\.\d+)*[.)]\s+[A-Z].{0,80}|SECTION\b.*|[A-Z][A-Z0-9 &/\-]{5,60}:?)$"
)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_text(name, data):
    if Path(name).suffix.lower() == ".pdf":
        from pypdf import PdfReader

        pages = PdfReader(io.BytesIO(data)).pages
        return "\n".join(page.extract_text() or "" for page in pages)
    return data.decode("utf-8-sig", errors="replace")


def split_sections(name, text):
    is_md = name.lower().endswith(".md")
    sections, body, stack = [], [], []
    heading = "Introduction"

    def flush():
        content = "\n".join(body).strip()
        if content:
            sections.append((heading, content))
        body.clear()

    for line in text.splitlines():
        stripped = line.strip()
        md = MD_HEADING.match(stripped) if is_md else None
        if md:
            flush()
            level = len(md.group(1))
            stack[:] = [h for h in stack if h[0] < level]
            stack.append((level, md.group(2).strip()))
            heading = " > ".join(title for _, title in stack)
        elif not is_md and TXT_HEADING.match(stripped):
            flush()
            heading = stripped.rstrip(":")
            body.append(stripped)
        else:
            body.append(line)
    flush()
    return sections


def split_long(body):
    if len(body) <= MAX_CHUNK_CHARS:
        return [body]

    units = []
    for para in re.split(r"\n\s*\n", body):
        units.extend(para.splitlines() if len(para) > MAX_CHUNK_CHARS else [para])

    parts, current = [], ""
    for unit in units:
        if current and len(current) + len(unit) > MAX_CHUNK_CHARS:
            parts.append(current.strip())
            current = ""
        current += unit + "\n"
    if current.strip():
        parts.append(current.strip())
    return parts


class TfidfEmbedder:

    name = "tfidf"
    min_score = 0.08

    def encode(self, docs, query):
        from sklearn.feature_extraction.text import TfidfVectorizer

        vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
        matrix = vec.fit_transform(docs + [query]).toarray().astype("float32")
        return matrix[:-1], matrix[-1:]


class DenseEmbedder:
    name = "minilm"
    min_score = 0.25

    def __init__(self):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
        self._cache = {}

    def _embed(self, texts):
        missing = [t for t in texts if t not in self._cache]
        if missing:
            for text, v in zip(missing, self.model.encode(missing, normalize_embeddings=True)):
                self._cache[text] = v
        return np.array([self._cache[t] for t in texts], dtype="float32")

    def encode(self, docs, query):
        return self._embed(docs), self._embed([query])


def default_embedder():
    try:
        return DenseEmbedder()
    except Exception as e:
        print(f"[rag] dense model unavailable ({type(e).__name__}), using TF-IDF")
        return TfidfEmbedder()


class DocumentStore:
    def __init__(self, index_dir=config.INDEX_DIR, embedder=None):
        self.path = Path(index_dir) / "chunks.json"
        self.embedder = embedder or default_embedder()
        self.docs = {}
        if self.path.exists():
            self.docs = json.loads(self.path.read_text(encoding="utf-8"))

    @property
    def chunks(self):
        return [c for doc in self.docs.values() for c in doc["chunks"]]

    def add(self, filename, data):
        name = Path(filename).name
        if Path(name).suffix.lower() not in ALLOWED:
            return f"{name}: unsupported file type"
        if len(data) > config.MAX_UPLOAD_BYTES:
            return f"{name}: file is too large"

        file_hash = hashlib.sha256(data).hexdigest()
        for other, doc in self.docs.items():
            if doc["hash"] == file_hash:
                return f"{name}: already indexed (as {other}), skipped"

        chunks = {}
        for heading, body in split_sections(name, read_text(name, data)):
            for part in split_long(body):
                chunk_id = sha(f"{name}|{heading}|{part}")[:12]
                chunks[chunk_id] = {
                    "chunk_id": chunk_id,
                    "filename": name,
                    "section": heading,
                    "text": part,
                    "content_hash": sha(part),
                }
        if not chunks:
            return f"{name}: no text found (scanned PDF?)"

        action = "updated" if name in self.docs else "added"
        self.docs[name] = {"hash": file_hash, "chunks": list(chunks.values())}
        self._save()
        return f"{name}: {action} ({len(chunks)} chunks)"

    def add_folder(self, folder):
        files = sorted(p for p in Path(folder).glob("*") if p.suffix.lower() in ALLOWED)
        return [self.add(p.name, p.read_bytes()) for p in files]

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.docs), encoding="utf-8")
        tmp.replace(self.path)

    def search(self, query, k=config.TOP_K):
        chunks = self.chunks
        if not chunks:
            return []
        texts = [f"{c['section']}\n{c['text']}" for c in chunks]
        doc_vecs, query_vec = self.embedder.encode(texts, query)

        faiss.normalize_L2(doc_vecs)
        faiss.normalize_L2(query_vec)
        index = faiss.IndexFlatIP(doc_vecs.shape[1])
        index.add(doc_vecs)
        scores, ids = index.search(query_vec, min(k, len(chunks)))

        return [
            {**chunks[i], "score": round(float(s), 3)}
            for s, i in zip(scores[0], ids[0])
            if s >= self.embedder.min_score
        ]
