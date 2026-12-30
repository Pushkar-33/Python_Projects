"""Run with:  python tests/test_type_data.py   (no GUI or internet needed)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from dexnav.type_data import (CHART, TYPES, defense_profile, effectiveness, group_defense,  # noqa: E402
                              offense_profile)


def test_single_and_dual():
    assert effectiveness("water", ["fire"])[0] == 2.0
    assert effectiveness("fire", ["grass", "steel"])[0] == 4.0          # double weakness
    assert effectiveness("grass", ["fire", "flying"])[0] == 0.25        # double resist
    assert effectiveness("ice", ["dragon", "flying"])[0] == 4.0


def test_immunities():
    assert effectiveness("ground", ["flying"])[0] == 0.0
    assert effectiveness("ground", ["flying", "fire"])[0] == 0.0        # immunity wins in dual types
    assert effectiveness("electric", ["ground", "water"])[0] == 0.0
    assert effectiveness("normal", ["ghost"])[0] == 0.0
    assert effectiveness("dragon", ["fairy"])[0] == 0.0
    assert effectiveness("psychic", ["dark"])[0] == 0.0
    assert effectiveness("poison", ["steel"])[0] == 0.0
    assert effectiveness("fighting", ["ghost"])[0] == 0.0
    assert effectiveness("ghost", ["normal"])[0] == 0.0


def test_charizard():
    g = group_defense(["fire", "flying"])
    assert g[4.0] == ["rock"]
    assert set(g[2.0]) == {"water", "electric"}
    assert g[0.0] == ["ground"]


def test_table_complete():
    assert len(TYPES) == 18
    assert all(len(CHART[a]) == 18 for a in TYPES)
    assert set(offense_profile("fire")["super"]) == {"grass", "ice", "bug", "steel"}
    assert len(defense_profile(["water"])) == 18


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
