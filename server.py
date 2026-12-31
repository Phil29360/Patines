#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Atelier Patines — application de gestion de banque de produits et de recettes
de patines pour sculptures en terre (biscuit).

Aucune dépendance externe : bibliothèque standard Python uniquement.

Lancement :
    python3 server.py
puis ouvrir http://127.0.0.1:8080 dans un navigateur.
"""

import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "patines.db"
STATIC_DIR = BASE_DIR / "static"
PORT = 8080

# --------------------------------------------------------------------------
# Base de données
# --------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    category TEXT NOT NULL DEFAULT 'Autre',
    unit TEXT NOT NULL DEFAULT 'ml',
    description TEXT DEFAULT '',
    safety TEXT DEFAULT '',
    advice TEXT DEFAULT '',
    drying_minutes INTEGER DEFAULT 0,
    tags TEXT DEFAULT '',
    in_stock INTEGER NOT NULL DEFAULT 1,
    stock_quantity REAL
);

CREATE TABLE IF NOT EXISTS recipes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    effect TEXT DEFAULT '',
    description TEXT DEFAULT '',
    advice TEXT DEFAULT '',
    ingredients TEXT NOT NULL DEFAULT '[]',
    steps TEXT NOT NULL DEFAULT '[]',
    source TEXT NOT NULL DEFAULT 'custom',
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT
);
"""

SCHEMA_VERSION = "4"
APP_VERSION = "3.2"

CATEGORIES = ["Oxyde / Pigment", "Liant", "Diluant", "Additif", "Fixatif", "Argile / Engobe", "Autre"]

