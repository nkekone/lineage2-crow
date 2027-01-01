import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import scripts.build as site_build
from scripts.build import (
    PAGE_ORDER,
    validate_accessories,
    validate_class_tree,
    validate_coupons,
)


def accessory_data():
    return [{
        'id': 'acc-example',
        'name': 'テストリング',
        'category': 'accessory',
        'type': 'ring',
        'stats': [{
            'name': '魔法抵抗力',
            'values': {'+0': '73'},
        }],
        'enchantment_stats': [{
            'name': '最大HP',
            'values': {'+0': '+100'},
        }],
        'special_effects': [{
            'enchantments': [2, 3],
            'effect': 'ダメージを反射',
        }],
    }]


class ValidateAccessoriesTests(unittest.TestCase):
    def test_accepts_valid_accessory(self):
        validate_accessories(accessory_data())

    def test_requires_base_magic_resistance_in_stats(self):
        accessories = accessory_data()
        accessories[0]['stats'][0]['name'] = '最大HP'

        with self.assertRaisesRegex(ValueError, 'base 魔法抵抗力'):
            validate_accessories(accessories)

    def test_accepts_negative_stat_values(self):
        accessories = accessory_data()
        accessories[0]['enchantment_stats'].append({
            'name': 'ダメージ反射',
            'values': {'+0': '-5%'},
        })

        validate_accessories(accessories)

    def test_rejects_unsigned_positive_stat_values(self):
        for value in ('100', '10%'):
            with self.subTest(value=value):
                accessories = accessory_data()
                accessories[0]['enchantment_stats'][0]['values']['+0'] = value

                with self.assertRaisesRegex(
                    ValueError, 'positive values with "\\+"'
                ):
                    validate_accessories(accessories)

    def test_rejects_duplicate_ids(self):
        accessories = accessory_data()
        accessories.append(accessory_data()[0])

        with self.assertRaisesRegex(ValueError, 'duplicates acc-example'):
            validate_accessories(accessories)

    def test_rejects_unsupported_category(self):
        accessories = accessory_data()
        accessories[0]['category'] = 'weapon'

        with self.assertRaisesRegex(ValueError, "category must be 'accessory'"):
            validate_accessories(accessories)

    def test_rejects_unsupported_type(self):
        accessories = accessory_data()
        accessories[0]['type'] = 'sword'

        with self.assertRaisesRegex(ValueError, 'type must be one of'):
            validate_accessories(accessories)

    def test_rejects_unsupported_enchantment(self):
        accessories = accessory_data()
        accessories[0]['stats'][0]['values']['+7'] = '100'

        with self.assertRaisesRegex(ValueError, 'unsupported enchantment'):
            validate_accessories(accessories)

    def test_rejects_invalid_special_effect_enchantment(self):
        accessories = accessory_data()
        accessories[0]['special_effects'][0]['enchantments'] = [7]

        with self.assertRaisesRegex(ValueError, 'integers from 0 to 6'):
            validate_accessories(accessories)

    def test_rejects_special_effect_in_stats(self):
        accessories = accessory_data()
        accessories[0]['enchantment_stats'].append({
            'name': '特殊効果',
            'values': {'+2': 'ダメージを反射'},
        })

        with self.assertRaisesRegex(ValueError, 'must use special_effects'):
            validate_accessories(accessories)

    def test_rejects_combined_attack_resistance_and_attack_magic_stats(self):
        for stat_name in (
            '感染攻撃/攻撃耐性',
            'ショック攻撃および攻撃耐性',
            'サイレンス攻撃確率 / 攻撃耐性',
            'フィアー攻撃確率 / 攻撃耐性',
            '攻撃力 / 魔力',
            '防御力/魔法抵抗力',
        ):
            with self.subTest(stat_name=stat_name):
                accessories = accessory_data()
                accessories[0]['enchantment_stats'].append({
                    'name': stat_name,
                    'values': {'+0': '10%'},
                })

                with self.assertRaisesRegex(ValueError, 'must be split'):
                    validate_accessories(accessories)

    def test_rejects_attack_probability_in_stat_name(self):
        accessories = accessory_data()
        accessories[0]['enchantment_stats'].append({
            'name': 'サイレンス攻撃確率',
            'values': {'+0': '10%'},
        })

        with self.assertRaisesRegex(ValueError, 'must omit "確率"'):
            validate_accessories(accessories)

    def test_rejects_enchantment_category_in_stat_name(self):
        accessories = accessory_data()
        accessories[0]['enchantment_stats'].append({
            'name': '魔法抵抗力（エンチャント効果）',
            'values': {'+2': '35'},
        })

        with self.assertRaisesRegex(
            ValueError, 'must not include the enchantment category'
        ):
            validate_accessories(accessories)


