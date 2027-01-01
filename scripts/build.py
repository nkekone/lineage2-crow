import re
import shutil
import json
from datetime import date, datetime
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

import markdown
import yaml

ROOT_DIR = Path(__file__).resolve().parent.parent
PAGES_DIR = ROOT_DIR / 'pages'
TEMPLATE_FILE = ROOT_DIR / 'template.html'
OUTPUT_DIR = ROOT_DIR / 'dist'
OUTPUT_FILE = OUTPUT_DIR / 'index.html'
STATIC_DIRS = ['assets']
STATIC_FILES = ['robots.txt', 'sitemap.xml']
DATA_DIR = ROOT_DIR / 'data'
ITEM_NAME_QUALIFIERS = re.compile(r'\((?:期間限定|期間制)\)|\[刻印\]')

PAGE_CONFIG = [
    {'id': 'home', 'label': 'ホーム'},
    {'id': 'coupon', 'label': 'クーポン'},
    {'id': 'schedule', 'label': 'スケジュール'},
    {'id': 'faq', 'label': 'よくある質問（Q&A）'},
    {'id': 'invasion', 'label': 'モンスター侵攻', 'category': 'イベント'},
    {'id': 'boss', 'label': 'ボス討伐戦', 'category': 'イベント'},
    {'id': 'dimension_boss', 'label': '次元の扉 ボス討伐', 'category': 'イベント'},
    {'id': 'accessories', 'label': 'レアアクセサリー', 'category': 'アイテム'},
    {'id': 'accessory_compare', 'label': '装備比較', 'category': 'アイテム'},
    {'id': 'class_tree', 'label': 'クラスツリー', 'category': 'クラス'},
    {'id': 'crowpass', 'label': 'CROWPASS', 'category': '課金'},
    {'id': 'weekly_monthly', 'label': 'ウィークリーマンスリーパッケージ', 'category': '課金'},
    {'id': 'limited_packages', 'label': '限定パッケージ', 'category': '課金'},
]
PAGE_ORDER = [page['id'] for page in PAGE_CONFIG]

ENCHANTMENT_LABELS = [f'+{level}' for level in range(7)]
ACCESSORY_CATEGORY = 'accessory'
ACCESSORY_TYPE_LABELS = {
    'ring': ('💍 リング', 'badge-ring'),
    'earring': ('🦻 イヤリング', 'badge-earring'),
    'necklace': ('📿 ネックレス', 'badge-necklace'),
}
COMBINED_ACCESSORY_STAT_NAMES = {
    '攻撃力/魔力',
    '攻撃力 / 魔力',
    '防御力/魔法抵抗力',
    '防御力 / 魔法抵抗力',
}
COMBINED_ATTACK_RESISTANCE_PATTERN = re.compile(
    r'(?:攻撃|攻撃確率)\s*(?:/|および)\s*攻撃耐性'
)


def normalize_item_name(name):
    return ITEM_NAME_QUALIFIERS.sub('', name).strip()


def validate_coupons(coupons):
    if not isinstance(coupons, list):
        raise ValueError('coupons.yaml must contain a list')

    seen_ids = set()
    for index, coupon in enumerate(coupons):
        label = f'coupons[{index}]'
        if not isinstance(coupon, dict):
            raise ValueError(f'{label} must be a mapping')

        coupon_id = coupon.get('id')
        if not isinstance(coupon_id, str) or not coupon_id.strip():
            raise ValueError(f'{label}.id must be non-empty')
        if coupon_id in seen_ids:
            raise ValueError(f'{label}.id duplicates {coupon_id}')
        seen_ids.add(coupon_id)

        if not isinstance(coupon.get('name'), str) or not coupon['name'].strip():
            raise ValueError(f'{label}.name must be non-empty')

        code = coupon.get('code')
        if code is not None and (
            not isinstance(code, str) or not code.strip()
        ):
            raise ValueError(f'{label}.code must be non-empty')

        expiration = coupon.get('expiration')
        if expiration is not None:
            if not isinstance(expiration, dict):
                raise ValueError(f'{label}.expiration must be a mapping')
            expiration_at = expiration.get('at')
            if not isinstance(expiration_at, str) or not expiration_at.strip():
                raise ValueError(f'{label}.expiration.at must be non-empty')
            try:
                datetime.fromisoformat(expiration_at.replace('Z', '+00:00'))
            except ValueError as error:
                raise ValueError(
                    f'{label}.expiration.at must be a valid ISO 8601 datetime'
                ) from error
            if not isinstance(expiration.get('display'), str) or not expiration['display'].strip():
                raise ValueError(
                    f'{label}.expiration.display must be non-empty'
                )

        items = coupon.get('items')
        if not isinstance(items, list):
            raise ValueError(f'{label}.items must be a list')
        for item_index, item in enumerate(items):
            item_label = f'{label}.items[{item_index}]'
            if not isinstance(item, dict):
                raise ValueError(f'{item_label} must be a mapping')
            if not isinstance(item.get('name'), str) or not item['name'].strip():
                raise ValueError(f'{item_label}.name must be non-empty')


def validate_class_tree(entries):
    if not isinstance(entries, list):
        raise ValueError('class_tree.yaml must contain a list')

    required_fields = ('race', 'gender', 'initial', 'lv20', 'lv40', 'lv76')
    for index, entry in enumerate(entries):
        label = f'class_tree[{index}]'
        if not isinstance(entry, dict):
            raise ValueError(f'{label} must be a mapping')
        for field in required_fields:
            if not isinstance(entry.get(field), str) or not entry[field].strip():
                raise ValueError(f'{label}.{field} must be non-empty')


