"""Assistant à règles : question en français -> filtres + calcul Pandas.

Aucun modèle de langage ni service externe : chaque réponse vient d'un calcul
sur les CSV. Ce qui n'est pas compris est signalé, jamais deviné.
"""
import re
import unicodedata
from dataclasses import dataclass, field

import pandas as pd

from . import analytics
from .formats import MOIS, entier, euros, mois_fr, pourcent


@dataclass
class Filtres:
    debut: pd.Timestamp | None = None  # s'applique à close_date
    fin: pd.Timestamp | None = None
    region: str | None = None
    commercial: str | None = None
    secteur: str | None = None
    produit: str | None = None


@dataclass
class Reponse:
    texte: str
    tableau: pd.DataFrame | None = None
    graphique: dict | None = None  # {"x", "y", "type", "titre", "format"}
    calcul: str = ""
    filtres: list[str] = field(default_factory=list)
    avertissements: list[str] = field(default_factory=list)
    export: pd.DataFrame | None = None  # liste détaillée proposée au téléchargement


def normaliser(texte: str) -> str:
    texte = unicodedata.normalize("NFKD", texte.lower())
    texte = "".join(c for c in texte if not unicodedata.combining(c))
    return " " + " ".join(re.findall(r"[a-z0-9]+", texte)) + " "


INTENTIONS = {
    "risque": r"a risque|risques?|relancer|relances?|bloquee?s?|stagn\w*|(?:engaging|en cours|ouvertes?) depuis",
    "pipeline": r"pipeline|etapes?|prospecting|prospection|engaging|en cours|won|lost",
    "evolution": r"evolution|evolue\w*|par mois|mensuel\w*|tendance|saisonnalite|(?:meilleur|pire) mois",
    "secteurs": r"secteurs?|industries?",
    "commerciaux": r"commerciaux|commercial|vendeurs?|vendeuses?|agents?",
    "produits": r"produits?|articles?|rentab\w*",
    "kpi": r"chiffre d affaires?|ca|conversion|panier|kpis?|indicateurs?|ventes? gagnees?|cycle|bilan|synthese",
}

# Mots sans incidence sur le calcul ; tout autre mot non reconnu est signalé.
MOTS_NEUTRES = set("""
a affiche afficher ai argent au aux avec avons bureau bureaux ce ces cette chaque chiffre
classement classe client clients combien comment conclu conclus d dans de des detail
donne donner du elle elles en entreprise equipe equipes est et fait faits font gagne gagnee
gagnees gagnent gagner generent genere general global globale il ils je l la le les leur
liste lequel lesquels laquelle lesquelles m ma mes moi mois mon montant montre montrer
nombre nos notre nous on opportunite opportunites par performance performances
performant performants plus pour pourcentage qu quel quelle quelles quels qui quoi rapporte
rapportent realise realisee realises region repartition resultats s se selon son sont sur
ta taux te top total un une vend vendent vendre vendu vendus vendues vente ventes voir
y meilleur meilleure meilleurs meilleures premier premiers moins pire pires faible faibles
mauvais moyen moyenne depuis jour jours plus
""".split())

REGIONS = {"central": "Central", "centre": "Central", "east": "East",
           "region est": "East", "west": "West", "ouest": "West"}


def _retirer(q: str, motif: str) -> str:
    return re.sub(rf"(?<= )(?:{motif})(?= )", " ", q)


def _trouver(q: str, motif: str):
    return re.search(rf"(?<= )(?:{motif})(?= )", q)


