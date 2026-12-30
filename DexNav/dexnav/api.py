"""
PokéAPI client (https://pokeapi.co) with a small on-disk cache.

Pokémon DB (pokemondb.net) has no public API, so DexNav pulls the same National
Dex data from PokéAPI and links out to Pokémon DB for the full write-up.
Only the standard library is used for networking (no extra dependency).
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Tuple

from . import paths
from .type_data import TYPES

BASE = "https://pokeapi.co/api/v2"
USER_AGENT = "DexNav/1.0 (desktop app)"
INDEX_TTL = 14 * 24 * 3600          # refresh the name list every two weeks

STAT_LABELS = {
    "hp": "HP", "attack": "ATK", "defense": "DEF",
    "special-attack": "SpA", "special-defense": "SpD", "speed": "SPD",
}


class ApiError(Exception):
    pass


class NotFound(ApiError):
    pass


@dataclass
class IndexEntry:
    id: int
    name: str

    @property
    def display(self) -> str:
        return pretty_name(self.name)


@dataclass
class Pokemon:
    id: int
    name: str
    display: str
    species: str
    types: List[str]
    height_m: float
    weight_kg: float
    stats: List[Tuple[str, int]] = field(default_factory=list)
    abilities: List[str] = field(default_factory=list)
    artwork_url: Optional[str] = None


def pretty_name(name: str) -> str:
    return name.replace("-", " ").title()


def _norm(q: str) -> str:
    return q.strip().lower().replace(" ", "-").replace("’", "").replace("'", "").replace(".", "")


def _http_get(url: str, timeout: float = 12) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read()
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise NotFound("Not found") from e
        raise ApiError(f"PokéAPI returned an error ({e.code}).") from e
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        raise ApiError("Can't reach PokéAPI - check your internet connection.") from e


class PokeAPI:
    def __init__(self) -> None:
        self.cache = paths.cache_dir()
        (self.cache / "pokemon").mkdir(exist_ok=True)
        (self.cache / "img").mkdir(exist_ok=True)
        self.index: List[IndexEntry] = []
        self._mem: Dict[str, Pokemon] = {}

    # ---------------------------------------------------------------- index
    def load_index(self, force: bool = False) -> List[IndexEntry]:
        """Name list of every Pokémon (and form). Cached; falls back to stale cache offline."""
        f = self.cache / "index.json"
        cached = None
        if f.exists():
            try:
                cached = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                cached = None
        fresh = cached and (time.time() - cached.get("fetched", 0) < INDEX_TTL)
        if cached and fresh and not force:
            self.index = [IndexEntry(i, n) for i, n in cached["results"]]
            return self.index
        try:
            raw = _http_get(f"{BASE}/pokemon?limit=100000&offset=0")
            data = json.loads(raw)
            results = []
            for r in data["results"]:
                pid = int(r["url"].rstrip("/").split("/")[-1])
                results.append([pid, r["name"]])
            results.sort()
            f.write_text(json.dumps({"fetched": time.time(), "results": results}), encoding="utf-8")
            self.index = [IndexEntry(i, n) for i, n in results]
        except ApiError:
            if cached:                       # stale but better than nothing
                self.index = [IndexEntry(i, n) for i, n in cached["results"]]
            else:
                raise
        return self.index

    def species_count(self) -> int:
        return sum(1 for e in self.index if e.id < 10000)

    def search(self, query: str, limit: int = 8) -> List[IndexEntry]:
        q = _norm(query)
        if not q or not self.index:
            return []
        if q.isdigit():
            n = int(q)
            return [e for e in self.index if e.id == n][:limit]
        starts, contains = [], []
        for e in self.index:
            if e.name.startswith(q):
                starts.append(e)
            elif q in e.name:
                contains.append(e)
        key = lambda e: (e.id >= 10000, e.id)
        return (sorted(starts, key=key) + sorted(contains, key=key))[:limit]

    # -------------------------------------------------------------- pokemon
    def get_pokemon(self, name_or_id) -> Pokemon:
        key = _norm(str(name_or_id))
        if not key:
            raise NotFound("Empty search")
        if key in self._mem:
            return self._mem[key]
        f = self.cache / "pokemon" / f"{key}.json"
        if f.exists():
            try:
                d = json.loads(f.read_text(encoding="utf-8"))
                d["stats"] = [tuple(s) for s in d.get("stats", [])]
                p = Pokemon(**d)
                self._mem[key] = p
                return p
            except (OSError, ValueError, TypeError):
                pass
        data = json.loads(_http_get(f"{BASE}/pokemon/{key}"))
        p = self._parse(data)
        try:
            f.write_text(json.dumps(asdict(p)), encoding="utf-8")
        except OSError:
            pass
        self._mem[key] = p
        return p

    def resolve_pokemon(self, query: str) -> Pokemon:
        """Find a Pokémon from free text: exact name / number, else best local match."""
        q = _norm(query)
        try:
            return self.get_pokemon(q)
        except NotFound:
            matches = self.search(q, 1)
            if matches:
                return self.get_pokemon(matches[0].id)
            raise NotFound(f"No Pokémon found for “{query.strip()}”.")

    @staticmethod
    def _parse(data: dict) -> Pokemon:
        types = [t["type"]["name"] for t in sorted(data["types"], key=lambda t: t["slot"])]
        types = [t for t in types if t in TYPES]
        sprites = data.get("sprites") or {}
        art = ((sprites.get("other") or {}).get("official-artwork") or {}).get("front_default")
        art = art or sprites.get("front_default")
        stats = [(STAT_LABELS.get(s["stat"]["name"], s["stat"]["name"]), int(s["base_stat"]))
                 for s in data.get("stats", [])]
        abilities = [pretty_name(a["ability"]["name"]) for a in data.get("abilities", [])]
        return Pokemon(
            id=int(data["id"]), name=data["name"], display=pretty_name(data["name"]),
            species=(data.get("species") or {}).get("name", data["name"]),
            types=types, height_m=data.get("height", 0) / 10.0, weight_kg=data.get("weight", 0) / 10.0,
            stats=stats, abilities=abilities, artwork_url=art,
        )

    def get_artwork(self, p: Pokemon) -> Optional[bytes]:
        if not p.artwork_url:
            return None
        f = self.cache / "img" / f"{p.id}.png"
        if f.exists():
            try:
                return f.read_bytes()
            except OSError:
                pass
        data = _http_get(p.artwork_url)
        try:
            f.write_bytes(data)
        except OSError:
            pass
        return data

    # ---------------------------------------------------------------- cache
    def cache_size(self) -> int:
        total = 0
        for p in self.cache.rglob("*"):
            if p.is_file():
                try:
                    total += p.stat().st_size
                except OSError:
                    pass
        return total

    def clear_cache(self) -> None:
        for p in self.cache.rglob("*"):
            if p.is_file():
                try:
                    p.unlink()
                except OSError:
                    pass
        self._mem.clear()