SEED_PRODUCTS = [
    {
        "name": "Oxyde de fer rouge",
        "category": "Oxyde / Pigment", "unit": "g",
        "description": "Colorant brun-rouge de base, chaud, translucide en jus. donne les tons fauves, rouilles et terres cuites.",
        "safety": "Poudre fine : porter un masque FFP3 à la pesée.",
        "advice": "En jus dilué 2 à 8 % sur biscuit, appliquer au pinceau large puis essuyer les reliefs.",
        "drying_minutes": 30, "tags": "fauve rouge rouille terre",
    },
    {
        "name": "Oxyde de fer noir",
        "category": "Oxyde / Pigment", "unit": "g",
        "description": "Colorant noir-brun profond, idéal pour les bringures, le masque et les zones d'ombre.",
        "safety": "Poudre fine : porter un masque FFP3 à la pesée.",
        "advice": "Diluer à 5-10 % pour les traits de bringure ; estomper à la brosse sèche pour adoucir les bords.",
        "drying_minutes": 30, "tags": "noir brun bringure ombre masque",
    },
    {
        "name": "Dioxyde de manganèse",
        "category": "Oxyde / Pigment", "unit": "g",
        "description": "Colorant brun-noir très couvrant, ton profond caractéristique des bringées foncées et du brun chocolat.",
        "safety": "Toxique par inhalation : masque FFP3 obligatoire, peser sous hotte ou dehors, ne pas dépasser 10-15 % du mélange.",
        "advice": "Jus à 5-10 % sur biscuit. Recuire à 980 °C pour fixer. Rendu velouté brun-noir.",
        "drying_minutes": 60, "tags": "noir brun bringure foncé",
    },
    {
        "name": "Ocre jaune",
        "category": "Oxyde / Pigment", "unit": "g",
        "description": "Pigment naturel jaune terreux, base des robes fauvées et sable.",
        "safety": "Quasi inoffensif, masque recommandé à la pesée.",
        "advice": "2 à 6 % en jus ou dans la cire pour la couleur de base fauve.",
        "drying_minutes": 30, "tags": "jaune fauve sable base",
    },
    {
        "name": "Terre de Sienne naturelle",
        "category": "Oxyde / Pigment", "unit": "g",
        "description": "Pigment brun-doré chaud, adoucit et enrichit les fauves.",
        "safety": "Masque recommandé à la pesée.",
        "advice": "1 à 5 % en addition à l'ocre jaune pour un fauve plus doré.",
        "drying_minutes": 30, "tags": "doré brun chaud fauve",
    },
    {
        "name": "Sienne brûlée",
        "category": "Oxyde / Pigment", "unit": "g",
        "description": "Pigment brun-rouge profond pour les ombres et le modelé.",
        "safety": "Masque recommandé à la pesée.",
        "advice": "À renforcer dans les plis, sous le ventre, autour des yeux.",
        "drying_minutes": 30, "tags": "brun ombre modelé",
    },
    {
        "name": "Carbonate de cuivre",
        "category": "Oxyde / Pigment", "unit": "g",
        "description": "Donne les verts (vert-de-gris) en cuisson, vert turquoise selon la base.",
        "safety": "Toxique : masque FFP3, gants, éviter toute dispersion.",
        "advice": "Jus à 4-8 % sur biscuit, recuire à 980-1000 °C.",
        "drying_minutes": 60, "tags": "vert verdigris",
    },
    {
        "name": "Cire microcristalline",
        "category": "Liant", "unit": "g",
        "description": "Liant de la patine à froid : fixe les pigments, donne un satiné profond et protège la pièce.",
        "safety": "Fondre au bain-marie, jamais en flamme directe ; aérer la pièce.",
        "advice": "Diluer au white spirit (environ 1 cire / 1 diluant en volume) pour une consistance de crème liquide. Lustrer au chiffon doux après séchage.",
        "drying_minutes": 30, "tags": "cire froid liant finition",
    },
    {
        "name": "White spirit",
        "category": "Diluant", "unit": "ml",
        "description": "Dilue la cire et permet le décapage d'une patine à froid qui déplaît.",
        "safety": "Inflammable, aérer, loin de toute flamme.",
        "advice": "Ajuster la consistance de la cire pigments ; sert aussi à effacer et recommencer.",
        "drying_minutes": 30, "tags": "diluant cire décapage",
    },
    {
        "name": "Eau",
        "category": "Diluant", "unit": "ml",
        "description": "Diluant des jus d'oxydes sur biscuit.",
        "safety": "—",
        "advice": "Le biscuit plus ou moins sec absorbe plus ou moins : humidifier légèrement la pièce pour un jus plus régulier.",
        "drying_minutes": 20, "tags": "diluant jus",
    },
    {
        "name": "Frit 3134",
        "category": "Additif", "unit": "g",
        "description": "Frit borique qui fluxe légèrement les oxydes : les fixe au tesson à la recuisson et donne un léger satiné.",
        "safety": "Poudre : masque à la pesée.",
        "advice": "1 à 3 % dans un jus d'oxyde destiné à être recuit.",
        "drying_minutes": 30, "tags": "flux fixatif cuisson",
    },
    {
        "name": "Gomme CMC",
        "category": "Additif", "unit": "g",
        "description": "Liant aqueux : suspend les oxydes dans le jus et améliore l'accroche sur biscuit.",
        "safety": "—",
        "advice": "0,5 à 2 % dans l'eau avant d'ajouter les oxydes ; laisser hydrater une nuit si possible.",
        "drying_minutes": 30, "tags": "liant accroche jus",
    },
    {
        "name": "Kaolin (argile blanche)",
        "category": "Argile / Engobe", "unit": "g",
        "description": "Argile blanche très fine : base des engobes et, décantée, des terres sigillées.",
        "safety": "Poudre : masque recommandé à la pesée (silice).",
        "advice": "Pour une sigillée : hydrater 24 h dans l'eau avec le défloculant, ne prélever que la couche moyenne, la plus fine.",
        "drying_minutes": 60, "tags": "argile blanche engobe sigillee kaolin",
    },
    {
        "name": "Carbonate de soude (défloculant)",
        "category": "Additif", "unit": "g",
        "description": "Défloculant : fluidifie le mélange argile/eau et permet la décantation de la sigillée.",
        "safety": "Irritant : éviter le contact avec les yeux, gants recommandés.",
        "advice": "1 à 2 % du mélange. Trop de défloculant rend la sigillée poudreuse après cuisson.",
        "drying_minutes": 30, "tags": "defloculant sigillee decantation fluide",
    },
    {
        "name": "Sulfate de cuivre",
        "category": "Additif", "unit": "g",
        "description": "Sel métallique pour l'enfumage : donne des verts et bleus-verts irréguliers sur la sigillée.",
        "safety": "Toxique : masque FFP3 et gants, enfumage à l'extérieur, se laver les mains après usage.",
        "advice": "6-8 % dans la sciure d'enfumage. Rendus variables selon l'humidité de la sciure.",
        "drying_minutes": 60, "tags": "enfumage vert bleu cuivre sulfate",
    },
    {
        "name": "Sulfate de fer",
        "category": "Additif", "unit": "g",
        "description": "Sel métallique pour l'enfumage : donne des oranges, rouilles et jaunes ambrés.",
        "safety": "Irritant : masque et gants à la manipulation.",
        "advice": "6-8 % dans la sciure d'enfumage, se marie bien avec le sulfate de cuivre.",
        "drying_minutes": 60, "tags": "enfumage orange rouille fer sulfate",
    },
    {
        "name": "Sel fin (chlorure de sodium)",
        "category": "Additif", "unit": "g",
        "description": "Sel pour l'enfumage : accentue les contrastes et module les couleurs des sels métalliques.",
        "safety": "—",
        "advice": "8-10 % dans la sciure d'enfumage.",
        "drying_minutes": 30, "tags": "enfumage sel chlorure",
    },
    {
        "name": "Sciure de bois fine",
        "category": "Autre", "unit": "g",
        "description": "Combustible de l'enfumage : la fumée dépose les noirs et les tons chauds sur la sigillée.",
        "safety": "Inflammable : enfumer dehors ou dans un local aéré, seau d'eau à portée de main.",
        "advice": "Sciure de feuillus (chêne, hêtre) tamisée, légèrement humidifiée pour une fumée lente et dense.",
        "drying_minutes": 0, "tags": "enfumage combustible fumee sciure",
    },
    {
        "name": "Gomme-laque",
        "category": "Fixatif", "unit": "ml",
        "description": "Vernis naturel de finition : fixe et donne un aspect ciré-brillant type terre cuite ancienne.",
        "safety": "Dilué à l'alcool : inflammable, aérer.",
        "advice": "En finition, couche fine au pinceau doux ou au chiffon, après patine sèche.",
        "drying_minutes": 60, "tags": "vernis finition fixatif",
    },
    {
        "name": "Feldspath potassique (Custer)",
        "category": "Additif", "unit": "g",
        "description": "Feldspath potassique : fondant principal des émaux haute température (cône 6-10), donne la vitrification et la brillance.",
        "safety": "Poudre contenant de la silice libre : masque FFP3 à la pesée.",
        "advice": "40 à 50 % d'un émail cône 6. Tamiser à 80 mesh avant usage.",
        "drying_minutes": 30, "tags": "feldspath custer email flux potasse",
    },
    {
        "name": "Silice 325 mesh",
        "category": "Additif", "unit": "g",
        "description": "Quartz très fin : verre de base des émaux, apporte dureté et brillance après cuisson.",
        "safety": "Silice libre très fine : masque FFP3 obligatoire à la pesée et au tamisage.",
        "advice": "15 à 30 % d'un émail. Toujours tamiser avant d'ajouter les colorants.",
        "drying_minutes": 30, "tags": "silice quartz email verre 325",
    },
    {
        "name": "Whiting (carbonate de calcium)",
        "category": "Additif", "unit": "g",
        "description": "Carbonate de calcium : fondant secondaire des émaux, durcit la surface et favorise les effets texturés.",
        "safety": "Poudre : masque recommandé à la pesée.",
        "advice": "5 à 20 % d'un émail. Trop de whiting rend l'émail mat et terne.",
        "drying_minutes": 30, "tags": "whiting calcium email fondant",
    },
    {
        "name": "Carbure de silice 180-240 mesh",
        "category": "Additif", "unit": "g",
        "description": "L'ingrédient clé des émaux cratère / Fat Lava : il se décompose à la cuisson en libérant du CO2, l'émail bout, gonfle et forme cratères et bulles éclatées.",
        "safety": "Poudre abrasive très fine : masque FFP3 obligatoire. Après cuisson, ébarber les cratères tranchants avec une pierre ponce et des gants.",
        "advice": "2 à 6 % du mélange, ajouté EN DERNIER au tamis. Toujours faire des carreaux d'essai (2 %, 4 %, 6 %) avant la pièce définitive. Pièce non alimentaire.",
        "drying_minutes": 60, "tags": "carbure silice cratere lave volcanique ecume fat lava",
    },
    {
        "name": "Dioxyde de titane",
        "category": "Oxyde / Pigment", "unit": "g",
        "description": "Opacifiant blanc-bleuté : donne les tons écume et les nuances laiteuses des émaux texturés.",
        "safety": "Poudre fine : masque recommandé à la pesée.",
        "advice": "5 à 12 % du mélange pour un effet écume opalescent. Plus il y en a, plus l'émail est blanc et opaque.",
        "drying_minutes": 30, "tags": "titane blanc opacifiant ecume",
    },
    {
        "name": "Carbonate de cobalt",
        "category": "Oxyde / Pigment", "unit": "g",
        "description": "Colorant bleu le plus puissant en cuisson : du bleu clair au bleu marine profond selon le dosage.",
        "safety": "Toxique : masque FFP3 et gants obligatoires à la pesée, ne jamais disperser la poudre.",
        "advice": "1 à 3 % pour un bleu franc, jusqu'à 4 % associé à l'oxyde de fer pour un bleu marine sombre.",
        "drying_minutes": 30, "tags": "cobalt bleu marine colorant",
    },
]

