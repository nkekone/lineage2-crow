# lineage2-crow

## ディレクトリ構成

```text
lineage2-crow/
├── data/
│   ├── coupons.yaml        # クーポン情報と報酬
│   ├── notices.yaml        # お知らせ・スケジュール・履歴ページの元データ
│   ├── items.yaml          # アイテムの説明
│   ├── accessories.yaml    # レアアクセサリーの構造化データ
│   └── class_tree.yaml     # クラスツリーの構造化データ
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
│   ├── class_tree.md       # クラスツリー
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

ページの本文は `pages/` 内の Markdown ファイルを、お知らせ・スケジュール・CROW PASSと限定パッケージの履歴データは `data/notices.yaml` を、クーポン情報は `data/coupons.yaml` を、アイテムの説明は `data/items.yaml` を、レアアクセサリーの一覧データは `data/accessories.yaml` を、サイトのレイアウトは `template.html` を編集してください。画像などの静的ファイルは `assets/` に置きます。生成される `dist/index.html` は直接編集しないでください。

`scripts/build.py` は各 Markdown ファイル、`data/coupons.yaml`、`data/notices.yaml`、`data/items.yaml`、`data/accessories.yaml` をテンプレートに組み込み、`dist/index.html` を生成します。また `assets/` と `sitemap.xml` を `dist/` にコピーします。生成物は `.gitignore` により Git 管理対象外です。

サイト内検索はページ本文・見出し・表をブラウザー内で検索し、該当ページの最初の一致箇所へ移動して一時的に強調表示します。空白の有無・位置、全角半角、英字の大文字小文字を区別しません。誤字や類義語の検索には対応しません。検索データの外部送信はありません。

## お知らせ・スケジュールの登録

イベントや販売のお知らせは [data/notices.yaml](data/notices.yaml) に登録します。1件のお知らせに公式タイトルとURLを記録し、必要な場合は `periods` にスケジュール期間を追加します。同じお知らせに複数の開催期間がある場合も、1件のレコード内に複数の期間を設定できます。スケジュール表示名を公式タイトルと変える場合は `name`、期間ごとに表示名が違う場合は各期間の `name` を指定します。

### 項目一覧

| 項目 | 必須 | 設定内容 |
| --- | --- | --- |
| `category` | 必須 | スケジュール上の大分類。`event`（イベント）または `sale`（販売）。 |
| `type` | 必須 | 内容の分類。`event` の場合は `standard_event` または `purchase_bonus`。`sale` の場合は `crowpass`、`limited_package`、`season_pass`、`other_sale`。 |
| `payment` | イベントでは必須 | 購入条件の分類。`free`（購入不要）、`optional_purchase`（購入は任意）、`purchase_required`（購入必須）、`unreviewed`（未確認）。現在はデータ上の分類で、ページ表示には影響しません。 |
| `title` | 必須 | 公式お知らせのタイトル。 |
| `name` | 任意 | スケジュール表示用の名前。省略時は `title` を使います。 |
| `url` | 任意 | 公式お知らせのURL。履歴ページにも載せる場合は必須です。 |
| `periods` | 任意 | スケジュール期間のリスト。省略するとスケジュールには表示しません。同じお知らせに期間が複数ある場合は、ここに複数登録します。 |
| `periods[].name` | 任意 | その期間だけに使う表示名。`name` より優先し、省略時はレコードの `name`、さらに省略時は `title` を使います。 |
| `periods[].start` / `periods[].end` | 期間ごとに必須 | 開始日と終了日。`YYYY-MM-DD` 形式で、終了日は開始日以降にします。終了日もスケジュール表示に含みます。 |
| `published_on` | 限定パッケージ履歴では必須 | お知らせの掲載日。`YYYY-MM-DD` 形式です。販売期間とは別の日付です。 |
| `edition` | CROW PASS履歴では必須 | CROW PASSの対象月。`YYYY-MM` 形式です。 |
| `collections` | 任意 | 履歴ページへの掲載先リスト。`crowpass` または `limited_packages` を指定します。 |
| `comment` | 任意 | CROW PASSごとのコメント。CROW PASS履歴ページに表示します。 |
| `notes` | 任意 | CROW PASSのお知らせに追加リンクを載せる場合のリスト。各項目に `title` と `url` を設定します。 |

`type` は分類用の情報で、履歴ページへの掲載先は `collections` で指定します。販売期間や掲載日が不明な履歴レコードは、分かる項目だけ登録できます。

```yaml
notices:
  - category: event
    type: standard_event
    payment: unreviewed
    title: "イベントのお知らせ"
    url: "https://example.com/event"
    periods:
      - name: "イベント名"
        start: "2026-12-01"
        end: "2026-12-08"
  - category: sale
    type: limited_package
    title: "限定パッケージ販売のお知らせ"
    name: "限定パッケージ"
    url: "https://example.com/package"
    published_on: "2026-12-01"
    collections:
      - limited_packages
    periods:
      - start: "2026-12-01"
        end: "2026-12-08"
  - category: sale
    type: crowpass
    title: "「[1月]CROW PASS」販売のお知らせ"
    url: "https://example.com/crowpass"
    edition: "2027-01"
    collections:
      - crowpass
    comment: "特典の内容やおすすめポイントなど"
