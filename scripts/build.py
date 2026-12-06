import re
import shutil
from datetime import date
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
STATIC_FILES = ['sitemap.xml']
DATA_DIR = ROOT_DIR / 'data'
ITEM_NAME_QUALIFIERS = re.compile(r'\((?:期間限定|期間制)\)|\[刻印\]')

PAGE_ORDER = [
    'home',
    'schedule',
    'coupon',
    'faq',
    'invasion',
    'boss',
    'dimension_boss',
    'limited_packages',
    'crowpass',
    'weekly_monthly',
    'accessories'
    ]

ENCHANTMENT_LABELS = [f'+{level}' for level in range(7)]
CATEGORY_LABELS = {
    'ring': ('💍 リング', 'badge-ring'),
    'earring': ('🦻 イヤリング', 'badge-earring'),
    'necklace': ('📿 ネックレス', 'badge-necklace'),
}


def normalize_item_name(name):
    return ITEM_NAME_QUALIFIERS.sub('', name).strip()


def render_accessories():
    yaml_file = DATA_DIR / 'accessories.yaml'
    if not yaml_file.is_file():
        raise FileNotFoundError(f'{yaml_file} not found')

    with yaml_file.open('r', encoding='utf-8') as file:
        accessories = yaml.safe_load(file) or []

    counts = {
        'all': len(accessories),
        'ring': sum(item['category'] == 'ring' for item in accessories),
        'earring': sum(item['category'] == 'earring' for item in accessories),
        'necklace': sum(item['category'] == 'necklace' for item in accessories),
    }

    parts = ['<div class="accessory-nav">']
    filters = [
        ('all', f'すべて ({counts["all"]})'),
        ('ring', f'💍 リング ({counts["ring"]})'),
        ('earring', f'🦻 イヤリング ({counts["earring"]})'),
        ('necklace', f'📿 ネックレス ({counts["necklace"]})'),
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
        category = accessory['category']
        badge_label, badge_class = CATEGORY_LABELS[category]

        parts.append(
            f'<div id="{accessory_id}" class="accessory-item-card" '
            f'data-category="{category}">'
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

        for stat in accessory['stats']:
            stat_name = escape(str(stat['name']))
            is_special_effect = stat['name'] == '特殊効果'
            values = stat.get('values') or {}
            parts.append('<tr>')
            parts.append(f'<td class="cell-name">{stat_name}</td>')
            for enchantment in ENCHANTMENT_LABELS:
                value = values.get(enchantment)
                if value is None:
                    parts.append('<td class="cell-empty">-</td>')
                else:
                    safe_value = escape(str(value))
                    if is_special_effect:
                        safe_value = (
                            f'<span class="special-effect-text">'
                            f'{safe_value}</span>'
                        )
                    parts.append(
                        f'<td class="cell-val">{safe_value}</td>'
                    )
            parts.append('</tr>')

        parts.append('</tbody></table>')
        parts.append('</div>')
        parts.append('</div>')

    return '\n'.join(parts)


def render_crowpass():
    yaml_file = DATA_DIR / 'crowpass.yaml'
    if not yaml_file.is_file():
        raise FileNotFoundError(f'{yaml_file} not found')

    with yaml_file.open('r', encoding='utf-8') as file:
        data = yaml.safe_load(file) or {}
    if not isinstance(data, dict):
        raise ValueError('crowpass.yaml must contain a mapping')

    years = data.get('years')
    if not isinstance(years, list):
        raise ValueError('crowpass.yaml years must be a list')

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
    yaml_file = DATA_DIR / 'limited_packages.yaml'
    if not yaml_file.is_file():
        raise FileNotFoundError(f'{yaml_file} not found')

    with yaml_file.open('r', encoding='utf-8') as file:
        entries = yaml.safe_load(file) or []
    if not isinstance(entries, list):
        raise ValueError('limited_packages.yaml must contain a list')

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
        entry_label = f'limited_packages[{index}]'
        if not isinstance(entry, dict):
            raise ValueError(f'{entry_label} must be a mapping')

        title = entry.get('title')
        url = entry.get('url')
        notice_date = entry.get('date')
        if not isinstance(title, str) or not title.strip():
            raise ValueError(f'{entry_label}.title must be non-empty')
        if not isinstance(url, str) or not url.strip():
            raise ValueError(f'{entry_label}.url must be non-empty')
        parsed_url = urlsplit(url)
        if parsed_url.scheme not in {'http', 'https'} or not parsed_url.netloc:
            raise ValueError(f'{entry_label}.url must be a valid HTTP(S) URL')
        notice_date = parse_schedule_date(notice_date, 'date', entry_label)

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
    yaml_file = DATA_DIR / 'schedules.yaml'
    if not yaml_file.is_file():
        raise FileNotFoundError(f'{yaml_file} not found')

    with yaml_file.open('r', encoding='utf-8') as file:
        schedule = yaml.safe_load(file)
    if not isinstance(schedule, dict):
        raise ValueError('schedules.yaml must contain a mapping')

    entries = schedule.get('schedules', [])
    if not isinstance(entries, list):
        raise ValueError('schedules.yaml schedules must be a list')

    categories = {'event': 'イベント', 'sale': '販売'}
    normalized_entries = []
    for index, entry in enumerate(entries):
        entry_label = f'schedules[{index}]'
        if not isinstance(entry, dict):
            raise ValueError(f'{entry_label} must be a mapping')

        category = entry.get('category')
        if not isinstance(category, str) or category not in categories:
            raise ValueError(
                f'{entry_label}.category must be one of: '
                f'{", ".join(categories)}'
            )

        name = entry.get('name')
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f'{entry_label}.name must be a non-empty string')

        start = parse_schedule_date(
            entry.get('start'), 'start', entry_label
        )
        end = parse_schedule_date(
            entry.get('end'), 'end', entry_label
        )
        if end < start:
            raise ValueError(f'{entry_label}.end must be on or after start')

        url = entry.get('url')
        if url is not None:
            if not isinstance(url, str) or not url.strip():
                raise ValueError(f'{entry_label}.url must be a non-empty URL')
            parsed_url = urlsplit(url)
            if (
                parsed_url.scheme not in {'http', 'https'}
                or not parsed_url.netloc
            ):
                raise ValueError(
                    f'{entry_label}.url must use the http or https scheme'
                )

        url_attribute = (
            f' data-url="{escape(url, quote=True)}"' if url is not None else ''
        )
        normalized_entries.append({
            'category': category,
            'name': name,
            'url': url,
            'start': start.isoformat(),
            'end': end.isoformat(),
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


def build():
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

    full_content = "\n\n".join(sections_html)
    final_html = template_html.replace('<!-- PAGE_CONTENT_PLACEHOLDER -->', full_content)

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

    print(f'{OUTPUT_FILE} の生成が正常に完了しました！')

if __name__ == '__main__':
    build()