def validate_accessories(accessories):
    if not isinstance(accessories, list):
        raise ValueError('accessories.yaml must contain a list')

    seen_ids = set()
    for index, accessory in enumerate(accessories):
        label = f'accessories[{index}]'
        if not isinstance(accessory, dict):
            raise ValueError(f'{label} must be a mapping')

        accessory_id = accessory.get('id')
        if (
            not isinstance(accessory_id, str)
            or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', accessory_id)
        ):
            raise ValueError(
                f'{label}.id must use lowercase letters, numbers, and hyphens'
            )
        if accessory_id in seen_ids:
            raise ValueError(f'{label}.id duplicates {accessory_id}')
        seen_ids.add(accessory_id)

        name = accessory.get('name')
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f'{label}.name must be non-empty')

        category = accessory.get('category')
        if category != ACCESSORY_CATEGORY:
            raise ValueError(
                f'{label}.category must be {ACCESSORY_CATEGORY!r}'
            )

        accessory_type = accessory.get('type')
        if (
            not isinstance(accessory_type, str)
            or accessory_type not in ACCESSORY_TYPE_LABELS
        ):
            raise ValueError(
                f'{label}.type must be one of: '
                f'{", ".join(sorted(ACCESSORY_TYPE_LABELS))}'
            )

        stats = accessory.get('stats')
        if (
            not isinstance(stats, list)
            or len(stats) != 1
            or not isinstance(stats[0], dict)
            or stats[0].get('name') != '魔法抵抗力'
        ):
            raise ValueError(
                f'{label}.stats must contain only the base 魔法抵抗力'
            )

        enchantment_stats = accessory.get('enchantment_stats')
        if not isinstance(enchantment_stats, list) or not enchantment_stats:
            raise ValueError(
                f'{label}.enchantment_stats must be a non-empty list'
            )

        for group_name, stat_group in (
            ('stats', stats),
            ('enchantment_stats', enchantment_stats),
        ):
            for stat_index, stat in enumerate(stat_group):
                stat_label = f'{label}.{group_name}[{stat_index}]'
                if not isinstance(stat, dict):
                    raise ValueError(f'{stat_label} must be a mapping')

                stat_name = stat.get('name')
                if not isinstance(stat_name, str) or not stat_name.strip():
                    raise ValueError(f'{stat_label}.name must be non-empty')
                if (
                    stat_name in COMBINED_ACCESSORY_STAT_NAMES
                    or COMBINED_ATTACK_RESISTANCE_PATTERN.search(stat_name)
                ):
                    raise ValueError(
                        f'{stat_label}.name must be split into separate stats'
                    )
                if stat_name.endswith('攻撃確率'):
                    raise ValueError(
                        f'{stat_label}.name must omit "確率" from attack stats'
                    )
                if stat_name.endswith('（エンチャント効果）'):
                    raise ValueError(
                        f'{stat_label}.name must not include the '
                        'enchantment category'
                    )
                if stat_name == '特殊効果':
                    raise ValueError(
                        f'{stat_label} must use special_effects instead'
                    )

                values = stat.get('values')
                if not isinstance(values, dict) or not values:
                    raise ValueError(
                        f'{stat_label}.values must be a non-empty mapping'
                    )

                for enchantment, value in values.items():
                    if enchantment not in ENCHANTMENT_LABELS:
                        raise ValueError(
                            f'{stat_label}.values has unsupported enchantment '
                            f'{enchantment!r}'
                        )
                    if not isinstance(value, str) or not value.strip():
                        raise ValueError(
                            f'{stat_label}.values[{enchantment!r}] '
                            'must be a non-empty string'
                        )
                    if (
                        group_name == 'enchantment_stats'
                        and re.fullmatch(r'\d+(?:\.\d+)?%?', value)
                    ):
                        raise ValueError(
                            f'{stat_label}.values[{enchantment!r}] must prefix '
                            'positive values with "+"'
                        )

        special_effects = accessory.get('special_effects', [])
        if not isinstance(special_effects, list):
            raise ValueError(f'{label}.special_effects must be a list')
        for effect_index, special_effect in enumerate(special_effects):
            effect_label = f'{label}.special_effects[{effect_index}]'
            if not isinstance(special_effect, dict):
                raise ValueError(f'{effect_label} must be a mapping')

            enchantments = special_effect.get('enchantments')
            if not isinstance(enchantments, list) or not enchantments:
                raise ValueError(
                    f'{effect_label}.enchantments must be a non-empty list'
                )
            if any(
                type(enchantment) is not int or enchantment not in range(7)
                for enchantment in enchantments
            ):
                raise ValueError(
                    f'{effect_label}.enchantments must be integers from 0 to 6'
                )
            if len(set(enchantments)) != len(enchantments):
                raise ValueError(
                    f'{effect_label}.enchantments must not contain duplicates'
                )

            effect_text = special_effect.get('effect')
            if not isinstance(effect_text, str) or not effect_text.strip():
                raise ValueError(f'{effect_label}.effect must be non-empty')


