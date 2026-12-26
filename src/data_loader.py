"""Chargement des CSV de data/ et préparation de la table d'analyse."""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
FICHIERS = ("sales_pipeline.csv", "accounts.csv", "products.csv", "sales_teams.csv")

# Harmonisations appliquées en mémoire : les CSV sources ne sont jamais modifiés.
CORRECTIONS_PRODUITS = {"GTXPro": "GTX Pro"}
SECTEURS_FR = {
    "technolgy": "Technologie",  # faute de frappe présente dans accounts.csv
    "medical": "Médical",
    "retail": "Commerce de détail",
    "software": "Logiciels",
    "entertainment": "Divertissement",
    "marketing": "Marketing",
    "finance": "Finance",
    "telecommunications": "Télécommunications",
    "services": "Services",
    "employment": "Emploi",
}


def charger_donnees(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Une ligne par opportunité, enrichie du compte, du produit et de l'équipe."""
    pipeline = pd.read_csv(data_dir / "sales_pipeline.csv", parse_dates=["engage_date", "close_date"])
    accounts = pd.read_csv(data_dir / "accounts.csv")
    products = pd.read_csv(data_dir / "products.csv")
    teams = pd.read_csv(data_dir / "sales_teams.csv")

    pipeline["product"] = pipeline["product"].replace(CORRECTIONS_PRODUITS)
    accounts["sector"] = accounts["sector"].map(SECTEURS_FR).fillna(accounts["sector"])

    # validate="many_to_one" : un doublon dans une table de référence gonflerait le CA.
    df = pipeline.merge(accounts[["account", "sector"]], on="account", how="left", validate="many_to_one")
    df = df.merge(products, on="product", how="left", validate="many_to_one")
    return df.merge(teams, on="sales_agent", how="left", validate="many_to_one")
