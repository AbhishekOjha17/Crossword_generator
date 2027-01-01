"""Resume the existing hosted study using its pinned protocol and free Groq account."""

import argparse
from contextlib import contextmanager
from dataclasses import asdict
from datetime import timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
import math
import msvcrt
import os
from pathlib import Path
import re
import time
from types import SimpleNamespace
from unittest.mock import patch

import requests

from daily.news import digest
from daily.player import LIMITS
from v2 import experiment, provider, sources
from v2.operations import progress


PROJECT = Path("C:/Users/abhis/OneDrive/Desktop/Internship/dubdub")
PROTOCOL = "f30b1354f64c7980c1c2c1c104f82590a8a2b8def62ef895a733d57dd19fa01c"
TOKENIZER_FILE = "fb374d419588a4632f3f557e76b4b70aebbca790"
DAY = 86400
MINUTE = 61
DAILY_CALLS = 95
DAILY_TOKENS = 190000
MINUTE_CALLS = 9
MINUTE_TOKENS = 7900


class Stop(provider.Paused):
    """A controlled stop with a message safe for public progress reports."""


@contextmanager
def exclusive(path):
    # Windows releases the byte-range lock when the process or handle closes.
    # Leave the file in place so every worker locks the same file.
    with path.open("a+b") as handle:
        handle.seek(0)
        try:
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            raise Stop("Another resume worker holds the study lock.") from None
        yield


def ledger_rows(path):
    try:
        rows = provider.read(path)
    except (OSError, ValueError):
        raise Stop("The existing Groq meter is missing or unreadable.") from None
    if not isinstance(rows, list):
        raise Stop("The existing Groq meter is invalid.")
    prior = 0
    for row in rows:
        if (
            not isinstance(row, list)
            or len(row) != 2
            or type(row[0]) not in (int, float)
            or not math.isfinite(row[0])
            or row[0] <= 0
            or row[0] < prior
            or type(row[1]) is not int
            or row[1] <= 0
        ):
            raise Stop("The existing Groq meter is invalid.")
        prior = row[0]
    return rows


def budget_slot(rows, now, size, *, provider_paced=False):
    """Return remaining daily reservations and the first eligible time."""
    if size > MINUTE_TOKENS:
        raise Stop("Request exceeds the local free-plan minute budget.")
    if rows and rows[-1][0] > now:
        raise Stop("The local clock precedes a saved meter reservation.")
    daily = [row for row in rows if row[0] > now - DAY]
    minute = [row for row in daily if row[0] > now - MINUTE]
    wake = now
    windows = [(minute, MINUTE, MINUTE_CALLS, MINUTE_TOKENS)]
    if not provider_paced:
        windows.append((daily, DAY, DAILY_CALLS, DAILY_TOKENS))
    for active, window, calls, tokens in windows:
        remaining_tokens = sum(row[1] for row in active)
        for index, (timestamp, reserved) in enumerate(active):
            if len(active) - index < calls and remaining_tokens + size <= tokens:
                break
            remaining_tokens -= reserved
            wake = max(wake, timestamp + window + 0.2)
    return daily, wake


def retry_after(value, now):
    if value is None:
        return now + 60
    try:
        if value.strip().isascii() and value.strip().isdecimal():
            return now + max(1, int(value))
        when = parsedate_to_datetime(value)
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        return max(now + 1, when.timestamp())
    except (AttributeError, TypeError, ValueError, OverflowError):
        raise Stop("Groq HTTP 429 supplied an invalid Retry-After value.") from None


def quota_reset(headers, now):
    wake = None
    for resource in ("requests", "tokens"):
        if headers.get(f"x-ratelimit-remaining-{resource}") != "0":
            continue
        value = headers.get(f"x-ratelimit-reset-{resource}", "").strip()
        parts = re.fullmatch(
            r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+(?:\.\d+)?)s)?", value,
        )
        if parts is None or not value:
            raise Stop(f"Groq reported zero {resource} without a usable reset.")
        hours, minutes, seconds = (float(part or 0) for part in parts.groups())
        end = now + max(1, hours * 3600 + minutes * 60 + seconds)
        if not math.isfinite(end):
            raise Stop("Groq supplied an invalid rate-limit reset.")
        wake = max(wake or now, end)
    return wake


