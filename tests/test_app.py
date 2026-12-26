"""Vérifications : python -m unittest discover -s tests"""
import sys
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from src import analytics  # noqa: E402
from src.assistant import repondre  # noqa: E402
from src.data_loader import charger_donnees  # noqa: E402

DF = charger_donnees()


class TestCalculs(unittest.TestCase):
    def test_kpis(self):
        k = analytics.kpis(DF)
        self.assertEqual(k["ca"], 10_005_534)
        self.assertEqual(k["ventes_gagnees"], 4238)
        self.assertAlmostEqual(k["panier_moyen"], 2360.91, places=2)
        self.assertAlmostEqual(k["taux_conversion"], 0.6315, places=4)

    def test_totaux_conserves(self):
        self.assertEqual(len(DF), 8800)
        for colonne in ("sector", "sales_agent", "product"):
            self.assertEqual(analytics.performance(DF, colonne)["ca"].sum(), 10_005_534)
        self.assertEqual(analytics.ventes_mensuelles(DF)["ca"].sum(), 10_005_534)
        self.assertFalse(DF["sales_price"].isna().any())


class TestAssistant(unittest.TestCase):
    def test_filtres_de_la_question(self):
        r = repondre("CA par secteur au T3 dans la région West", DF)
        attendu = DF[(DF.regional_office == "West") & (DF.deal_stage == "Won")
                     & DF.close_date.between("2017-07-01", "2017-09-30")].close_value.sum()
        self.assertEqual(r.tableau["ca"].sum(), attendu)
        self.assertEqual(r.avertissements, [])

    def test_top_n_et_taux(self):
        r = repondre("top 3 des commerciaux par taux de conversion", DF)
        self.assertEqual(len(r.tableau), 3)
        self.assertTrue(r.tableau["taux_conversion"].is_monotonic_decreasing)

    def test_classement_inverse(self):
        r = repondre("Quels sont les 5 pires commerciaux ?", DF)
        self.assertEqual(len(r.tableau), 5)
        self.assertTrue(r.tableau["ca"].is_monotonic_increasing)

    def test_opportunites_a_risque(self):
        r = repondre("Quelles opportunités sont à risque ?", DF)
        self.assertEqual(len(r.export), 1532)
        self.assertEqual(analytics.risque_par_commercial(r.export)["a_risque"].sum(), 1532)
        self.assertTrue((r.export["jours"] > 60).all())
        r90 = repondre("opportunités en engaging depuis plus de 90 jours dans la région West", DF)
        self.assertTrue((r90.export["jours"] > 90).all())
        self.assertTrue((r90.export["regional_office"] == "West").all())
        self.assertEqual(len(r90.avertissements), 1)  # date de référence uniquement

    def test_non_compris(self):
        self.assertIn("pas compris", repondre("quelle météo demain ?", DF).texte)
        self.assertTrue(repondre("CA par secteur en Allemagne", DF).avertissements)
        self.assertIn("Aucune donnée", repondre("CA en 2025", DF).texte)


class TestApplication(unittest.TestCase):
    def test_boutons(self):
        app = AppTest.from_file(str(RACINE / "app" / "app.py"), default_timeout=60).run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.metric), 4)
        for i in range(len(app.button)):
            app.button[i].click().run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.dataframe), 1)
            question = app.text_input[0].value
            self.assertEqual(len(app.warning) > 0, "produits" in question or "risque" in question)


if __name__ == "__main__":
    unittest.main()
