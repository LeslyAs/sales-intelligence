#  Sales Intelligence — NovaCloud

Pilotage commercial d'un éditeur SaaS B2B fictif, de la qualité des données CRM jusqu'à un assistant qui répond aux questions en français.

**Stack :** Python · Pandas · Streamlit · Plotly · Power BI

| Module | Contenu | État |
|---|---|---|
| A — Dashboard | Power BI : KPIs, évolution mensuelle, pipeline, qualité | Guide et mesures DAX prêts ([`powerbi/`](powerbi/)) |
| B — Qualité des données | Script Python de contrôle + rapport | 
| C — Assistant | Application Streamlit : questions en français, réponses calculées | 

## Contexte business

NovaCloud dispose d'un historique CRM de **8 800 opportunités**, **85 comptes clients** et **35 commerciaux** référencés (30 ont des opportunités), répartis en trois régions.

La directrice commerciale (persona principal) n'a aucun outil centralisé pour suivre le chiffre d'affaires et la conversion, repérer les opportunités à risque, ni savoir si les données sont fiables.

Cadrage et backlog : [`docs/CADRAGE_PRODUIT.md`](docs/CADRAGE_PRODUIT.md), [`docs/BACKLOG.md`](docs/BACKLOG.md).

**Données :** jeu public Kaggle *CRM Sales Opportunities* (4 fichiers CSV + dictionnaire dans [`data/`](data/)). Chaque opportunité passe par *Prospecting* → *Engaging* → *Won* ou *Lost*.

## Lancement

Depuis la racine du projet (Python 3.11 ou plus récent) :

```bash
pip install -r requirements.txt
python -m streamlit run app/app.py
```

L'application s'ouvre sur <http://localhost:8501>.

## Architecture

```
sales-intelligence/
├── app/app.py            # Module C : interface Streamlit
├── src/
│   ├── data_loader.py    # chargement, jointures, harmonisations
│   ├── analytics.py      # KPIs et agrégations Pandas
│   ├── assistant.py      # question en français -> filtres + calcul
│   ├── formats.py        # formats français
│   ├── clean_data.py     # Module B : contrôles qualité
│   └── explore_data.py   # exploration initiale
├── data/                 # CSV du CRM et rapport_qualite.csv
├── docs/                 # cadrage, qualité, backlog
├── powerbi/              # Module A : guide, mesures DAX, .pbix et captures
├── tests/test_app.py     # tests des calculs et de l'interface
└── requirements.txt
```

Scripts et tests :

```bash
python src/explore_data.py
python src/clean_data.py
python -m unittest discover -s tests
```

## Module B — Audit qualité des données

| Règle | Lignes | Part |
|---|---|---|
| Opportunité sans compte client | 1 425 | 16,19 % |
| Montant de vente négatif | 0 | 0 % |
| Clôture antérieure à l'engagement | 0 | 0 % |
| Compte client en doublon | 0 | 0 % |

Les comptes manquants concernent **uniquement des opportunités ouvertes** : 1 088 en *Engaging* et 337 en *Prospecting*, aucune en *Won* ou *Lost*. Le CA par secteur n'est donc pas affecté. Détail et recommandation : [`docs/RAPPORT_QUALITE.md`](docs/RAPPORT_QUALITE.md).

Autres écarts repérés au chargement, corrigés en mémoire (les CSV sources restent intacts) :

- `GTXPro` dans le pipeline contre `GTX Pro` dans le catalogue : sans correction, 1 480 opportunités perdent leur jointure produit ;
- secteur orthographié `technolgy` dans les comptes.

## Module A — Dashboard Power BI

Trois pages : synthèse des KPIs, pipeline par étape, qualité des données. Le guide de construction et les mesures DAX sont dans [`powerbi/README.md`](powerbi/README.md) ; le fichier `.pbix` et les captures sont dans [`powerbi/`](powerbi/).

<!-- Décommenter une fois les captures enregistrées dans powerbi/captures/ :
![Synthèse](powerbi/captures/01_synthese.png)
![Pipeline](powerbi/captures/02_pipeline.png)
![Qualité des données](powerbi/captures/03_qualite.png)
-->

Valeurs de référence, calculées sur les CSV, pour contrôler le dashboard :

| KPI | Définition | Valeur |
|---|---|---|
| CA réalisé | somme de `close_value` des ventes *Won* | 10 005 534 € |
| Ventes gagnées | nombre d'opportunités *Won* | 4 238 |
| Panier moyen | CA / ventes gagnées | 2 361 € |
| Taux de conversion | Won / (Won + Lost) | 63,2 % |
| Cycle de vente moyen | `close_date - engage_date`, ventes closes | 48 jours |
| Taux d'anomalie CRM | comptes manquants / total | 16,19 % |
| Opportunités à risque | *Engaging* depuis plus de 60 jours au 31/12/2017 | 1 532 sur 1 589 |

Clôtures du 1er mars au 31 décembre 2017. La devise (€) est une convention du projet : les CSV ne la précisent pas pour `close_value`.

## Module C — Assistant intelligent

- KPIs en tête de page, filtrables par période et région.
- Boutons de questions rapides et saisie libre en français.
- Thèmes : secteurs, classement des commerciaux, produits, évolution mensuelle, pipeline, opportunités à relancer, KPIs globaux.
- Opportunités à relancer (US06) : *Engaging* depuis plus de 60 jours (seuil modifiable dans la question), regroupées par commercial, liste complète téléchargeable en CSV.
- Filtres compris dans la question : région, commercial, secteur, produit, mois, trimestre, « N derniers mois », « top N ».
- Sous chaque réponse : le tableau et le code Pandas du calcul.
- Les termes non reconnus sont signalés.

Exemples : « top 5 des commerciaux par taux de conversion au T4 », « CA par secteur dans la région West », « opportunités à risque depuis plus de 90 jours ».

L'assistant fonctionne **par règles** (reconnaissance de mots-clés), sans modèle de langage ni service externe : aucune donnée ne sort du poste et les chiffres viennent toujours d'un calcul.

### Quelques résultats

- Premier secteur : Commerce de détail, 1 867 528 € (18,7 % du CA).
- Premier commercial en CA : Darcel Schlecht, 1 153 214 €. Meilleur taux de conversion : Hayden Neloms, 70,4 %.
- Produit le plus vendu : GTX Basic (915 ventes). Premier en CA : GTX Pro (3 510 578 €).
- À relancer : 1 532 opportunités en *Engaging* depuis plus de 60 jours, dont 1 051 sans compte client ; Vicki Laflamme est la plus concernée (102).

## Limites

- Aucune donnée de coût : la rentabilité est approchée par le CA et le montant moyen par vente, pas par la marge.
- L'assistant ne croise pas deux axes d'analyse (par exemple produit × secteur) et ne fait pas de prévision.
- Le jeu de données s'arrête au 31/12/2017 : l'ancienneté des opportunités est mesurée à cette date, pas à la date du jour.
