"""Uji konsistensi model dan dua skenario Streamlit tanpa mengakses internet."""
import hashlib
from pathlib import Path
import unittest

import numpy as np
from streamlit.testing.v1 import AppTest

import engine

FOLDER = Path(__file__).resolve().parent
DATA = FOLDER / "Dataset" / "volume_usda.csv.gz"


class ModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = engine.build(DATA)

    def test_01_data_dan_waktu(self):
        self.assertEqual(hashlib.sha256(DATA.read_bytes()).hexdigest(),
                         "73318783f7a22af2ecc69a0c16d47fe57a58d0a0a814f5831e6a8e4df9d024c5")
        self.assertEqual(self.model.records, (449510, 449234))
        week = self.model.weekly
        self.assertEqual(week.masa.value_counts().to_dict(), {"Latih": 8277, "Uji": 3922})
        dates = week.index.get_level_values(engine.WEEK)
        self.assertTrue((dates[week.masa == "Latih"].year < 2026).all())
        self.assertTrue((dates[week.masa == "Uji"].year == 2026).all())
        self.assertTrue(week.index.equals(self.model.products.index))
        self.assertTrue(week.index.is_unique)
        actual = np.asarray(self.model.scaler.mean_, dtype=np.float64)
        expected = week.loc[week.masa == "Latih", engine.FEATURES].mean().to_numpy(dtype=np.float64)
        np.testing.assert_allclose(actual, expected)

    def test_02_klaster_dan_batas(self):
        self.assertEqual(self.model.model.n_clusters, 2)
        self.assertAlmostEqual(self.model.tuning.iloc[0].silhouette, .512433, places=5)
        self.assertAlmostEqual(self.model.test["silhouette"], .496032, places=5)
        self.assertAlmostEqual(self.model.test["dbi"], .799254, places=5)
        self.assertEqual(self.model.predict(54.46, 5), "Ringan")
        self.assertEqual(self.model.predict(54.47, 5), "Padat")
        for volume, days in [(0, 5), (-1, 7), (np.nan, 1), (500, 8), (50, 0)]:
            with self.assertRaises(ValueError):
                self.model.predict(volume, days)

    def test_03_aturan_beku(self):
        for group, total, kept in [("Padat", 2902, 2477), ("Ringan", 15, 10), ("Global", 1791, 1575)]:
            frame = self.model.pairs[group]
            self.assertEqual(len(frame), total)
            self.assertEqual(frame.lolos.sum(), kept)
            self.assertTrue(engine.passes(frame).all())
            self.assertTrue(frame.leverage.is_monotonic_decreasing)
        dense = self.model.pairs["Padat"].iloc[0]
        self.assertEqual((dense.A, dense.B, dense.nAB_uji, dense.nA_uji),
                         ("Cauliflower", "Broccoli", 534, 569))
        self.assertTrue(dense.lolos)
        light = self.model.pairs["Ringan"].iloc[0]
        self.assertEqual((light.A, light.B, light.nAB_uji, light.nA_uji),
                         ("Tomatoes, Cherry", "Cucumbers", 31, 41))
        self.assertLess(light.support_uji, .02)
        self.assertFalse(light.lolos)

    def test_04_validasi_triwulan(self):
        folds, ari = engine.validate(self.model)
        chosen = folds.loc[folds.k == 2]
        self.assertEqual(len(folds), 16)
        self.assertEqual(len(chosen), 4)
        self.assertAlmostEqual(chosen.silhouette.mean(), .496263, places=4)
        self.assertAlmostEqual(chosen.Padat.mean(), .8009, places=4)
        self.assertAlmostEqual(chosen.Ringan.mean(), .3445, places=4)
        self.assertGreater(ari, .999)


class DashboardTests(unittest.TestCase):
    def test_05_simulasi(self):
        app = AppTest.from_file(str(FOLDER / "streamlit_app.py"), default_timeout=50).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "93,85%")
        app.button(key="light").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[1].value, "1,71%")
        self.assertIn("Tunda", app.warning[0].value)
        app.button(key="dense").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.metric[0].value, "93,85%")


if __name__ == "__main__":
    unittest.main(verbosity=2)
