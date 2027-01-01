import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from daily.news import TOPICS, Story

from .audit import exposure, link_evidence, verify
from .creator import START
from .game import game
from .provider import read
from .simulator import Simulator


def fixture(day):
    names = [
        "Cox",
        "Noel",
        "Gail",
        "Holt",
        "Dale",
        "Sol",
        "Hart",
        "Alan",
        "Kerr",
        "Ash",
        "Neal",
        "Arch",
        "Nora",
        "Rose",
        "Ollie",
        "Moe",
        "Maya",
        "Sean",
    ]
    return [
        Story(
            f"https://example.org/{day}/{i}",
            day,
            TOPICS[i % 3],
            f"Local winner {name} celebrates Saturday win at stadium",
            f"On Saturday {name} took the trophy in London after a tough game. "
            f"The silver trophy was awarded to {name} in London on Saturday.",
        )
        for i, name in enumerate(names)
    ]


class AuditTest(unittest.TestCase):
    def test_round_and_mutations(self):
        day = "2026-11-10"
        stories = fixture(day)
        with TemporaryDirectory() as folder:
            folder = Path(folder)
            result = game((day, stories, {}), START, Simulator(), folder, None)
            puzzle = read(folder / "puzzle.json")
            self.assertEqual(result["before"], START)
            self.assertEqual(result["layout"]["achieved"]["direct_assigned"], 3)
            self.assertEqual(len(result["memory_tags"]["sports_fan"]), 8)
            self.assertEqual(result["plans"], read(folder / "preplay.json")["plans"])
            verify(puzzle, result["entries"], stories)
            for mutate in (
                lambda p: p["words"][0]["source"].update(published_date="1999-12-31"),
                lambda p: p["plays"][0].update(words_solved=99),
                lambda p: p["grid"].__setitem__(4, "#########"),
                lambda p: p["words"][0].update(
                    clue="Leak " + p["words"][0]["answer"] + " here"
                ),
            ):
                bad = deepcopy(puzzle)
                mutate(bad)
                with self.assertRaises(ValueError):
                    verify(bad, result["entries"], stories)

    def test_informative_letter(self):
        words = [
            dict(id="1A", direction="across", answer="PANDYA", row=3, col=1),
            dict(id="2D", direction="down", answer="PUNE", row=1, col=3),
        ]
        links = link_evidence(
            words, [dict(id="1A", blind=""), dict(id="2D", blind="PURI")]
        )
        self.assertEqual(
            links, [dict(donor="1A", target="2D", letter="N", position=3, rival="PURI")]
        )
        words[0].update(row=1, col=3)
        self.assertFalse(
            link_evidence(words, [dict(id="1A", blind=""), dict(id="2D", blind="PURI")])
        )

    def test_other_source_mention(self):
        source = [dict(id="1", text="New York festival", url="film")]
        p = dict(words=[dict(id="1A", source=dict(url="football"))])
        entries = [
            dict(
                id="1A",
                answer="YORK",
                topic="sports",
                depth="body",
                span="New York team",
            )
        ]
        tag = exposure(
            entries, {"entertainment_fan": dict(excerpts=source)}, source, p
        )["entertainment_fan"]["1A"]
        self.assertEqual(tag["access"], "other body")
        self.assertTrue(tag["retained"])
        self.assertFalse(tag["source_retained"])
