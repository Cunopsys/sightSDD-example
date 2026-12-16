import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from favorites import items, update


class Save(unittest.TestCase):
    def test_returning_customer_sees_one_copy(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "shop.db"
            self.assertEqual(items(path, "sam"), [])
            update(path, "sam", "blue", favorite=True)
            update(path, "sam", "blue", favorite=True)
            self.assertEqual(items(path, "sam"), ["blue"])
            self.assertEqual(items(path, "lee"), [])
