"""Embedding backend abstraction.

`HashingEmbedder` is a real, deterministic, offline embedder (character n-gram feature hashing).
It supports Arabic and English and needs no model download. Swap in a neural embedder
(e.g. multilingual-e5) or pgvector/Qdrant by implementing `embed()` and `EMBEDDING_BACKEND`.
"""
import hashlib
import math

from django.conf import settings

from .text import terms

DIM = 1024


def _h(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=4).digest(), "little")


class HashingEmbedder:
    name = "hashing-ngram-v1"

    def embed(self, text: str) -> dict:
        vec = {}
        for w in terms(text):
            padded = f"#{w}#"
            feats = [padded] if len(padded) <= 4 else []
            feats += [padded[i:i + 3] for i in range(len(padded) - 2)]
            feats.append("w:" + w)
            for f in feats:
                idx = _h(f) % DIM
                vec[idx] = vec.get(idx, 0.0) + (2.0 if f.startswith("w:") else 1.0)
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {str(k): v / norm for k, v in vec.items()}


def get_embedder():
    return HashingEmbedder()


def cosine(a: dict, b: dict) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(v * b.get(k, 0.0) for k, v in a.items())
