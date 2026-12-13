"""Low-disk warning: a full drive stops every SQLite write (BoboServ, 2026-12-13)."""

import time
import unittest

from tests.helpers import TempDB
from ccutracker import maintenance, server

GB = 1024 ** 3


def usage(free_gb, total_gb=500):
    return lambda _path: (total_gb * GB, (total_gb - free_gb) * GB, int(free_gb * GB))


class DiskSpaceTests(unittest.TestCase):
    def setUp(self):
        maintenance._disk_logged.update(level=None, ts=0.0)

    def alerts(self, t):
        return t.conn.execute("SELECT kind, severity, title FROM alerts ORDER BY id").fetchall()

    def test_plenty_of_space_is_quiet(self):
        with TempDB() as t:
            info = maintenance.check_disk_space(t.conn, t.cfg, usage(200))
            self.assertIsNone(info["level"])
            self.assertEqual(self.alerts(t), [])

    def test_low_warns_once_a_day_and_logs_hourly(self):
        with TempDB() as t, self.assertLogs("maint", "WARNING") as logs:
            for _ in range(3):
                info = maintenance.check_disk_space(t.conn, t.cfg, usage(12))
            self.assertEqual(info["level"], "warn")
            rows = self.alerts(t)
            self.assertEqual([(r[0], r[1]) for r in rows], [("disk_space", "warn")])
            self.assertIn("12.0 GB free", rows[0][2])
            self.assertEqual(len(logs.output), 1)          # not every minute
            maintenance._disk_logged["ts"] = time.time() - 3601
            maintenance.check_disk_space(t.conn, t.cfg, usage(12))
            self.assertEqual(len(logs.output), 2)          # again after an hour

    def test_very_low_is_critical(self):
        with TempDB() as t, self.assertLogs("maint", "WARNING"):
            maintenance.check_disk_space(t.conn, t.cfg, usage(12))
            maintenance.check_disk_space(t.conn, t.cfg, usage(3))     # under a quarter of 20 GB
            self.assertEqual([r[1] for r in self.alerts(t)], ["warn", "critical"])

    def test_dashboard_reports_disk(self):
        with TempDB() as t:
            d = server.App(t.cfg)._disk()
            self.assertGreater(d["total"], 0)
            self.assertEqual(d["warn"], 20 * GB)


class TempStoreTests(unittest.TestCase):
    def test_scratch_space_is_memory_not_tmp(self):
        # PufferPanel's sandbox gives /tmp only 50 MB; SQLite must not put its scratch files there.
        from ccutracker import db
        with TempDB() as t:
            self.assertEqual(t.conn.execute("PRAGMA temp_store").fetchone()[0], 2)    # 2 = MEMORY
            from pathlib import Path
            path = Path(t.conn.execute("PRAGMA database_list").fetchone()[2])
            ro = db.connect(path, readonly=True)
            self.assertEqual(ro.execute("PRAGMA temp_store").fetchone()[0], 2)
            ro.close()


if __name__ == "__main__":
    unittest.main()