def render_class_tree():
    yaml_file = DATA_DIR / 'class_tree.yaml'
    if not yaml_file.is_file():
        raise FileNotFoundError(f'{yaml_file} not found')

    with yaml_file.open('r', encoding='utf-8') as file:
        entries = yaml.safe_load(file) or []
    validate_class_tree(entries)

    races = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError('class_tree.yaml entries must be mappings')
        race = entry.get('race')
        if not isinstance(race, str) or not race.strip():
            raise ValueError('class_tree.yaml race must be non-empty')
        if race not in races:
            races.append(race)

    race_buttons = ['<div class="class-tree-filter" aria-label="種族フィルター">']
    race_buttons.append(
        '<button type="button" class="class-tree-filter-btn is-active" '
        'data-class-race="all">すべて</button>'
    )
    for race in races:
        race_buttons.append(
            '<button type="button" class="class-tree-filter-btn" '
            f'data-class-race="{escape(race, quote=True)}">'
            f'{escape(race)}</button>'
        )
    race_buttons.append('</div>')

    parts = race_buttons
    parts.append('<div class="class-tree-table-wrap">')
    parts.append('<table class="class-tree-table">')
    parts.append(
        '<thead><tr>'
        '<th class="class-tree-race-col">種族</th>'
        '<th class="class-tree-gender-col">性別</th>'
        '<th>初期職</th>'
        '<th>1次職 LV20</th>'
        '<th>2次職 LV40</th>'
        '<th>3次職 LV76</th>'
        '</tr></thead><tbody>'
    )

    for index, entry in enumerate(entries):
        race = str(entry.get('race') or '')
        gender = str(entry.get('gender') or '')
        columns = (
            str(entry.get('initial') or ''),
            str(entry.get('lv20') or ''),
            str(entry.get('lv40') or ''),
            str(entry.get('lv76') or ''),
        )
        show_race = (
            index == 0 or race != str(entries[index - 1].get('race') or '')
        )
        show_gender = (
            show_race
            or gender != str(entries[index - 1].get('gender') or '')
        )

        row_attrs = f'data-class-race="{escape(race, quote=True)}"'
        parts.append(f'<tr {row_attrs}>')
        if show_race:
            race_count = sum(
                str(item.get('race') or '') == race
                for item in entries
            )
            parts.append(
                f'<td class="class-tree-race" rowspan="{race_count}">'
                f'{escape(race)}</td>'
            )
        if show_gender:
            gender_count = 0
            for item in entries[index:]:
                if str(item.get('race') or '') != race:
                    break
                if str(item.get('gender') or '') == gender:
                    gender_count += 1
                else:
                    break
            parts.append(
                f'<td class="class-tree-gender" rowspan="{gender_count}">'
                f'{escape(gender)}</td>'
            )
        for value in columns:
            parts.append(f'<td>{escape(value)}</td>')
        parts.append('</tr>')

    parts.append('</tbody></table></div>')
    return '\n'.join(parts)


def load_notices():
    yaml_file = DATA_DIR / 'notices.yaml'
    if not yaml_file.is_file():
        raise FileNotFoundError(f'{yaml_file} not found')

    with yaml_file.open('r', encoding='utf-8') as file:
        data = yaml.safe_load(file)
    if not isinstance(data, dict):
        raise ValueError('notices.yaml must contain a mapping')

    notices = data.get('notices')
    if not isinstance(notices, list):
        raise ValueError('notices.yaml notices must be a list')

    categories = {'event', 'sale'}
    event_types = {'standard_event', 'purchase_bonus'}
    sale_types = {
        'crowpass', 'limited_package', 'season_pass', 'other_sale',
    }
    payment_types = {
        'free', 'optional_purchase', 'purchase_required', 'unreviewed',
    }
    collections = {'crowpass', 'limited_packages'}
    normalized_notices = []

    for index, notice in enumerate(notices):
        notice_label = f'notices[{index}]'
        if not isinstance(notice, dict):
            raise ValueError(f'{notice_label} must be a mapping')

        category = notice.get('category')
        if not isinstance(category, str) or category not in categories:
            raise ValueError(
                f'{notice_label}.category must be one of: '
                f'{", ".join(sorted(categories))}'
            )

        notice_type = notice.get('type')
        if not isinstance(notice_type, str) or not notice_type.strip():
            raise ValueError(f'{notice_label}.type must be non-empty')
        allowed_types = event_types if category == 'event' else sale_types
        if notice_type not in allowed_types:
            raise ValueError(
                f'{notice_label}.type must be one of: '
                f'{", ".join(sorted(allowed_types))}'
            )

        title = notice.get('title')
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f'{notice_label}.title must be non-empty')

        name = notice.get('name')
        if name is not None and (
            not isinstance(name, str) or not name.strip()
        ):
            raise ValueError(f'{notice_label}.name must be non-empty')

        comment = notice.get('comment')
        if comment is not None and (
            not isinstance(comment, str) or not comment.strip()
        ):
            raise ValueError(f'{notice_label}.comment must be non-empty')

        url = notice.get('url')
        if url is not None:
            if not isinstance(url, str) or not url.strip():
                raise ValueError(f'{notice_label}.url must be non-empty')
            parsed_url = urlsplit(url)
            if (
                parsed_url.scheme not in {'http', 'https'}
                or not parsed_url.netloc
            ):
                raise ValueError(f'{notice_label}.url must be a valid HTTP(S) URL')

        payment = notice.get('payment')
        if category == 'event' and (
            not isinstance(payment, str) or payment not in payment_types
        ):
            raise ValueError(
                f'{notice_label}.payment must be one of: '
                f'{", ".join(sorted(payment_types))}'
            )
        if payment is not None and (
            not isinstance(payment, str) or payment not in payment_types
        ):
            raise ValueError(
                f'{notice_label}.payment must be one of: '
                f'{", ".join(sorted(payment_types))}'
            )

        published_on = notice.get('published_on')
        if published_on is not None:
            published_on = parse_schedule_date(
                published_on, 'published_on', notice_label
            )

        edition = notice.get('edition')
        if edition is not None:
            if (
                not isinstance(edition, str)
                or not re.fullmatch(r'\d{4}-(0[1-9]|1[0-2])', edition)
            ):
                raise ValueError(
                    f'{notice_label}.edition must use the YYYY-MM format'
                )

        notice_collections = notice.get('collections', [])
        if not isinstance(notice_collections, list):
            raise ValueError(f'{notice_label}.collections must be a list')
        if any(
            not isinstance(collection, str) or collection not in collections
            for collection in notice_collections
        ):
            raise ValueError(
                f'{notice_label}.collections contains an unsupported collection'
            )
        if (
            'limited_packages' in notice_collections
            and published_on is None
        ):
            raise ValueError(
                f'{notice_label}.published_on is required for limited_packages'
            )
        if notice_collections and url is None:
            raise ValueError(
                f'{notice_label}.url is required for archive collections'
            )
        if 'crowpass' in notice_collections and edition is None:
            raise ValueError(
                f'{notice_label}.edition is required for crowpass'
            )
        if 'crowpass' in notice_collections and notice_type != 'crowpass':
            raise ValueError(
                f'{notice_label}.type must be crowpass for the crowpass collection'
            )

        periods = notice.get('periods', [])
        if not isinstance(periods, list):
            raise ValueError(f'{notice_label}.periods must be a list')
        normalized_periods = []
        for period_index, period in enumerate(periods):
            period_label = f'{notice_label}.periods[{period_index}]'
            if not isinstance(period, dict):
                raise ValueError(f'{period_label} must be a mapping')
            period_name = period.get('name')
            if period_name is not None and (
                not isinstance(period_name, str) or not period_name.strip()
            ):
                raise ValueError(f'{period_label}.name must be non-empty')

            start = parse_schedule_date(
                period.get('start'), 'start', period_label
            )
            end = parse_schedule_date(period.get('end'), 'end', period_label)
            if end < start:
                raise ValueError(
                    f'{period_label}.end must be on or after start'
                )

            normalized_periods.append({
                'name': period_name,
                'start': start.isoformat(),
                'end': end.isoformat(),
            })

        normalized_notices.append({
            'category': category,
            'type': notice_type,
            'payment': payment,
            'title': title,
            'name': name,
            'comment': comment,
            'url': url,
            'published_on': published_on,
            'edition': edition,
            'collections': notice_collections,
            'periods': normalized_periods,
            'notes': notice.get('notes'),
        })

    return normalized_notices


