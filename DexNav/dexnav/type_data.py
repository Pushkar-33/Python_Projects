"""
Type matchup data and calculations (Generation 6+ chart, 18 types).

Everything here is plain Python (dicts / lists) so it works offline and can be
unit-tested without any GUI.
"""
from __future__ import annotations

from typing import Dict, List, Sequence, Tuple

TYPES: List[str] = [
    "normal", "fire", "water", "electric", "grass", "ice",
    "fighting", "poison", "ground", "flying", "psychic", "bug",
    "rock", "ghost", "dragon", "dark", "steel", "fairy",
]

# Tile colours sampled from the type-chart screenshot.
TYPE_COLORS: Dict[str, str] = {
    "normal": "#818181", "fire": "#e4613e", "water": "#309ae2",
    "electric": "#e0bc28", "grass": "#439837", "ice": "#47caca",
    "fighting": "#e49120", "poison": "#9354cc", "ground": "#a4733c",
    "flying": "#75abd2", "psychic": "#e96c8c", "bug": "#a0a028",
    "rock": "#a9a481", "ghost": "#6d4570", "dragon": "#576fbc",
    "dark": "#4f4747", "steel": "#6badca", "fairy": "#dc83d6",
}

# attacker -> (super effective against, not very effective against, no effect on)
_RAW: Dict[str, Tuple[str, str, str]] = {
    "normal":   ("", "rock steel", "ghost"),
    "fire":     ("grass ice bug steel", "fire water rock dragon", ""),
    "water":    ("fire ground rock", "water grass dragon", ""),
    "electric": ("water flying", "electric grass dragon", "ground"),
    "grass":    ("water ground rock", "fire grass poison flying bug dragon steel", ""),
    "ice":      ("grass ground flying dragon", "fire water ice steel", ""),
    "fighting": ("normal ice rock dark steel", "poison flying psychic bug fairy", "ghost"),
    "poison":   ("grass fairy", "poison ground rock ghost", "steel"),
    "ground":   ("fire electric poison rock steel", "grass bug", "flying"),
    "flying":   ("grass fighting bug", "electric rock steel", ""),
    "psychic":  ("fighting poison", "psychic steel", "dark"),
    "bug":      ("grass psychic dark", "fire fighting poison flying ghost steel fairy", ""),
    "rock":     ("fire ice flying bug", "fighting ground steel", ""),
    "ghost":    ("psychic ghost", "dark", "normal"),
    "dragon":   ("dragon", "steel", "fairy"),
    "dark":     ("psychic ghost", "fighting dark fairy", ""),
    "steel":    ("ice rock fairy", "fire water electric steel", ""),
    "fairy":    ("fighting dragon dark", "fire poison steel", ""),
}

# CHART[attacker][defender] -> 0, 0.5, 1 or 2
CHART: Dict[str, Dict[str, float]] = {}
for _atk, (_se, _nve, _imm) in _RAW.items():
    row = {d: 1.0 for d in TYPES}
    for d in _se.split():
        row[d] = 2.0
    for d in _nve.split():
        row[d] = 0.5
    for d in _imm.split():
        row[d] = 0.0
    CHART[_atk] = row
del _atk, _se, _nve, _imm, row


def title(type_name: str) -> str:
    return type_name.capitalize()


def multiplier(attacker: str, defender: str) -> float:
    """Damage multiplier of one attacking type against one defending type."""
    return CHART[attacker][defender]


def clean_types(types: Sequence[str]) -> List[str]:
    """Drop blanks / duplicates and keep at most two types."""
    out: List[str] = []
    for t in types:
        if t and t in CHART and t not in out:
            out.append(t)
    return out[:2]


def effectiveness(attacker: str, defenders: Sequence[str]) -> Tuple[float, List[Tuple[str, float]]]:
    """
    Total multiplier of `attacker` against a (possibly dual-typed) defender.

    Returns (total, [(defending type, multiplier), ...]).  Any immunity makes the
    total 0, because 0 x anything is 0 - exactly how the games work.
    """
    parts = [(d, multiplier(attacker, d)) for d in clean_types(defenders)]
    total = 1.0
    for _, m in parts:
        total *= m
    return total, parts


def defense_profile(defenders: Sequence[str]) -> Dict[str, float]:
    """attacking type -> multiplier taken by a defender with these types."""
    return {atk: effectiveness(atk, defenders)[0] for atk in TYPES}


# Order used when showing a defensive breakdown.
DEFENSE_ORDER = [4.0, 2.0, 1.0, 0.5, 0.25, 0.0]


def group_defense(defenders: Sequence[str]) -> Dict[float, List[str]]:
    profile = defense_profile(defenders)
    groups: Dict[float, List[str]] = {m: [] for m in DEFENSE_ORDER}
    for atk in TYPES:
        groups.setdefault(profile[atk], []).append(atk)
    return groups


def offense_profile(attacker: str) -> Dict[str, List[str]]:
    row = CHART[attacker]
    return {
        "super": [d for d in TYPES if row[d] == 2.0],
        "resisted": [d for d in TYPES if row[d] == 0.5],
        "immune": [d for d in TYPES if row[d] == 0.0],
    }


def fmt_mult(m: float) -> str:
    return {4.0: "4×", 2.0: "2×", 1.0: "1×", 0.5: "½×", 0.25: "¼×", 0.0: "0×"}.get(m, f"{m:g}×")


def describe(m: float) -> str:
    if m == 0:
        return "No effect"
    if m >= 4:
        return "Ultra effective"
    if m >= 2:
        return "Super effective"
    if m == 1:
        return "Normal damage"
    if m <= 0.25:
        return "Barely effective"
    return "Not very effective"