def _extraire_filtres(q: str, df: pd.DataFrame, f: Filtres):
    """Lit les filtres écrits dans la question ; ils priment sur ceux de la barre latérale."""
    for mot, region in REGIONS.items():
        if _trouver(q, mot):
            f.region, q = region, _retirer(q, mot)

    for colonne, attribut in (("sales_agent", "commercial"), ("sector", "secteur"), ("product", "produit")):
        noms = sorted(df[colonne].dropna().unique(), key=len, reverse=True)
        for nom in noms:
            variantes = {normaliser(nom).strip()}
            if colonne == "sales_agent":
                variantes.add(normaliser(nom.split()[-1]).strip())
            if colonne == "product":
                variantes.add(normaliser(nom).replace(" ", ""))
            motif = "|".join(map(re.escape, variantes))
            # « Services », « Marketing »... : un secteur doit être introduit explicitement.
            if attribut == "secteur":
                motif = rf"(?:secteur(?: d[eu]| des| de la| de l)?|industrie|dans (?:le|la|les|l)) (?:{motif})"
            if _trouver(q, motif):
                setattr(f, attribut, nom)
                q = _retirer(q, motif)
                break

    dates = df["close_date"].dropna()
    dernier = dates.max().to_period("M")
    annee_defaut = dernier.year
    noms_mois = [normaliser(m).strip() for m in MOIS]
    periode = None

    m = _trouver(q, r"(?:(\d+) )?derniers? mois|mois dernier")
    t = _trouver(q, r"(?:t|q|trimestre )([1-4])(?: (20\d\d))?")
    mm = _trouver(q, rf"(?:depuis |de |entre )?({'|'.join(noms_mois)})"
                     rf"(?: (?:a|et|jusqu a) ({'|'.join(noms_mois)}))?(?: (20\d\d))?")
    a = _trouver(q, r"20\d\d")
    if m:
        n = int(m.group(1) or 1)
        periode, motif = (dernier - max(n, 1) + 1, dernier), m
    elif t:
        annee = int(t.group(2) or annee_defaut)
        debut = pd.Period(year=annee, month=3 * int(t.group(1)) - 2, freq="M")
        periode, motif = (debut, debut + 2), t
    elif mm:
        annee = int(mm.group(3) or annee_defaut)
        debut = pd.Period(year=annee, month=noms_mois.index(mm.group(1)) + 1, freq="M")
        fin = pd.Period(year=annee, month=noms_mois.index(mm.group(2) or mm.group(1)) + 1, freq="M")
        if mm.group(0).startswith("depuis"):
            fin = dernier
        periode, motif = (debut, fin), mm
    elif a:
        annee = int(a.group(0))
        periode = (pd.Period(year=annee, month=1, freq="M"), pd.Period(year=annee, month=12, freq="M"))
        motif = a
    if periode:
        f.debut, f.fin = periode[0].start_time, periode[1].end_time.normalize()
        q = q[: motif.start()] + " " + q[motif.end():]
    return q, f


def appliquer(df: pd.DataFrame, f: Filtres, periode: bool = True):
    """Renvoie (données filtrées, lignes de code Pandas, libellés des filtres)."""
    code, libelles = [], []
    for colonne, valeur, nom in (("regional_office", f.region, "Région"),
                                 ("sales_agent", f.commercial, "Commercial"),
                                 ("sector", f.secteur, "Secteur"),
                                 ("product", f.produit, "Produit")):
        if valeur:
            df = df[df[colonne] == valeur]
            code.append(f'df = df[df["{colonne}"] == "{valeur}"]')
            libelles.append(f"{nom} : {valeur}")
    if periode and f.debut is not None:
        df = df[df["close_date"].between(f.debut, f.fin)]
        code.append(f'df = df[df["close_date"].between("{f.debut:%Y-%m-%d}", "{f.fin:%Y-%m-%d}")]')
        libelles.append(f"Clôtures du {f.debut:%d/%m/%Y} au {f.fin:%d/%m/%Y}")
    return df, code, libelles


CODE_PERF = """closes = df[df["deal_stage"].isin(["Won", "Lost"])]
t = closes.assign(
    gagnee=closes["deal_stage"].eq("Won"),
    perdue=closes["deal_stage"].eq("Lost"),
    ca=closes["close_value"].where(closes["deal_stage"].eq("Won"), 0),
).groupby("{col}").agg(ca=("ca", "sum"), gagnees=("gagnee", "sum"), perdues=("perdue", "sum"))
t["taux_conversion"] = t["gagnees"] / (t["gagnees"] + t["perdues"])
t["panier_moyen"] = t["ca"] / t["gagnees"]
t["part_ca"] = t["ca"] / t["ca"].sum()"""


def _secteurs(df, n, croissant, q):
    t = analytics.performance(df, "sector").sort_values("ca", ascending=croissant)
    tete = t.iloc[0]
    rang = "le moins" if croissant else "le plus"
    texte = (f"Le secteur qui rapporte {rang} est **{tete['sector']}** : **{euros(tete['ca'])}** "
             f"({pourcent(tete['part_ca'])} du CA, {entier(tete['gagnees'])} ventes gagnées).")
    t = t.head(n) if n else t
    return Reponse(texte, t[["sector", "ca", "part_ca", "gagnees", "perdues", "taux_conversion", "panier_moyen"]],
                   {"x": "sector", "y": "ca", "type": "barres", "titre": "CA réalisé par secteur", "format": "euros"},
                   CODE_PERF.format(col="sector") + f'\nt.sort_values("ca", ascending={croissant})')