def render_accessories():
    yaml_file = DATA_DIR / 'accessories.yaml'
    if not yaml_file.is_file():
        raise FileNotFoundError(f'{yaml_file} not found')

    with yaml_file.open('r', encoding='utf-8') as file:
        accessories = yaml.safe_load(file)
    validate_accessories(accessories)

    counts = {'all': len(accessories)}
    counts.update({
        accessory_type: sum(
            item['type'] == accessory_type for item in accessories
        )
        for accessory_type in ACCESSORY_TYPE_LABELS
    })

    parts = ['<div class="accessory-nav">']
    filters = [
        ('all', f'すべて ({counts["all"]})'),
    ] + [
        (
            accessory_type,
            f'{label} ({counts[accessory_type]})',
        )
        for accessory_type, (label, _) in ACCESSORY_TYPE_LABELS.items()
    ]
    for index, (category, label) in enumerate(filters):
        active = ' is-active' if index == 0 else ''
        parts.append(
            f'<button type="button" class="filter-btn{active}" '
            f'data-filter="{category}">{escape(label)}</button>'
        )
    parts.append('</div>')

    parts.append('<div class="accessory-quick-jump">')
    parts.append('<span class="quick-jump-label">目次ジャンプ:</span>')
    for accessory in accessories:
        accessory_id = escape(str(accessory['id']), quote=True)
        name = escape(str(accessory['name']))
        parts.append(
            f'<a href="#{accessory_id}" class="quick-jump-chip">{name}</a>'
        )
    parts.append('</div>')

    for accessory in accessories:
        accessory_id = escape(str(accessory['id']), quote=True)
        name = escape(str(accessory['name']))
        accessory_type = accessory['type']
        badge_label, badge_class = ACCESSORY_TYPE_LABELS[accessory_type]

        parts.append(
            f'<div id="{accessory_id}" class="accessory-item-card" '
            f'data-type="{accessory_type}">'
        )
        parts.append('<div class="accessory-header">')
        parts.append(f'<h2 class="accessory-name">{name}</h2>')
        parts.append(
            f'<span class="accessory-badge {badge_class}">'
            f'{escape(badge_label)}</span>'
        )
        parts.append('</div>')
        parts.append('<div class="table-responsive">')
        parts.append('<table class="accessory-table">')
        parts.append('<thead><tr>')
        parts.append('<th class="col-name">項目</th>')
        for enchantment in ENCHANTMENT_LABELS:
            parts.append(
                f'<th class="col-enchant">{escape(enchantment)}</th>'
            )
        parts.append('</tr></thead><tbody>')

        for group_label, stat_group in (
            (None, accessory['stats']),
            ('エンチャント効果', accessory['enchantment_stats']),
        ):
            if group_label:
                parts.append(
                    '<tr class="stat-group-row">'
                    f'<th colspan="{len(ENCHANTMENT_LABELS) + 1}">'
                    f'{escape(group_label)}</th></tr>'
                )
            for stat in stat_group:
                stat_name = escape(str(stat['name']))
                values = stat.get('values') or {}
                parts.append('<tr>')
                parts.append(f'<td class="cell-name">{stat_name}</td>')
                for enchantment in ENCHANTMENT_LABELS:
                    value = values.get(enchantment)
                    if value is None:
                        parts.append('<td class="cell-empty">-</td>')
                    else:
                        parts.append(
                            f'<td class="cell-val">{escape(str(value))}</td>'
                        )
                parts.append('</tr>')

        parts.append('</tbody></table>')
        parts.append('</div>')
        special_effects = accessory.get('special_effects') or []
        if special_effects:
            parts.append(
                '<section class="accessory-special-effects" '
                'aria-label="特殊効果">'
            )
            parts.append('<h3>特殊効果</h3><ul>')
            for special_effect in special_effects:
                enchantment_labels = '・'.join(
                    f'+{level}' for level in special_effect['enchantments']
                )
                parts.append(
                    '<li><span class="special-effect-enchantments">'
                    f'{escape(enchantment_labels)}</span>'
                    f'<span>{escape(special_effect["effect"])}</span></li>'
                )
            parts.append('</ul></section>')
        parts.append('</div>')

    return '\n'.join(parts)


