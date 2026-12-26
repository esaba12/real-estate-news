import io
import sys
import types
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch


def load_audio_pipeline():
    """Import audio_pipeline with stand-ins for its heavy dependencies."""
    fakes = {
        "schedule": types.ModuleType("schedule"),
        "news": types.ModuleType("news"),
        "script_gen": types.ModuleType("script_gen"),
        "tts_gen": types.ModuleType("tts_gen"),
    }
    fakes["news"].get_weekly_articles = lambda: []
    fakes["script_gen"].make_market_update = lambda articles: "script"
    fakes["tts_gen"].gen_audio = lambda text, out_path="voice.wav": out_path
    with patch.dict(sys.modules, fakes):
        sys.modules.pop("audio_pipeline", None)
        import audio_pipeline
        return audio_pipeline


class RunSafelyTests(unittest.TestCase):
    def setUp(self):
        self.ap = load_audio_pipeline()

    def test_failure_is_logged_not_raised(self):
        out = io.StringIO()
        with patch.object(self.ap, "run_consolidated_pipeline", side_effect=RuntimeError("quota")), \
                redirect_stdout(out):
            self.ap.run_safely()  # must not raise, or the scheduler loop would end
        self.assertIn("Run failed", out.getvalue())
        self.assertIn("quota", out.getvalue())

    def test_success_runs_the_pipeline_once(self):
        with patch.object(self.ap, "run_consolidated_pipeline") as run:
            self.ap.run_safely()
        run.assert_called_once_with()


class ScheduleWeeklyTests(unittest.TestCase):
    def test_unknown_day_exits_with_a_clear_message(self):
        ap = load_audio_pipeline()
        with self.assertRaises(SystemExit) as ctx:
            ap.schedule_weekly("funday", "09:00")
        self.assertIn("funday", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