# Modèles de génération : rôle -> (catégorie ou mot-clé de recherche, pourcentage, unité, libellé)
GENERATOR_TEMPLATES = {
    "Patine fauve + bringures (à froid, cire)": {
        "description": "Robe fauve à la cire puis bringures foncées dans le sens du poil, pour biscuit.",
        "ingredients": [
            ("Liant", 62.0, "g", "Cire microcristalline (base de la patine)"),
            ("Diluant", 32.0, "ml", "White spirit (dilution de la cire)"),
            ("fauve", 4.5, "g", "Pigment fauve (ocre jaune / Sienne naturelle)"),
            ("chaud", 1.0, "g", "Pigment d'ombre chaud (Sienne brûlée)"),
            ("bringure", 0.5, "g", "Pigment de bringure (oxyde de fer noir ou manganèse)"),
        ],
        "steps": [
            "Fondre la cire au bain-marie, diluer au white spirit jusqu'à consistance de crème liquide, incorporer les pigments fauves.",
            ("Appliquer la couche fauve au pinceau large ou au chiffon sur toute la pièce.", 30),
            ("Essuyer les reliefs (dos, crâne, cuisses) au chiffon : la couleur reste dans les creux et modelé la pièce.", 30),
            ("Peindre les bringures avec la cire chargée en pigment foncé, au pinceau fin, en suivant le sens du poil (rayonnant de l'échine vers le ventre).", 20),
            ("Estomper immédiatement chaque trait à la brosse sèche pour flouter les bords.", 20),
            ("Lustrer au chiffon doux. Renouveler les couches si besoin.", 60),
        ],
    },
    "Jus d'oxyde bringé (recuisson)": {
        "description": "Bringures au jus de manganèse sur biscuit, fixées par une recuisson à 980 °C.",
        "ingredients": [
            ("Diluant", 93.0, "ml", "Eau"),
            ("bringure", 5.0, "g", "Pigment de bringure (dioxyde de manganèse ou oxyde de fer noir)"),
            ("flux", 1.5, "g", "Frit 3134 (fixation à la cuisson)"),
            ("liant", 0.5, "g", "Gomme CMC (accroche)"),
        ],
        "steps": [
            "Hydrater la gomme CMC dans l'eau (idéalement la veille), ajouter le pigment puis le frit.",
            ("Tracer les bringures au pinceau sur le biscuit nu, en suivant le sens du poil.", 30),
            ("Laisser sécher complètement la pièce.", 720),
            ("Recuire à 980-1000 °C pour fixer les oxydes au tesson.", 0),
        ],
    },
    "Jus fauve de base (recuisson)": {
        "description": "Fond fauve uniforme en jus d'oxydes, à recuire : sert de base avant les bringures au jus foncé.",
        "ingredients": [
            ("Diluant", 93.0, "ml", "Eau"),
            ("fauve", 4.0, "g", "Pigment fauve (oxyde de fer rouge / ocre jaune)"),
            ("chaud", 2.0, "g", "Pigment chaud (Sienne brûlée)"),
            ("liant", 1.0, "g", "Gomme CMC (accroche)"),
        ],
        "steps": [
            "Hydrater la gomme, ajouter les pigments, bien délayer.",
            ("Appliquer au pinceau large sur le biscuit humidifié, uniformément.", 30),
            ("Passer un chiffon humide sur les reliefs pour éclaircir les aspérités.", 30),
            ("Laisser sécher puis recuire à 980 °C. Les bringures au jus foncé s'appliquent ensuite par-dessus.", 720),
        ],
    },
    "Patine façon bronze à l'ancienne": {
        "description": "Superposition de lasures d'oxydes imitant le bronze ancien, finition cire.",
        "ingredients": [
            ("Diluant", 90.0, "ml", "Eau"),
            ("brun", 6.0, "g", "Pigment brun (Sienne brûlée / oxyde de fer rouge)"),
            ("vert", 2.0, "g", "Pigment vert (carbonate de cuivre, touches de vert-de-gris)"),
            ("liant", 1.0, "g", "Gomme CMC (accroche)"),
            ("Liant", 1.0, "g", "Cire microcristalline (finition)"),
        ],
        "steps": [
            ("Première lasure brun foncé sur toute la pièce, au pinceau large.", 120),
            ("Essuyer les reliefs au chiffon pour réserver les arêtes.", 60),
            ("Seconde lasure plus claire en insistant sur les creux, superposition qui donne la profondeur.", 120),
            ("Touches de vert-de-gris (carbonate de cuivre) dans les creux et les angles, en tampon.", 60),
            ("Finition : cire microcristalline appliquée au chiffon puis lustrée.", 60),
        ],
    },
    "Vert-de-gris (cuisson)": {
        "description": "Vert antique obtenu au jus de carbonate de cuivre, recuit.",
        "ingredients": [
            ("Diluant", 92.0, "ml", "Eau"),
            ("vert", 6.0, "g", "Pigment vert (carbonate de cuivre)"),
            ("flux", 1.5, "g", "Frit 3134 (fixation)"),
            ("liant", 0.5, "g", "Gomme CMC"),
        ],
        "steps": [
            "Mélanger pigment, frit et gomme hydratée.",
            ("Appliquer en insistant dans les creux, plus légèrement sur les reliefs.", 30),
            ("Sécher complet puis recuire à 980-1000 °C.", 720),
        ],
    },
    "Terre cuite à l'ancienne (finition gomme-laque)": {
        "description": "Finition chaleureuse de terre cuite patinée : lasure légère puis gomme-laque.",
        "ingredients": [
            ("Fixatif", 85.0, "ml", "Gomme-laque (finition)"),
            ("Diluant", 12.0, "ml", "White spirit ou alcool (dilution)"),
            ("rouge", 3.0, "g", "Pigment terre cuite (oxyde de fer rouge)"),
        ],
        "steps": [
            ("Lasure très légère d'oxyde de fer rouge à l'eau, sécher.", 60),
            ("Diluer la gomme-laque (2 volumes produit / 1 diluant), appliquer une couche fine au chiffon.", 60),
            ("Après séchage complet, seconde couche fine si un brillant plus soutenu est souhaité.", 60),
        ],
    },
    "Terre sigillée blanche (brillance)": {
        "description": "Sigillée blanche à décantation, appliquée sur terre dure puis lustrée : la brillance sans couverte.",
        "ingredients": [
            ("kaolin", 37.0, "g", "Kaolin (argile blanche)"),
            ("Diluant", 62.0, "ml", "Eau"),
            ("defloculant", 1.0, "g", "Carbonate de soude (défloculant)"),
        ],
        "steps": [
            ("Mélanger kaolin, eau et défloculant, laisser hydrater et reposer 24 h.", 1440),
            ("Prélever uniquement la couche moyenne (particules fines) à la poire ou au gobelet, jeter le fond sableux et l'eau claire du dessus.", 30),
            ("Appliquer 2 à 3 couches fines croisées au pinceau souple sur la terre dure (stade cuir), sans saturer.", 30),
            ("Lustrer à la cuillère, au galet ou au chiffon doux lorsque la surface est mat mais ferme.", 60),
            ("Laisser sécher complètement puis biscuire. La brillance ressort après le biscuit ; un enfumage ou une cire peut compléter.", 720),
        ],
    },
    "Terre sigillée colorée (fauve)": {
        "description": "Sigillée fauve au jus d'oxyde de fer : même principe que la blanche, teintée dans la masse.",
        "ingredients": [
            ("kaolin", 35.0, "g", "Kaolin (argile blanche)"),
            ("Diluant", 61.0, "ml", "Eau"),
            ("fauve", 3.0, "g", "Pigment fauve (oxyde de fer rouge / ocre jaune)"),
            ("defloculant", 1.0, "g", "Carbonate de soude (défloculant)"),
        ],
        "steps": [
            ("Mélanger kaolin, eau, pigment et défloculant, laisser reposer 24 h.", 1440),
            ("Prélever la couche moyenne après décantation.", 30),
            ("Appliquer 2 à 3 couches fines croisées sur la terre dure.", 30),
            ("Lustrer au galet ou au chiffon doux avant séchage complet.", 60),
            ("Séchage complet puis cuisson biscuit. Parfaite comme base avant un enfumage.", 720),
        ],
    },
    "Enfumage additivé (après sigillée)": {
        "description": "Mélange de sciure pour l'enfumage d'une pièce sigillée biscuitée : verts du cuivre, rouilles du fer, contrastes du sel.",
        "ingredients": [
            ("sciure", 80.0, "g", "Sciure de bois fine"),
            ("sulfate de cuivre", 6.0, "g", "Sulfate de cuivre"),
            ("sulfate de fer", 6.0, "g", "Sulfate de fer"),
            ("sel", 8.0, "g", "Sel fin (chlorure de sodium)"),
        ],
        "steps": [
            ("Mélanger soigneusement sciure et sels, humidifier légèrement (la sciure doit rester pulvérulente, non mouillée).", 30),
            ("Dans un conteneur métallique ou une brique percée (à l'extérieur), déposer une couche de mélange, poser la pièce, combler autour.", 30),
            ("Allumer par le dessus : la fumée doit couver lentement, pas de flamme franche. Laisser enfumer 1 à 3 h selon l'intensité souhaitée.", 180),
            ("Laisser refroidir, sortir la pièce, brosser légèrement les dépôts.", 60),
            ("Finition : cire microcristalline au chiffon pour nourrir et fixer les couleurs de fumée.", 60),
        ],
    },
    "Émail bleu volcanique — base marine (cône 6)": {
        "description": "Base bleu marine profonde et brillante, façon Vallauris « écume de mer » : première couche avant l'écume de lave.",
        "ingredients": [
            ("frit 3134", 23.0, "g", "Frit 3134"),
            ("feldspath", 41.0, "g", "Feldspath potassique (Custer)"),
            ("kaolin", 15.0, "g", "Kaolin (argile blanche)"),
            ("silice", 13.0, "g", "Silice 325 mesh"),
            ("whiting", 8.0, "g", "Whiting (carbonate de calcium)"),
            ("cobalt", 2.0, "g", "Carbonate de cobalt"),
            ("fer rouge", 3.0, "g", "Oxyde de fer rouge"),
        ],
        "steps": [
            "Tamiser ensemble tous les composants (80 mesh), puis ajouter carbonate de cobalt et oxyde de fer rouge, tamiser à nouveau. Délayer en eau jusqu'à densité 1,4 (crème liquide).",
            ("Appliquer 2 couches fines régulières par trempage ou pinceau souple sur le biscuit.", 30),
            ("Laisser sécher 12 à 24 h avant l'application de l'écume : la base doit être bien sèche pour supporter la couche épaisse qui suit.", 720),
        ],
    },
    "Écume de lave — cratère au carbure de silice (par-dessus)": {
        "description": "Couche épaisse qui bout et forme cratères et bulles éclatées, effet Fat Lava / écume de mer Vallauris, à recouvrir sur la base marine.",
        "ingredients": [
            ("frit 3134", 50.0, "g", "Frit 3134"),
            ("kaolin", 15.0, "g", "Kaolin (argile blanche)"),
            ("silice", 25.0, "g", "Silice 325 mesh"),
            ("titane", 10.0, "g", "Dioxyde de titane"),
            ("carbure", 5.0, "g", "Carbure de silice 180-240 mesh"),
            ("cuivre", 2.0, "g", "Carbonate de cuivre"),
        ],
        "steps": [
            "Tamiser frit, kaolin, silice et titane. Ajouter le carbonate de cuivre, puis incorporer le carbure de silice EN DERNIER, au tamis fin, sans écraser les grains. Densité 1,5 (plus épais que la base).",
            ("Appliquer EN COUCHE TRÈS ÉPAISSE (3-4 mm) uniquement sur les zones d'écume : à la louche, à la brosse dure ou en coulures par-dessus la base marine. C'est l'épaisseur qui fait bouillir l'émail.", 60),
            ("Séchage complet obligatoire avant cuisson : 24 h minimum (pièce épaisse, risque d'éclatement sinon).", 1440),
            ("Cuisson 1200-1230 °C (cône 6-7). Protéger le four : kiln wash sous la pièce, l'écume peut couler.", 0),
            ("Après cuisson : ébarber doucement les cratères tranchants à la pierre ponce avec des gants (points de SiC non fondus = coupants). Pièce non alimentaire.", 60),
        ],
    },
    "Bleu volcanique version terre cuite (basse température)": {
        "description": "Même effet écume de lave adapté à une cuisson faïence / terre cuite 1000-1050 °C : plus de carbure de silice et application encore plus épaisse.",
        "ingredients": [
            ("frit 3134", 55.0, "g", "Frit 3134"),
            ("kaolin", 12.0, "g", "Kaolin (argile blanche)"),
            ("silice", 28.0, "g", "Silice 325 mesh"),
            ("titane", 5.0, "g", "Dioxyde de titane"),
            ("carbure", 6.0, "g", "Carbure de silice 180-240 mesh"),
            ("cobalt", 3.0, "g", "Carbonate de cobalt"),
        ],
        "steps": [
            "Mélanger et tamiser tous les composants, carbure de silice ajouté en dernier. Densité 1,5.",
            ("Application en 2 temps : d'abord une couche fine de teinte sur toute la pièce, puis la couche écume très épaisse (4 mm) sur les volumes.", 60),
            ("Séchage 24 h minimum avant cuisson.", 1440),
            ("Cuisson 1000-1050 °C. À basse température il faut plus de SiC et plus d'épaisseur pour que l'effet cratère se déclenche.", 0),
            ("Ébarbage des cratères tranchants après cuisson, au greffon doux ou à la pierre ponce.", 60),
        ],
    },
    "Engobe blanc coloré (avant biscuit)": {
        "description": "Engobe simple appliqué sur terre dure avant le biscuit : fond clair pour recevoir ensuite jus d'oxydes et bringures.",
        "ingredients": [
            ("kaolin", 30.0, "g", "Kaolin (argile blanche)"),
            ("Diluant", 65.0, "ml", "Eau"),
            ("fauve", 5.0, "g", "Pigment (ocre jaune, oxyde de fer rouge, manganèse…)"),
        ],
        "steps": [
            ("Délayer le kaolin dans l'eau, ajouter le pigment, bien tamiser le mélange.", 30),
            ("Appliquer au pinceau large sur la terre dure (stade cuir), en 2 couches croisées fines.", 60),
            ("Laisser sécher complètement puis cuire le biscuit. Les jus d'oxydes et bringures s'appliquent ensuite sur l'engobe.", 720),
        ],
    },
}


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript(SCHEMA)
    # Migration légère : ajoute les colonnes d'inventaire si la base est ancienne.
    cols = {r[1] for r in conn.execute("PRAGMA table_info(products)")}
    if "in_stock" not in cols:
        conn.execute("ALTER TABLE products ADD COLUMN in_stock INTEGER NOT NULL DEFAULT 1")
    if "stock_quantity" not in cols:
        conn.execute("ALTER TABLE products ADD COLUMN stock_quantity REAL")
    row = conn.execute("SELECT value FROM meta WHERE key='schema_version'").fetchone()
    if row and row[0] == SCHEMA_VERSION:
        conn.commit()
        conn.close()
        return
    # Installation neuve ou migration : ajoute les produits de la banque de référence
    # sans toucher aux produits existants ni à ceux supprimés par l'utilisateur.
    for p in SEED_PRODUCTS:
        conn.execute(
            "INSERT OR IGNORE INTO products (name, category, unit, description, safety, advice, drying_minutes, tags) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (p["name"], p["category"], p["unit"], p["description"], p["safety"],
             p["advice"], p["drying_minutes"], p["tags"]),
        )
    # Ajoute les recettes exemples manquantes (par nom), sans dupliquer ni écraser.
    for name, tpl in GENERATOR_TEMPLATES.items():
        if conn.execute("SELECT 1 FROM recipes WHERE name=?", (name,)).fetchone():
            continue
        ingredients = [
            {"product_id": None, "name": label, "quantity": qty, "unit": unit, "note": ""}
            for (_, qty, unit, label) in tpl["ingredients"]
        ]
        steps = [{"text": s[0], "drying_minutes": s[1]} for s in tpl["steps"]]
        conn.execute(
            "INSERT INTO recipes (name, effect, description, advice, ingredients, steps, source) "
            "VALUES (?, ?, ?, ?, ?, ?, 'seed')",
            (name, name, tpl["description"], "", json.dumps(ingredients), json.dumps(steps)),
        )
    conn.execute(
        "INSERT OR REPLACE INTO meta (key, value) VALUES ('schema_version', ?)",
        (SCHEMA_VERSION,),
    )
    conn.commit()
    conn.close()


