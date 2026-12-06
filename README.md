# lineage2-crow

## ディレクトリ構成

```text
lineage2-crow/
├── data/
│   ├── coupons.yaml        # クーポン情報と報酬
│   ├── crowpass.yaml       # CROW PASSの年度・月別リンク
│   ├── limited_packages.yaml # 限定パッケージのお知らせ
│   ├── items.yaml          # アイテムの説明
│   ├── schedules.yaml      # イベント・アイテム販売の期間
│   └── accessories.yaml    # レアアクセサリーの構造化データ
├── pages/                  # ページ原稿 (Markdown)
│   ├── home.md
│   ├── schedule.md         # スケジュール
│   ├── coupon.md
│   ├── faq.md               # Q&A本文 (質問は見出し、回答はMarkdown)
│   ├── invasion.md
│   ├── boss.md
│   ├── dimension_boss.md
│   ├── crowpass.md
│   ├── limited_packages.md # 限定パッケージ
│   ├── weekly_monthly.md  # ウィークリーマンスリーパッケージ
│   └── accessories.md      # 説明文のみ。アクセサリー一覧は data/ で管理
├── scripts/
│   └── build.py            # 公開ファイルを生成するビルドスクリプト
├── assets/
│   └── crow-cat.png        # サイトで使用する画像
├── template.html           # 共通HTMLテンプレート
├── requirements.txt        # Python依存パッケージ
├── sitemap.xml             # サイトマップ
├── dist/                   # ビルド出力先 (Git管理対象外)
│   ├── index.html
│   ├── assets/
│   └── sitemap.xml
└── README.md
```

`dist/` はビルド時に生成されるため、最初は存在しない場合があります。

## サイトの更新

ページの本文は `pages/` 内の Markdown ファイルを、クーポン情報は `data/coupons.yaml` を、CROW PASSの年度・月別リンクは `data/crowpass.yaml` を、限定パッケージのお知らせは `data/limited_packages.yaml` を、アイテムの説明は `data/items.yaml` を、レアアクセサリーの一覧データは `data/accessories.yaml` を、サイトのレイアウトは `template.html` を編集してください。画像などの静的ファイルは `assets/` に置きます。生成される `dist/index.html` は直接編集しないでください。

`scripts/build.py` は各 Markdown ファイル、`data/coupons.yaml`、`data/crowpass.yaml`、`data/limited_packages.yaml`、`data/items.yaml`、`data/schedules.yaml`、`data/accessories.yaml` をテンプレートに組み込み、`dist/index.html` を生成します。また `assets/` と `sitemap.xml` を `dist/` にコピーします。生成物は `.gitignore` により Git 管理対象外です。

限定パッケージのお知らせは `data/limited_packages.yaml` に掲載日、タイトル、公式URLを登録します。掲載日は `YYYY-MM-DD` 形式で記入し、新しい順に並べてください。

イベントとアイテム販売の期間は [data/schedules.yaml](data/schedules.yaml) の `schedules` に登録します。各項目に分類の `category`（`event` または `sale`）、`name`、`start`、`end` を設定してください。公式ページへのリンクを表示する場合は、任意項目 `url` に `http` または `https` のURLを設定します。URLを設定した予定名は公式ページへのリンクになり、新しいタブで開きます。イベント、販売の順に分け、それぞれ終了日の早い順に並べて、端末の現在日時を基準に過去3日から7日先まで（今日を含む11日間）の曜日付きタイムラインに表示します。イベントと販売は色で区別します。開始日と終了日は `YYYY-MM-DD` 形式で記入し、終了日も表示期間に含みます。予定がない場合は `schedules: []` にします。

```yaml
schedules:
  - category: event
    name: "イベント名"
    start: "2026-12-01"
    end: "2026-12-08"
    url: "https://example.com/event"
  - category: sale
    name: "販売アイテム名"
    start: "2026-12-01"
    end: "2026-12-08"
```

終了日は開始日と同日またはそれ以降にしてください。

クーポンを追加・更新する場合は、[data/coupons.yaml](data/coupons.yaml) を編集してください。`name` と `items` を設定し、`code` と `target` は必要な場合だけ記載します。コードを省略すると「クーポンボックスで配布」と表示されます。有効期限は表示用の `expiration.display` と期限判定用の `expiration.at` を設定し、期限情報自体がない場合は `expiration` を省略します。報酬アイテムの `name`、`quantity`、`deletion_date` は未設定の項目が空欄で表示されます。

クーポンページでは、初期表示を有効なクーポンに限定し、「過去のクーポン」を選択すると期限切れのクーポンを確認できます。期限判定はブラウザーの現在日時と `expiration.at` を比較し、日付が変わったタイミングでも自動更新されます。

報酬アイテムの説明を表示する場合は、[data/items.yaml](data/items.yaml) にアイテム名と説明を追加してください。説明が登録されたアイテム名は、マウスオーバー、キーボードフォーカス、タップで説明を確認できます。`(期間限定)`、`(期間制)`、`[刻印]` の表記は説明を照合するときだけ無視し、クーポン表には元のアイテム名をそのまま表示します。

レアアクセサリーを追加・更新する場合は、[data/accessories.yaml](data/accessories.yaml) の `id`、`name`、`category`、`stats` を編集してください。強化値に表示する数値がない場合は、対応するキーを省略します。

## Cloudflare Pages の設定

Cloudflare Pages でこの GitHub リポジトリを接続し、次のように設定してください。

- **Framework preset:** None
- **Root directory:** 空欄（リポジトリのルート）
- **Build command:** `pip install -r requirements.txt && python scripts/build.py`
- **Build output directory:** `dist`

`main` にプッシュすると Cloudflare Pages が自動でビルドと公開を行います。ビルド成果物を Git にコミットしないため、公開後に生成されたファイルを `git pull` する必要はありません。
