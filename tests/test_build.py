import unittest

from scripts.build import validate_accessories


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


if __name__ == '__main__':
    unittest.main()
