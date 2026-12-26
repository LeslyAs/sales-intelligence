"""Module C — Assistant intelligent NovaCloud (Streamlit)."""
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import analytics  # noqa: E402
from src.assistant import Filtres, appliquer, repondre  # noqa: E402
from src.data_loader import DATA_DIR, FICHIERS, charger_donnees  # noqa: E402
from src.formats import COLONNES, entier, euros, mois_fr, pourcent, presenter  # noqa: E402

BLEU = "#2a78d6"
QUESTIONS = {
    "🏭 Secteurs": "Quels secteurs rapportent le plus d'argent ?",
    "🏆 Commerciaux": "Classement des meilleurs commerciaux",
    "📦 Produits": "Quels sont les produits les plus vendus et les plus rentables ?",
    "📈 Ventes par mois": "Évolution des ventes par mois",
    "🔀 Pipeline": "Répartition du pipeline par étape",
    "⏰ À relancer": "Quelles opportunités sont à risque ?",
}

st.set_page_config(page_title="NovaCloud — Sales Intelligence", page_icon="📊", layout="wide")


@st.cache_data
def lire(dates_modification: tuple) -> pd.DataFrame:
    """Le cache est invalidé dès qu'un CSV est modifié."""
    return charger_donnees()


try:
    df = lire(tuple((DATA_DIR / f).stat().st_mtime for f in FICHIERS))
except FileNotFoundError as erreur:
    st.error(f"Fichier de données introuvable : {erreur.filename}")
    st.stop()


def graphique(tableau: pd.DataFrame, spec: dict):
    x, y = spec["x"], spec["y"]
    formater = {"euros": euros, "pourcent": pourcent, "entier": entier}[spec["format"]]
    d = tableau.assign(
        _x=tableau[x].map(mois_fr) if x == "mois" else tableau[x],
        _texte=tableau[y].map(formater),
    )
    libelle = COLONNES[y][0]
    if spec["type"] == "courbe":
        fig = px.line(d, x="_x", y=y, markers=True, custom_data=["_texte"])
        fig.update_traces(line=dict(color=BLEU, width=2), marker=dict(size=9))
        fig.update_layout(height=380, xaxis_title=None, yaxis_title=libelle, hovermode="x")
        fig.update_yaxes(rangemode="tozero")
        fig.update_traces(hovertemplate="%{x}<br>%{customdata[0]}<extra></extra>")
    else:
        fig = px.bar(d, x=y, y="_x", orientation="h", text="_texte", custom_data=["_texte"])
        fig.update_traces(marker_color=BLEU, marker_cornerradius=4, textposition="outside",
                          cliponaxis=False,
                          hovertemplate="%{y}<br>%{customdata[0]}<extra></extra>")
        fig.update_yaxes(autorange="reversed", title=None)
        fig.update_xaxes(visible=False, range=[0, d[y].max() * 1.18 or 1])
        fig.update_layout(height=max(260, 34 * len(d) + 80), bargap=0.35)
    fig.update_layout(title=spec["titre"], margin=dict(l=10, r=10, t=50, b=10), separators=", ")
    st.plotly_chart(fig, config={"displayModeBar": False})


# ── Barre latérale : filtres globaux ─────────────────────────────────────────
dates = df["close_date"].dropna()
mois_disponibles = [str(p) for p in pd.period_range(dates.min(), dates.max(), freq="M")]

with st.sidebar:
    st.header("Filtres")
    debut, fin = st.select_slider(
        "Période de clôture", options=mois_disponibles,
        value=(mois_disponibles[0], mois_disponibles[-1]), format_func=mois_fr,
    )
    region = st.selectbox("Région", ["Toutes"] + sorted(df["regional_office"].dropna().unique()))
    st.caption(f"Source : fichiers CSV du dossier data/ ({entier(len(df))} opportunités). "
               "Un filtre écrit dans la question remplace celui-ci.")

filtres = Filtres(region=None if region == "Toutes" else region)
if (debut, fin) != (mois_disponibles[0], mois_disponibles[-1]):
    filtres.debut = pd.Period(debut).start_time
    filtres.fin = pd.Period(fin).end_time.normalize()

# ── En-tête et KPIs ──────────────────────────────────────────────────────────
st.title("📊 NovaCloud — Sales Intelligence")
st.caption("Assistant commercial : indicateurs calculés en direct à partir du CRM.")

selection, _, libelles = appliquer(df, filtres)
k = analytics.kpis(selection)
c1, c2, c3, c4 = st.columns([1.4, 1, 1, 1])
c1.metric("Chiffre d'affaires", euros(k["ca"]), border=True,
          help="Somme de close_value des opportunités Won")
c2.metric("Panier moyen", euros(k["panier_moyen"]), border=True,
          help="CA / nombre de ventes gagnées")
c3.metric("Ventes gagnées", entier(k["ventes_gagnees"]), border=True,
          help="Nombre d'opportunités Won")
c4.metric("Taux de conversion", pourcent(k["taux_conversion"]), border=True,
          help="Won / (Won + Lost)")
if libelles:
    st.caption("Filtres actifs : " + " · ".join(libelles))

# ── Assistant ────────────────────────────────────────────────────────────────
st.subheader("💬 Posez votre question")


def choisir(question: str):
    st.session_state.saisie = question


for colonne, (etiquette, question) in zip(st.columns(len(QUESTIONS)), QUESTIONS.items()):
    colonne.button(etiquette, on_click=choisir, args=(question,), width="stretch", help=question)

question = st.text_input(
    "Votre question", key="saisie",
    placeholder="Ex. : top 5 des commerciaux par taux de conversion au T4 · opportunités à risque depuis plus de 90 jours",
)

if question.strip():
    reponse = repondre(question, df, filtres)
    with st.container(border=True):
        st.markdown(reponse.texte)
        if reponse.filtres:
            st.caption("Périmètre : " + " · ".join(reponse.filtres))
        for avertissement in reponse.avertissements:
            st.warning(avertissement)
        if reponse.graphique:
            graphique(reponse.tableau, reponse.graphique)
        if reponse.calcul:
            st.markdown("**🔎 Détail du calcul**")
            if reponse.tableau is not None:
                st.dataframe(presenter(reponse.tableau), hide_index=True, width="stretch")
            st.code(reponse.calcul, language="python")
        if reponse.export is not None:
            st.download_button(
                f"📥 Télécharger la liste complète ({entier(len(reponse.export))} lignes, CSV)",
                reponse.export.to_csv(index=False, sep=";", date_format="%d/%m/%Y").encode("utf-8-sig"),
                file_name="opportunites_a_risque.csv", mime="text/csv",
            )
else:
    st.info("Cliquez sur une question rapide ou saisissez la vôtre.")
