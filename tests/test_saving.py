import json
import sqlite3
import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest
import database

REPORT = {'research_request': 'Test request', 'summary': 'Completed research.', 'findings': []}


class SavingTests(unittest.TestCase):
    def test_save_creates_table_and_retry_is_idempotent(self):
        with TemporaryDirectory() as folder, patch.object(database, 'DATABASE_PATH', Path(folder) / 'library.db'):
            first = database.save_report(REPORT)
            second = database.save_report(REPORT)
            rows = database.get_reports()
        self.assertEqual(first, second)
        self.assertEqual(len(rows), 1)
        self.assertEqual(json.loads(rows[0]['report_json']), REPORT)

    def test_save_failure_retains_research_and_retry_does_not_research(self):
        db = types.ModuleType('database')
        db.create_tables = MagicMock()
        db.create_report_table = MagicMock()
        db.get_reports = MagicMock(return_value=[])
        db.save_report = MagicMock(side_effect=[sqlite3.OperationalError('database is locked'), 1])
        scout = types.ModuleType('scout')
        scout.run_scout = MagicMock(return_value=REPORT)
        with patch.dict(sys.modules, {'database': db, 'scout': scout}):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / 'app.py')).run()
            app.text_area[0].set_value('Test request')
            next(button for button in app.button if button.label == 'Run Scout').click().run()
            self.assertFalse(app.exception)
            self.assertEqual(app.session_state['scout_results'], REPORT)
            self.assertEqual(app.session_state['scout_save_error'], 'database is locked')
            next(button for button in app.button if button.label == 'Retry saving to library').click().run()
            self.assertFalse(app.exception)
            self.assertIsNone(app.session_state['scout_save_error'])
            self.assertEqual(scout.run_scout.call_count, 1)
            self.assertEqual(db.save_report.call_count, 2)


if __name__ == '__main__':
    unittest.main()
