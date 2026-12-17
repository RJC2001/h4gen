"""Name generation and small localized strings used inside generated maps."""

from __future__ import annotations

import random

FACTION_SYLLABLES = {
    "life": (["Haven", "Bright", "Golden", "White", "Sun", "Dawn", "Grace", "Aure"],
             ["ford", "shire", "vale", "keep", "hall", "reach", "crest", "haven"]),
    "order": (["Academy", "Silver", "Azure", "Star", "Lore", "Mystic", "Arcane", "Crystal"],
              ["spire", "tower", "hold", "gate", "arch", "haven", "realm", "keep"]),
    "death": (["Necro", "Shadow", "Bone", "Grave", "Dark", "Raven", "Grim", "Dusk"],
              ["moor", "fell", "crypt", "reach", "vale", "hollow", "keep", "barrow"]),
    "chaos": (["Ashen", "Flame", "Cinder", "Blood", "Wild", "Ember", "Storm", "Rift"],
              ["fire", "forge", "peak", "waste", "spire", "hold", "burn", "gate"]),
    "nature": (["Green", "Elder", "Moss", "Thorn", "Wild", "Fern", "Briar", "Oak"],
               ["wood", "grove", "glen", "hollow", "leaf", "brook", "dell", "copse"]),
    "might": (["Iron", "Stone", "War", "Grim", "Red", "Boulder", "Battle", "Storm"],
              ["hold", "keep", "fort", "crag", "peak", "march", "gate", "watch"]),
    # A random town may become any faction, so its name must fit them all.
    "random": (["River", "High", "North", "Old", "Fair", "Cold", "Long", "West",
                "East", "South", "Hill", "Lake"],
               ["ford", "stead", "bridge", "wick", "ton", "mere", "holm", "field",
                "port", "dale", "by", "cross"]),
}

TITLE_A = [
    "Lost", "Hidden", "Broken", "Silent", "Burning", "Frozen", "Forgotten",
    "Crimson", "Emerald", "Shattered", "Distant", "Ancient",
]
TITLE_B = [
    "Crown", "Valley", "Isles", "Dominion", "Realm", "Bastion", "Frontier",
    "Legacy", "Horizon", "Expanse", "Kingdom", "March",
]

TITLE_A_PL = [
    "Zaginiona", "Ukryta", "Złamana", "Cicha", "Płonąca", "Mroźna", "Zapomniana",
    "Krwawa", "Szmaragdowa", "Strzaskana", "Odległa", "Pradawna",
]
TITLE_B_PL = [
    "Korona", "Dolina", "Wyspy", "Domena", "Kraina", "Bastion", "Granica",
    "Spuścizna", "Horyzont", "Przestrzeń", "Królestwo", "Marchia",
]


def town_name(rng: random.Random, faction: str) -> str:
    first, second = FACTION_SYLLABLES.get(faction, FACTION_SYLLABLES["life"])
    name = rng.choice(first) + rng.choice(second)
    if rng.random() < 0.25:
        name += rng.choice(["", " Keep", " Reach", " Rest", " Gate"])
    return name


def seed_title(seed: int, language: str = "pl") -> str:
    rng = random.Random(seed ^ 0x7E47)
    if language == "pl":
        return f"{rng.choice(TITLE_A_PL)} {rng.choice(TITLE_B_PL)}"
    return f"The {rng.choice(TITLE_A)} {rng.choice(TITLE_B)}"


def victory_text(language: str = "pl") -> str:
    if language == "pl":
        return "Zdobycie wszystkich miast i pokonanie wrogich bohaterów."
    return "Capture all towns and defeat all enemy heroes."


def welcome_text(language: str = "pl") -> str:
    if language == "pl":
        return "Powodzenia!"
    return "Good luck!"


def loss_text(language: str = "pl") -> str:
    if language == "pl":
        return "Utrata wszystkich miast i bohaterów."
    return "Lose all your towns and heroes."


def arena_victory_text(language: str = "pl") -> str:
    if language == "pl":
        return "Pokonanie przeciwnika na arenie."
    return "Defeat your opponent in the arena."


def mission_texts(language: str = "pl") -> dict:
    """Short localized strings used by the one-time mission huts.

    The reward sentence depends on the single reward category, so a unit
    reward reads as creatures joining out of gratitude rather than as a person
    handing them over.
    """
    if language == "pl":
        return {
            "title": "Misja",
            "quest": "Pokonaj strażników w pobliżu tego miejsca.",
            "intro": "Mieszkańcy proszą o oczyszczenie okolicy ze strażników.",
            "waiting": "Strażnicy wciąż stoją na posterunku.",
            "guard": "Strażnicy tego miejsca zostali pokonani.",
            "final": "Mieszkańcy dziękują za pomoc.",
            "rewards": {
                "resources": ("Strażnicy zostali pokonani. W nagrodę "
                              "otrzymujesz surowce."),
                "artifact": ("Strażnicy zostali pokonani. W nagrodę "
                             "otrzymujesz artefakt."),
                "units": ("Strażnicy zostali pokonani. Wdzięczne stworzenia "
                          "dołączają do Twojej armii."),
                "experience": ("Strażnicy zostali pokonani. Zdobywasz "
                               "doświadczenie."),
            },
        }
    return {
        "title": "Mission",
        "quest": "Defeat the guardians near this place.",
        "intro": ("The inhabitants ask you to clear the guardians that have "
                  "taken over the surrounding area."),
        "waiting": "The guardians are still standing.",
        "guard": "The guardians of this place have been defeated.",
        "final": "The inhabitants thank you for your help.",
        "rewards": {
            "resources": ("The guardians are gone. Your reward is a supply "
                          "of resources."),
            "artifact": ("The guardians are gone. Your reward is an artifact."),
            "units": ("The guardians are gone. Grateful creatures join your "
                      "army."),
            "experience": ("The guardians are gone. You gain experience."),
        },
    }



def default_description(language: str = "pl") -> str:
    if language == "pl":
        return "Losowa mapa wygenerowana przez h4gen."
    return "A random map generated by h4gen."
