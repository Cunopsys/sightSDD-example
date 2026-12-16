import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from favorites import items, update


class Remove(unittest.TestCase):
    def test_removal_only_affects_that_customer_and_product(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "shop.db"
            update(path, "sam", "blue", favorite=True)
            update(path, "sam", "green", favorite=True)
            update(path, "lee", "blue", favorite=True)
            update(path, "sam", "blue", favorite=False)
            self.assertEqual(items(path, "sam"), ["green"])
            self.assertEqual(items(path, "lee"), ["blue"])
