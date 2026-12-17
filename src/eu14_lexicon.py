"""EU-14 food allergen definitions (Regulation (EU) No 1169/2011, Annex II) and hidden-derivative rules."""

from __future__ import annotations

# Canonical EU-14 allergen keys and display names
EU14_LABELS: dict[str, str] = {
    "gluten": "Cereals containing gluten",
    "crustaceans": "Crustaceans",
    "eggs": "Eggs",
    "fish": "Fish",
    "peanuts": "Peanuts",
    "soybeans": "Soybeans",
    "milk": "Milk",
    "tree_nuts": "Tree nuts",
    "celery": "Celery",
    "mustard": "Mustard",
    "sesame": "Sesame seeds",
    "sulphites": "Sulphur dioxide and sulphites",
    "lupin": "Lupin",
    "molluscs": "Molluscs",
}

# Mapping from Open Food Facts allergens_tags / traces_tags to canonical EU-14 keys
OFF_TAG_TO_EU14: dict[str, str] = {
    "en:gluten": "gluten",
    "en:wheat": "gluten",
    "en:rye": "gluten",
    "en:barley": "gluten",
    "en:oats": "gluten",
    "en:spelt": "gluten",
    "en:crustaceans": "crustaceans",
    "en:eggs": "eggs",
    "en:fish": "fish",
    "en:peanuts": "peanuts",
    "en:soybeans": "soybeans",
    "en:soy": "soybeans",
    "en:milk": "milk",
    "en:nuts": "tree_nuts",
    "en:almonds": "tree_nuts",
    "en:hazelnuts": "tree_nuts",
    "en:walnuts": "tree_nuts",
    "en:cashew-nuts": "tree_nuts",
    "en:pecan-nuts": "tree_nuts",
    "en:brazil-nuts": "tree_nuts",
    "en:pistachio-nuts": "tree_nuts",
    "en:macadamia-nuts": "tree_nuts",
    "en:celery": "celery",
    "en:mustard": "mustard",
    "en:sesame-seeds": "sesame",
    "en:sulphur-dioxide-and-sulphites": "sulphites",
    "en:lupin": "lupin",
    "en:molluscs": "molluscs",
}

# Structured EU-14 terms: direct names + common hidden derivatives and E-numbers
EU14_TERMS: dict[str, list[str]] = {
    "gluten": [
        "gluten", "wheat", "barley", "rye", "oats", "oat", "spelt", "kamut", "khorasan",
        "durum", "semolina", "couscous", "bulgur", "farro", "einkorn", "emmer", "triticale",
        "seitan", "malt extract", "barley malt", "wheat flour", "wheat starch", "wheat bran",
        "wheat germ", "bread crumbs", "breadcrumbs",
    ],
    "crustaceans": [
        "crustacean", "crustaceans", "shrimp", "shrimps", "prawn", "prawns", "crab",
        "lobster", "crayfish", "langoustine", "krill", "scampi",
    ],
    "eggs": [
        "egg", "eggs", "egg yolk", "egg white", "whole egg", "egg powder", "dried egg",
        "albumin", "albumen", "ovalbumin", "ovomucoid", "livetin", "lysozyme", "e1105",
        "mayonnaise", "meringue",
    ],
    "fish": [
        "fish", "cod", "salmon", "tuna", "haddock", "mackerel", "sardine", "sardines",
        "anchovy", "anchovies", "herring", "trout", "pollock", "halibut", "plaice",
        "hake", "tilapia", "pangasius", "isinglass", "surimi", "fish sauce", "fish oil",
        "worcestershire sauce",
    ],
    "peanuts": [
        "peanut", "peanuts", "groundnut", "groundnuts", "arachis", "arachis oil",
        "monkey nut", "monkey nuts", "peanut butter", "peanut flour",
    ],
    "soybeans": [
        "soy", "soya", "soybean", "soybeans", "soya bean", "soya beans", "soy lecithin",
        "soya lecithin", "tofu", "tempeh", "edamame", "miso", "tamari", "soy protein",
        "soya protein", "soy sauce", "soya sauce", "soy flour", "soya flour",
        "hydrolysed soy protein", "hydrolyzed soy protein",
    ],
    "milk": [
        "milk", "skimmed milk", "whole milk", "milk powder", "milk fat", "milk solids",
        "milk protein", "lactose", "casein", "caseinate", "sodium caseinate",
        "calcium caseinate", "whey", "whey powder", "whey protein", "butter",
        "buttermilk", "butterfat", "butter oil", "ghee", "cream", "double cream",
        "single cream", "sour cream", "cheese", "cheddar", "mozzarella", "parmesan",
        "pecorino", "mascarpone", "ricotta", "paneer", "yogurt", "yoghurt", "curd",
        "kefir", "condensed milk", "evaporated milk", "lactalbumin", "lactoglobulin",
    ],
    "tree_nuts": [
        "almond", "almonds", "hazelnut", "hazelnuts", "walnut", "walnuts", "cashew",
        "cashews", "pecan", "pecans", "brazil nut", "brazil nuts", "pistachio",
        "pistachios", "macadamia", "queensland nut", "marzipan", "praline", "gianduja",
        "frangipane", "nut paste", "tree nut", "tree nuts",
    ],
    "celery": [
        "celery", "celeriac", "celery salt", "celery seed", "celery powder",
        "celery extract", "celery leaf",
    ],
    "mustard": [
        "mustard", "mustard seed", "mustard seeds", "mustard flour", "mustard powder",
        "dijon mustard", "sinapis",
    ],
    "sesame": [
        "sesame", "sesame seed", "sesame seeds", "sesame oil", "sesame paste",
        "tahini", "halva", "halvah", "gomashio", "benne",
    ],
    "sulphites": [
        "sulphite", "sulphites", "sulfite", "sulfites", "sulphur dioxide",
        "sulfur dioxide", "sodium metabisulphite", "sodium metabisulfite",
        "potassium metabisulphite", "potassium metabisulfite", "sodium sulphite",
        "sodium sulfite", "sodium bisulphite", "sodium bisulfite",
        "e220", "e221", "e222", "e223", "e224", "e225", "e226", "e227", "e228",
    ],
    "lupin": [
        "lupin", "lupine", "lupin flour", "lupin seed", "lupin seeds", "lupin protein",
    ],
    "molluscs": [
        "mollusc", "molluscs", "mollusk", "mollusks", "squid", "calamari", "octopus",
        "mussel", "mussels", "oyster", "oysters", "clam", "clams", "scallop", "scallops",
        "snail", "snails", "cockle", "cockles", "whelk", "cuttlefish", "oyster sauce",
    ],
}

