from pathlib import Path

import pandas as pd

# Chemin du dossier data/, calculé depuis l'emplacement du script
DATA_DIR = Path(__file__).resolve().parents[1] / "data"

# On charge le fichier principal(les opportunités commerciales)
pipeline = pd.read_csv(DATA_DIR / "sales_pipeline.csv")

print("=" * 50)
print("APERÇU DES DONNÉES — sales_pipeline")
print("=" * 50)

# Combien de lignes et colonnes au total ?
print(f"\nNombre de lignes : {pipeline.shape[0]}")
print(f"Nombre de colonnes : {pipeline.shape[1]}")

# Quelles sont les colonnes exactement ?
print(f"\nColonnes : {list(pipeline.columns)}")

# Quels sont les statuts possibles(Won, Lost, Engaging...) et combien de lignes pour chacun ?
print("\nRépartition par deal_stage :")
print(pipeline["deal_stage"].value_counts())

# Y a-t-il des valeurs manquantes ?(très important pour notre futur Module B qualité des données)
print("\nValeurs manquantes par colonne :")
print(pipeline.isnull().sum())

# Un aperçu statistique rapide
# des montants (close_value)
print("\nStatistiques sur close_value :")
print(pipeline["close_value"].describe())

print("\n\n" + "=" * 50)
print("TABLE accounts (les clients)")
print("=" * 50)

accounts = pd.read_csv(DATA_DIR / "accounts.csv")
print(f"Nombre de lignes : {accounts.shape[0]}")
print(f"Colonnes : {list(accounts.columns)}")
print("\nAperçu (5 premières lignes) :")
print(accounts.head())
print("\nValeurs manquantes :")
print(accounts.isnull().sum())

print("\n\n" + "=" * 50)
print("TABLE products (les produits)")
print("=" * 50)

products = pd.read_csv(DATA_DIR / "products.csv")
print(f"Nombre de lignes : {products.shape[0]}")
print(products)


print("\n\n" + "=" * 50)
print("TABLE sales_teams (les commerciaux)")
print("=" * 50)

sales_teams = pd.read_csv(DATA_DIR / "sales_teams.csv")
print(f"Nombre de lignes : {sales_teams.shape[0]}")
print(f"Colonnes : {list(sales_teams.columns)}")
print("\nAperçu (5 premières lignes) :")
print(sales_teams.head())