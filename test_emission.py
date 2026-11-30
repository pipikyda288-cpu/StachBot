import unittest
from datetime import datetime,timedelta
from emission import blocked
class TestEmission(unittest.TestCase):
    def test_boundary(self):
        t=datetime(2026,12,1,12)
        self.assertTrue(blocked(t-timedelta(minutes=40),t,40,15))
        self.assertFalse(blocked(t-timedelta(minutes=41),t,40,15))
        self.assertTrue(blocked(t-timedelta(minutes=41),t,40,15,60))
        self.assertFalse(blocked(t+timedelta(minutes=15),t,40,15))
    def test_uncertain(self):
        from emission import uncertain_window
        t=datetime(2026,12,1,12)
        self.assertIsNone(uncertain_window(t+timedelta(hours=2),t))
        self.assertEqual(uncertain_window(t+timedelta(hours=2,minutes=20),t)[1],t+timedelta(hours=4,minutes=10))
        self.assertIsNone(uncertain_window(t+timedelta(hours=4,minutes=10),t))
        self.assertIsNone(uncertain_window(t+timedelta(hours=9),t)[1])
