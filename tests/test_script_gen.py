import os
import sys
import types
import unittest
from unittest.mock import patch


def load_script_gen():
    """Import script_gen with stand-ins for openai and dotenv, which the tests don't need."""
    fake_openai = types.ModuleType("openai")
    fake_openai.OpenAI = lambda api_key=None: object()
    fake_dotenv = types.ModuleType("dotenv")
    fake_dotenv.load_dotenv = lambda *a, **k: None
    with patch.dict(sys.modules, {"openai": fake_openai, "dotenv": fake_dotenv}), \
            patch.dict(os.environ, {"OPENAI_API_KEY": "test"}):
        sys.modules.pop("script_gen", None)
        import script_gen
        return script_gen


class FirstSentenceTests(unittest.TestCase):
    def setUp(self):
        self.sg = load_script_gen()

    def test_keeps_decimals_intact(self):
        text = "Vacancy rose to 4.5% in Q3. Rents were flat."
        self.assertEqual(self.sg.first_sentence(text), "Vacancy rose to 4.5% in Q3")

    def test_keeps_dollar_figures_intact(self):
        self.assertEqual(self.sg.first_sentence("Funds raised $1.2B this year. More."), "Funds raised $1.2B this year")

    def test_single_sentence_and_empty_text(self):
        self.assertEqual(self.sg.first_sentence("No trailing period"), "No trailing period")
        self.assertEqual(self.sg.first_sentence("Ends with a period."), "Ends with a period")
        self.assertEqual(self.sg.first_sentence(""), "")


if __name__ == "__main__":
    unittest.main()
