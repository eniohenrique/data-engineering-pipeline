import sqlite3
import tempfile
import unittest
from pathlib import Path
from pipeline import process, transform

SAMPLE = Path(__file__).parent / 'data' / 'orders.csv'


class PipelineTests(unittest.TestCase):
    def test_transform(self):
        self.assertEqual(transform({'order_id': ' X ', 'order_date': '2026-01-01', 'region': 'se', 'amount_cents': '123'}), ('X', '2026-01-01', 'SE', 123))

    def test_invalid_amount(self):
        with self.assertRaises(ValueError):
            transform({'order_id': 'X', 'order_date': '2026-01-01', 'region': 'SE', 'amount_cents': '-1'})

    def test_ingestion_and_reprocessing(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / 'test.db'
            first = process(SAMPLE, db)
            self.assertEqual((first.inserted, first.duplicate, first.rejected), (3, 1, 3))
            second = process(SAMPLE, db)
            self.assertEqual((second.inserted, second.duplicate, second.rejected), (0, 4, 3))
            with sqlite3.connect(db) as conn:
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM orders').fetchone()[0], 3)
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM rejected').fetchone()[0], 3)
                self.assertEqual(conn.execute('SELECT COUNT(*) FROM runs').fetchone()[0], 2)
                self.assertEqual(conn.execute('SELECT amount_cents FROM orders WHERE order_id=?', ('ORD-001',)).fetchone()[0], 12000)

    def test_invalid_header(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'bad.csv'
            source.write_text('wrong,header\n1,2\n')
            with self.assertRaisesRegex(ValueError, 'cabeçalho'):
                process(source, Path(tmp) / 'test.db')


if __name__ == '__main__':
    unittest.main()
