"""Formatage des nombres et des dates à la française."""
import pandas as pd

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
        "août", "septembre", "octobre", "novembre", "décembre"]


def entier(x) -> str:
    return "–" if pd.isna(x) else f"{x:,.0f}".replace(",", " ")


def euros(x) -> str:
    return "–" if pd.isna(x) else f"{entier(x)} €"


def pourcent(x) -> str:
    return "–" if pd.isna(x) else f"{x * 100:.1f} %".replace(".", ",")


def mois_fr(periode: str) -> str:
    annee, mois = str(periode).split("-")[:2]
    return f"{MOIS[int(mois) - 1]} {annee}"


# nom technique -> (libellé affiché, formateur)
COLONNES = {
    "sector": ("Secteur", None),
    "sales_agent": ("Commercial", None),
    "product": ("Produit", None),
    "mois": ("Mois", mois_fr),
    "deal_stage": ("Étape", None),
    "ca": ("CA réalisé", euros),
    "gagnees": ("Ventes gagnées", entier),
    "perdues": ("Ventes perdues", entier),
    "taux_conversion": ("Taux de conversion", pourcent),
    "panier_moyen": ("Panier moyen", euros),
    "part_ca": ("Part du CA", pourcent),
    "prix_catalogue": ("Prix catalogue", euros),
    "prix_realise_vs_catalogue": ("Prix obtenu / catalogue", pourcent),
    "variation_ca": ("Variation du CA", pourcent),
    "opportunites": ("Opportunités", entier),
    "montant": ("Montant encaissé", euros),
    "sans_compte": ("Sans compte client", entier),
    "part": ("Part du total", pourcent),
    "rang": ("Rang", None),
    "a_risque": ("Opportunités à risque", entier),
    "anciennete_moyenne": ("Ancienneté moyenne (jours)", entier),
    "valeur_catalogue": ("Valeur catalogue", euros),
}


def presenter(df: pd.DataFrame):
    """Tableau prêt à afficher : libellés français, valeurs formatées, tri conservé."""
    libelles = {c: COLONNES.get(c, (c, None))[0] for c in df.columns}
    formats = {libelles[c]: COLONNES[c][1] for c in df.columns if c in COLONNES and COLONNES[c][1]}
    return df.rename(columns=libelles).style.format(formats)
