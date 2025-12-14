 - CLI出力の保存オプション: --json-out <path> で結果をファイル保存し、グラフ化や後処理をしやすくする。
  - ディレクトリ/期間フィルタ: --include path, --exclude path, --since YYYY-MM-DD, --until YYYY-MM-DD などで範囲を
    絞った分析を可能にする。
  - バイグラム以上の n-gram 対応: --ngram 3 などで tri-gram を集計できるようにする。
  - Word Cloud 用データ出力: 頻度を CSV/JSON で吐き出し、外部ツールで可視化しやすくする。
  - ストップワードの外部ファイル読み込み: --stopwords custom.txt でユーザー定義を追加できるフック。
  - フォルダ別ランキング: --by-folder depth=1 のようにトップ語をフォルダ単位で出力し、話題分布を比較できるように
    する。
  - シンプルなレポート生成: Markdown で上位語・クラスターをレポート化し、Obsidian にそのまま取り込めるようにする。

