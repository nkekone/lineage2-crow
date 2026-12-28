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
        'special_effects': [{
            'enchantments': [2, 3],
            'effect': 'ダメージを反射',
        }],
    }]


class ValidateAccessoriesTests(unittest.TestCase):
    def test_accepts_valid_accessory(self):
        validate_accessories(accessory_data())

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
        accessories[0]['stats'].append({
            'name': '特殊効果',
            'values': {'+2': 'ダメージを反射'},
        })

        with self.assertRaisesRegex(ValueError, 'must use special_effects'):
            validate_accessories(accessories)


if __name__ == '__main__':
    unittest.main()
