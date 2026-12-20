"""Canon lookup in ChromaDB. Same query text always returns the same rows."""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings
from chromadb.utils.embedding_functions import register_embedding_function
from pydantic import BaseModel, ConfigDict, Field

CANON_DIR = Path(__file__).resolve().parent.parent / "prompts" / "canon"
STORE_PATH = Path(__file__).resolve().parent.parent / ".chroma"
COLLECTION_NAME = "canon"
TOP_K = 3
EMBED_DIM = 64
TOKEN = re.compile(r"[a-z0-9]+")

_client: chromadb.ClientAPI | None = None
_collection = None
_store_path = STORE_PATH


class CanonEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    genre: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    name: str = Field(min_length=1)
    text: str = Field(min_length=1)


class CanonHit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    genre: str
    kind: str
    name: str
    text: str


@register_embedding_function
class HashingEmbedding(EmbeddingFunction[Documents]):
    """Fixed hashing embedder. No model download and no random state."""

    def __init__(self) -> None:
        return None

    def __call__(self, input: Documents) -> Embeddings:
        return [embed_text(text) for text in input]

    @staticmethod
    def name() -> str:
        return "entropi-hashing"

    def get_config(self) -> dict[str, int]:
        return {"dim": EMBED_DIM}

    @classmethod
    def build_from_config(cls, config: dict[str, int]) -> "HashingEmbedding":
        if int(config.get("dim", EMBED_DIM)) != EMBED_DIM:
            raise ValueError("Hashing embedding dimension is fixed.")
        return cls()


def embed_text(text: str) -> list[float]:
    vector = [0.0] * EMBED_DIM
    tokens = TOKEN.findall(text.casefold()) or ["_"]
    for token in tokens:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        index = int.from_bytes(digest[:2], "big") % EMBED_DIM
        sign = 1.0 if digest[2] % 2 == 0 else -1.0
        vector[index] += sign
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def cosine_distance(left: list[float], right: list[float]) -> float:
    return 1.0 - sum(a * b for a, b in zip(left, right, strict=True))


def query_text(action: str, location: str) -> str:
    return f"{action.strip()} {location.strip()}".strip()


def document_text(entry: CanonEntry) -> str:
    return f"{entry.kind} {entry.name}. {entry.text}"


def load_canon_entries(directory: Path = CANON_DIR) -> list[CanonEntry]:
    entries: list[CanonEntry] = []
    seen: set[str] = set()
    for path in sorted(directory.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        genre = path.stem
        for raw in data["entries"]:
            entry = CanonEntry(
                id=str(raw["id"]).strip(),
                genre=genre,
                kind=str(raw["kind"]).strip(),
                name=str(raw["name"]).strip(),
                text=str(raw["text"]).strip(),
            )
            if entry.id in seen:
                raise ValueError(f"Duplicate canon id: {entry.id}")
            seen.add(entry.id)
            entries.append(entry)
    return entries


def configure_store(path: Path | None = None) -> None:
    """Point retrieval at a store directory. Tests use a temporary path."""

    global _client, _collection, _store_path
    _client = None
    _collection = None
    _store_path = path if path is not None else STORE_PATH


def _open_collection():
    global _client, _collection
    if _collection is not None:
        return _collection
    _store_path.mkdir(parents=True, exist_ok=True)
    _client = chromadb.PersistentClient(path=str(_store_path))
    embedding = HashingEmbedding()
    _collection = _client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding,
        metadata={"hnsw:space": "cosine"},
    )
    _seed(_collection)
    return _collection


def _seed(collection) -> None:
    entries = load_canon_entries()
    if not entries:
        return
    collection.upsert(
        ids=[entry.id for entry in entries],
        documents=[document_text(entry) for entry in entries],
        metadatas=[
            {
                "genre": entry.genre,
                "kind": entry.kind,
                "name": entry.name,
                "text": entry.text,
            }
            for entry in entries
        ],
        embeddings=[embed_text(document_text(entry)) for entry in entries],
    )


def retrieve(action: str, location: str, genre: str) -> list[CanonHit]:
    """Return the top canon hits for this action, location, and genre."""

    genre_id = genre.strip()
    if not genre_id:
        return []
    collection = _open_collection()
    stored = collection.get(
        where={"genre": genre_id},
        include=["documents", "metadatas", "embeddings"],
    )
    ids = list(stored.get("ids") or [])
    if not ids:
        return []
    documents = list(stored.get("documents") or [])
    metadatas = list(stored.get("metadatas") or [])
    embeddings = stored.get("embeddings")
    query = embed_text(query_text(action, location))
    ranked: list[tuple[float, str, CanonHit]] = []
    for index, entry_id in enumerate(ids):
        meta = metadatas[index] or {}
        hit = CanonHit(
            id=entry_id,
            genre=str(meta.get("genre", genre_id)),
            kind=str(meta.get("kind", "")),
            name=str(meta.get("name", "")),
            text=str(meta.get("text", "")),
        )
        if embeddings is None:
            document = documents[index] if index < len(documents) else document_text(
                CanonEntry(
                    id=hit.id,
                    genre=hit.genre,
                    kind=hit.kind or "place",
                    name=hit.name or hit.id,
                    text=hit.text or hit.id,
                )
            )
            vector = embed_text(str(document))
        else:
            vector = [float(value) for value in embeddings[index]]
        ranked.append((cosine_distance(query, vector), entry_id, hit))
    ranked.sort(key=lambda row: (row[0], row[1]))
    return [hit for _, _, hit in ranked[:TOP_K]]


def canon_prompt_lines(hits: list[CanonHit]) -> list[str]:
    if not hits:
        return []
    lines = ["Canon you must not contradict:"]
    for hit in hits:
        lines.append(f"{hit.id}: {hit.text}")
    return lines