def find_product(conn, keyword, category=None):
    """Recherche un produit dans la banque par mot-clé puis catégorie."""
    query = "SELECT * FROM products WHERE (name LIKE ? OR tags LIKE ?)"
    params = [f"%{keyword}%", f"%{keyword}%"]
    if category:
        query += " AND category = ?"
        params.append(category)
    return conn.execute(query + " LIMIT 1", params).fetchone()


def generate_recipe(effect):
    tpl = GENERATOR_TEMPLATES.get(effect)
    if not tpl:
        return None
    conn = get_db()
    ingredients, missing = [], []
    for (key, qty, unit, label) in tpl["ingredients"]:
        if key in CATEGORIES:
            prod = find_product(conn, label.split("(")[0].strip().split()[0], category=key)
        else:
            prod = find_product(conn, key)
        if prod:
            ingredients.append({
                "product_id": prod["id"], "name": prod["name"],
                "quantity": qty, "unit": unit,
                "note": prod["advice"] if key not in CATEGORIES else "",
                "in_stock": bool(prod["in_stock"]),
            })
        else:
            ingredients.append({"product_id": None, "name": label, "quantity": qty,
                                "unit": unit, "note": ""})
            missing.append(label)
    conn.close()
    steps = [{"text": s[0], "drying_minutes": s[1]} for s in tpl["steps"]]
    return {
        "name": effect,
        "effect": effect,
        "description": tpl["description"],
        "advice": ("Produits manquants dans la banque : " + ", ".join(missing)) if missing else "",
        "ingredients": ingredients,
        "steps": steps,
        "source": "generated",
    }


