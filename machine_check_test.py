"""The rules of machine_check.py, with what its parts measure made up: a wrong verdict takes a good card off the market, or
leaves a bad one on it. And the lines as their readers know them (README.md)."""

import contextlib
import io
import json
import unittest

import machine_check

# Of two cards one: the verdict is about the machine.
FREE = {"busyPercent": [2, 3], "memoryUsedPercent": [9, 8]}
IN_USE = {"busyPercent": [2, 60], "memoryUsedPercent": [9, 8]}
FULL = {"busyPercent": [0, 0], "memoryUsedPercent": [9, 88]}
NO_ANSWER = {"error": "cuInit answered 100"}


def cards(percent, wrong=0):
    good = {"name": "A", "percent": 99, "wrongAnswers": 0}
    return {"cards": [good, {"name": "B", "percent": percent, "wrongAnswers": wrong}]}


def lines(measured, *args):
    """What the program prints when its parts measure this."""
    real = machine_check.bounded
    machine_check.bounded = lambda name, limit: dict(measured.get(name, {"error": "not made up"}))
    try:
        with contextlib.redirect_stdout(io.StringIO()) as output:
            machine_check.main(list(args))
    finally:
        machine_check.bounded = real
    return [json.loads(line) for line in output.getvalue().splitlines()]


def verdict(part, measured):
    return next(line["verdict"] for line in lines(measured) if line["part"] == part)


class Verdicts(unittest.TestCase):
    def test_a_card(self):
        for before, card, expected, what in (
            (FREE, cards(98), "good", "as fast as it is built for"),
            (IN_USE, cards(98), "good", "as fast, though something else uses it"),
            (FREE, cards(55), "slow", "slow by itself"),
            (IN_USE, cards(55), "busy", "slow because something else uses it"),
            (FULL, cards(98), "busy", "fast, but with no room for a model"),
            (FULL, NO_ANSWER, "busy", "with no room for the test either"),
            (FULL, cards(98, wrong=1), "faulty", "wrong, whatever else"),
            (FREE, {"cards": [{"name": "A", "wrongAnswers": 3}]}, "faulty", "wrong, and not measured any further"),
            (FREE, NO_ANSWER, "unknown", "without an answer"),
            (NO_ANSWER, cards(98), "good", "whose use before is not known"),
        ):
            with self.subTest(what):
                self.assertEqual(verdict("gpu", {"idle": before, "gpu": card}), expected)

    def test_a_disk_and_a_line(self):
        for part, measured, expected in (
            ("disk", {"readMBps": 450, "wrongBlocks": 0}, "good"),
            ("disk", {"readMBps": 140, "wrongBlocks": 0}, "slow"),
            ("disk", {"readMBps": 450, "wrongBlocks": 1}, "faulty"),
            ("disk", NO_ANSWER, "unknown"),
            ("line", {"downMBps": 12.5}, "good"),
            ("line", {"downMBps": 3}, "slow"),
            ("line", NO_ANSWER, "unknown"),
        ):
            with self.subTest(f"{part}: {measured}"):
                self.assertEqual(verdict(part, {part: measured}), expected)

    def test_the_lines_as_their_readers_know_them(self):
        disk = {"readMBps": 140, "writeMBps": 120, "wrongBlocks": 0}
        measured = {"idle": FREE, "gpu": cards(98), "disk": disk, "line": {"downMBps": 12.5, "delayMs": 21.4}}
        said = lines(measured)
        self.assertEqual([line["part"] for line in said], ["idle", "gpu", "processor", "disk", "line", "done"])
        self.assertEqual((said[3]["verdict"], said[3]["readMBps"]), ("slow", 140))
        self.assertEqual((said[4]["verdict"], said[4]["downMBps"]), ("good", 12.5))
        self.assertEqual(said[5], {"part": "done"})
        self.assertEqual(
            [line["part"] for line in lines(measured, "--no-card", "--no-line")], ["processor", "disk", "done"]
        )
        self.assertEqual({line.get("run") for line in lines(measured, "--no-card", "--run", "7f3a")}, {"7f3a"})


if __name__ == "__main__":
    unittest.main()
