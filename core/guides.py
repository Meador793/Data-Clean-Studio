"""Load the bundled cleaning guides and search them (keyword BM25, no extra dependencies)."""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

GUIDES_DIR = Path(__file__).resolve().parent.parent / "guides"
_WORD = re.compile(r"[a-z0-9]+")
_STOP = set("the a an and or of to in for is are be with on by as it this that at from not no do if when use".split())


@dataclass
class Chunk:
    folder: str
    file: str
    heading: str
    text: str

    @property
    def path(self) -> str:
        return f"{self.folder}/{self.file}"


def _tokens(s: str) -> list[str]:
    return [w for w in _WORD.findall(s.lower()) if w not in _STOP and len(w) > 1]


class GuideLibrary:
    def __init__(self, root: Path = GUIDES_DIR):
        self.root = root
        self.chunks: list[Chunk] = []
        for md in sorted(root.rglob("*.md")):
            rel = md.relative_to(root)
            folder = rel.parts[0] if len(rel.parts) > 1 else ""
            file = "/".join(rel.parts[1:]) if len(rel.parts) > 1 else rel.parts[0]
            text = md.read_text(encoding="utf-8", errors="replace")
            for heading, body in self._split(text):
                self.chunks.append(Chunk(folder, file, heading, body))
        self._tf = [Counter(_tokens(c.heading + " " + c.heading + " " + c.text)) for c in self.chunks]
        self._len = [sum(t.values()) for t in self._tf]
        self._avg = sum(self._len) / max(len(self._len), 1)
        df = Counter()
        for t in self._tf:
            df.update(t.keys())
        n = len(self._tf)
        self._idf = {w: math.log(1 + (n - f + .5) / (f + .5)) for w, f in df.items()}

    @staticmethod
    def _split(text: str):
        parts = re.split(r"(?m)^(#{1,3} .+)$", text)
        title = parts[0].strip()
        if title:
            yield "Introduction", title
        for i in range(1, len(parts), 2):
            body = parts[i + 1].strip() if i + 1 < len(parts) else ""
            yield parts[i].lstrip("#").strip(), body

    def folders(self) -> list[str]:
        return sorted({c.folder for c in self.chunks if c.folder})

    def files(self, folder: str) -> list[str]:
        return sorted({c.file for c in self.chunks if c.folder == folder})

    def read(self, folder: str, file: str) -> str:
        p = self.root / folder / file
        return p.read_text(encoding="utf-8", errors="replace") if p.exists() else ""

    def search(self, query: str, folders: list[str] | None = None, k: int = 6) -> list[tuple[float, Chunk]]:
        q = _tokens(query)
        scored = []
        for i, c in enumerate(self.chunks):
            if folders and c.folder not in folders:
                continue
            tf, ln = self._tf[i], self._len[i]
            s = 0.0
            for w in q:
                f = tf.get(w, 0)
                if f:
                    s += self._idf.get(w, 0) * f * 2.2 / (f + 1.2 * (0.25 + 0.75 * ln / self._avg))
            if s > 0:
                scored.append((s, c))
        scored.sort(key=lambda x: -x[0])
        return scored[:k]

    def context(self, query: str, folders: list[str] | None = None, k: int = 4, max_chars: int = 5000) -> str:
        out, used = [], 0
        for _, c in self.search(query, folders, k):
            block = f"[{c.path} § {c.heading}]\n{c.text}"
            if used + len(block) > max_chars:
                block = block[:max(max_chars - used, 0)]
            out.append(block)
            used += len(block)
            if used >= max_chars:
                break
        return "\n\n".join(out)