# --------------------------------------------------------------------------
# Serveur HTTP
# --------------------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json_body(self):
        length = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(length) or b"{}")

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            path = "/index.html"
        if not path.startswith("/api/"):
            fpath = (STATIC_DIR / path.lstrip("/")).resolve()
            if not str(fpath).startswith(str(STATIC_DIR)) or not fpath.is_file():
                return self._send(404, {"error": "introuvable"})
            ctype = {"html": "text/html; charset=utf-8", "js": "text/javascript; charset=utf-8",
                     "css": "text/css; charset=utf-8"}.get(fpath.suffix.lstrip("."), "application/octet-stream")
            data = fpath.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            # Pas de cache : chaque mise à jour de l'application est chargée immédiatement.
            self.send_header("Cache-Control", "no-cache, no-store, must-revalidate")
            self.end_headers()
            self.wfile.write(data)
            return
        conn = get_db()
        try:
            if path == "/api/products":
                rows = conn.execute("SELECT * FROM products ORDER BY category, name").fetchall()
                return self._send(200, [dict(r) for r in rows])
            if path == "/api/categories":
                return self._send(200, CATEGORIES)
            if path == "/api/recipes":
                rows = conn.execute("SELECT * FROM recipes ORDER BY name").fetchall()
                out = []
                for r in rows:
                    d = dict(r)
                    d["ingredients"] = json.loads(d["ingredients"])
                    d["steps"] = json.loads(d["steps"])
                    out.append(d)
                return self._send(200, out)
            if path.startswith("/api/recipes/"):
                rid = int(path.rsplit("/", 1)[1])
                r = conn.execute("SELECT * FROM recipes WHERE id=?", (rid,)).fetchone()
                if not r:
                    return self._send(404, {"error": "recette introuvable"})
                d = dict(r)
                d["ingredients"] = json.loads(d["ingredients"])
                d["steps"] = json.loads(d["steps"])
                return self._send(200, d)
            if path == "/api/effects":
                return self._send(200, list(GENERATOR_TEMPLATES.keys()))
            if path == "/api/version":
                return self._send(200, {"version": APP_VERSION, "schema": SCHEMA_VERSION})
            return self._send(404, {"error": "route inconnue"})
        finally:
            conn.close()

    def do_POST(self):
        path = urlparse(self.path).path
        conn = get_db()
        try:
            if path == "/api/products":
                b = self._json_body()
                cur = conn.execute(
                    "INSERT INTO products (name, category, unit, description, safety, advice, drying_minutes, tags, in_stock, stock_quantity) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (b["name"], b.get("category", "Autre"), b.get("unit", "ml"),
                     b.get("description", ""), b.get("safety", ""), b.get("advice", ""),
                     int(b.get("drying_minutes", 0)), b.get("tags", ""),
                     1 if b.get("in_stock", True) else 0,
                     b.get("stock_quantity") if b.get("stock_quantity") not in (None, "") else None))
                conn.commit()
                return self._send(201, {"id": cur.lastrowid})
            if path == "/api/recipes":
                b = self._json_body()
                cur = conn.execute(
                    "INSERT INTO recipes (name, effect, description, advice, ingredients, steps, source) "
                    "VALUES (?, ?, ?, ?, ?, ?, 'custom')",
                    (b["name"], b.get("effect", ""), b.get("description", ""), b.get("advice", ""),
                     json.dumps(b.get("ingredients", []), ensure_ascii=False),
                     json.dumps(b.get("steps", []), ensure_ascii=False)))
                conn.commit()
                return self._send(201, {"id": cur.lastrowid})
            if path == "/api/generate":
                b = self._json_body()
                gen = generate_recipe(b.get("effect", ""))
                if gen is None:
                    return self._send(404, {"error": "type de patine inconnu"})
                if b.get("save"):
                    cur = conn.execute(
                        "INSERT INTO recipes (name, effect, description, advice, ingredients, steps, source) "
                        "VALUES (?, ?, ?, ?, ?, ?, 'generated')",
                        (gen["name"], gen["effect"], gen["description"], gen["advice"],
                         json.dumps(gen["ingredients"], ensure_ascii=False),
                         json.dumps(gen["steps"], ensure_ascii=False)))
                    conn.commit()
                    gen["id"] = cur.lastrowid
                return self._send(200, gen)
            return self._send(404, {"error": "route inconnue"})
        finally:
            conn.close()

    def do_PUT(self):
        path = urlparse(self.path).path
        conn = get_db()
        try:
            if path.startswith("/api/products/") and path.endswith("/stock"):
                pid = int(path.split("/")[3])
                b = self._json_body()
                conn.execute(
                    "UPDATE products SET in_stock=?, stock_quantity=? WHERE id=?",
                    (1 if b.get("in_stock", True) else 0,
                     b.get("stock_quantity") if b.get("stock_quantity") not in (None, "") else None,
                     pid))
                conn.commit()
                return self._send(200, {"ok": True})
            if path.startswith("/api/products/"):
                pid = int(path.rsplit("/", 1)[1])
                b = self._json_body()
                conn.execute(
                    "UPDATE products SET name=?, category=?, unit=?, description=?, safety=?, advice=?, drying_minutes=?, tags=?, in_stock=?, stock_quantity=? "
                    "WHERE id=?",
                    (b["name"], b.get("category", "Autre"), b.get("unit", "ml"),
                     b.get("description", ""), b.get("safety", ""), b.get("advice", ""),
                     int(b.get("drying_minutes", 0)), b.get("tags", ""),
                     1 if b.get("in_stock", True) else 0,
                     b.get("stock_quantity") if b.get("stock_quantity") not in (None, "") else None,
                     pid))
                conn.commit()
                return self._send(200, {"ok": True})
            if path.startswith("/api/recipes/"):
                rid = int(path.rsplit("/", 1)[1])
                b = self._json_body()
                conn.execute(
                    "UPDATE recipes SET name=?, effect=?, description=?, advice=?, ingredients=?, steps=? WHERE id=?",
                    (b["name"], b.get("effect", ""), b.get("description", ""), b.get("advice", ""),
                     json.dumps(b.get("ingredients", []), ensure_ascii=False),
                     json.dumps(b.get("steps", []), ensure_ascii=False), rid))
                conn.commit()
                return self._send(200, {"ok": True})
            return self._send(404, {"error": "route inconnue"})
        finally:
            conn.close()

    def do_DELETE(self):
        path = urlparse(self.path).path
        conn = get_db()
        try:
            if path.startswith("/api/products/"):
                conn.execute("DELETE FROM products WHERE id=?", (int(path.rsplit("/", 1)[1]),))
                conn.commit()
                return self._send(200, {"ok": True})
            if path.startswith("/api/recipes/"):
                conn.execute("DELETE FROM recipes WHERE id=?", (int(path.rsplit("/", 1)[1]),))
                conn.commit()
                return self._send(200, {"ok": True})
            return self._send(404, {"error": "route inconnue"})
        finally:
            conn.close()

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    init_db()
    print(f"Atelier Patines — http://127.0.0.1:{PORT}  (Ctrl+C pour arrêter)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