def render_accessory_compare():
    yaml_file = DATA_DIR / 'accessories.yaml'
    if not yaml_file.is_file():
        raise FileNotFoundError(f'{yaml_file} not found')

    with yaml_file.open('r', encoding='utf-8') as file:
        accessories = yaml.safe_load(file)
    validate_accessories(accessories)

    parts = [
        '<div class="accessory-compare" data-accessory-compare>',
        '<div class="accessory-compare-controls">',
        '<div class="accessory-compare-type">',
        '<label for="compare-type">部位</label>',
        '<select id="compare-type" data-compare-type>',
    ]
    for accessory_type, (label, _) in ACCESSORY_TYPE_LABELS.items():
        count = sum(
            accessory['type'] == accessory_type
            for accessory in accessories
        )
        if count:
            parts.append(
                f'<option value="{escape(accessory_type)}">'
                f'{escape(label)} ({count})</option>'
            )
    parts.extend([
        '</select>',
        '</div>',
        '<fieldset class="accessory-compare-side">',
        '<legend>装備A</legend>',
        '<label for="compare-accessory-a">装備</label>',
        '<select id="compare-accessory-a" data-compare-accessory="a"></select>',
        '<label for="compare-enchantment-a">強化値</label>',
        '<select id="compare-enchantment-a" data-compare-enchantment="a"></select>',
        '</fieldset>',
        '<fieldset class="accessory-compare-side">',
        '<legend>装備B</legend>',
        '<label for="compare-accessory-b">装備</label>',
        '<select id="compare-accessory-b" data-compare-accessory="b"></select>',
        '<label for="compare-enchantment-b">強化値</label>',
        '<select id="compare-enchantment-b" data-compare-enchantment="b"></select>',
        '</fieldset>',
        '</div>',
        '<div class="accessory-compare-status" data-compare-status '
        'role="status" aria-live="polite"></div>',
        '<div class="accessory-compare-result" data-compare-result></div>',
        '</div>',
    ])

    data_json = json.dumps(
        accessories,
        ensure_ascii=False,
        separators=(',', ':'),
    ).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    parts.append(
        '<script type="application/json" '
        'data-accessory-comparison-data>'
        f'{data_json}</script>'
    )
    return '\n'.join(parts)


def render_crowpass():
    notices = [
        notice for notice in load_notices()
        if 'crowpass' in notice['collections']
    ]
    notices.sort(key=lambda notice: notice['edition'], reverse=True)

    grouped_notices = {}
    for notice in notices:
        year, month = notice['edition'].split('-')
        grouped_notices.setdefault(int(year), []).append({
            'month': f'{int(month)}月',
            'title': notice['title'],
            'comment': notice['comment'],
            'url': notice['url'],
            'notes': notice['notes'],
        })
    years = [
        {'year': year, 'entries': entries}
        for year, entries in sorted(grouped_notices.items(), reverse=True)
    ]

    link_icon = (
        '<svg width="15" height="15" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 '
        '0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9">'
        '</polyline><line x1="10" y1="14" x2="21" y2="3"></line>'
        '</svg>'
    )
    sub_link_icon = (
        '<svg width="13" height="13" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 '
        '0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9">'
        '</polyline><line x1="10" y1="14" x2="21" y2="3"></line>'
        '</svg>'
    )

    parts = []
    for year_index, year_data in enumerate(years):
        year_label = f'years[{year_index}]'
        if not isinstance(year_data, dict):
            raise ValueError(f'{year_label} must be a mapping')

        year = year_data.get('year')
        if not isinstance(year, int):
            raise ValueError(f'{year_label}.year must be an integer')
        entries = year_data.get('entries')
        if not isinstance(entries, list):
            raise ValueError(f'{year_label}.entries must be a list')

        parts.append('<div class="timeline-year-group">')
        parts.append('<div class="timeline-year-header">')
        parts.append(
            f'<span class="timeline-year-badge">{year}年</span>'
            '<div class="timeline-year-line"></div>'
        )
        parts.append('</div>')
        parts.append('<div class="timeline-list">')

        for entry_index, entry in enumerate(entries):
            entry_label = f'{year_label}.entries[{entry_index}]'
            if not isinstance(entry, dict):
                raise ValueError(f'{entry_label} must be a mapping')

            month = entry.get('month')
            title = entry.get('title')
            url = entry.get('url')
            if not isinstance(month, str) or not month.strip():
                raise ValueError(f'{entry_label}.month must be non-empty')
            if not isinstance(title, str) or not title.strip():
                raise ValueError(f'{entry_label}.title must be non-empty')
            if not isinstance(url, str) or not url.strip():
                raise ValueError(f'{entry_label}.url must be non-empty')
            parsed_url = urlsplit(url)
            if parsed_url.scheme not in {'http', 'https'} or not parsed_url.netloc:
                raise ValueError(f'{entry_label}.url must be a valid HTTP(S) URL')

            parts.append('<div class="timeline-item">')
            parts.append(
                '<div class="timeline-node">'
                f'<span class="timeline-month">{escape(month)}</span>'
                '</div>'
            )
            parts.append('<div class="timeline-content">')
            parts.append(
                f'<a href="{escape(url, quote=True)}" target="_blank" '
                'rel="noopener noreferrer" class="timeline-card">'
                '<div class="timeline-card-main">'
                f'<span class="timeline-title">{escape(title)}</span>'
                '</div>'
                f'<span class="timeline-link-icon" aria-hidden="true">{link_icon}</span>'
                '</a>'
            )

            comment = entry.get('comment')
            if comment:
                parts.append(
                    f'<p class="timeline-comment">{escape(comment)}</p>'
                )

            notes = entry.get('notes') or []
            if notes:
                if not isinstance(notes, list):
                    raise ValueError(f'{entry_label}.notes must be a list')
                parts.append('<div class="timeline-sub-card">')
                parts.append('<span class="sub-card-badge">特典・追記</span>')
                for note_index, note in enumerate(notes):
                    note_label = f'{entry_label}.notes[{note_index}]'
                    if not isinstance(note, dict):
                        raise ValueError(f'{note_label} must be a mapping')
                    note_title = note.get('title')
                    note_url = note.get('url')
                    if not isinstance(note_title, str) or not note_title.strip():
                        raise ValueError(f'{note_label}.title must be non-empty')
                    if not isinstance(note_url, str) or not note_url.strip():
                        raise ValueError(f'{note_label}.url must be non-empty')
                    note_parsed = urlsplit(note_url)
                    if (
                        note_parsed.scheme not in {'http', 'https'}
                        or not note_parsed.netloc
                    ):
                        raise ValueError(
                            f'{note_label}.url must be a valid HTTP(S) URL'
                        )
                    parts.append(
                        f'<a href="{escape(note_url, quote=True)}" '
                        'target="_blank" rel="noopener noreferrer" '
                        'class="sub-card-link">'
                        f'<span>{escape(note_title)}</span>{sub_link_icon}'
                        '</a>'
                    )
                parts.append('</div>')

            parts.append('</div>')
            parts.append('</div>')

        parts.append('</div>')
        parts.append('</div>')

    return '\n'.join(parts)


