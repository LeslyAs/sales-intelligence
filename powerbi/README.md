# Module A — Dashboard Power BI

Ce dossier contient le dashboard (`sales_intelligence.pbix`) et ses captures (`captures/`).
Le guide ci-dessous permet de le construire pas à pas dans Power BI Desktop et de vérifier que chaque chiffre est juste.

## 1. Charger les données

**Accueil → Obtenir les données → Texte/CSV**, puis chargez les quatre fichiers de `data/` :
`sales_pipeline.csv`, `accounts.csv`, `products.csv`, `sales_teams.csv`.

## 2. Corriger les données (Power Query)

**Accueil → Transformer les données**, puis :

| Table | Colonne | Action |
|---|---|---|
| `sales_pipeline` | `product` | Remplacer les valeurs : `GTXPro` → `GTX Pro` (sinon 1 480 ventes perdent leur produit) |
| `sales_pipeline` | `engage_date`, `close_date` | Type : **Date** |
| `accounts` | `sector` | Remplacer les valeurs : `technolgy` → `technology` |

**Fermer et appliquer.**

## 3. Relier les tables (vue Modèle)

Glissez chaque colonne vers la colonne du même nom (relation *plusieurs à un*, de `sales_pipeline` vers la table de référence) :

- `sales_pipeline[account]` → `accounts[account]`
- `sales_pipeline[product]` → `products[product]`
- `sales_pipeline[sales_agent]` → `sales_teams[sales_agent]`

## 4. Mesures DAX

Sur la table `sales_pipeline` : **Nouvelle mesure**, puis collez chaque formule.

```dax
CA réalisé =
CALCULATE ( SUM ( sales_pipeline[close_value] ), sales_pipeline[deal_stage] = "Won" )

Ventes gagnées =
CALCULATE ( COUNTROWS ( sales_pipeline ), sales_pipeline[deal_stage] = "Won" )

Panier moyen =
DIVIDE ( [CA réalisé], [Ventes gagnées] )

Taux de conversion =
DIVIDE (
    [Ventes gagnées],
    CALCULATE ( COUNTROWS ( sales_pipeline ), sales_pipeline[deal_stage] IN { "Won", "Lost" } )
)

Cycle de vente moyen (jours) =
AVERAGEX (
    FILTER ( sales_pipeline, sales_pipeline[deal_stage] IN { "Won", "Lost" } ),
    DATEDIFF ( sales_pipeline[engage_date], sales_pipeline[close_date], DAY )
)

Taux d'anomalie CRM =
DIVIDE (
    COUNTROWS ( FILTER ( sales_pipeline, sales_pipeline[account] = BLANK () ) ),
    COUNTROWS ( sales_pipeline )
)

Opportunités à risque =
COUNTROWS (
    FILTER (
        sales_pipeline,
        sales_pipeline[deal_stage] = "Engaging"
            && DATEDIFF ( sales_pipeline[engage_date], DATE ( 2017, 12, 31 ), DAY ) > 60
    )
)
```

Formats conseillés : `CA réalisé` et `Panier moyen` en devise (€, 0 décimale) ; `Taux de conversion` et `Taux d'anomalie CRM` en pourcentage (1 décimale).

## 5. Les trois pages

| Page | Visuels |
|---|---|
| **Synthèse** | 4 cartes : CA réalisé, Panier moyen, Ventes gagnées, Taux de conversion · courbe *CA réalisé* par mois de `close_date` · segments : région (`sales_teams[regional_office]`) et période |
| **Pipeline** | histogramme du nombre d'opportunités par `deal_stage` (ordre : Prospecting, Engaging, Won, Lost) · carte *Opportunités à risque* · tableau des commerciaux avec *Taux de conversion* |
| **Qualité des données** | carte *Taux d'anomalie CRM* · histogramme des opportunités sans compte par `deal_stage` (filtre : `account` vide) |

## 6. Contrôler les chiffres

Sans aucun filtre, le dashboard doit afficher exactement ces valeurs (calculées en Python sur les mêmes CSV, vérifiées par `tests/test_app.py`) :

| Mesure | Valeur attendue |
|---|---|
| CA réalisé | 10 005 534 € |
| Ventes gagnées | 4 238 |
| Panier moyen | 2 361 € |
| Taux de conversion | 63,2 % |
| Cycle de vente moyen | 48 jours |
| Taux d'anomalie CRM | 16,2 % |
| Opportunités à risque | 1 532 |
| Opportunités par étape | Prospecting 500 · Engaging 1 589 · Won 4 238 · Lost 2 473 |

Un écart sur le CA par produit signifie en général que l'étape 2 (`GTXPro` → `GTX Pro`) a été oubliée.

## 7. Captures

Enregistrez une capture PNG par page dans `captures/` :
`01_synthese.png`, `02_pipeline.png`, `03_qualite.png`.
Elles s'affichent alors dans le README principal du projet.
