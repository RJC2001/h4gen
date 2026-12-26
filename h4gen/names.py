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
    if kind == "wealth":               # a gate only looks into the purse
        return (("Brama bogaczy", f"Wróć, mając przy sobie {amount} sztuk złota.",
                 f"Przejdzie tylko ten, kto ma co najmniej {amount} sztuk złota. "
                 "Nikt mu ich nie odbierze.",
                 "Twój skarbiec jest zbyt pusty, by tędy przejść.",
                 "Strażnicy uznają twoje bogactwo. Przejść?") if pl else
                ("Gate of the wealthy", f"Come back owning {amount} gold.",
                 f"Only those who own at least {amount} gold may pass. Nobody will take it from them.",
                 "Your treasury is too empty to pass here.",
                 "The guards respect your wealth. Pass?"))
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


def dwelling_texts(language: str, creature: str, count: int, price: dict[int, int],
                   days: int = 7) -> dict:
    cost = cost_text(language, price)
    if language == "pl":
        return {
            "title": f"Siedlisko: {creature}",
            "offer": f"{creature} ({count}) za {cost}. Nająć?",
            "poor": f"Nie stać cię. Cena: {cost}.",
            "empty": f"Na razie nie ma tu nikogo do najęcia. Następni przychodzą {days} dni po zakupie.",
        }
    return {
        "title": f"Dwelling: {creature}",
        "offer": f"{creature} ({count}) for {cost}. Hire them?",
        "poor": f"You cannot afford it. Price: {cost}.",
        "empty": f"There is nobody to hire for now. The next come {days} days after a purchase.",
    }


def training_texts(language: str, price: int, experience: int) -> dict:
    cost = cost_text(language, {0: price})
    if language == "pl":
        return {"title": "Szkolenie",
                "offer": f"Szkolenie bohatera: {experience} punktów doświadczenia za {cost}. Zapłacić?",
                "poor": f"Nie stać cię. Cena: {cost}.", "nobody": "Szkolić można tylko bohatera.",
                "empty": "Na razie nie ma tu szkoleń. Następne będzie 7 dni po poprzednim."}
    return {"title": "Training",
            "offer": f"Training for the hero: {experience} experience for {cost}. Pay?",
            "poor": f"You cannot afford it. Price: {cost}.", "nobody": "Only a hero can be trained.",
            "empty": "There is no training for now. The next comes 7 days after the last."}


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


def mission_texts(language: str, guard: str, count: int, category: str) -> dict:
    """Texts of a mission hut with its guards inside."""
    if language == "pl":
        prize = {"gold": "Zabierasz ich złoto.", "resources": "Zabierasz ich surowce.",
                 "artifact": "Znajdujesz artefakt.",
                 "units": "Uwolnione istoty dołączają do twojej armii.",
                 "experience": "Zdobywasz doświadczenie.",
                 "level": "Bohater awansuje.", "bonus": "Bohater staje się silniejszy.",
                 "magic": "Bohater zyskuje punkty magii."}[category]
        return {"title": f"Kryjówka: {guard}",
                "offer": f"Wnętrza strzegą: {guard} ({count}). Walczyć?",
                "won": f"Strażnicy pokonani. {prize}",
                "empty": "Wnętrze jest puste. Strażnicy zostali już pokonani."}
    prize = {"gold": "You take their gold.", "resources": "You take their resources.",
             "artifact": "You find an artifact.",
             "units": "The freed creatures join your army.",
             "experience": "You gain experience.",
             "level": "The hero advances.", "bonus": "The hero grows stronger.",
             "magic": "The hero gains spell points."}[category]
    return {"title": f"Hideout: {guard}",
            "offer": f"Guards inside: {guard} ({count}). Fight them?",
            "won": f"The guards are defeated. {prize}",
            "empty": "Nobody is inside. The guards have been defeated."}


def bonus_text(language: str, bonus: tuple[str, int]) -> str:
    kind, amount = bonus
    if kind == "inc_level":
        if language == "pl":
            return f"awans bohatera o {amount} {'poziom' if amount == 1 else 'poziomy'}"
        return f"+{amount} {'level' if amount == 1 else 'levels'} for the hero"
    word = {"inc_max_hp": ("obrony", "defence"), "inc_damage": ("ataku", "attack"),
            "inc_max_mana": ("punktów magii", "spell points")}[kind]
    return (f"+{amount} {word[0]} bohatera na stałe" if language == "pl" else
            f"+{amount} {word[1]} for the hero, for good")


def task_texts(language: str, kind: str, what: str, prize: str) -> dict:
    """Texts of a hut with a task to do; ``what`` is wanted for ``prize``."""
    if language == "pl":
        title, task, offer = {
            "creatures": ("Przyprowadź istoty", f"Przyprowadź z bohaterem: {what}.", f"Oddać: {what}?"),
            "goods": ("Dostawa", f"Dostarcz: {what}.", f"Oddać: {what}?"),
            "hunt": ("Polowanie", f"Pokonaj bandę, która grasuje w okolicy: {what}.",
                     "Banda rozbita. Odebrać nagrodę?"),
            "level": ("Próba doświadczenia", f"Wróć z bohaterem {what} poziomu.",
                      "Bohater ma dość doświadczenia. Odebrać nagrodę?"),
        }[kind]
        return {"title": title, "task": f"{task} Nagroda: {prize}.",
                "offer": f"{offer} Nagroda: {prize}.", "done": f"Zadanie wykonane. Nagroda: {prize}.",
                "empty": "To zadanie zostało już wykonane."}
    title, task, offer = {
        "creatures": ("Recruiting", f"Bring with a hero: {what}.", f"Hand over: {what}?"),
        "goods": ("Delivery", f"Deliver: {what}.", f"Hand over: {what}?"),
        "hunt": ("The hunt", f"Defeat the band roaming nearby: {what}.",
                 "The band is broken. Take the reward?"),
        "level": ("Trial of experience", f"Come back with a hero of level {what}.",
                  "The hero has enough experience. Take the reward?"),
    }[kind]
    return {"title": title, "task": f"{task} Reward: {prize}.",
            "offer": f"{offer} Reward: {prize}.", "done": f"The task is done. Reward: {prize}.",
            "empty": "This task has already been done."}


def default_description(language: str = "pl") -> str:
    if language == "pl":
        return "Losowa mapa wygenerowana przez h4gen."
    return "A random map generated by h4gen."