def _commerciaux(df, n, croissant, q):
    par_taux = bool(_trouver(q, "taux|conversion|convertit|convertissent"))
    base = analytics.performance(df, "sales_agent")
    cle = "taux_conversion" if par_taux else "ca"
    t = base.sort_values([cle, "ca"], ascending=croissant)
    t.insert(0, "rang", range(1, len(t) + 1))
    tete = t.iloc[0]
    intro = "En queue de classement" if croissant else "En tête"
    if par_taux:
        texte = (f"{intro} sur le taux de conversion : **{tete['sales_agent']}** avec "
                 f"**{pourcent(tete['taux_conversion'])}** ({entier(tete['gagnees'])} gagnées, "
                 f"{entier(tete['perdues'])} perdues, {euros(tete['ca'])}).")
    else:
        texte = (f"{intro} sur le CA : **{tete['sales_agent']}** avec **{euros(tete['ca'])}** "
                 f"et un taux de conversion de **{pourcent(tete['taux_conversion'])}**.")
        if len(base) > 1:
            autre = base.sort_values("taux_conversion", ascending=croissant).iloc[0]
            texte += (f" Sur le taux de conversion seul : **{autre['sales_agent']}** "
                      f"({pourcent(autre['taux_conversion'])}).")
    t = t.head(n or 10)
    texte += f" Le tableau présente {len(t)} commercial(aux) sur {len(base)} ayant des ventes closes."
    titre = "Taux de conversion par commercial" if par_taux else "CA réalisé par commercial"
    return Reponse(texte, t[["rang", "sales_agent", "ca", "taux_conversion", "gagnees", "perdues", "panier_moyen"]],
                   {"x": "sales_agent", "y": cle, "type": "barres", "titre": titre,
                    "format": "pourcent" if par_taux else "euros"},
                   CODE_PERF.format(col="sales_agent")
                   + f'\nt.sort_values("{cle}", ascending={croissant}).head({n or 10})')


def _produits(df, n, croissant, q):
    t = analytics.produits(df)
    volume = bool(_trouver(q, r"vendus?|vendues?|vend|vendent|volume|unites?|quantites?"))
    rentable = bool(_trouver(q, r"rentab\w*|rapport\w*|ca|chiffre"))
    cle = "gagnees" if volume and not rentable else "ca"
    t = t.sort_values(cle, ascending=croissant)
    par_volume = t.sort_values("gagnees", ascending=croissant).iloc[0]
    par_ca = t.sort_values("ca", ascending=croissant).iloc[0]
    par_panier = t.sort_values("panier_moyen", ascending=croissant).iloc[0]
    sup = "le moins" if croissant else "le plus"
    texte = (f"- {sup.capitalize()} vendu : **{par_volume['product']}** ({entier(par_volume['gagnees'])} ventes gagnées)\n"
             f"- Rapporte {sup} : **{par_ca['product']}** ({euros(par_ca['ca'])}, {pourcent(par_ca['part_ca'])} du CA)\n"
             f"- Montant moyen par vente {sup} élevé : **{par_panier['product']}** ({euros(par_panier['panier_moyen'])})")
    rep = Reponse(texte, (t.head(n) if n else t)[["product", "gagnees", "ca", "part_ca", "panier_moyen",
                                                  "prix_catalogue", "prix_realise_vs_catalogue", "taux_conversion"]],
                  {"x": "product", "y": cle, "type": "barres",
                   "titre": "Ventes gagnées par produit" if cle == "gagnees" else "CA réalisé par produit",
                   "format": "entier" if cle == "gagnees" else "euros"},
                  CODE_PERF.format(col="product")
                  + '\nt["prix_realise_vs_catalogue"] = t["panier_moyen"] / products["sales_price"]'
                  + f'\nt.sort_values("{cle}", ascending={croissant})')
    rep.avertissements.append(
        "Les CSV ne contiennent aucun coût : la marge n'est pas calculable. « Rentable » désigne ici "
        "le chiffre d'affaires généré et le montant moyen par vente.")
    return rep