def local_counter(root):
    from tiktoken import load

    def read_cached(_url, expected_hash=None):
        data = (root / "private" / "tokenizer" / TOKENIZER_FILE).read_bytes()
        if expected_hash is None or sha256(data).hexdigest() != expected_hash:
            raise Stop("The local o200k_harmony tokenizer cache failed validation.")
        return data

    with patch.object(load, "read_file_cached", read_cached), patch.dict(os.environ):
        return provider.tokenizer(root)


class Operation:
    def __init__(self, root):
        self.root = root
        self.home = root / "private" / "v2"
        self.out = self.home / "groq" / "experiment-weighted-0.12"
        self.meter = self.home / "meter.json"
        self.pause = self.home / "PAUSE"
        self.status_path = self.home / "worker-status.json"
        self.last_update = 0
        self.last_status = None

    def protocol(self):
        try:
            pinned = provider.read(self.out / "protocol.json")
        except (OSError, ValueError):
            raise Stop("The existing study protocol is missing or unreadable.") from None
        if digest(pinned) != PROTOCOL or pinned["code"] != experiment.code_id():
            raise Stop("The pinned study protocol or code changed.")
        return pinned

    def validate(self):
        pinned = self.protocol()
        ledger_rows(self.meter)
        if not (self.out / "cache").is_dir():
            raise Stop("The existing hosted response cache is missing.")
        days = list(sources.snapshots(self.home / "news"))
        dates = experiment.validate_split(days)
        inputs = [digest([[asdict(story) for story in stories], html])
                  for _, stories, html in days]
        if dates != pinned["days"] + pinned["test"] or inputs != pinned["inputs"]:
            raise Stop("Frozen source inputs disagree with the pinned protocol.")
        return days, local_counter(self.root)

    def guard(self):
        if self.pause.exists():
            raise Stop("The study is paused by private/v2/PAUSE.")
        self.protocol()

    def issue(self, message):
        with (self.root / "v2" / "ISSUES.md").open("a", encoding="utf8") as handle:
            handle.write(f"\n### Resume worker · {progress.stamp()}\n\n{message}\n")

    def status(self, state, detail, *, wake=None):
        now = time.time()
        current = (state, detail, wake)
        if current == self.last_status and now - self.last_update < 60:
            return
        provider.save(self.status_path, dict(
            pid=os.getpid(), state=state, detail=detail, updated=now, wake=wake,
        ))
        self.protocol()
        report, html = progress.snapshot(self.out, detail, complete=state == "complete")
        progress.write(self.root / "v2" / "live.html", html)
        progress.write(self.root / "v2" / "PROGRESS.md", report)
        self.last_update = now
        self.last_status = current

    def wait(self, wake, state, reason):
        while True:
            self.guard()
            left = wake - time.time()
            if left <= 0:
                return
            self.status(state, f"{reason} Next attempt after {progress.stamp(wake)}.", wake=wake)
            time.sleep(min(15, left))


