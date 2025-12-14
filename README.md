# obsidian-wordmap

Obsidian Vault（デフォルトは `../Obsidian-Vault`）内の Markdown を走査し、頻出ワード・ビグラム・簡易クラスターを出力する小さなスクリプトです。日本語は形態素解析（fugashi + unidic-lite）で正規化し、英語は正規表現ベースで抽出します。`uv run` で実行できます。

## 使い方

```bash
# 集計（標準出力）
uv run obsidian-wordmap

# Vault のパスを明示する場合
uv run obsidian-wordmap --vault /Users/koichiro-hira/workspace/Obsidian-Vault

# 上位 100 語・ビグラムを表示し、クラスター閾値を下げる例
uv run obsidian-wordmap --top 100 --min-pair 3

# 機械可読な JSON で出力
uv run obsidian-wordmap --json > result.json
```

初回は形態素解析用の辞書（unidic-lite）がダウンロードされます。

## 出力例（抜粋）

- `files_scanned` / `total_tokens`  
- `Top words` 上位語と出現回数  
- `Top bigrams` 連続語の上位ペア  
- `Topic clusters` ビグラム出現回数が `--min-pair` 以上でつながる語の連結成分

## メモ

- `.obsidian/`, `images/`, `Excalidraw` などはスキップします。  
- ありふれた助詞・助動詞やコード構文をストップワードとして除外しています。  
- 日本語の形態素解析は行わず、連続文字列ベースの簡易トークナイズです。
