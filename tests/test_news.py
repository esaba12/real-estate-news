import datetime as dt
import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import news


def entry(title, days_ago, link="https://example.com/a"):
    when = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days_ago)
    return SimpleNamespace(title=title, link=link, published_parsed=time.struct_time(when.timetuple()))


class FakeArticle:
    fail_urls = set()

    def __init__(self, url):
        self.url = url
        self.text = f"text of {url}"

    def download(self):
        if self.url in self.fail_urls:
            raise RuntimeError("403")

    def parse(self):
        pass


class WeeklyArticlesTests(unittest.TestCase):
    def run_with(self, entries):
        feed = SimpleNamespace(entries=entries)
        with patch.object(news, "RSS_FEEDS", ["feed"]), \
                patch.object(news.feedparser, "parse", return_value=feed), \
                patch.object(news, "Article", FakeArticle):
            return news.get_weekly_articles()

    def test_excludes_articles_older_than_the_lookback_window(self):
        # 10 days old is outside the 7-day window.
        old = entry("Market outlook", 10)
        self.assertEqual(self.run_with([old]), [])

    def test_keeps_recent_non_deal_articles_and_drops_deals(self):
        recent = entry("Office vacancy rises", 1)
        deal = entry("Investor closes sale of tower", 1)
        result = self.run_with([recent, deal])
        self.assertEqual([a["title"] for a in result], ["Office vacancy rises"])

    def test_deal_keywords_match_whole_words_only(self):
        # "ideal" contains "deal" and "wholesale" contains "sale"; neither is a deal story.
        self.assertFalse(news.is_deal_title("Ideal conditions for industrial rents"))
        self.assertFalse(news.is_deal_title("Wholesale prices ease"))
        self.assertTrue(news.is_deal_title("Developer announces sale of tower"))
        self.assertTrue(news.is_deal_title("Deal closed downtown"))

    def test_entry_without_a_date_is_skipped(self):
        undated = SimpleNamespace(title="No date", link="https://example.com/n", published_parsed=None)
        self.assertEqual(self.run_with([undated]), [])

    def test_failed_download_skips_only_that_article(self):
        bad = entry("Paywalled report", 1, link="https://example.com/bad")
        good = entry("Rents flatten", 1, link="https://example.com/good")
        FakeArticle.fail_urls = {"https://example.com/bad"}
        try:
            result = self.run_with([bad, good])
        finally:
            FakeArticle.fail_urls = set()
        self.assertEqual([a["title"] for a in result], ["Rents flatten"])


if __name__ == "__main__":
    unittest.main()
