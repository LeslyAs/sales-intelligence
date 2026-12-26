"""KPIs et agrégations (définitions : docs/CADRAGE_PRODUIT.md)."""
import pandas as pd

ETAPES = ["Prospecting", "Engaging", "Won", "Lost"]


def kpis(df: pd.DataFrame) -> dict:
    gagnees = df[df["deal_stage"] == "Won"]
    perdues = df[df["deal_stage"] == "Lost"]
    closes = df[df["deal_stage"].isin(["Won", "Lost"])]
    nb_closes = len(gagnees) + len(perdues)
    return {
        "ca": gagnees["close_value"].sum(),
        "panier_moyen": gagnees["close_value"].mean() if len(gagnees) else float("nan"),
        "ventes_gagnees": len(gagnees),
        "ventes_perdues": len(perdues),
        "taux_conversion": len(gagnees) / nb_closes if nb_closes else float("nan"),
        "cycle_moyen": (closes["close_date"] - closes["engage_date"]).dt.days.mean(),
    }


def performance(df: pd.DataFrame, colonne: str) -> pd.DataFrame:
    """CA, ventes et conversion par valeur de `colonne` (opportunités closes)."""
    closes = df[df["deal_stage"].isin(["Won", "Lost"])]
    closes = closes.assign(
        gagnee=closes["deal_stage"].eq("Won"),
        perdue=closes["deal_stage"].eq("Lost"),
        ca=closes["close_value"].where(closes["deal_stage"].eq("Won"), 0),
    )
    t = closes.groupby(colonne).agg(
        ca=("ca", "sum"), gagnees=("gagnee", "sum"), perdues=("perdue", "sum")
    )
    t["taux_conversion"] = t["gagnees"] / (t["gagnees"] + t["perdues"])
    t["panier_moyen"] = t["ca"] / t["gagnees"].where(t["gagnees"] > 0)
    t["part_ca"] = t["ca"] / t["ca"].sum()
    return t.reset_index()


def produits(df: pd.DataFrame) -> pd.DataFrame:
    t = performance(df, "product")
    prix = df.drop_duplicates("product").set_index("product")["sales_price"]
    t["prix_catalogue"] = t["product"].map(prix)
    t["prix_realise_vs_catalogue"] = t["panier_moyen"] / t["prix_catalogue"]
    return t


def ventes_mensuelles(df: pd.DataFrame) -> pd.DataFrame:
    closes = df[df["deal_stage"].isin(["Won", "Lost"])]
    t = performance(closes.assign(mois=closes["close_date"].dt.to_period("M")), "mois")
    t = t.sort_values("mois").reset_index(drop=True)
    t["variation_ca"] = t["ca"].pct_change()
    t["mois"] = t["mois"].astype(str)
    return t.drop(columns="part_ca")


def opportunites_a_risque(df: pd.DataFrame, date_ref: pd.Timestamp, seuil: int = 60) -> pd.DataFrame:
    """Opportunités en Engaging depuis plus de `seuil` jours à `date_ref` (US06), les plus anciennes d'abord."""
    engaging = df[df["deal_stage"] == "Engaging"]
    t = engaging.assign(jours=(date_ref - engaging["engage_date"]).dt.days)
    t = t[t["jours"] > seuil].sort_values(["jours", "opportunity_id"], ascending=[False, True])
    colonnes = ["opportunity_id", "sales_agent", "manager", "regional_office", "account",
                "product", "sales_price", "engage_date", "jours"]
    return t[colonnes].reset_index(drop=True)


def risque_par_commercial(a_risque: pd.DataFrame) -> pd.DataFrame:
    t = a_risque.groupby("sales_agent").agg(
        a_risque=("opportunity_id", "count"),
        sans_compte=("account", lambda s: s.isna().sum()),
        anciennete_moyenne=("jours", "mean"),
        valeur_catalogue=("sales_price", "sum"),
    )
    return t.sort_values(["a_risque", "anciennete_moyenne"], ascending=False).reset_index()


def repartition_pipeline(df: pd.DataFrame) -> pd.DataFrame:
    t = (
        df.groupby("deal_stage")
        .agg(
            opportunites=("opportunity_id", "count"),
            montant=("close_value", "sum"),
            sans_compte=("account", lambda s: s.isna().sum()),
        )
        .reindex(ETAPES, fill_value=0)
    )
    t["part"] = t["opportunites"] / t["opportunites"].sum()
    return t.reset_index()
