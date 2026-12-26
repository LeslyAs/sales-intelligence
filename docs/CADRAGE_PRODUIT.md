#  Cadrage Produit — Sales Intelligence

## 1. Contexte métier

L'entreprise fictive **NovaCloud**, éditeur de logiciels SaaS B2B, dispose
d'un historique CRM contenant **8 800 opportunités commerciales**, gérées
par une équipe de **35 commerciaux** répartis en plusieurs bureaux régionaux,
auprès de **85 comptes clients** dans des secteurs variés (technologie,
médical...).

L'analyse exploratoire du jeu de données CRM révèle plusieurs constats :

- Le taux de conversion global (Won / (Won+Lost)) s'établit à **63 %**,
  mais varie potentiellement fortement selon les commerciaux, secteurs
  ou produits — information non consolidée aujourd'hui.
- **1 589 opportunités** sont actuellement en phase active (*Engaging*)
  et **500** en tout début de prospection, sans visibilité claire sur
  celles qui risquent de ne pas aboutir.
- **1 425 opportunités (16 %)** n'ont aucun compte client associé,
  une anomalie bloquant toute analyse fiable par secteur ou par client.
- La distribution des montants de vente est très asymétrique
  (moyenne 1 491 €, médiane 472 €), signe d'un petit nombre de très
  grosses ventes qui peuvent masquer la performance réelle du volume
  courant si on ne regarde que la moyenne.

**Problème à résoudre** : les responsables commerciaux n'ont aujourd'hui
aucun outil centralisé pour suivre ces indicateurs, identifier les
opportunités à risque, ni garantir la fiabilité des données sur
lesquelles ils basent leurs décisions.

## 2. Personas

| Persona | Besoin principal |
|---|---|
| **Directrice commerciale** *(persona principal du MVP)* | Comprendre les performances globales (CA, conversion, cycle de vente) pour piloter la stratégie |
| Responsable d'équipe régionale | Identifier les opportunités à risque dans son équipe |
| Commercial | Suivre ses propres clients et opportunités |
| Analyste Data | Garantir la fiabilité des indicateurs en contrôlant la qualité des données |

## 3. KPI définis

| KPI | Définition | Calcul |
|---|---|---|
| CA réalisé | Somme des ventes gagnées sur la période | `SUM(close_value) WHERE deal_stage = 'Won'` |
| Taux de conversion | Part des opportunités gagnées parmi les opportunités closes | `COUNT(Won) / COUNT(Won + Lost)` |
| Cycle de vente moyen | Durée moyenne entre engagement et clôture | `AVG(close_date - engage_date)` sur les deals clos |
| Opportunités à risque | Opportunités en *Engaging* depuis plus de 60 jours sans clôture | Filtre sur `engage_date` + statut |
| Taux d'anomalie CRM | Part des lignes présentant une donnée critique manquante | `COUNT(account manquant) / COUNT(total)` |

## 4. Modules du MVP

- **Module A** — Dashboard Power BI (synthèse KPI, pipeline par étape, qualité des données)
- **Module B** — Qualité des données (détection des 1 425 comptes manquants, doublons, incohérences de dates)
- **Module C** — Assistant IA (questions en langage naturel sur les KPI calculés)

## 5. Utilisateur principal du MVP

**La directrice commerciale**, car elle a le besoin le plus transverse
(vision globale) et représente le persona avec le pouvoir de décision
le plus direct sur l'adoption du produit.