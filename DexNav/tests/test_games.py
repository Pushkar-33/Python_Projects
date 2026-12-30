"""Run with:  python tests/test_games.py   (no GUI or internet needed)"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dexnav import dexdata, games  # noqa: E402

EXPECTED = {"kanto": 151, "hoenn": 202, "sinnoh_dp": 151, "sinnoh_pt": 210, "unova_bw": 156, "unova_b2w2": 301,
            "kalos_central": 153, "kalos_coastal": 153, "kalos_mountain": 151, "alola_sm": 302,
            "alola_usum": 403, "hisui": 242, "paldea": 400, "kitakami": 200, "blueberry": 243,
            "unbound_borrius": 494, "national": 809}


def test_game_list():
    assert [g.title for g in games.GAMES][:3] == ["FireRed / LeafGreen", "Ruby / Sapphire / Emerald",
                                                  "Diamond / Pearl / Platinum"]
    assert len(games.GAMES) == 9 and games.GAMES[-1].key == "unbound" and games.GAMES[-1].fan
    assert len(games.GAMES_BY_KEY["dppt"].variants) == 2
    assert len(games.GAMES_BY_KEY["xy"].variants[0].sections) == 3


def test_every_dex_is_hardcoded_and_complete():
    for key, n in EXPECTED.items():
        entries = games.dex_entries(key)
        assert len(entries) == n, (key, len(entries))
        assert len({e.slug for e in entries}) == n, key                      # unique ids for the checklist
    for g in games.GAMES:                                                   # every section resolves offline
        for v in g.variants:
            for s in v.sections:
                assert games.load_section(s), (g.key, v.key, s.label)


def test_known_entries():
    unova = games.dex_entries("unova_bw")
    assert (unova[0].number, unova[0].name) == (0, "Victini")                # Unova dexes start at #000
    assert games.dex_entries("hisui")[-1].name == "Darkrai"
    assert games.dex_entries("sinnoh_pt")[209].name == "Giratina"
    assert games.dex_entries("unbound_borrius")[448].name == "Pikachu"
    assert games.dex_entries("national")[808].name == "Melmetal"
    assert games.dex_entries("paldea")[399].name == "Miraidon"
    assert games.slugify("Nidoran♀") == "nidoran-f" and games.slugify("Mr. Mime") == "mr-mime"
    assert games.slugify("Flabébé") == "flabebe" and games.slugify("Type: Null") == "type-null"


def test_hisui_has_research_tab():
    la = games.GAMES_BY_KEY["la"].variants[0]
    assert la.has_research and [s.research for s in la.sections] == [False, True]
    assert not any(v.has_research for g in games.GAMES if g.key != "la" for v in g.variants)


def test_progress_and_research():
    path = Path(tempfile.mkdtemp()) / "gamedex.json"
    p = games.ProgressStore(path)
    p.toggle("la", "la", "rowlet")
    assert p.toggle_research("la", "la", "rowlet") is True
    assert p.toggle_research("la", "la", "dartrix") is False                # can't research an uncaught Pokémon
    p.set_summary("la", "Legends: Arceus", "Pokédex", 1, 242, research=(1, 242))
    again = games.ProgressStore(path)
    assert again.caught("la", "la") == {"rowlet"} and again.research("la", "la") == {"rowlet"}
    assert again.summary("la")["research_done"] == 1
    again.toggle("la", "la", "rowlet")                                      # un-catch -> research cleared too
    assert again.research("la", "la") == set()


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