class ResumeGroq(provider.Groq):
    def __init__(self, operation, counter, *, provider_paced=False):
        super().__init__(operation.root, operation.out / "cache", counter, DAILY_CALLS)
        self.operation = operation
        self.provider_paced = provider_paced
        self.secret = provider.key(operation.root)
        self.cooldown = operation.home / "worker-cooldown.json"
        self.size = 0
        self.extra = 0

    def wait_for_quota(self):
        if self.cooldown.exists():
            wake = provider.read(self.cooldown)["wake"]
            if type(wake) not in (int, float) or not math.isfinite(wake):
                raise Stop("The saved Groq rate-limit timestamp is invalid.")
            self.operation.wait(wake, "retry", "Waiting for the saved Groq cooldown.")

    def reserve(self, size):
        self.size = size
        charged = max(size, min(size + self.extra, MINUTE_TOKENS))
        self.wait_for_quota()
        while True:
            self.operation.guard()
            self.operation.status("running", "The pinned Groq study is running.")
            now = time.time()
            active, wake = budget_slot(
                ledger_rows(self.ledger), now, charged, provider_paced=self.provider_paced,
            )
            if wake <= now:
                self.operation.guard()
                provider.save(self.ledger, active + [[time.time(), charged]])
                self.calls += 1
                return
            self.operation.wait(wake, "budget", "Waiting for the local free-plan budget.")

    def __call__(self, role, system, payload):
        result = self._request(role, system, payload)
        # Only retry a provider-confirmed missing correction, never a legal guess.
        if role == "player" and "Format correction:" in system and result is None:
            original = self.scope
            try:
                for index, extra in ((1, 0), (2, 0), (3, 700), (4, 2100)):
                    self.scope = digest([original, "json-transport-retry", index])
                    self.extra = extra
                    result = self._request(role, system, payload)
                    if result is not None:
                        break
            finally:
                self.scope = original
                self.extra = 0
        if role == "player" and "Format correction:" in system and isinstance(result, dict):
            masks = {e["id"]: e["mask"] for e in payload["entries"]}
            word, guess = result.get("word"), result.get("guess")
            if (result.get("action") == "guess" and isinstance(word, str) and word in masks
                    and isinstance(guess, str) and re.fullmatch(r"[A-Za-z]+", guess)
                    and len(guess) == len(masks[word])
                    and not re.fullmatch(masks[word], guess.upper())):
                note = (f"Protocol deviation: {payload['persona']}, turn {len(payload['history']) + 1}, "
                        f"{word}: guess {guess} broke visible letters twice. Scored as a pass (miss).")
                log = self.operation.root / "v2" / "ISSUES.md"
                if note not in log.read_text(encoding="utf8"):
                    self.operation.issue(note)
                result = dict(word=word, action="pass", guess="", support="unknown",
                              citations=[], rival="", confidence="unknown")
        return result

    def _request(self, role, system, payload):
        self.operation.guard()
        send = requests.post
        success_headers = None

        def post(url, **kwargs):
            nonlocal success_headers
            if url != provider.URL or kwargs["json"]["model"] != provider.MODEL:
                raise Stop("Unexpected hosted provider or model.")
            for attempt in range(3):
                if attempt:
                    self.reserve(self.size)
                try:
                    request = kwargs
                    if self.extra:
                        cap = kwargs["json"]["max_completion_tokens"] + max(
                            0, min(self.extra, MINUTE_TOKENS - self.size))
                        request = {**kwargs, "json": {**kwargs["json"], "max_completion_tokens": cap}}
                        self.operation.issue(
                            f"Protocol deviation: retry sent with max_completion_tokens={cap}.")
                    response = send(url, **request)
                except (requests.Timeout, requests.ConnectionError):
                    reason = "Groq connection interrupted."
                    wake = time.time() + 15 * (attempt + 1)
                else:
                    if response.status_code in (401, 403):
                        raise Stop(f"Groq authorization rejected (HTTP {response.status_code}).")
                    if response.status_code == 400 and self.invalid_json(response):
                        identity = digest([self.scope, role, kwargs["json"]])
                        path = self.cache / (identity + "-0.json")
                        if path.exists():
                            raise Stop("A hosted response appeared during the request.")
                        provider.save(path, dict(
                            role=role, model=provider.MODEL, request=identity,
                            http_status=400, code="json_validate_failed", action=None,
                        ))
                        context = ""
                        if role == "player" and payload["persona"] in LIMITS:
                            context = f" for {payload['persona']}, turn {len(payload['history']) + 1}"
                        self.operation.issue(
                            f"Groq rejected generated JSON{context}. Saved a null action for "
                            "the existing format validator. The provider error costs no miss."
                        )
                        raise InvalidOutput
                    if response.status_code == 200:
                        success_headers = response.headers
                        return response
                    if response.status_code == 429:
                        reason = "Groq rate limited the study."
                        now = time.time()
                        header = response.headers.get("retry-after")
                        wake = retry_after(header, now)
                        provider.save(self.cooldown, dict(wake=wake))
                        if self.provider_paced:
                            reset = quota_reset(response.headers, now)
                            if reset is not None:
                                wake = max(wake, reset) if header else reset
                                provider.save(self.cooldown, dict(wake=wake))
                    elif response.status_code in (500, 502, 503, 504):
                        reason = f"Groq temporarily unavailable (HTTP {response.status_code})."
                        wake = time.time() + 15 * (attempt + 1)
                    else:
                        raise Stop(f"Groq request stopped on HTTP {response.status_code}.")
                if not attempt:
                    self.operation.issue(reason + " The request was metered locally.")
                if attempt == 2:
                    raise Stop(reason + " Retry limit reached.")
                self.operation.wait(wake, "retry", reason)

        # Reuse the pinned request construction, cache fingerprint and response parsing.
        transport = SimpleNamespace(post=post, RequestException=requests.RequestException)
        with patch.multiple(provider, requests=transport, key=lambda _root: self.secret):
            try:
                action = super().__call__(role, system, payload)
            except InvalidOutput:
                return None
        if self.provider_paced and success_headers is not None:
            wake = quota_reset(success_headers, time.time())
            if wake is not None:
                provider.save(self.cooldown, dict(wake=wake))
        if role == "plan" and "Correct this format" in system and isinstance(action, dict):
            # Keep the original provider output in cache. Only discard impossible
            # optional links before the existing strict validator checks the plan.
            from copy import deepcopy
            action = deepcopy(action)
            for fan, plan in (action.get("plans") or {}).items():
                order = plan.get("order")
                edges = plan.get("edges")
                if not isinstance(order, list) or not isinstance(edges, list):
                    continue
                kept = []
                for edge in edges:
                    if (isinstance(edge, list) and len(edge) == 2
                            and edge[0] in order and edge[1] in order
                            and order.index(edge[0]) < order.index(edge[1])
                            and (edge in payload["crossings"] or edge[::-1] in payload["crossings"])
                            and edge not in kept):
                        kept.append(edge)
                if kept != edges and fan in LIMITS:
                    note = f"Planner correction for {fan} omitted {len(edges)-len(kept)} impossible or repeated links. Raw response retained. Forecast order and solves unchanged."
                    log = self.operation.root / "v2" / "ISSUES.md"
                    if note not in log.read_text(encoding="utf8"):
                        self.operation.issue(note)
                plan["edges"] = kept
        return action

    @staticmethod
    def invalid_json(response):
        try:
            return response.json()["error"]["code"] == "json_validate_failed"
        except (ValueError, KeyError, TypeError):
            return False


