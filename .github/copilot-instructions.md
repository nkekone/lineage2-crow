# Copilot instructions

- 作業前に、変更対象に関係するREADMEの節と既存実装を確認する。README全体を毎回読む必要はない。
- 編集対象は `pages/`、`data/`、`scripts/`、`template.html` などのソースとし、生成物の `dist/` は直接編集しない。
- ページ構成を変更するときは、`scripts/build.py` の `PAGE_ORDER` と `template.html` のメニュー・ページIDの対応を確認する。
- データの意味を推測で変更せず、データ形式や検証ルールを変更した場合は関連テストも更新する。
- 変更後は `python scripts/build.py` を実行する。ビルド処理やデータ検証を変更した場合は `python -m unittest tests.test_build` も実行する。
