"""Determinisztikus fake embedding offline tesztekhez (hálózat és modell nélkül).

Szó-gyűrűs hash-vektorok: azonos szöveg -> azonos vektor; a szó-átfedés
arányos hasonlóságot ad, így a "hasonló vs. teljesen idegen" küszöbviselkedés
offline is tesztelhető.
"""

import hashlib
import math

from langchain_core.embeddings import Embeddings


class FakeEmbeddings(Embeddings):
    def __init__(self, dim: int = 8) -> None:
        self.dim = dim

    def _embed_one(self, text: str) -> list[float]:
        acc = [0.0] * self.dim
        for word in text.lower().split():
            digest = hashlib.md5(word.encode("utf-8")).digest()
            bucket = int.from_bytes(digest[:4], "big") % self.dim
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            acc[bucket] += sign
        norm = math.sqrt(sum(value * value for value in acc)) or 1.0
        return [value / norm for value in acc]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text)
