"""
obsidian-wordmap package

Exports analysis helpers and CLI entrypoint.
"""

from .analysis import (
    AnalysisResult,
    analyze,
    build_clusters,
    iter_markdown_files,
    strip_code_blocks,
    tokenize,
    to_serializable,
)

__all__ = [
    "AnalysisResult",
    "analyze",
    "build_clusters",
    "iter_markdown_files",
    "strip_code_blocks",
    "tokenize",
    "to_serializable",
]
