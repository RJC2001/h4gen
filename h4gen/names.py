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


_LEADERS = {
    "pl": ("Wódz Czerwonych", "Wódz Niebieskich", "Wódz Zielonych",
           "Wódz Pomarańczowych", "Wódz Fioletowych", "Wódz Turkusowych"),
    "en": ("Red Leader", "Blue Leader", "Green Leader",
           "Orange Leader", "Purple Leader", "Teal Leader"),
}


def leader_name(color: int, language: str = "pl") -> str:
    """Name of the only hero of a player; the map's script refers to it."""
    return _LEADERS.get(language, _LEADERS["en"])[color % 6]


def quest_barrier_texts(language: str, kind: str, amount: int = 0, what: int = 0) -> tuple:
    """``(title, quest, intro, waiting, offer)`` of a quest gate or guard."""
    pl = language == "pl"
    goods = ({1: "drewna", 2: "rudy"} if pl else {1: "wood", 2: "ore"}).get(what, "")
    if kind == "gold":
        return (("Myto", f"Przynieś {amount} sztuk złota.",
                 f"Strażnicy żądają myta: {amount} sztuk złota.",
                 "Bez zapłaty nikt tędy nie przejdzie.",
                 f"Masz {amount} sztuk złota. Zapłacić myto i przejść?") if pl else
                ("Toll", f"Bring {amount} gold.", f"The guards demand a toll of {amount} gold.",
                 "Nobody passes without paying.", f"You have {amount} gold. Pay the toll and pass?"))
    if kind == "goods":
        return (("Dostawa", f"Dostarcz surowiec: {amount} jednostek {goods}.",
                 f"Strażnicy budują fort i potrzebują {amount} jednostek {goods}.",
                 "Strażnicy wciąż czekają na dostawę.",
                 f"Oddać {amount} jednostek {goods} i przejść?") if pl else
                ("Delivery", f"Deliver {amount} {goods}.",
                 f"The guards are building a fort and need {amount} {goods}.",
                 "The guards are still waiting for the delivery.",
                 f"Hand over {amount} {goods} and pass?"))
    if kind == "level":
        return (("Próba doświadczenia", f"Wróć z bohaterem {amount} poziomu.",
                 f"Przejdzie tylko bohater, który osiągnął {amount} poziom.",
                 "Bohaterowi brak jeszcze doświadczenia.",
                 "Strażnicy uznają twoje doświadczenie. Przejść?") if pl else
                ("Trial of experience", f"Come back with a hero of level {amount}.",
                 f"Only a hero who has reached level {amount} may pass.",
                 "The hero still lacks experience.",
                 "The guards respect your experience. Pass?"))
    return (("Polowanie", "Pokonaj bandę, która grasuje w okolicy.",
             "Przejdzie tylko ten, kto rozbije bandę grasującą w okolicy.",
             "Banda wciąż grasuje w okolicy.",
             "Banda rozbita. Strażnicy przepuszczą cię z wdzięcznością. Przejść?") if pl else
            ("The hunt", "Defeat the band roaming nearby.",
             "Only the one who breaks the band roaming nearby may pass.",
             "The band is still roaming nearby.",
             "The band is broken. The grateful guards will let you through. Pass?"))


_MATERIALS = {
    "pl": ("sztuk złota", "drewna", "rudy", "kryształów", "siarki", "rtęci", "klejnotów"),
    "en": ("gold", "wood", "ore", "crystal", "sulfur", "mercury", "gems"),
}


def cost_text(language: str, price: dict[int, int]) -> str:
    """``{0: 16000, 4: 8}`` in words."""
    words = _MATERIALS.get(language, _MATERIALS["en"])
    parts = [f"{amount} {words[kind]}" for kind, amount in sorted(price.items()) if amount]
    return (" i " if language == "pl" else " and ").join(parts)


def dwelling_texts(language: str, creature: str, count: int, price: dict[int, int]) -> dict:
    cost = cost_text(language, price)
    if language == "pl":
        return {
            "title": f"Siedlisko: {creature}",
            "offer": f"{creature} ({count}) za {cost}. Nająć?",
            "poor": f"Nie stać cię. Cena: {cost}.",
            "empty": "Na razie nie ma tu nikogo do najęcia. Nowi przybędą w ciągu tygodnia.",
        }
    return {
        "title": f"Dwelling: {creature}",
        "offer": f"{creature} ({count}) for {cost}. Hire them?",
        "poor": f"You cannot afford it. Price: {cost}.",
        "empty": "There is nobody to hire for now. New ones will come within a week.",
    }


def shop_texts(language: str) -> dict:
    if language == "pl":
        return {"title": "Sklep z artefaktami", "poor": "Masz za mało złota.",
                "empty": "Półki są puste. Wszystko zostało sprzedane.",
                "offer": "Na sprzedaż: {name}. Cena: {price} sztuk złota. Kupić?"}
    return {"title": "Artifact shop", "poor": "You do not have enough gold.",
            "empty": "The shelves are empty. Everything has been sold.",
            "offer": "For sale: {name}. Price: {price} gold. Buy it?"}


def find_texts(language: str) -> dict:
    """Texts of Pandora's boxes, event spots and the band of a quest."""
    if language == "pl":
        return {
            "box": "Otwierasz puszkę Pandory. W środku czeka nagroda.",
            "spot": ("W zaroślach znajdujesz porzucony wóz kupca.",
                     "Pod kamieniem leży zakopana sakiewka.",
                     "Wdzięczny wędrowiec dzieli się z tobą zapasami."),
            "sea": "Fale wyrzuciły tu skrzynię.",
            "band": "Banda grasująca w okolicy została rozbita.",
        }
    return {
        "box": "You open Pandora's box. A reward waits inside.",
        "spot": ("You find a merchant's abandoned cart in the bushes.",
                 "A buried purse lies under a stone.",
                 "A grateful traveller shares supplies with you."),
        "sea": "The waves have brought a crate here.",
        "band": "The band roaming nearby has been broken.",
    }


def sign_text(language: str, town: str, rng) -> str:
    if language == "pl":
        return rng.choice((f"Droga do miasta {town}.", f"Do miasta {town} już niedaleko.",
                           f"Ziemie miasta {town}. Szanuj prawo."))
    return rng.choice((f"The road to {town}.", f"{town} is not far now.",
                       f"Lands of {town}. Respect the law."))


def danger_text(language: str, rng) -> str:
    if language == "pl":
        return rng.choice(("Zawróć, póki możesz.", "Tu kończy się bezpieczna droga.",
                           "Kto szedł dalej, ten nie wrócił."))
    return rng.choice(("Turn back while you can.", "The safe road ends here.",
                       "Those who went further did not return."))


def loss_text(language: str = "pl", single_hero: bool = False) -> str:
    if single_hero:
        return ("Śmierć lub uwięzienie twojego jedynego bohatera." if language == "pl" else
                "The death or capture of your only hero.")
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