def _risque(df, n, croissant, q, seuil, date_ref):
    engaging = int((df["deal_stage"] == "Engaging").sum())
    liste = analytics.opportunites_a_risque(df, date_ref, seuil)
    if liste.empty:
        return Reponse(f"Aucune opportunité en Engaging depuis plus de {seuil} jours au "
                       f"{date_ref:%d/%m/%Y} ({entier(engaging)} en Engaging).")
    t = analytics.risque_par_commercial(liste)
    tete = t.iloc[0]
    texte = (f"**{entier(len(liste))}** opportunités sont en *Engaging* depuis plus de **{seuil} jours** "
             f"au {date_ref:%d/%m/%Y}, sur {entier(engaging)} en Engaging ({pourcent(len(liste) / engaging)}). "
             f"Dont **{entier(liste['account'].isna().sum())}** sans compte client. "
             f"Valeur catalogue en jeu : **{euros(liste['sales_price'].sum())}**.\n\n"
             f"Commercial le plus concerné : **{tete['sales_agent']}** ({entier(tete['a_risque'])} opportunités, "
             f"ancienneté moyenne {entier(tete['anciennete_moyenne'])} jours). "
             f"La plus ancienne attend depuis **{entier(liste['jours'].iloc[0])} jours**.")
    t = t.head(n or 10)
    texte += f" Le tableau présente {len(t)} commercial(aux) ; la liste complète est téléchargeable."
    rep = Reponse(texte, t, {"x": "sales_agent", "y": "a_risque", "type": "barres",
                             "titre": f"Opportunités en Engaging depuis plus de {seuil} jours", "format": "entier"},
                  'engaging = df[df["deal_stage"] == "Engaging"]\n'
                  f'jours = (pd.Timestamp("{date_ref:%Y-%m-%d}") - engaging["engage_date"]).dt.days\n'
                  f'a_risque = engaging[jours > {seuil}]\n'
                  'a_risque.groupby("sales_agent").agg(a_risque=("opportunity_id", "count"), '
                  'sans_compte=("account", lambda s: s.isna().sum()))')
    rep.export = liste
    rep.avertissements.append(
        f"La date de référence est la dernière clôture du CRM ({date_ref:%d/%m/%Y}), pas la date du jour : "
        "le jeu de données s'arrête fin 2017.")
    return rep


def _evolution(df, n, croissant, q):
    t = analytics.ventes_mensuelles(df)
    haut = t.loc[t["ca"].idxmax()]
    bas = t.loc[t["ca"].idxmin()]
    texte = (f"Meilleur mois : **{mois_fr(haut['mois'])}** ({euros(haut['ca'])}). "
             f"Mois le plus faible : **{mois_fr(bas['mois'])}** ({euros(bas['ca'])}). "
             f"CA total sur les {len(t)} mois affichés : **{euros(t['ca'].sum())}**.")
    return Reponse(texte, t,
                   {"x": "mois", "y": "ca", "type": "courbe", "titre": "CA réalisé par mois de clôture",
                    "format": "euros"},
                   CODE_PERF.format(col="mois").replace('closes.assign(', 'closes.assign(\n    mois=closes["close_date"].dt.to_period("M"),')
                   + '\nt["variation_ca"] = t["ca"].pct_change()')


def _pipeline(df, n, croissant, q):
    t = analytics.repartition_pipeline(df)
    detail = " · ".join(f"{r.deal_stage} : **{entier(r.opportunites)}** ({pourcent(r.part)})" for r in t.itertuples())
    ouvertes = t[t["deal_stage"].isin(["Prospecting", "Engaging"])]
    texte = (f"{entier(t['opportunites'].sum())} opportunités. {detail}.\n\n"
             f"**{entier(ouvertes['opportunites'].sum())}** sont encore ouvertes, dont "
             f"**{entier(ouvertes['sans_compte'].sum())}** sans compte client.")
    return Reponse(texte, t,
                   {"x": "deal_stage", "y": "opportunites", "type": "barres",
                    "titre": "Opportunités par étape", "format": "entier"},
                   'df.groupby("deal_stage").agg(\n    opportunites=("opportunity_id", "count"),\n'
                   '    montant=("close_value", "sum"),\n    sans_compte=("account", lambda s: s.isna().sum()),\n'
                   ').reindex(["Prospecting", "Engaging", "Won", "Lost"], fill_value=0)')