def render_limited_packages():
    entries = [
        notice for notice in load_notices()
        if 'limited_packages' in notice['collections']
    ]
    entries.sort(key=lambda notice: notice['published_on'], reverse=True)

    link_icon = (
        '<svg width="15" height="15" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="2.2" '
        'stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 '
        '0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9">'
        '</polyline><line x1="10" y1="14" x2="21" y2="3"></line>'
        '</svg>'
    )

    parts = []
    current_month = None
    for index, entry in enumerate(entries):
        title = entry['title']
        url = entry['url']
        notice_date = entry['published_on']

        month_key = (notice_date.year, notice_date.month)
        if month_key != current_month:
            if current_month is not None:
                parts.append('</div></div>')
            current_month = month_key
            parts.append('<div class="timeline-year-group">')
            parts.append('<div class="timeline-year-header">')
            parts.append(
                '<span class="limited-package-month-badge">'
                f'{notice_date.year}年{notice_date.month}月</span>'
                '<div class="timeline-year-line"></div>'
            )
            parts.append('</div><div class="timeline-list">')

        parts.append('<div class="timeline-item">')
        parts.append(
            '<div class="timeline-node">'
            f'<span class="limited-package-day">{notice_date.day}日</span>'
            '</div>'
        )
        parts.append('<div class="timeline-content">')
        parts.append(
            f'<a href="{escape(url, quote=True)}" target="_blank" '
            'rel="noopener noreferrer" class="timeline-card">'
            '<div class="timeline-card-main">'
            f'<span class="timeline-title">{escape(title)}</span>'
            '</div>'
            f'<span class="timeline-link-icon" aria-hidden="true">{link_icon}</span>'
            '</a></div></div>'
        )

    if current_month is not None:
        parts.append('</div></div>')
    return '\n'.join(parts)


def render_coupons():
    yaml_file = DATA_DIR / 'coupons.yaml'
    if not yaml_file.is_file():
        raise FileNotFoundError(f'{yaml_file} not found')

    with yaml_file.open('r', encoding='utf-8') as file:
        coupons = yaml.safe_load(file) or []
    validate_coupons(coupons)

    items_file = DATA_DIR / 'items.yaml'
    if not items_file.is_file():
        raise FileNotFoundError(f'{items_file} not found')

    with items_file.open('r', encoding='utf-8') as file:
        items = yaml.safe_load(file) or []
    item_descriptions = {}
    for item in items:
        if not item.get('name') or not item.get('description'):
            continue
        normalized_name = normalize_item_name(item['name'])
        description = item['description']
        existing_description = item_descriptions.get(normalized_name)
        if existing_description and existing_description != description:
            raise ValueError(
                f'Conflicting item descriptions for {normalized_name}'
            )
        item_descriptions[normalized_name] = description

    parts = [
        '<div class="coupon-nav" aria-label="クーポンの表示切り替え">',
        '<button type="button" class="coupon-filter-btn is-active" '
        'data-coupon-filter="current">有効なクーポン</button>',
        '<button type="button" class="coupon-filter-btn" '
        'data-coupon-filter="past">過去のクーポン</button>',
        '</div>',
        '<p class="coupon-empty" data-coupon-empty hidden>'
        '現在有効なクーポンはありません。</p>',
    ]
    for coupon in coupons:
        coupon_id = escape(str(coupon['id']), quote=True)
        name = escape(str(coupon['name']))
        parts.append(f'<article id="{coupon_id}" class="coupon-item">')
        parts.append(f'<h2>{name}</h2>')

        code = coupon.get('code')
        if code:
            code_id = escape(f'{coupon_id}-code', quote=True)
            safe_code = escape(str(code), quote=True)
            parts.append('<div class="coupon-code-card">')
            parts.append('<div class="coupon-code-row">')
            parts.append(
                f'<input class="coupon-code-value" id="{code_id}" '
                f'type="text" value="{safe_code}" readonly '
                f'aria-label="{name} クーポンコード">'
            )
            parts.append(
                f'<button class="coupon-copy-button" type="button" '
                f'data-copy-target="{code_id}" '
                f'aria-label="{name} クーポンコードをコピー">'
                '<svg viewBox="0 0 24 24" aria-hidden="true" '
                'focusable="false">'
                '<rect x="8" y="8" width="13" height="13" rx="2"></rect>'
                '<path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 '
                '0 0 0 2 2h3"></path></svg></button>'
            )
            parts.append('</div>')
            parts.append(
                '<p class="coupon-copy-status" role="status" '
                'aria-live="polite"></p>'
            )
            parts.append('</div>')
        else:
            parts.append(
                '<p class="coupon-delivery-note">クーポンボックスで配布</p>'
            )

        expiration = coupon.get('expiration') or {}
        expiration_text = expiration.get('display')
        if expiration_text:
            expiration_at = expiration.get('at')
            data_expires_at = (
                f' data-expires-at="{escape(str(expiration_at), quote=True)}"'
                if expiration_at else ''
            )
            parts.append(
                '<p><span class="coupon-expiration"'
                f'{data_expires_at}><strong>有効期限:</strong> '
                f'{escape(str(expiration_text))}</span></p>'
            )

        targets = coupon.get('target') or []
        if targets:
            parts.append(
                '<div class="coupon-target"><strong>配布対象:</strong><ul>'
            )
            for target in targets:
                parts.append(f'<li>{escape(str(target))}</li>')
            parts.append('</ul></div>')

        parts.append('<div class="coupon-reward-table-wrap">')
        parts.append('<table class="coupon-reward-table">')
        parts.append(
            '<thead><tr><th>アイテム名</th><th>個数</th>'
            '<th>削除日</th></tr></thead><tbody>'
        )
        for item_index, item in enumerate(coupon.get('items') or []):
            item_name = str(item.get('name') or '')
            safe_item_name = escape(item_name)
            description = item_descriptions.get(normalize_item_name(item_name))
            parts.append('<tr><td>')
            if description:
                tooltip_id = escape(
                    f'{coupon_id}-item-{item_index}', quote=True
                )
                parts.append('<span class="item-tooltip-container">')
                parts.append(
                    f'<button class="item-tooltip-trigger" type="button" '
                    f'aria-describedby="{tooltip_id}">{safe_item_name}</button>'
                )
                parts.append(
                    f'<span id="{tooltip_id}" class="item-tooltip" '
                    f'role="tooltip">{escape(str(description))}</span>'
                )
                parts.append('</span>')
            else:
                parts.append(safe_item_name)
            parts.append('</td>')
            for key in ('quantity', 'deletion_date'):
                parts.append(f'<td>{escape(str(item.get(key) or ""))}</td>')
            parts.append('</tr>')
        parts.append('</tbody></table></div></article>')

    return '\n'.join(parts)


