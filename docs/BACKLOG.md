#  Backlog Produit — Sales Intelligence

| ID | User Story | Priorité |
|---|---|---|
| US01 | En tant que directrice commerciale, je veux visualiser le CA réalisé par mois afin de suivre la performance globale de l'équipe. | Must |
| US02 | En tant que directrice commerciale, je veux visualiser le taux de conversion global et par commercial afin d'identifier les équipes les plus performantes. | Must |
| US03 | En tant que directrice commerciale, je veux voir la répartition des opportunités par étape (Prospecting/Engaging/Won/Lost) afin de comprendre l'état du pipeline. | Must |
| US04 | En tant qu'analyste Data, je veux un rapport des opportunités sans compte client associé afin de signaler cette anomalie aux équipes commerciales. | Must |
| US05 | En tant qu'analyste Data, je veux détecter les doublons de comptes clients afin de fiabiliser les futurs indicateurs par secteur. | Should |
| US06 | En tant que responsable d'équipe, je veux identifier les opportunités en *Engaging* depuis plus de 60 jours afin de relancer les commerciaux concernés. | Should |
| US07 | En tant que directrice commerciale, je veux poser une question en langage naturel sur un KPI (ex : "quel est le CA par secteur ?") afin d'obtenir une réponse sans construire de rapport. | Should |
| US08 | En tant que directrice commerciale, je veux visualiser le cycle de vente moyen par produit afin d'identifier les produits les plus longs à vendre. | Could |
| US09 | En tant qu'administratrice, je veux exporter un rapport PDF du dashboard afin de le partager en comité de direction. | Won't (hors MVP) |

---

## Critères d'acceptation — US01 (exemple détaillé)

**User Story** : En tant que directrice commerciale, je veux visualiser
le CA réalisé par mois afin de suivre la performance globale de l'équipe.

**Critères d'acceptation :**
- Le CA affiché correspond uniquement aux opportunités avec `deal_stage = 'Won'`
- Le CA est calculé à partir de `close_value`, regroupé par mois de `close_date`
- Les opportunités sans `close_date` (encore en cours) ne sont PAS comptabilisées
- Un filtre temporel permet de sélectionner une période (ex: 6 derniers mois)
- La somme affichée correspond exactement à la somme vérifiable par une requête SQL de contrôle

## Critères d'acceptation — US04 (exemple détaillé)

**User Story** : En tant qu'analyste Data, je veux un rapport des
opportunités sans compte client associé afin de signaler cette anomalie.

**Critères d'acceptation :**
- Le rapport liste toutes les lignes où `account` est vide (NaN)
- Le rapport précise le nombre total de lignes concernées et le pourcentage
  par rapport au total des opportunités
- Le rapport indique si ces opportunités sont plutôt concentrées sur
  certains commerciaux ou certaines périodes
- Le résultat est reproductible : relancer le script donne exactement
  le même nombre de lignes détectées