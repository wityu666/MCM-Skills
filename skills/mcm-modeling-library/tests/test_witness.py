"""Independent small exhaustive solver for minimum-span interval assignments."""

import itertools
import random
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from math_evidence import _witness, _EvidenceIndex


def pairs(items):
    return None if not items else [(v["start"], v["end"]) for v in items]


def test_choice_can_force_backtracking():
    patterns = [re.compile(k) for k in ("A", "B|C", "B|BX")]
    assert pairs(_witness("ABC", patterns, 10)) == [(10, 11), (11, 12), (12, 13)]


def test_late_and_shortest():
    q = "a " * 32 + "x " * 300 + "b " * 32 + "c " * 32 + " abc"
    proof = _witness(q, [re.compile(k) for k in "abc"], 0)
    assert pairs(proof) == [(i, i + 1) for i in range(len(q) - 3, len(q))]
    assert not _witness("a" + " " * 524 + "b", [re.compile(k) for k in "ab"], 0)
    assert _witness("a" + " " * 523 + "b", [re.compile(k) for k in "ab"], 0)
    assert not _witness("a b without c", [re.compile(k) for k in "abc"], 0)


@pytest.mark.parametrize("seed", range(10))
def test_disjoint_span_matches_small_oracle(seed):
    g = random.Random(seed)
    for _ in range(70):
        q = "".join(g.choices("abcd", k=g.randint(4, 13)))
        pats = [
            re.compile("|".join(g.sample(["a", "b", "c", "d", "aa", "ba", "ab", "bc", "cd", "adc"], 2)))
            for _ in range(g.randint(2, 5))
        ]
        values = [[m.span() for m in p.finditer(q)] for p in pats]
        best = None
        for raw in itertools.product(*values):
            v = sorted(raw)
            if any(a[1] > b[0] for a, b in zip(v, v[1:])):
                continue
            length = v[-1][1] - v[0][0]
            if best is None or length < best:
                best = length
        got = _witness(q, pats, 652)
        assert (got is None) == (best is None)
        if got:
            assert got[-1]["end"] - got[0]["start"] == best
            assert all(q[m["start"] - 652 : m["end"] - 652] == m["text"] for m in got)


def test_duplicate_card_in_local_index_rejected():
    with pytest.raises(ValueError):
        _EvidenceIndex(b'{"cards":[{"id":"a"},{"id":"a"}]}', b'{"examples":[{"id":"a"}]}')
