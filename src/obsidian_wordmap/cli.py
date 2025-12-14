from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path
from typing import Sequence

from .analysis import analyze, suggest_stopwords, to_serializable


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Analyze frequent words and topic co-occurrence in an Obsidian vault."
    )
    parser.add_argument(
        "--vault",
        type=Path,
        default=Path(__file__).resolve().parents[3] / "Obsidian-Vault",
        help="Path to the Obsidian vault root (default: ../Obsidian-Vault)",
    )
    parser.add_argument("--top", type=int, default=40, help="Number of top words/bigrams to show.")
    parser.add_argument(
        "--min-pair",
        type=int,
        default=5,
        help="Minimum bigram frequency to connect words into clusters.",
    )
    parser.add_argument(
        "--max-cluster-words",
        type=int,
        default=200,
        help="Limit of top words considered for clustering.",
    )
    parser.add_argument(
        "--pos-filter",
        type=str,
        default="",
        help="Comma-separated POS (fugashi pos1) to include for Japanese tokens. Example: noun,verb,adjective",
    )
    parser.add_argument(
        "--suggest-stopwords",
        type=int,
        default=0,
        help="If >0, show low-idf/high-tf Japanese words as stopword candidates (top K).",
    )
    parser.add_argument("--json", action="store_true", help="Output as JSON.")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    vault_dir: Path = args.vault
    if not vault_dir.exists():
        raise SystemExit(f"Vault path not found: {vault_dir}")

    allow_pos = (
        {p.strip().lower() for p in args.pos_filter.split(",") if p.strip()}
        if args.pos_filter
        else None
    )

    result = analyze(
        vault_dir=vault_dir,
        top_n=args.top,
        min_pair=args.min_pair,
        max_words_for_cluster=args.max_cluster_words,
        allow_pos=allow_pos,
    )

    if args.json:
        print(json.dumps(to_serializable(result), ensure_ascii=False, indent=2))
        return

    print(f"files_scanned: {result.files_scanned}")
    print(f"total_tokens : {result.total_tokens}")
    print("\nTop words:")
    for word, cnt in result.top_words:
        print(f"  {word:20} {cnt}")

    print("\nTop bigrams:")
    for (a, b), cnt in result.top_bigrams:
        print(f"  {a:15} {b:15} {cnt}")

    print("\nTopic clusters (connected by ≥ min_pair bigrams):")
    for idx, cluster in enumerate(result.clusters, 1):
        if len(cluster) < 2:
            continue
        print(f"  [{idx:02d}] {' , '.join(cluster)}")

    if args.suggest_stopwords > 0:
        print("\nSuggested stopword candidates (low idf / high tf):")
        candidates = suggest_stopwords(
            result.doc_freq + Counter(),  # doc_freq is already Counter
            result.doc_freq,
            result.files_scanned,
            top_k=args.suggest_stopwords,
        )
        for word, score, tf, df in candidates:
            print(f"  {word:20} tf={tf:6d} df={df:5d} score={score:8.3f}")


if __name__ == "__main__":
    main()
