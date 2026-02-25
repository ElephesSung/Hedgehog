from __future__ import annotations
from dataclasses import dataclass
from typing import Sequence
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import linear_kernel

@dataclass(frozen=True)
class Scored:
    idx: int
    score: float

def rank_by_tfidf(texts: Sequence[str], query: str, top_k: int) -> list[Scored]:
    vec = TfidfVectorizer(stop_words="english", max_features=60000)
    X = vec.fit_transform(texts)
    q = vec.transform([query])
    scores = linear_kernel(q, X).ravel()
    order = scores.argsort()[::-1][:top_k]
    return [Scored(int(i), float(scores[i])) for i in order]