# Known non-allergenic phrases / false-positive traps to mask before scanning
FALSE_POSITIVE_PHRASES: dict[str, list[str]] = {
    "gluten": [
        "gluten-free", "gluten free", "free from gluten", "without gluten",
        "sans gluten", "ohne gluten",
        "buckwheat", "wheat-free", "wheat free",
    ],
    "milk": [
        "dairy-free", "dairy free", "milk-free", "milk free", "lactose-free", "lactose free",
        "cocoa butter", "cacao butter", "shea butter", "peanut butter", "almond butter",
        "cashew butter", "hazelnut butter", "coconut butter", "apple butter",
        "butternut", "butternut squash",
        "coconut milk", "oat milk", "soy milk", "soya milk", "almond milk", "rice milk",
        "hemp milk", "pea milk", "cashew milk",
        "coconut cream", "cream of tartar", "ice cream flavour", "lactate", "lactic acid",
        "sodium stearoyl lactylate", "calcium stearoyl lactylate",
        "yogurt cultures", "yoghurt cultures", "yogurt culture", "yoghurt culture",
        "live yogurt cultures", "live yoghurt cultures",
        "yogurt ferments", "yoghurt ferments", "yogurt ferment", "yoghurt ferment",
    ],
    "eggs": [
        "egg-free", "egg free", "without egg", "eggplant", "nutmeg",
        "bovine alimentary albumin", "bovine albumin",
    ],
    "peanuts": [
        "peanut-free", "peanut free", "free from peanuts",
    ],
    "tree_nuts": [
        "nut-free", "nut free", "coconut", "nutmeg", "butternut", "water chestnut",
        "shea nut", "sheanut", "tiger nut",
    ],
    "soybeans": [
        "soy-free", "soy free", "soya-free", "soya free",
    ],
    "sesame": [
        "sesame-free", "sesame free",
    ],
    "sulphites": [
        "sulphite-free", "sulphite free", "sulfite-free", "sulfite free",
        "no added sulphites", "no added sulfites",
        "sulphite ammonia caramel", "sulfite ammonia caramel",
        "ammonium sulphite caramel", "ammonium sulfite caramel",
    ],
}

# Basic non-vegetarian / non-vegan animal-derived ingredient keywords
NON_VEGETARIAN_TERMS: list[str] = [
    "beef", "pork", "chicken", "turkey", "duck", "lamb", "mutton", "veal", "venison",
    "bacon", "ham", "sausage", "salami", "pepperoni", "chorizo", "pancetta", "lard",
    "tallow", "suet", "gelatin", "gelatine", "pork gelatin", "beef gelatin",
    "meat", "poultry", "rennet", "carmine", "cochineal", "e120", "isinglass", "bovine",
    "anchovy", "anchovies", "fish", "salmon", "tuna", "cod", "shrimp", "prawn",
    "crab", "lobster", "squid", "mussel", "oyster", "clam",
]

NON_VEGAN_EXTRA_TERMS: list[str] = [
    "honey", "beeswax", "e901", "shellac", "e904", "propolis", "royal jelly",
    "lanolin", "vitamin d3 (sheep",
]
