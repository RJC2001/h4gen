"""Name generation and small localized strings used inside generated maps."""

from __future__ import annotations

import random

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
        return (("Pokaż złoto", f"Wróć, gdy będziesz mieć {amount} sztuk złota. Zostaną u ciebie.",
                 f"Aby przejść, musisz mieć co najmniej {amount} sztuk złota. "
                 "Nic nie oddajesz, złoto zostaje u ciebie.",
                 "Masz za mało złota.",
                 "Masz dość złota. Zostanie u ciebie. Przejść?") if pl else
                ("Show your gold", f"Come back when you have {amount} gold. You keep it.",
                 f"To pass you must have at least {amount} gold. You pay nothing and keep it.",
                 "You do not have enough gold.",
                 "You have enough gold and keep it. Pass?"))
    if kind == "goods":
        return (("Dostawa", f"Dostarcz surowiec: {amount} jednostek {goods}.",
                 f"Strażnicy budują fort i potrzebują {amount} jednostek {goods}.",
                 "Strażnicy wciąż czekają na dostawę.",
                 f"Oddać {amount} jednostek {goods} i przejść?") if pl else
                ("Delivery", f"Deliver {amount} {goods}.",
                 f"The guards are building a fort and need {amount} {goods}.",
                 "The guards are still waiting for the delivery.",
                 f"Hand over {amount} {goods} and pass?"))
    if kind == "stores":               # and into the stores
        have = cost_text(language, {what: amount})
        return (("Pokaż surowce", f"Wróć, gdy będziesz mieć: {have}. Zostaną u ciebie.",
                 f"Aby przejść, musisz mieć co najmniej: {have}. Nic nie oddajesz, surowce zostają u ciebie.",
                 "Masz za mało surowców.",
                 "Masz dość surowców. Zostaną u ciebie. Przejść?") if pl else
                ("Show your resources", f"Come back when you have {have}. You keep them.",
                 f"To pass you must have at least {have}. You hand over nothing and keep them.",
                 "You do not have enough resources.",
                 "You have enough resources and keep them. Pass?"))
    if kind == "level":
        return (("Próba doświadczenia", f"Wróć z bohaterem na poziomie {amount} lub wyższym.",
                 f"Przejdzie bohater na poziomie {amount} lub wyższym.",
                 "Bohaterowi brak jeszcze doświadczenia.",
                 "Strażnicy uznają twoje doświadczenie. Przejść?") if pl else
                ("Trial of experience", f"Come back with a hero of level {amount} or higher.",
                 f"A hero of level {amount} or higher may pass.",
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


def _counted(one: str, few: str, many: str):
    """The Polish form for an amount: 1 kryształ, 3 kryształy, 5 kryształów."""
    return lambda n: (one if n == 1 else
                      few if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else many)


_COUNTED = {
    "pl": {3: _counted("kryształ", "kryształy", "kryształów"),
           6: _counted("klejnot", "klejnoty", "klejnotów")},
    "en": {6: lambda n: "gem" if n == 1 else "gems"},
}


def cost_text(language: str, price: dict[int, int]) -> str:
    """``{0: 16000, 4: 8}`` in words."""
    words = _MATERIALS.get(language, _MATERIALS["en"])
    parts = [f"{amount} {_COUNTED[language][kind](amount) if kind in _COUNTED.get(language, ()) else words[kind]}"
             for kind, amount in sorted(price.items()) if amount]
    return (" i " if language == "pl" else " and ").join(parts)


def dwelling_texts(language: str, creatures: str, group: str, price: dict[int, int],
                   days: int = 0) -> dict:
    """``creatures`` in general, a ``group`` with its number, ``days`` until the next group; 0 when there is only one."""
    cost = cost_text(language, price)
    if language == "pl":
        return {
            "title": f"Najem: {creatures}",
            "offer": f"{group} za {cost}. {'' if days else 'Tylko raz. '}Nająć?",
            "poor": f"Nie stać cię. Cena: {cost}.",
            "empty": (f"Na razie nie ma tu nikogo do najęcia. Następni przychodzą {days} dni po zakupie."
                      if days else "Nie ma tu już nikogo do najęcia."),
        }
    return {
        "title": f"For hire: {creatures}",
        "offer": f"{group} for {cost}. {'' if days else 'Only once. '}Hire?",
        "poor": f"You cannot afford it. Price: {cost}.",
        "empty": (f"There is nobody to hire for now. The next come {days} days after a purchase."
                  if days else "There is nobody left to hire."),
    }


def training_texts(language: str, exp: int, price: int) -> dict:
    if language == "pl":
        return {"title": "Nauka", "poor": f"Nie stać cię. Cena: {price} sztuk złota.",
                "offer": f"Nauka: {exp} punktów doświadczenia za {price} sztuk złota. Zapłacić?",
                "empty": "Lekcja już się odbyła. Nauczyciel odszedł.",
                "alone": "Uczyć może się tylko bohater."}
    return {"title": "Lessons", "poor": f"You cannot afford it. Price: {price} gold.",
            "offer": f"A lesson: {exp} experience for {price} gold. Pay?",
            "empty": "The lesson is over. The teacher has left.",
            "alone": "Only a hero can learn here."}


def shop_texts(language: str) -> dict:
    if language == "pl":
        return {"title": "Sklep z artefaktami", "poor": "Masz za mało złota.",
                "empty": "Półki są puste. Wszystko zostało sprzedane.",
                "offer": "Na sprzedaż: {name}. Cena: {price} sztuk złota. Kupić?"}
    return {"title": "Artifact shop", "poor": "You do not have enough gold.",
            "empty": "The shelves are empty. Everything has been sold.",
            "offer": "For sale: {name}. Price: {price} gold. Buy it?"}


def alliance_texts(language: str) -> dict:
    """What a player of a smaller team reads when help comes."""
    if language == "pl":
        return {"stock": "Twoja drużyna jest mniejsza, więc dostajesz większe zapasy.",
                "weekly": "Nadeszła cotygodniowa dostawa surowców.",
                "troops": "Do miasta przybyły posiłki."}
    return {"stock": "Your team is smaller, so you get larger supplies.",
            "weekly": "The weekly supply of materials has arrived.",
            "troops": "Reinforcements have arrived in your town."}


def find_texts(language: str) -> dict:
    """Texts of Pandora's boxes, event spots and the band of a quest."""
    if language == "pl":
        return {
            "box": "Otwierasz puszkę Pandory.",
            "ambush": "Otwierasz puszkę Pandory. Ze środka wyskakują strażnicy!",
            "won": "Strażnicy z puszki pokonani.",
            "spot": {"gold": "Pod kamieniem leży zakopana sakiewka.",
                     "goods": "Wdzięczny wędrowiec dzieli się z tobą zapasami.",
                     "artifact": "W zaroślach znajdujesz porzucony wóz kupca.",
                     "troops": "Napotkani wędrowcy chcą walczyć u twego boku.",
                     "exp": "Stary weteran dzieli się z tobą swoją wiedzą.",
                     "choice": "Ocalony kupiec chce ci się odwdzięczyć."},
            "sea": "Fale wyrzuciły tu skrzynię.",
            "band": "Banda grasująca w okolicy została rozbita.",
        }
    return {
        "box": "You open Pandora's box.",
        "ambush": "You open Pandora's box. Guards leap out!",
        "won": "The guards of the box are beaten.",
        "spot": {"gold": "A buried purse lies under a stone.",
                 "goods": "A grateful traveller shares supplies with you.",
                 "artifact": "You find a merchant's abandoned cart in the bushes.",
                 "troops": "Wanderers you meet want to fight by your side.",
                 "exp": "An old veteran shares his knowledge with you.",
                 "choice": "A merchant you saved wants to repay you."},
        "sea": "The waves have brought a crate here.",
        "band": "The band roaming nearby has been broken.",
    }


def sign_text(language: str, rng) -> str:
    if language == "pl":
        return rng.choice(("Droga do miasta.", "Do miasta już niedaleko.", "Ziemie miasta. Szanuj prawo."))
    return rng.choice(("The road to town.", "The town is not far now.", "Town lands. Respect the law."))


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


def mission_texts(language: str, guards: str, group: str) -> dict:
    """Texts of a mission hut with its ``guards`` inside, ``group`` with their
    number where it is known."""
    if language == "pl":
        return {"title": f"Kryjówka: {guards}",
                "offer": f"Straż: {group}. Walczyć?",
                "won": "Strażnicy pokonani.",
                "empty": "Wnętrze jest puste. Strażnicy zostali już pokonani."}
    return {"title": f"Hideout: {guards}",
            "offer": f"Guards: {group}. Fight?",
            "won": "The guards are defeated.",
            "empty": "Nobody is inside. The guards have been defeated."}


def choice_text(language: str, lead: str, gold: int, exp: int) -> str:
    return (f"{lead} Do wyboru: {gold} sztuk złota albo {exp} punktów doświadczenia. Zabrać złoto?"
            if language == "pl" else
            f"{lead} Yours to choose: {gold} gold or {exp} experience. Take the gold?").strip()


def gain_text(language: str, lead: str, what: str) -> str:
    return f"{lead} {'Otrzymujesz' if language == 'pl' else 'You get'}: {what}."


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
            "find": ("Zaginiony artefakt", f"Znajdź w okolicy i przynieś z bohaterem: {what}.",
                     f"Oddać: {what}?"),
            "tribute": ("Danina", f"Zapłać: {what}.", f"Zapłacić: {what}?"),
            "goods": ("Dostawa", f"Dostarcz: {what}.", f"Oddać: {what}?"),
            "hunt": ("Polowanie", f"Pokonaj bandę, która grasuje w okolicy: {what}.",
                     "Banda rozbita. Odebrać nagrodę?"),
            "level": ("Próba doświadczenia", f"Wróć z bohaterem na poziomie {what} lub wyższym.",
                      "Bohater ma dość doświadczenia. Odebrać nagrodę?"),
        }[kind]
        return {"title": title, "task": f"{task} Nagroda: {prize}.",
                "offer": f"{offer} Nagroda: {prize}.", "done": f"Zadanie wykonane. Nagroda: {prize}.",
                "empty": "To zadanie zostało już wykonane."}
    title, task, offer = {
        "creatures": ("Recruiting", f"Bring with a hero: {what}.", f"Hand over: {what}?"),
        "find": ("The lost artifact", f"Find it nearby and bring it with a hero: {what}.",
                 f"Hand over: {what}?"),
        "tribute": ("Tribute", f"Pay: {what}.", f"Pay: {what}?"),
        "goods": ("Delivery", f"Deliver: {what}.", f"Hand over: {what}?"),
        "hunt": ("The hunt", f"Defeat the band roaming nearby: {what}.",
                 "The band is broken. Take the reward?"),
        "level": ("Trial of experience", f"Come back with a hero of level {what} or higher.",
                  "The hero has enough experience. Take the reward?"),
    }[kind]
    return {"title": title, "task": f"{task} Reward: {prize}.",
            "offer": f"{offer} Reward: {prize}.", "done": f"The task is done. Reward: {prize}.",
            "empty": "This task has already been done."}


def default_description(language: str = "pl") -> str:
    if language == "pl":
        return "Losowa mapa wygenerowana przez h4gen."
    return "A random map generated by h4gen."
