from pathlib import Path

import pandas as pd

# Chemin du dossier data/, calculé depuis l'emplacement du script
DATA_DIR = Path(__file__).resolve().parents[1] / "data"

pipeline = pd.read_csv(DATA_DIR / "sales_pipeline.csv")
accounts = pd.read_csv(DATA_DIR / "accounts.csv")

# On convertit les colonnes de dates en vrais
# objets "date" Python, pour pouvoir les comparer
# (sinon elles sont juste du texte)
pipeline["engage_date"] = pd.to_datetime(pipeline["engage_date"])
pipeline["close_date"] = pd.to_datetime(pipeline["close_date"])

anomalies = []

# ─────────────────────────────────────
# RÈGLE 1 — Opportunités sans compte client
# ─────────────────────────────────────

sans_compte = pipeline[pipeline["account"].isnull()]
anomalies.append({
    "regle": "Opportunité sans compte client",
    "nombre_lignes": len(sans_compte),
    "pourcentage": round(len(sans_compte) / len(pipeline) * 100, 2)
})

# ─────────────────────────────────────
# RÈGLE 2 — Montants négatifs
# ─────────────────────────────────────

montants_negatifs = pipeline[pipeline["close_value"] < 0]
anomalies.append({
    "regle": "Montant de vente négatif",
    "nombre_lignes": len(montants_negatifs),
    "pourcentage": round(len(montants_negatifs) / len(pipeline) * 100, 2)
})

# ─────────────────────────────────────
# RÈGLE 3 — Date de clôture avant date d'engagement
# ─────────────────────────────────────

dates_incoherentes = pipeline[
    (pipeline["close_date"].notnull()) &
    (pipeline["engage_date"].notnull()) &
    (pipeline["close_date"] < pipeline["engage_date"])
]
anomalies.append({
    "regle": "Date de clôture antérieure à la date d'engagement",
    "nombre_lignes": len(dates_incoherentes),
    "pourcentage": round(len(dates_incoherentes) / len(pipeline) * 100, 2)
})

# ─────────────────────────────────────
# RÈGLE 4 — Doublons de comptes clients
# ─────────────────────────────────────

doublons_comptes = accounts[accounts.duplicated(subset=["account"], keep=False)]
anomalies.append({
    "regle": "Compte client en doublon",
    "nombre_lignes": len(doublons_comptes),
    "pourcentage": round(len(doublons_comptes) / len(accounts) * 100, 2)
})

# ─────────────────────────────────────
# ANALYSE APPROFONDIE — Règle 1
# Les opportunités sans compte sont-elles
# concentrées sur certains commerciaux ?
# ─────────────────────────────────────

print("\n" + "=" * 60)
print("ANALYSE DÉTAILLÉE — Opportunités sans compte client")
print("=" * 60)

print("\nRépartition par commercial (top 5) :")
print(sans_compte["sales_agent"].value_counts().head(5))

print("\nRépartition par deal_stage :")
print(sans_compte["deal_stage"].value_counts())

# ─────────────────────────────────────
# AFFICHAGE DU RAPPORT
# ─────────────────────────────────────

rapport = pd.DataFrame(anomalies)

print("=" * 60)
print("RAPPORT DE QUALITÉ DES DONNÉES — CRM NovaCloud")
print("=" * 60)
print(rapport.to_string(index=False))

# On sauvegarde aussi ce rapport en CSV
# pour pouvoir le montrer dans Power BI
# ou dans le portfolio final
rapport.to_csv(DATA_DIR / "rapport_qualite.csv", index=False)
print("\n Rapport sauvegardé dans data/rapport_qualite.csv")