```

`collections` に `crowpass` または `limited_packages` を設定すると、対応する履歴ページにも表示されます。CROW PASSの履歴には `edition` を `YYYY-MM` 形式で、限定パッケージの履歴には告知日を `published_on` に `YYYY-MM-DD` 形式で設定してください。スケジュールの終了日は開始日と同日またはそれ以降にしてください。イベント、販売の順に分け、それぞれ終了日の早い順に、端末の現在日時を基準に過去3日から7日先まで（今日を含む11日間）の曜日付きタイムラインに表示します。予定期間がないお知らせはスケジュールには表示されません。

クーポンを追加・更新する場合は、[data/coupons.yaml](data/coupons.yaml) を編集してください。`name` と `items` を設定し、`code` と `target` は必要な場合だけ記載します。コードを省略すると「クーポンボックスで配布」と表示されます。有効期限は表示用の `expiration.display` と期限判定用の `expiration.at` を設定し、期限情報自体がない場合は `expiration` を省略します。報酬アイテムの `name`、`quantity`、`deletion_date` は未設定の項目が空欄で表示されます。

クーポンページでは、初期表示を有効なクーポンに限定し、「過去のクーポン」を選択すると期限切れのクーポンを確認できます。期限判定はブラウザーの現在日時と `expiration.at` を比較し、日付が変わったタイミングでも自動更新されます。

報酬アイテムの説明を表示する場合は、[data/items.yaml](data/items.yaml) にアイテム名と説明を追加してください。説明が登録されたアイテム名は、マウスオーバー、キーボードフォーカス、タップで説明を確認できます。`(期間限定)`、`(期間制)`、`[刻印]` の表記は説明を照合するときだけ無視し、クーポン表には元のアイテム名をそのまま表示します。

レアアクセサリーを追加・更新する場合は、[data/accessories.yaml](data/accessories.yaml) の `id`、`name`、`category`、`type`、`stats`、`enchantment_stats` を編集してください。アクセサリーの `category` は `accessory`、部位は `type`（`ring`、`earring`、`necklace`）で指定します。装備自体の魔法抵抗力だけを `stats` に記載し、それ以外のステータスはすべて `enchantment_stats` に記載します。エンチャント側の項目名には「エンチャント効果」などの補足を付けず、通常のステータス名を使います。画面ではエンチャント項目の前に「エンチャント効果」と表示し、装備自体のステータスには見出しを付けません。

装備比較ページでは、レアアクセサリーを部位ごとに選び、装備A・装備Bの強化値を個別に設定してステータスと特殊効果を比較できます。リング、イヤリング、ネックレスは同じ部位内だけで比較できます。

正の加算値は固定値・％を問わず `+` を付け、減少値は `-` を付けます。強化値に表示する数値がない場合は、対応するキーを省略します。攻撃確率の項目名は「○○攻撃」、対応する耐性は「○○攻撃耐性」として分けます。攻撃力と魔力、防御力と魔法抵抗力など、複合表記の項目も個別に分け、元の値をそれぞれに記載します。特殊効果は `special_effects` に記載し、同じ効果が複数の強化段階で有効なら `enchantments` に段階をまとめます。

## Cloudflare Pages の設定

Cloudflare Pages でこの GitHub リポジトリを接続し、次のように設定してください。

- **Framework preset:** None
- **Root directory:** 空欄（リポジトリのルート）
- **Build command:** `pip install -r requirements.txt && python scripts/build.py`
- **Build output directory:** `dist`

`main` にプッシュすると Cloudflare Pages が自動でビルドと公開を行います。ビルド成果物を Git にコミットしないため、公開後に生成されたファイルを `git pull` する必要はありません。

## 検証

ソースを更新したら、リポジトリのルートで次を実行してください。

- `python scripts/build.py`
- `python -m unittest tests.test_build`

データ検証に失敗した場合は、エラーに表示された `id`、項目名、日付形式を修正してください。
