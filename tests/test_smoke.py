"""Smoke tests for ClaimScout (no network, stubbed search/fetch)."""

import unittest

from claimscout.scout import handle_query, parse_intent
from claimscout.verify import verify_offer

STUB_HITS = [
    {
        "title": "Free VPS - No Credit Card Required",
        "url": "https://example.com/free-vps",
        "snippet": "Free tier VPS, no credit card required.",
    },
    {
        "title": "Cloud VPS Trial",
        "url": "https://example.com/trial",
        "snippet": "Start your 30 day free trial today.",
    },
    {
        "title": "Cheap VPS Hosting",
        "url": "https://example.com/paid",
        "snippet": "Plans start at $5/month.",
    },
]

STUB_PAGES = {
    "https://example.com/free-vps": (
        "Our free tier VPS is free forever. No credit card required. "
        "Sign up with just an email, $0 per month."
    ),
    "https://example.com/trial": (
        "Start your free trial today. 30 days free, then paid plans apply."
    ),
    "https://example.com/paid": (
        "VPS plans start at $5 per month. Add a credit card to activate."
    ),
}


def stub_search(query, max_results=5):
    return STUB_HITS[:max_results]


def stub_fetch(url, max_chars=8000, timeout=20):
    return STUB_PAGES.get(url, "")


class TestIntent(unittest.TestCase):
    def test_vps_intent(self):
        self.assertEqual(parse_intent("any new free VPS today?")["category"], "vps")

    def test_ai_intent_zh(self):
        self.assertEqual(parse_intent("今天有没有免费 AI 额度")["category"], "ai-credits")

    def test_region(self):
        self.assertEqual(parse_intent("free VPS Europe")["region"], "europe")


class TestVerify(unittest.TestCase):
    def test_free_no_card(self):
        v = verify_offer("Free VPS", "https://x", STUB_PAGES["https://example.com/free-vps"])
        self.assertEqual(v["verdict"], "free-no-card")

    def test_trial(self):
        v = verify_offer("Trial", "https://x", STUB_PAGES["https://example.com/trial"])
        self.assertEqual(v["verdict"], "free-trial")

    def test_needs_card(self):
        v = verify_offer("Paid", "https://x", STUB_PAGES["https://example.com/paid"])
        self.assertEqual(v["verdict"], "needs-card")

    def test_unverified(self):
        v = verify_offer("Mystery", "https://x", "some page with no signals at all")
        self.assertEqual(v["verdict"], "unverified")


class TestPipeline(unittest.TestCase):
    def test_en_reply_has_sources(self):
        reply = handle_query(
            "any new free VPS?", search_fn=stub_search, fetch_fn=stub_fetch
        )
        self.assertIn("https://example.com/free-vps", reply)
        self.assertIn("Verified free, no card", reply)
        self.assertIn("https://example.com/paid", reply)

    def test_zh_reply(self):
        reply = handle_query(
            "今天有没有免费 VPS", search_fn=stub_search, fetch_fn=stub_fetch
        )
        self.assertIn("已核实免费", reply)
        self.assertIn("链接：", reply)

    def test_no_results_honest(self):
        reply = handle_query(
            "free VPS", search_fn=lambda q, max_results=5: [], fetch_fn=stub_fetch
        )
        self.assertIn("No verifiable results", reply)


if __name__ == "__main__":
    unittest.main()