def parse_schedule_date(value, field, entry_label):
    if not isinstance(value, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
        raise ValueError(
            f'{entry_label}.{field} must use the YYYY-MM-DD format'
        )
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f'{entry_label}.{field} is not a valid date') from error


def load_schedule_entries():
    normalized_entries = []
    for notice_index, notice in enumerate(load_notices()):
        for period_index, period in enumerate(notice['periods']):
            entry_label = (
                f'notices[{notice_index}].periods[{period_index}]'
            )
            name = period['name'] or notice['name'] or notice['title']
            url = notice['url']
            url_attribute = (
                f' data-url="{escape(url, quote=True)}"'
                if url is not None else ''
            )
            normalized_entries.append({
                'category': notice['category'],
                'name': name,
                'url': url,
                'start': period['start'],
                'end': period['end'],
                'url_attribute': url_attribute,
            })

    return normalized_entries


def render_schedule_entry_data(entries):
    parts = ['<div class="schedule-timeline-data" hidden>']
    for entry in entries:
        parts.append(
            '<div class="schedule-timeline-entry" '
            'data-category="{}" data-name="{}"{} '
            'data-start="{}" data-end="{}"></div>'.format(
                escape(entry['category'], quote=True),
                escape(entry['name'], quote=True),
                entry['url_attribute'],
                escape(entry['start'], quote=True),
                escape(entry['end'], quote=True),
            )
        )
    parts.append('</div>')
    return '\n'.join(parts)


def render_schedule():
    entries = load_schedule_entries()
    parts = [
        '<div class="schedule-timeline" data-schedule-timeline>',
        render_schedule_entry_data(entries),
        '<p class="schedule-timeline-window" '
        'data-schedule-window aria-live="polite"></p>',
        '<div class="schedule-timeline-scroll" '
        'data-schedule-scroll tabindex="0">',
        '<table class="schedule-timeline-table" '
        'data-schedule-table></table></div>',
        '<p class="schedule-timeline-empty" data-schedule-empty hidden>'
        'この期間に表示する予定はありません。</p>',
        '<noscript><p>スケジュールの表示にはJavaScriptが必要です。</p></noscript>',
        '</div>',
    ]
    return '\n'.join(parts)


def render_today_schedule():
    entries = load_schedule_entries()
    return '\n'.join([
        '<section class="today-schedule" data-today-schedule '
        'aria-labelledby="today-schedule-title">',
        '<div class="today-schedule-header">',
        '<div>',
        '<h2 id="today-schedule-title">開催中のイベント</h2>',
        '<p class="today-schedule-date" data-today-schedule-date '
        'aria-live="polite"></p>',
        '</div>',
        '<a href="#schedule" class="today-schedule-link">一覧を見る</a>',
        '</div>',
        render_schedule_entry_data(entries),
        '<ul class="today-schedule-list" data-today-schedule-list></ul>',
        '<p class="today-schedule-empty" data-today-schedule-empty hidden>'
        '現在開催中のイベントはありません。</p>',
        '<noscript><p>開催中のイベント表示にはJavaScriptが必要です。</p></noscript>',
        '</section>',
    ])


def render_faq(html_content):
    questions = list(re.finditer(r'<h2>(.*?)</h2>', html_content, re.DOTALL))
    if not questions:
        return html_content

    parts = [html_content[:questions[0].start()]]
    for index, question in enumerate(questions):
        answer_start = question.end()
        answer_end = (
            questions[index + 1].start()
            if index + 1 < len(questions)
            else len(html_content)
        )
        answer = html_content[answer_start:answer_end].strip()
        parts.append('<article class="faq-item">')
        parts.append(
            f'<h2 class="faq-question"><span>Q</span> '
            f'{question.group(1)}</h2>'
        )
        parts.append(
            '<div class="faq-answer"><span>A</span><div>'
            f'{answer}</div></div></article>'
        )

    return '\n'.join(parts)


