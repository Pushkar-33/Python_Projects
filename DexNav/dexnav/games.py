"""
GameDex data: the supported games, their (hard-coded, offline) regional Pokédexes, and the local
save file that remembers which Pokémon you've caught - plus Research Level 10 for Legends: Arceus.
"""
from __future__ import annotations

import json
import os
import re
import tempfile
import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from . import dexdata, paths


# ------------------------------------------------------------------ definitions
@dataclass(frozen=True)
class Section:
    label: str
    dex: str                       # key into dexdata.DEXES
    note: str = ""
    research: bool = False         # True -> "Research Level 10" checklist (only caught Pokémon appear)


@dataclass(frozen=True)
class Variant:
    key: str
    label: str
    sections: Tuple[Section, ...]

    @property
    def has_research(self) -> bool:
        return any(s.research for s in self.sections)


@dataclass(frozen=True)
class Game:
    key: str
    title: str
    subtitle: str
    color: str
    variants: Tuple[Variant, ...]
    fan: bool = False


def _one(key, label, *sections):
    return (Variant(key, label, tuple(sections)),)


UNBOUND_NOTE = ("Fan game (a FireRed hack). The Borrius list is compiled from community Pokédex data "
                "(494 entries) - some Unbound versions differ slightly, so use the National tab for "
                "anything not listed here.")
RESEARCH_NOTE = ("Only Pokémon you've marked as caught appear here. Tick each one once its Pokédex research "
                 "reaches Level 10 - un-ticking a Pokémon as caught also clears its research.")

GAMES: List[Game] = [
    Game("frlg", "FireRed / LeafGreen", "Kanto · Gen III", "#e4613e",
         _one("frlg", "FireRed / LeafGreen", Section("Kanto", "kanto"))),
    Game("rse", "Ruby / Sapphire / Emerald", "Hoenn · Gen III", "#34b36b",
         _one("rse", "Ruby / Sapphire / Emerald", Section("Hoenn", "hoenn"))),
    Game("dppt", "Diamond / Pearl / Platinum", "Sinnoh · Gen IV", "#6d8bf0", (
        Variant("dp", "Diamond / Pearl", (Section("Sinnoh", "sinnoh_dp"),)),
        Variant("pt", "Platinum", (Section("Sinnoh (extended)", "sinnoh_pt"),)),
    )),
    Game("bw", "Black / White 1 & 2", "Unova · Gen V", "#9aa3b8", (
        Variant("bw", "Black / White", (Section("Unova", "unova_bw"),)),
        Variant("b2w2", "Black 2 / White 2", (Section("Unova (new)", "unova_b2w2"),)),
    )),
    Game("xy", "X / Y", "Kalos · Gen VI", "#e0457b",
         _one("xy", "X / Y",
              Section("Central", "kalos_central"),
              Section("Coastal", "kalos_coastal"),
              Section("Mountain", "kalos_mountain"))),
    Game("sm", "Sun / Moon (+ Ultra)", "Alola · Gen VII", "#f0a020", (
        Variant("sm", "Sun / Moon", (Section("Alola", "alola_sm"),)),
        Variant("usum", "Ultra Sun / Ultra Moon", (Section("Alola (updated)", "alola_usum"),)),
    )),
    Game("la", "Legends: Arceus", "Hisui · Gen VIII", "#b8a46a",
         _one("la", "Legends: Arceus",
              Section("Pokédex", "hisui"),
              Section("Research Level 10", "hisui", note=RESEARCH_NOTE, research=True))),
    Game("sv", "Scarlet / Violet", "Paldea · Gen IX", "#a855f7",
         _one("sv", "Scarlet / Violet",
              Section("Paldea", "paldea"),
              Section("Kitakami (DLC)", "kitakami"),
              Section("Blueberry (DLC)", "blueberry"))),
    Game("unbound", "Pokémon Unbound", "Borrius · Fan game", "#22d3ee",
         _one("unbound", "Pokémon Unbound",
              Section("Borrius", "unbound_borrius", note=UNBOUND_NOTE),
              Section("National (Gen 1–7)", "national",
                      note="National Dex #1–809. Gen 8 Pokémon only appear post-game via Mystery Gift in "
                           "Unbound, so they aren't listed.")),
         fan=True),
]
GAMES_BY_KEY: Dict[str, Game] = {g.key: g for g in GAMES}


# -------------------------------------------------------------------- entries
@dataclass(frozen=True)
class DexEntry:
    number: int
    slug: str
    name: str


def slugify(name: str) -> str:
    s = name.replace("♂", "-m").replace("♀", "-f")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = s.lower().replace(".", "").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


_cache: Dict[str, List[DexEntry]] = {}