def _kpi(df, n, croissant, q):
    k = analytics.kpis(df)
    texte = (f"- CA réalisé : **{euros(k['ca'])}**\n- Ventes gagnées : **{entier(k['ventes_gagnees'])}**\n"
             f"- Panier moyen : **{euros(k['panier_moyen'])}**\n"
             f"- Taux de conversion : **{pourcent(k['taux_conversion'])}**\n"
             f"- Cycle de vente moyen : **{entier(k['cycle_moyen'])} jours**")
    return Reponse(texte, None, None,
                   'won = df[df["deal_stage"] == "Won"]\nlost = df[df["deal_stage"] == "Lost"]\n'
                   'closes = df[df["deal_stage"].isin(["Won", "Lost"])]\n'
                   'ca = won["close_value"].sum()\npanier_moyen = won["close_value"].mean()\n'
                   'taux_conversion = len(won) / (len(won) + len(lost))\n'
                   'cycle_moyen = (closes["close_date"] - closes["engage_date"]).dt.days.mean()')


CALCULS = {"risque": _risque, "pipeline": _pipeline, "evolution": _evolution, "secteurs": _secteurs,
           "commerciaux": _commerciaux, "produits": _produits, "kpi": _kpi}

AIDE = ("Je sais répondre sur : les secteurs, les commerciaux, les produits, l'évolution mensuelle, "
        "la répartition du pipeline, les opportunités à relancer et les KPIs globaux. Vous pouvez préciser une région, un commercial, "
        "un produit ou une période (ex. « CA par secteur au T3 dans la région West »).")


def repondre(question: str, df: pd.DataFrame, filtres_base: Filtres | None = None) -> Reponse:
    filtres = Filtres(**vars(filtres_base or Filtres()))
    q, filtres = _extraire_filtres(normaliser(question), df, filtres)

    croissant = bool(_trouver(q, r"moins|pires?|faibles?|mauvais"))
    top = _trouver(q, r"top (\d+)|(\d+) (?:meilleure?s?|premiere?s?|pires?|moins)")
    n = max(int(top.group(1) or top.group(2)), 1) if top else None
    if top:
        q = q[: top.start()] + " top " + q[top.end():]
    jours = _trouver(q, r"(?:plus de )?(\d+) jours?")
    seuil = int(jours.group(1)) if jours else 60
    if jours:
        q = q[: jours.start()] + " " + q[jours.end():]

    trouvees = [nom for nom, motif in INTENTIONS.items() if _trouver(q, motif)]
    if not trouvees:
        # Un filtre seul (« ventes de Moses Frase ») donne la synthèse correspondante.
        _, _, libelles = appliquer(df, filtres)
        if libelles and _trouver(q, r"ventes?|resultats?|performances?|combien|total"):
            trouvees = ["kpi"]
        else:
            return Reponse("Je n'ai pas compris cette question. " + AIDE)
    intention = trouvees[0]

    avertissements = []
    dimensions = [i for i in trouvees if i in ("secteurs", "commerciaux", "produits")]
    if len(dimensions) > 1 or (intention in ("pipeline", "evolution") and dimensions):
        avertissements.append("Le croisement de deux axes d'analyse n'est pas géré : "
                              f"la réponse porte uniquement sur l'axe « {intention} ».")

    reste = q
    for motif in INTENTIONS.values():
        reste = _retirer(reste, motif)
    ignores = [m for m in reste.split()
               if m not in MOTS_NEUTRES and not re.fullmatch(r"volume|unites?|quantites?|convertit|convertissent", m)]
    if ignores:
        avertissements.append(f"Termes non pris en compte : {', '.join(ignores)}. "
                              "Vérifiez que la réponse correspond bien à votre question.")

    # Le pipeline est une photo à date : les opportunités ouvertes n'ont pas de close_date.
    avec_periode = intention not in ("pipeline", "risque")
    donnees, code, libelles = appliquer(df, filtres, periode=avec_periode)
    if not avec_periode and filtres.debut is not None:
        avertissements.append("Le filtre de période ne s'applique pas à cette question : "
                              "les opportunités en cours n'ont pas de date de clôture.")

    besoin_closes = avec_periode
    vide = donnees[donnees["deal_stage"].isin(["Won", "Lost"])].empty if besoin_closes else donnees.empty
    if vide:
        dates = df["close_date"]
        return Reponse(f"Aucune donnée pour ces critères. Les clôtures disponibles vont du "
                       f"{dates.min():%d/%m/%Y} au {dates.max():%d/%m/%Y}.",
                       filtres=libelles, avertissements=avertissements)

    if intention == "risque":
        rep = _risque(donnees, n, croissant, q, seuil, df["close_date"].max())
    else:
        rep = CALCULS[intention](donnees, n, croissant, q)
    rep.filtres = libelles
    rep.avertissements = avertissements + rep.avertissements
    rep.calcul = "\n".join(["# df : sales_pipeline + accounts + products + sales_teams"] + code + [rep.calcul])
    return rep
