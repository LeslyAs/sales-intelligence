# Rapport de Qualité des Données — CRM NovaCloud

## Résumé des règles de validation appliquées

| Règle | Lignes concernées | % du total |
|---|---|---|
| Opportunité sans compte client | 1 425 | 16,19 % |
| Montant de vente négatif | 0 | 0 % |
| Date de clôture antérieure à la date d'engagement | 0 | 0 % |
| Compte client en doublon | 0 | 0 % |

**Conclusion générale** : le jeu de données est globalement fiable sur
les aspects de cohérence des montants et des dates. Une seule anomalie
significative a été identifiée et mérite une analyse approfondie.

## Analyse approfondie — Opportunités sans compte client

### Répartition par étape du pipeline

| Étape | Nombre de lignes concernées |
|---|---|
| Engaging | 1 088 |
| Prospecting | 337 |
| Won | 0 |
| Lost | 0 |

**Interprétation** : aucune opportunité clôturée (Won ou Lost) ne présente
de compte client manquant. Cela indique que l'absence de compte n'est
**pas une erreur de saisie aléatoire**, mais reflète un processus métier
cohérent : le CRM permet de créer et faire progresser une opportunité
en phase de prospection avant l'identification définitive du client,
l'association du compte devenant obligatoire uniquement à la clôture.

### Répartition par commercial (top 5)

| Commercial | Nombre de lignes concernées |
|---|---|
| Darcel Schlecht | 134 |
| Vicki Laflamme | 77 |
| Anna Snelling | 69 |
| Versie Hillebrand | 69 |
| Kary Hendrixson | 66 |

**Interprétation** : Darcel Schlecht présente un volume nettement supérieur
aux autres commerciaux. Une analyse complémentaire serait nécessaire pour
déterminer si ce volume est proportionnel à son activité totale, ou s'il
traduit une pratique individuelle différente (ex : création d'opportunités
plus en amont dans le cycle de prospection).

## Recommandation

Cette anomalie ne nécessite **pas de correction corrective immédiate**,
le processus actuel étant cohérent avec le fonctionnement du CRM.
Il est en revanche recommandé de mettre en place une **alerte automatique**
pour les opportunités restant plus de 30 jours en statut *Engaging* sans
compte client identifié, afin d'éviter qu'une opportunité avancée ne reste
bloquée faute d'identification du client.