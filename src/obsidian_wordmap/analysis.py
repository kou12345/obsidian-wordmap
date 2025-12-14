from __future__ import annotations

import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, List, Sequence, Set

from .stopwords import ALLOW_SHORT, STOP_CODE, STOP_EN, STOP_JA, STOP_META

# 日本語・英語をまとめて拾うシンプルな正規表現。記号や数字だけは除外。
TOKEN_PATTERN = re.compile(r"[一-龯々〆ヵヶぁ-ゔァ-ヴーｦ-ﾟー]+|[A-Za-z][A-Za-z0-9_.+#/@-]*")

try:
    from fugashi import Tagger

    _TAGGER = Tagger()
except Exception:  # pragma: no cover - fallback when fugashi is not installed
    _TAGGER = None


@dataclass
class AnalysisResult:
    top_words: List[tuple[str, int]]
    top_bigrams: List[tuple[tuple[str, str], int]]
    clusters: List[List[str]]
    total_tokens: int
    files_scanned: int
    doc_freq: Counter[str]
    doc_freq: Counter[str]


def strip_code_blocks(text: str) -> str:
    """``` で囲まれたコードブロックを除去して集計ノイズを下げる。"""
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


def _tokenize_japanese_chunk(chunk: str) -> Iterator[str]:
    """Use fugashi to split Japanese chunk into lemmas."""
    if _TAGGER is None:
        return iter(())
    for tok in _TAGGER(chunk):
        surface = tok.surface
        if surface.isdigit():
            continue
        # ASCII は英語トークナイザーに任せる
        if surface.encode("utf-8").isascii():
            continue
        lemma = getattr(tok.feature, "lemma", None) or getattr(tok.feature, "base_form", None) or surface
        pos = getattr(tok.feature, "pos1", None) or getattr(tok.feature, "pos", None)
        token = lemma
        if len(token) <= 1:
            continue
        yield token, pos


def _tokenize_english_token(raw: str) -> Sequence[str]:
    is_ascii = raw.encode("utf-8").isascii()
    if not is_ascii:
        return ()
    token = raw.lower()
    if token.isdigit():
        return ()
    if len(token) <= 2 and token not in ALLOW_SHORT:
        return ()
    if token in STOP_EN or token in STOP_CODE or token in STOP_META:
        return ()
    cleaned = re.sub(r"[^a-z0-9]", "", token)
    if not cleaned:
        return ()
    return (cleaned,)


def tokenize(text: str, allow_pos: Set[str] | None = None) -> Iterator[str]:
    """
    Combine regex-based scanning (順序を保持) と fugashi による日本語の正規化を行う。
    """
    for raw in TOKEN_PATTERN.findall(text):
        if raw.startswith(("http", "https", "www.")):
            continue
        if raw.encode("utf-8").isascii():
            for tok in _tokenize_english_token(raw):
                yield tok
        else:
            # 日本語チャンクを形態素解析し、必要なら英語抽出も行う
            for tok, pos in _tokenize_japanese_chunk(raw):
                if tok in STOP_JA:
                    continue
                if allow_pos and pos and pos not in allow_pos:
                    continue
                yield tok
            # チャンク内に紛れた英単語を拾う
            for tok in _tokenize_english_token(raw):
                yield tok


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
    allow_pos: Set[str] | None = None,
) -> AnalysisResult:
    word_counter: Counter[str] = Counter()
    bigram_counter: Counter[tuple[str, str]] = Counter()
    doc_freq: Counter[str] = Counter()
    files_scanned = 0

    for md_file in iter_markdown_files(vault_dir):
        try:
            text = md_file.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = md_file.read_text(encoding="utf-8", errors="ignore")

        text = strip_code_blocks(text)
        tokens = list(tokenize(text, allow_pos=allow_pos))
        if not tokens:
            continue

        files_scanned += 1
        word_counter.update(tokens)
        bigram_counter.update(zip(tokens, tokens[1:]))
        doc_freq.update(set(tokens))

    top_words = word_counter.most_common(top_n)
    top_bigrams = bigram_counter.most_common(top_n)
    clusters = build_clusters(word_counter, bigram_counter, min_pair, max_words_for_cluster)

    return AnalysisResult(
        top_words=top_words,
        top_bigrams=top_bigrams,
        clusters=clusters,
        total_tokens=sum(word_counter.values()),
        files_scanned=files_scanned,
        doc_freq=doc_freq,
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
        "doc_freq": result.doc_freq,
    }


def suggest_stopwords(
    word_counter: Counter[str],
    doc_freq: Counter[str],
    files_scanned: int,
    top_k: int = 50,
) -> list[tuple[str, float, int, int]]:
    """
    Suggest stopword candidates by low IDF (appears in many files) and high TF.
    Returns list of (word, tfidf_like_score, tf, df) sorted ascending by score.
    """
    candidates = []
    for word, tf in word_counter.most_common():
        df = doc_freq.get(word, 0)
        if df == 0:
            continue
        idf = 0 if files_scanned == 0 else (1.0 + __import__("math").log(files_scanned / (1 + df)))
        score = tf * idf  # small score => high tf, low idf
        candidates.append((word, score, tf, df))
    candidates.sort(key=lambda x: x[1])
    return candidates[:top_k]