def render_page_menu():
    categories = []
    standalone = []
    for page in PAGE_CONFIG:
        category = page.get('category')
        if category:
            categories.append((category, page))
        else:
            standalone.append(page)

    parts = []
    for page in standalone:
        parts.append(
            f'<li><a href="#{page["id"]}" data-page="{page["id"]}">'
            f'{escape(page["label"])}</a></li>'
        )

    grouped = {}
    for category, page in categories:
        grouped.setdefault(category, []).append(page)
    for category in ('イベント', 'アイテム', 'クラス', '課金'):
        pages = grouped.get(category, [])
        if not pages:
            continue
        parts.append('<li>')
        parts.append(f'<span class="menu-category">{escape(category)}</span>')
        parts.append('<ul class="menu-sublist">')
        for page in pages:
            parts.append(
                f'<li><a href="#{page["id"]}" data-page="{page["id"]}">'
                f'{escape(page["label"])}</a></li>'
            )
        parts.append('</ul>')
        parts.append('</li>')

    return '\n'.join(parts)


def render_page_js_map():
    lines = []
    for page in PAGE_CONFIG:
        lines.append(
            f'    {page["id"]}: document.getElementById('
            f"'page-{page['id']}'),"
        )
    return '\n'.join(lines)


def validate_page_sources():
    duplicate_ids = {
        page_id for page_id in PAGE_ORDER
        if PAGE_ORDER.count(page_id) > 1
    }
    if duplicate_ids:
        raise ValueError(
            'PAGE_CONFIG contains duplicate page ids: ' +
            ', '.join(sorted(duplicate_ids))
        )

    missing_pages = [
        page_id for page_id in PAGE_ORDER
        if not (PAGES_DIR / f'{page_id}.md').is_file()
    ]
    if missing_pages:
        raise ValueError(
            'PAGE_CONFIG references missing pages: ' +
            ', '.join(missing_pages)
        )


def update_sitemap():
    sitemap_file = OUTPUT_DIR / 'sitemap.xml'
    source_paths = [
        TEMPLATE_FILE,
        PAGES_DIR,
        DATA_DIR,
        sitemap_file,
    ]
    newest_timestamp = max(
        source_path.stat().st_mtime
        if source_path.is_file()
        else max(
            child.stat().st_mtime
            for child in source_path.rglob('*')
            if child.is_file()
        )
        for source_path in source_paths
    )
    lastmod = date.fromtimestamp(newest_timestamp).isoformat()
    content = sitemap_file.read_text(encoding='utf-8')
    content = re.sub(
        r'<lastmod>[^<]*</lastmod>',
        f'<lastmod>{lastmod}</lastmod>',
        content,
        count=1,
    )
    sitemap_file.write_text(content, encoding='utf-8')


def build():
    validate_page_sources()
    md = markdown.Markdown(extensions=['tables', 'fenced_code', 'nl2br', 'attr_list'])

    sections_html = []

    for page_id in PAGE_ORDER:
        file_path = PAGES_DIR / f'{page_id}.md'
        if not file_path.is_file():
            print(f"Warning: {file_path} not found!")
            continue

        content_md = file_path.read_text(encoding='utf-8')

        html_content = md.convert(content_md)
        md.reset()

        if page_id == 'coupon':
            html_content = f'{html_content}\n{render_coupons()}'
        elif page_id == 'home':
            html_content = f'{html_content}\n{render_today_schedule()}'
        elif page_id == 'schedule':
            html_content = f'{html_content}\n{render_schedule()}'
        elif page_id == 'crowpass':
            html_content = f'{html_content}\n{render_crowpass()}'
        elif page_id == 'limited_packages':
            html_content = f'{html_content}\n{render_limited_packages()}'
        elif page_id == 'accessories':
            html_content = f'{html_content}\n{render_accessories()}'
        elif page_id == 'accessory_compare':
            html_content = f'{html_content}\n{render_accessory_compare()}'
        elif page_id == 'class_tree':
            html_content = f'{html_content}\n{render_class_tree()}'
        elif page_id == 'faq':
            html_content = render_faq(html_content)

        hidden_attr = ' hidden' if page_id != 'home' else ''
        section_code = f'<section id="page-{page_id}" class="page"{hidden_attr}>\n  <div class="content-card">\n    {html_content}\n  </div>\n</section>'
        sections_html.append(section_code)

    if not TEMPLATE_FILE.is_file():
        raise FileNotFoundError(f'{TEMPLATE_FILE} not found')
    template_html = TEMPLATE_FILE.read_text(encoding='utf-8')
    if '<!-- PAGE_CONTENT_PLACEHOLDER -->' not in template_html:
        raise ValueError(f'{TEMPLATE_FILE} is missing the page content placeholder')
    for placeholder in (
        '<!-- PAGE_MENU_PLACEHOLDER -->',
        '<!-- PAGE_JS_MAP_PLACEHOLDER -->',
    ):
        if placeholder not in template_html:
            raise ValueError(f'{TEMPLATE_FILE} is missing {placeholder}')

    full_content = "\n\n".join(sections_html)
    final_html = template_html.replace('<!-- PAGE_CONTENT_PLACEHOLDER -->', full_content)
    final_html = final_html.replace(
        '<!-- PAGE_MENU_PLACEHOLDER -->',
        render_page_menu(),
    )
    final_html = final_html.replace(
        '<!-- PAGE_JS_MAP_PLACEHOLDER -->',
        render_page_js_map(),
    )

    if OUTPUT_DIR.exists():
        shutil.rmtree(OUTPUT_DIR)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(final_html, encoding='utf-8')

    for static_dir in STATIC_DIRS:
        source = ROOT_DIR / static_dir
        if not source.is_dir():
            raise FileNotFoundError(f'{source} not found')
        shutil.copytree(source, OUTPUT_DIR / static_dir, dirs_exist_ok=True)

    for static_file in STATIC_FILES:
        source = ROOT_DIR / static_file
        if not source.is_file():
            raise FileNotFoundError(f'{source} not found')
        shutil.copy2(source, OUTPUT_DIR / static_file)
    update_sitemap()

    print(f'{OUTPUT_FILE} の生成が正常に完了しました！')

if __name__ == '__main__':
    build()