"""Offline checks for resuming safely at the existing study boundary."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import requests

from v2 import provider
from v2.operations import worker


class BudgetTests(unittest.TestCase):
    def test_overfull_daily_meter_waits_until_94_remain(self):
        now = 100000
        rows = [[now - worker.DAY + 10 + index, 1000] for index in range(100)]
        active, wake = worker.budget_slot(rows, now, 1000)
        self.assertEqual(len(active), 100)
        self.assertAlmostEqual(wake, now + 15.2)
        self.assertEqual(worker.budget_slot(rows, now, 1000, provider_paced=True)[1], now)

    def test_token_budget_requires_enough_expirations(self):
        now = 100000
        rows = [[now - worker.DAY + index, 3000] for index in range(2, 65)]
        self.assertAlmostEqual(worker.budget_slot(rows, now, 7000)[1], now + 3.2)

    def test_provider_pacing_keeps_minute_limit(self):
        now = 100000
        rows = [[now - 15 + index, 1000] for index in range(8)]
        self.assertAlmostEqual(
            worker.budget_slot(rows, now, 1000, provider_paced=True)[1], now + 47.2,
        )

    def test_rate_headers(self):
        self.assertEqual(worker.retry_after("120", 100), 220)
        self.assertEqual(worker.retry_after("Thu, 01 Jan 1970 00:03:40 GMT", 100), 220)
        self.assertEqual(worker.quota_reset({
            "x-ratelimit-remaining-requests": "0",
            "x-ratelimit-reset-requests": "1m1.5s",
        }, 100), 161.5)

    def test_lock_is_exclusive_and_released_on_exit(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "worker.lock"
            with worker.exclusive(path):
                with self.assertRaisesRegex(worker.Stop, "holds the study lock"):
                    with worker.exclusive(path):
                        self.fail("The same lock was taken twice.")
            with worker.exclusive(path):
                self.assertTrue(path.is_file())


class ProviderTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.operation = worker.Operation(Path(temp.name))
        self.operation.guard = Mock()
        self.operation.status = Mock()
        self.operation.wait = Mock()
        self.operation.issue = Mock()
        provider.save(self.operation.meter, [])
        with patch.object(provider, "key", return_value="test-key"):
            self.ask = worker.ResumeGroq(self.operation, len, provider_paced=True)
        self.payload = dict(persona="sports", history=[])

    @staticmethod
    def response(status, *, body=None, headers=None):
        return SimpleNamespace(
            status_code=status, json=lambda: body,
            headers=requests.structures.CaseInsensitiveDict(headers or {}),
        )

    def test_json_validate_failed_is_cached_as_null(self):
        bad_json = self.response(400, body={"error": {"code": "json_validate_failed"}})
        with patch.object(requests, "post", return_value=bad_json) as send:
            self.assertIsNone(self.ask("player", "system", self.payload))
            self.assertIsNone(self.ask("player", "system", self.payload))
        self.assertEqual(send.call_count, 1)
        cache = list(self.operation.out.glob("cache/*.json"))
        self.assertEqual(len(cache), 1)
        self.assertIsNone(provider.read(cache[0])["action"])
        self.operation.issue.assert_called_once()

    def test_non_validation_400_and_authorization_errors_stop(self):
        for status in (400, 401, 403):
            with self.subTest(status=status):
                with patch.object(requests, "post", return_value=self.response(status)) as send:
                    with self.assertRaisesRegex(worker.Stop, str(status)):
                        self.ask("player", "system", self.payload)
                    send.assert_called_once()
        self.assertFalse(list(self.operation.out.glob("cache/*.json")))

    def test_retry_after_is_persisted_and_each_attempt_is_metered(self):
        rate_limit = self.response(429, headers={"Retry-After": "120"})
        action = self.response(200, body=dict(
            model=provider.MODEL, choices=[dict(message=dict(content='{"guess":"ABC"}'))],
        ))
        with patch.object(requests, "post", side_effect=[rate_limit, action]) as send:
            self.assertEqual(self.ask("player", "system", self.payload), {"guess": "ABC"})
        self.assertEqual(len(provider.read(self.operation.meter)), 2)
        wake = provider.read(self.ask.cooldown)["wake"]
        self.assertGreater(wake, worker.time.time())
        for call in send.call_args_list:
            self.assertEqual(call.kwargs["headers"], {"Authorization": "Bearer test-key"})

    def test_missing_ledger_stops_before_transport(self):
        self.operation.meter.unlink()
        with patch.object(requests, "post") as send:
            with self.assertRaisesRegex(worker.Stop, "missing or unreadable"):
                self.ask("player", "system", self.payload)
        send.assert_not_called()


if __name__ == "__main__":
    unittest.main()
