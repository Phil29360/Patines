# 🏺 Atelier Patines

Application de gestion de **banque de produits** et de **recettes de patines** pour
sculptures en terre biscuitée (première cuisson).

Fonctionne **100 % hors ligne**, sans installation de paquet : Python (bibliothèque
standard uniquement) + SQLite.

## Lancement

```bash
python3 server.py
```

Puis ouvrir **http://127.0.0.1:8080** dans un navigateur.

La base `patines.db` est créée automatiquement au premier lancement, pré-remplie
avec **73 produits** (banque de référence + inventaire complet de l'atelier, avec
les conditionnements réels en stock) et **17 recettes** (patines et émaux, toutes
modifiables ou supprimables). Catégories : oxydes, liants, diluants, additifs,
fixatifs, argiles/engobes, **émail/couverte**, **peinture/acrylique**, autres.
Les produits de référence absents de l'inventaire de l'atelier sont marqués
**épuisés** et remontent automatiquement dans l'onglet Courses.
Recettes construites sur le stock de l'atelier : lasure à la gomme arabique,
cire pigmentée aux terres, effet fer rouillé (Métalis + Oxyrouille),
sigillée teintée à l'ocre.
Les mises à jour ajoutent automatiquement les nouveaux produits et
recettes de référence, sans jamais toucher à vos données personnelles.

## Fonctionnalités

### 📖 Recettes
- Chaque recette est exprimée **pour 100 ml**, avec le **pourcentage** de chaque
  ingrédient (recalculé automatiquement, affiché avec une barre visuelle).
- Étapes d'application numérotées avec **temps de séchage** après chaque couche.
- Création, modification, suppression, recherche.
- Les ingrédients pointent vers la banque de produits (ou restent « libres »).

### 🧪 Banque de produits
- **Fiche d'inventaire imprimable** (🖨️) et exportable (⬇️) : toutes les références classées
  par catégorie, avec le stock en **ml et L** pour les liquides, **g et kg** pour les poudres,
  et des colonnes vides « Quantité relevée » / « Observations » pour le comptage physique.
- Ajout, modification, suppression de vos propres produits : pigments, oxydes,
  liants (cire, gomme CMC), diluants, fixatifs…
- Chaque produit comporte : catégorie, unité (ml/g), description,
  **précautions de sécurité**, **conseils d'application** et **temps de séchage**,
  plus des mots-clés utilisés par le générateur.

### 🛒 Liste de courses
- Chaque produit porte un **état d'inventaire** : en stock (avec quantité optionnelle) ou épuisé.
- L'onglet **Courses** rassemble automatiquement les produits épuisés : après un achat,
  indiquez la quantité et cliquez sur « ✓ Acheté » pour remettre le produit en stock.
- Impression de la liste avec une colonne « Qté achetée » à remplir à la main.
- Le générateur signale par un badge les ingrédients épuisés d'une recette.

### 🌋 Émaux haute température (cône 6) — effet volcanique
- Trois recettes façon Vallauris « écume de mer » / Fat Lava : **base bleu marine**
  (cobalt + fer, cône 6), **écume de lave au carbure de silice** (cratères et bulles
  éclatées, à recouvrir sur la base) et **version terre cuite** (1000-1050 °C).
- Conseils intégrés : application en couche très épaisse (3-4 mm), séchage 24 h avant
  cuisson, kiln wash, ébarbage des cratères tranchants, pièce non alimentaire,
  carreaux d'essai recommandés (2 %, 4 %, 6 % de SiC).

### ✨ Générateur de recettes
- Choisissez un type de patine (fauve + bringures, jus d'oxyde bringé,
  façon bronze, vert-de-gris, terre cuite à l'ancienne…) : l'application construit
  une recette pour 100 ml à partir **des produits réellement présents dans votre
  banque**, signale les produits manquants, et détaille les étapes avec les temps
  de séchage.
- Aperçu avant enregistrement, ou génération + enregistrement direct.

## Recettes incluses (exemples)

| Recette | Usage |
|---|---|
| Patine fauve + bringures (à froid, cire) | robe fauve puis bringures dans le sens du poil |
| Jus d'oxyde bringé (recuisson) | bringures au manganèse fixées à 980 °C |
| Jus fauve de base (recuisson) | fond fauve avant les bringures |
| Patine façon bronze à l'ancienne | superposition de lasures d'oxydes |
| Vert-de-gris (cuisson) | vert antique au carbonate de cuivre |
| Terre cuite à l'ancienne | finition gomme-laque |

## ⚠️ Sécurité

Les oxydes et pigments (manganèse, cuivre, fer) sont des poudres fines parfois
toxiques : porter un masque FFP3 à la pesée, travailler dans un espace aéré, et
ne jamais utiliser une pièce patinée (sans couverte alimentaire) en contact
alimentaire. L'application rappelle les précautions de chaque produit.

## Structure

```
patines/
├── server.py        # serveur HTTP + API + base SQLite (stdlib uniquement)
├── static/
│   ├── index.html   # interface
│   ├── app.js       # logique front-end
│   └── style.css
└── patines.db       # base de données (créée au 1er lancement)
```