class ValidateCouponTests(unittest.TestCase):
    def valid_coupon(self):
        return [{
            'id': 'coupon-example',
            'name': 'テストクーポン',
            'code': 'TESTCODE',
            'expiration': {
        'display': '2027年1月1日まで',
        'at': '2027-01-01T23:59:59+09:00',
            },
            'items': [{
        'name': 'テストアイテム',
        'quantity': '1',
            }],
        }]

    def test_accepts_valid_coupon(self):
        validate_coupons(self.valid_coupon())

    def test_rejects_duplicate_coupon_ids(self):
        coupons = self.valid_coupon()
        coupons.append(coupons[0].copy())
        with self.assertRaisesRegex(ValueError, 'duplicates coupon-example'):
            validate_coupons(coupons)

    def test_rejects_invalid_expiration_datetime(self):
        coupons = self.valid_coupon()
        coupons[0]['expiration']['at'] = '2027/01/01'
        with self.assertRaisesRegex(ValueError, 'ISO 8601'):
            validate_coupons(coupons)

    def test_rejects_missing_item_name(self):
        coupons = self.valid_coupon()
        coupons[0]['items'][0]['name'] = ''
        with self.assertRaisesRegex(ValueError, 'items\\[0\\].name'):
            validate_coupons(coupons)


class ValidateClassTreeTests(unittest.TestCase):
    def test_accepts_valid_class_tree_entry(self):
        validate_class_tree([{
            'race': 'ヒューマン',
            'gender': '共通',
            'initial': 'ファイター',
            'lv20': 'ナイト',
            'lv40': 'パラディン',
            'lv76': 'フェニックスナイト',
        }])

    def test_rejects_missing_class_tree_field(self):
        entries = [{
            'race': 'ヒューマン',
            'gender': '共通',
            'initial': 'ファイター',
            'lv20': 'ナイト',
            'lv40': 'パラディン',
            'lv76': '',
        }]
        with self.assertRaisesRegex(ValueError, 'lv76 must be non-empty'):
            validate_class_tree(entries)


class PageConfigurationTests(unittest.TestCase):
    def test_page_order_has_unique_entries(self):
        self.assertEqual(len(PAGE_ORDER), len(set(PAGE_ORDER)))

    def test_template_has_mobile_navigation_controls(self):
        template = (
            Path(__file__).resolve().parent.parent / 'template.html'
        ).read_text(encoding='utf-8')
        self.assertIn('mobile-menu-toggle', template)
        self.assertIn('aria-controls="mobile-site-menu"', template)
        self.assertIn('id="mobile-site-menu"', template)

    def test_template_has_mobile_schedule_overflow_hint(self):
        template = (
            Path(__file__).resolve().parent.parent / 'template.html'
        ).read_text(encoding='utf-8')
        self.assertIn('左右にスクロール', template)
        self.assertIn('position: sticky', template)


class GeneratedHtmlTests(unittest.TestCase):
    def test_crowpass_comment_is_rendered_as_escaped_text(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            data_dir = Path(temp_dir)
            (data_dir / 'notices.yaml').write_text(
                'notices:\n'
                '  - category: sale\n'
                '    type: crowpass\n'
                '    title: "テストCROW PASS"\n'
                '    url: "https://example.com/crowpass"\n'
                '    edition: "2027-01"\n'
                '    collections:\n'
                '      - crowpass\n'
                '    comment: "<script>補足</script>"\n',
                encoding='utf-8',
            )
            with patch.object(site_build, 'DATA_DIR', data_dir):
                html = site_build.render_crowpass()

        self.assertIn(
            '<p class="timeline-comment">'
            '&lt;script&gt;補足&lt;/script&gt;</p>',
            html,
        )
        self.assertNotIn('<script>', html)

    def test_build_outputs_pages_menu_and_dynamic_features(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = Path(temp_dir) / 'dist'
            output_file = output_dir / 'index.html'
            with patch.object(
                site_build, 'OUTPUT_DIR', output_dir
            ), patch.object(site_build, 'OUTPUT_FILE', output_file):
                site_build.build()

            html = output_file.read_text(encoding='utf-8')

        for page_id in PAGE_ORDER:
            with self.subTest(page_id=page_id):
                self.assertIn(f'id="page-{page_id}"', html)
                self.assertIn(
                    f'href="#{page_id}" data-page="{page_id}"',
                    html,
                )

        for expected_markup in (
            'class="coupon-item"',
            'data-schedule-timeline',
            'data-today-schedule',
            'class="mobile-menu-toggle"',
            'id="mobile-site-menu"',
            'data-site-search-input',
            'data-site-search-results',
            'data-accessory-compare',
            'data-compare-accessory="a"',
            'data-compare-accessory="b"',
            'data-accessory-comparison-data',
            'B-A',
            "normalize('NFKC')",
            'site-search-match',
            '左右にスクロール',
        ):
            with self.subTest(markup=expected_markup):
                self.assertIn(expected_markup, html)


if __name__ == '__main__':
    unittest.main()