class InvalidOutput(Exception):
    """The exact provider-confirmed validation failure is already cached."""


def resume(operation, *, provider_paced=False):
    with exclusive(operation.home / "worker.lock"):
        try:
            operation.guard()
            days, counter = operation.validate()
            ask = ResumeGroq(operation, counter, provider_paced=provider_paced)
            ask.wait_for_quota()
            operation.status("running", "The pinned Groq study is running.")
            experiment.run(days, ask, operation.out, counter, "test")
            operation.status("complete", "Learning and frozen evaluation are complete.")
        except (Exception, KeyboardInterrupt) as error:
            if isinstance(error, Stop):
                message = str(error)
            elif isinstance(error, provider.Paused) and str(error) in (
                "Missing Groq key in GROK_API_KEY. No request sent.",
                "Model mismatch.", "Malformed provider envelope.",
            ):
                message = str(error)
            elif isinstance(error, KeyboardInterrupt):
                message = "The resume worker was interrupted."
            elif isinstance(error, ValueError) and (
                str(error).startswith("Invalid player output after retry:")
                or " response rejected after correction:" in str(error)
            ):
                message = f"The validator rejected the model response: {error}"
            else:
                message = f"The resume worker stopped on {type(error).__name__}."
            try:
                operation.issue(message)
            finally:
                try:
                    operation.status("stopped", message)
                except Exception:
                    print("Public progress could not be refreshed.")
            raise Stop(message) from None


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--groq-free", action="store_true", help="Confirm the existing account is free.")
    cli.add_argument("--check", action="store_true", help="Check local inputs without sending requests.")
    cli.add_argument("--provider-paced", action="store_true",
                     help="Use Groq's daily quota with local minute pacing and metering.")
    args = cli.parse_args()
    if args.provider_paced and not args.groq_free:
        cli.error("--provider-paced requires --groq-free.")
    if not (args.groq_free or args.check):
        cli.error("Specify --groq-free to resume or --check for offline validation.")
    operation = Operation(experiment.ROOT)
    try:
        if args.check:
            operation.validate()
            now = time.time()
            active, wake = budget_slot(
                ledger_rows(operation.meter), now, 0, provider_paced=args.provider_paced,
            )
            print(f"Pinned inputs verified. {len(active)} active reservations. "
                  f"Next local count slot {progress.stamp(wake)}.")
        else:
            if experiment.ROOT.resolve() != PROJECT.resolve():
                raise Stop("Run the worker from the existing pinned study project.")
            resume(operation, provider_paced=args.provider_paced)
    except Stop as error:
        cli.exit(1, f"{error}\n")
    except Exception as error:
        cli.exit(1, f"Local study check stopped on {type(error).__name__}.\n")


if __name__ == "__main__":
    main()
