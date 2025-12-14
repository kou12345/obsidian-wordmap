# Agent Guidelines for obsidian-wordmap

## Language & Tone
- 日本語での回答を基本とし、丁寧な「です・ます調」を使うこと。
- コード内の識別子・コメントは英語で統一する。

## Development Conventions
- Python パッケージは `src/` レイアウトを使用する（`src/obsidian_wordmap/`）。
- 依存は可能な限り標準ライブラリで済ませ、追加が必要な場合は `pyproject.toml` に明記する。
- ストップワードや定数は専用モジュール（`stopwords.py` など）に分離し、ロジックと設定を分ける。

## Tools & Execution
- Python を実行するときは `uv run` を推奨する。
- キャッシュディレクトリが必要な場合は `UV_CACHE_DIR` を指定して衝突を避ける。

## Files to Avoid Editing
- `uv.lock` は自動生成されるため、不要な変更を避ける。
- `obsidian_wordmap.egg-info` は生成物。通常は編集しない。

## Safety & Cleanup
- 不要になったビルド成果物や重複した `.egg-info` ディレクトリは削除してクリーンな状態を保つ。
- 破壊的な操作（例: 強制削除、履歴改変）は必ず確認してから行う。
