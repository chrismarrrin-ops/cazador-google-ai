import tempfile
from pathlib import Path
import unittest

from src.classifier import classify_item
from src.storage import Storage


class TestClassifierAndStorage(unittest.TestCase):
    def test_real_google_ai_ultra_promo(self):
        res = classify_item(
            "Google AI Ultra student offer",
            "Google announced a 50% discount promo for Google AI Ultra on one.google.com",
            "https://one.google.com/about/plans",
        )
        self.assertEqual(res.label, "REAL")

    def test_noise_unrelated(self):
        res = classify_item(
            "ChatGPT new plugin",
            "OpenAI released a new feature today",
            "https://example.com",
        )
        self.assertEqual(res.label, "NOISE")

    def test_noise_spam_giveaway(self):
        res = classify_item(
            "Google AI Pro free giveaway",
            "DM me on WhatsApp for cracked Google AI Pro account and crypto airdrop!",
            "https://example.com",
        )
        self.assertEqual(res.label, "NOISE")

    def test_rumor_unconfirmed(self):
        res = classify_item(
            "Rumor about Google AI Ultra",
            "Allegedly maybe Google AI Ultra will be free next year, unconfirmed.",
            "https://example.com",
        )
        self.assertEqual(res.label, "RUMOR")

    def test_storage_deduplication_and_serpapi_counter(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = Path(tmpdir) / "test.db"
            storage = Storage(db_path)

            self.assertFalse(storage.is_seen("telegram_public", "chan/1"))
            storage.mark_seen("telegram_public", "chan/1", "https://t.me/chan/1", "REAL")
            self.assertTrue(storage.is_seen("telegram_public", "chan/1"))

            self.assertEqual(storage.get_serpapi_monthly_usage("2026-12"), 0)
            self.assertEqual(storage.increment_serpapi_usage(1, "2026-12"), 1)
            self.assertEqual(storage.increment_serpapi_usage(2, "2026-12"), 3)

    def test_topic_extraction(self):
        res = classify_item(
            "Google AI Ultra student discount",
            "Exclusive promo for Google AI Ultra students on one.google.com",
            "https://one.google.com",
        )
        self.assertEqual(res.label, "REAL")
        self.assertEqual(res.topic, "google_ai_ultra_promo")

    def test_topic_cooldown(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            storage = Storage(Path(tmpdir) / "cooldown.db")
            topic = "google_ai_ultra_promo"
            self.assertTrue(storage.can_alert_topic(topic, 24))
            storage.mark_alert_topic(topic)
            self.assertFalse(storage.can_alert_topic(topic, 24))
            self.assertTrue(storage.can_alert_topic("google_ai_pro_launch", 24))


if __name__ == "__main__":
    unittest.main()
