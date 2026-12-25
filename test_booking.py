import sys, pathlib, tempfile, datetime, unittest
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))
import booking, db
NOW = datetime.datetime(2027, 1, 1, 9, 0)
F = dict(service="2", start="600", day="2027-01-12", name="Анна", phone="+7 900 000-00-00", plate="а001аа")

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.c = db.connect(pathlib.Path(self.tmp.name) / "t.db")
    def tearDown(self):
        self.c.close(); self.tmp.cleanup()
    def add(self, **k):
        return booking.create(self.c, {**F, **k}, NOW)
    def test_three_boxes_only(self):
        self.assertEqual([self.add()[1] is None for _ in range(4)], [True, True, True, False])
    def test_overlap(self):
        for _ in range(3): self.add()
        self.assertNotIn(630, booking.slots(self.c, F["day"], 1, NOW))
        self.assertIn(660, booking.slots(self.c, F["day"], 1, NOW))
    def test_validation(self):
        for k in (dict(phone="123"), dict(name=" "), dict(day="2026-01-01"), dict(start="1260")):
            self.assertIsNone(self.add(**k)[0], k)
    def test_cancel_frees_and_cannot_restore_busy(self):
        first = self.add()[0]; self.add(); self.add()
        booking.set_status(self.c, first, "Отменена")
        self.assertIsNotNone(self.add()[0])
        self.assertTrue(booking.set_status(self.c, first, "Новая"))
    def test_search_and_report(self):
        n = self.add()[0]
        self.assertEqual(len(booking.listing(self.c, "", "8 900 000 00 00")), 1)
        booking.set_status(self.c, n, "Выполнена")
        self.assertEqual(booking.report(self.c, F["day"]), (1, 1200))

if __name__ == "__main__":
    unittest.main()
