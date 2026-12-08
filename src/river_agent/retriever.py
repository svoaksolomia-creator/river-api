"""Пошук знань (retrieval) у базі знань knowledge/*.md.

Документи розбиваються на абзаци-фрагменти, слова нормалізуються (відкидаються
закінчення, щоб «Дніпра» і «Дніпро» збігалися), а фрагменти ранжуються за BM25.
Реалізація на чистому Python — без векторних баз і скомпільованих бібліотек.
"""

import math
import re
from collections import Counter
from pathlib import Path

from river_agent.interfaces import Chunk

WORD_RE = re.compile(r"[a-zа-щьюяґєії']+")
ENDINGS = (
    "ами", "ями", "ові", "еві", "ого", "ому", "ими", "іми", "ій", "ої", "ою", "ею",
    "ах", "ях", "ів", "ам", "ям", "ом", "ем", "а", "я", "у", "ю", "і", "и", "е", "о", "ь", "й",
)  # fmt: skip
TITLE_BONUS = 3.0
STOP_WORDS = {
    "що", "як", "де", "який", "яка", "яке", "які", "зараз", "в", "у", "на", "з", "із", "і",
    "й", "та", "про", "це", "ти", "мені", "скажи", "розкажи", "привіт", "вмієш", "можеш",
    "чи", "є", "до", "від", "по", "для", "не", "а", "the", "is", "of",
}  # fmt: skip


def normalize(word: str) -> str:
    """Груба нормалізація слова: прибрати закінчення і взяти основу до 5 літер."""
    for ending in ENDINGS:
        if len(word) > len(ending) + 2 and word.endswith(ending):
            word = word[: -len(ending)]
            break
    return word[:5]


def tokenize(text: str) -> list[str]:
    text = text.lower().replace("’", "'").replace("ʼ", "'")
    return [normalize(w) for w in WORD_RE.findall(text) if w not in STOP_WORDS]


class KeywordRetriever:
    """BM25-пошук по абзацах markdown-документів."""

    def __init__(self, folder: Path, min_score: float = 1.0) -> None:
        self._min_score = min_score
        self._chunks: list[tuple[str, str, list[str]]] = []
        self._titles: dict[str, set[str]] = {}
        for path in sorted(folder.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            title = text.splitlines()[0].lstrip("# ").strip()
            self._titles[path.name] = set(tokenize(title))
            for paragraph in re.split(r"\n\s*\n", text):
                paragraph = paragraph.strip()
                if not paragraph or paragraph.startswith("#"):
                    continue
                # Заголовок документа додаємо до кожного абзацу, щоб «Дністер»
                # знаходився навіть в абзаці, де назва річки не повторюється.
                tokens = tokenize(f"{title} {paragraph}")
                self._chunks.append((path.name, paragraph, tokens))
        total = sum(len(tokens) for _, _, tokens in self._chunks)
        self._avg_len = total / max(len(self._chunks), 1)
        doc_freq: Counter[str] = Counter()
        for _, _, tokens in self._chunks:
            doc_freq.update(set(tokens))
        n = len(self._chunks)
        self._idf = {t: math.log(1 + (n - df + 0.5) / (df + 0.5)) for t, df in doc_freq.items()}

    def retrieve(self, question: str, k: int = 3) -> list[Chunk]:
        query = set(tokenize(question))
        k1, b = 1.5, 0.75
        scored: list[Chunk] = []
        for source, text, tokens in self._chunks:
            tf = Counter(tokens)
            score = 0.0
            for term in query & tf.keys():
                freq = tf[term]
                norm = freq + k1 * (1 - b + b * len(tokens) / self._avg_len)
                score += self._idf[term] * freq * (k1 + 1) / norm
            # Збіг із назвою документа (назва річки) важить більше за звичайні слова
            score += TITLE_BONUS * len(query & self._titles[source]) if score else 0.0
            if score >= self._min_score:
                scored.append(Chunk(source=source, text=text, score=round(score, 2)))
        scored.sort(key=lambda c: c.score, reverse=True)
        return scored[:k]
