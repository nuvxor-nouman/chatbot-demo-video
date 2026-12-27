import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from render import ScriptError, load, validate  # noqa: E402

GOOD = {
    "hook": "Hello", "bot": {"name": "Luna"}, "cta": {"line": "Done"},
    "messages": [{"from": "bot", "text": "Pick", "buttons": ["A", "B"]}, {"from": "user", "tap": 1}],
}


class ScriptTests(unittest.TestCase):
    def bad(self, text, **changes):
        s = copy.deepcopy(GOOD)
        s.update(changes)
        with self.assertRaises(ScriptError) as e:
            validate(s)
        self.assertIn(text, str(e.exception))

    def test_examples_load(self):
        for f in (ROOT / "examples").glob("*.json"):
            with self.subTest(f.name):
                load(f)

    def test_good_script(self):
        validate(copy.deepcopy(GOOD))

    def test_missing_hook(self):
        self.bad("hook", hook=" ")

    def test_unknown_theme(self):
        self.bad("theme", theme="neon")

    def test_tap_out_of_range(self):
        self.bad("0 to 1", messages=GOOD["messages"][:1] + [{"from": "user", "tap": 5}])

    def test_tap_without_buttons(self):
        self.bad("earlier message", messages=[{"from": "user", "tap": 0}])

    def test_empty_message(self):
        self.bad("message 1", messages=[{"from": "bot"}])

    def test_bad_colour(self):
        self.bad("accent", accent="red")


if __name__ == "__main__":
    unittest.main()