def dex_entries(key: str) -> List[DexEntry]:
    """Entries of one hard-coded Pokédex, in dex order (instant, no network)."""
    if key not in _cache:
        start, packed = dexdata.DEXES[key]
        _cache[key] = [DexEntry(start + i, slugify(n), n) for i, n in enumerate(packed.split("|"))]
    return _cache[key]


def load_section(section: Section) -> List[DexEntry]:
    return dex_entries(section.dex)


# ------------------------------------------------------------------- progress
class ProgressStore:
    """Caught + Research Lv.10 checklists, saved as JSON in %LOCALAPPDATA%\\DexNav\\gamedex.json."""

    def __init__(self, path=None):
        self.path = path or (paths.data_dir() / "gamedex.json")
        self._caught: Dict[str, Set[str]] = {}
        self._research: Dict[str, Set[str]] = {}
        self._last_game: Optional[str] = None
        self._last_variant: Dict[str, str] = {}
        self._recent: List[str] = []
        self._summary: Dict[str, dict] = {}
        self._load()

    # persistence ------------------------------------------------------------
    def _load(self):
        try:
            d = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        try:
            self._caught = {k: set(v) for k, v in d.get("caught", {}).items()}
            self._research = {k: set(v) for k, v in d.get("research", {}).items()}
            last = d.get("last", {})
            self._last_game = last.get("game")
            self._last_variant = dict(last.get("variants", {}))
            self._recent = list(d.get("recent", []))
            self._summary = dict(d.get("summary", {}))
        except (AttributeError, TypeError, ValueError):
            self._caught, self._research = {}, {}
            self._last_game, self._last_variant, self._recent, self._summary = None, {}, [], {}

    def save(self):
        data = {
            "version": 2,
            "last": {"game": self._last_game, "variants": self._last_variant},
            "recent": self._recent,
            "caught": {k: sorted(v) for k, v in self._caught.items()},
            "research": {k: sorted(v) for k, v in self._research.items() if v},
            "summary": self._summary,
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=str(self.path.parent), suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass

    # caught -----------------------------------------------------------------
    @staticmethod
    def _key(game: str, variant: str) -> str:
        return f"{game}|{variant}"

    def caught(self, game: str, variant: str) -> Set[str]:
        return self._caught.setdefault(self._key(game, variant), set())

    def research(self, game: str, variant: str) -> Set[str]:
        return self._research.setdefault(self._key(game, variant), set())

    def toggle(self, game: str, variant: str, slug: str) -> bool:
        s = self.caught(game, variant)
        if slug in s:
            s.discard(slug)
            self.research(game, variant).discard(slug)     # no research without the catch
            on = False
        else:
            s.add(slug)
            on = True
        self.save()
        return on

    def set_many(self, game: str, variant: str, slugs, on: bool):
        s = self.caught(game, variant)
        if on:
            s.update(slugs)
        else:
            s.difference_update(slugs)
            self.research(game, variant).difference_update(slugs)
        self.save()

    # research level 10 (Legends: Arceus) --------------------------------------
    def toggle_research(self, game: str, variant: str, slug: str) -> bool:
        r = self.research(game, variant)
        if slug in r:
            r.discard(slug)
            on = False
        elif slug in self.caught(game, variant):          # only caught Pokémon can be researched
            r.add(slug)
            on = True
        else:
            on = False
        self.save()
        return on

    def set_many_research(self, game: str, variant: str, slugs, on: bool):
        r = self.research(game, variant)
        if on:
            c = self.caught(game, variant)
            r.update(s for s in slugs if s in c)
        else:
            r.difference_update(slugs)
        self.save()

    # remembering the last game ---------------------------------------------
    def set_last(self, game: str, variant: str):
        self._last_game = game
        self._last_variant[game] = variant
        if game in self._recent:
            self._recent.remove(game)
        self._recent.insert(0, game)
        self.save()

    def last_game(self) -> Optional[str]:
        return self._last_game if self._last_game in GAMES_BY_KEY else None

    def last_variant(self, game: str) -> Optional[str]:
        return self._last_variant.get(game)

    # summaries (for game tiles + dashboard) ---------------------------------
    def set_summary(self, game: str, variant_label: str, section_label: str, caught: int, total: int,
                    research: Optional[Tuple[int, int]] = None):
        new = {"variant": variant_label, "section": section_label, "caught": caught, "total": total}
        if research:
            new["research_done"], new["research_total"] = research
        if self._summary.get(game) != new:
            self._summary[game] = new
            self.save()

    def summary(self, game: str) -> Optional[dict]:
        return self._summary.get(game)

    def recent(self, limit: int = 3) -> List[Tuple[str, dict]]:
        out = []
        for g in self._recent:
            if g in GAMES_BY_KEY and g in self._summary:
                out.append((g, self._summary[g]))
            if len(out) >= limit:
                break
        return out
