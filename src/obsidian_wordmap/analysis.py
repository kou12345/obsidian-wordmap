from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, List

from .stopwords import ALLOW_SHORT, STOP_CODE, STOP_EN, STOP_JA, STOP_META

# 日本語・英語をまとめて拾うシンプルな正規表現。記号や数字だけは除外。
TOKEN_PATTERN = re.compile(r"[一-龯々〆ヵヶぁ-ゔァ-ヴーｦ-ﾟー]+|[A-Za-z][A-Za-z0-9_.+#/@-]*")


@dataclass
class AnalysisResult:
    top_words: List[tuple[str, int]]
    top_bigrams: List[tuple[tuple[str, str], int]]
    clusters: List[List[str]]
    total_tokens: int
    files_scanned: int


def strip_code_blocks(text: str) -> str:
    """``` で囲まれたコードブロックを除去して集計ノイズを下げる。"""
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


def tokenize(text: str) -> Iterator[str]:
    for raw in TOKEN_PATTERN.findall(text):
        if raw.startswith(("http", "https", "www.")):
            continue
        is_ascii = raw.encode("utf-8").isascii()
        token = raw.lower() if is_ascii else raw

        if token.isdigit():
            continue
        if len(token) <= 2 and token not in ALLOW_SHORT:
            continue

        if token in STOP_EN or token in STOP_JA or token in STOP_CODE or token in STOP_META:
            continue

        # 英単語から記号を削ぎ落として意味のある部分だけ残す
        if is_ascii:
            cleaned = re.sub(r"[^a-z0-9]", "", token)
            if not cleaned:
                continue
            token = cleaned

        yield token


def iter_markdown_files(vault_dir: Path) -> Iterable[Path]:
    skip_top = {".obsidian", "images"}
    for path in vault_dir.rglob("*.md"):
        if any(part in skip_top for part in path.parts):
            continue
        if "Excalidraw" in path.parts or path.name.endswith(".excalidraw.md"):
            continue
        yield path


def analyze(
    vault_dir: Path,
    top_n: int = 40,
    min_pair: int = 5,
    max_words_for_cluster: int = 200,
) -> AnalysisResult:
    word_counter: Counter[str] = Counter()
    bigram_counter: Counter[tuple[str, str]] = Counter()
    files_scanned = 0

    for md_file in iter_markdown_files(vault_dir):
        try:
            text = md_file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = md_file.read_text(encoding="utf-8", errors="ignore")

        text = strip_code_blocks(text)
        tokens = list(tokenize(text))
        if not tokens:
            continue

        files_scanned += 1
        word_counter.update(tokens)
        bigram_counter.update(zip(tokens, tokens[1:]))

    top_words = word_counter.most_common(top_n)
    top_bigrams = bigram_counter.most_common(top_n)
    clusters = build_clusters(word_counter, bigram_counter, min_pair, max_words_for_cluster)

    return AnalysisResult(
        top_words=top_words,
        top_bigrams=top_bigrams,
        clusters=clusters,
        total_tokens=sum(word_counter.values()),
        files_scanned=files_scanned,
    )


def build_clusters(
    word_counter: Counter[str],
    bigram_counter: Counter[tuple[str, str]],
    min_pair: int,
    max_words: int,
) -> List[List[str]]:
    # 上位の単語だけをクラスタリング対象にする
    target_words = {w for w, _ in word_counter.most_common(max_words)}

    parent: dict[str, str] = {}

    def find(x: str) -> str:
        parent.setdefault(x, x)
        if parent[x] != x:
            parent[x] = find(parent[x])
        return parent[x]

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for (a, b), freq in bigram_counter.items():
        if freq < min_pair:
            continue
        if a not in target_words or b not in target_words:
            continue
        union(a, b)

    clusters_dict: defaultdict[str, List[str]] = defaultdict(list)
    for word in target_words:
        if word not in parent:
            continue
        clusters_dict[find(word)].append(word)

    # サイズ順で並べ替え、内部も頻度順に整列
    clusters: List[List[str]] = []
    for component in clusters_dict.values():
        component.sort(key=lambda w: word_counter[w], reverse=True)
        clusters.append(component)

    clusters.sort(key=len, reverse=True)
    return clusters


def to_serializable(result: AnalysisResult) -> dict:
    return {
        "files_scanned": result.files_scanned,
        "total_tokens": result.total_tokens,
        "top_words": result.top_words,
        "top_bigrams": [({"a": a, "b": b}, cnt) for (a, b), cnt in result.top_bigrams],
        "clusters": result.clusters,
    }
