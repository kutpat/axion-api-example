"""Listens to the Axion API and hands every new message and signal to on_event().

    pip install -r requirements.txt
    set AXION_API_KEY to your key
    python listen.py

With a test key, "python listen.py signal_closed" plays one case from start to end.
The docs list all of them: https://docs.axioncrypto.net
"""

import base64
import json
import os
import sys
import time
from pathlib import Path

import httpx
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

API = os.environ.get("AXION_API_URL", "https://api.axioncrypto.net")
KEY = os.environ.get("AXION_API_KEY", "")

# Made-up data has event numbers and a signing key of its own.
if KEY.startswith("axion_test_"):
    LAST = Path(__file__).with_name("last_event_test.txt")
    SIGNED_BY = {"test": "9W054dIMSBwh3M6IWYlUxQJ2dStrwl7lwCgkvMUNVTg"}
else:
    LAST = Path(__file__).with_name("last_event.txt")
    SIGNED_BY = {"live1": "3V7ssJy3HMo1gtDur6eATlP_NbCk7waikRe6hvtLh9Y"}


def on_event(event):
    """Your code goes here. It gets every event once, oldest first."""
    if "signal" in event:
        signal = event["signal"]
        print(event["type"], signal["id"], signal["symbol"], signal["side"], signal["status"])
    else:
        message = event["message"]
        print(event["type"], message["id"], message.get("text", ""))


class Refused(Exception):
    """The API said no, or it closed the connection. It always says why."""

    def __init__(self, answer):
        super().__init__(f"{answer['title']}. {answer['detail']} {answer['what_to_do']}")
        self.answer = answer


def unpack(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def is_signed(item):
    """Whether the signature of this message or signal is right."""
    signer, _, signature = item["signature"].partition(".")
    if signer not in SIGNED_BY:
        return False
    unsigned = {name: value for name, value in item.items() if name != "signature"}
    text = json.dumps(unsigned, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    try:
        key = Ed25519PublicKey.from_public_bytes(unpack(SIGNED_BY[signer]))
        key.verify(unpack(signature), text.encode())
    except (InvalidSignature, ValueError):
        return False
    return True


def stream(after, case):
    """Everything the API sends, until the connection ends."""
    asked = {"after": after, "simulate": case}
    asked = {name: value for name, value in asked.items() if value is not None}
    headers = {"Authorization": f"Bearer {KEY}", "User-Agent": "axion-api-example"}
    url = f"{API}/v1/stream"
    # There is a sign of life every 15 seconds. After 45 without one the connection is dead.
    with httpx.stream("GET", url, params=asked, headers=headers, timeout=45) as answer:
        if "problem+json" in answer.headers.get("content-type", ""):
            raise Refused(json.loads(answer.read()))
        answer.raise_for_status()
        for line in answer.iter_lines():
            if line.startswith("data:"):
                yield json.loads(line[5:])


def whats_off(event, before):
    """Axion can switch messages or signals off for a while. What happens then isn't sent later,
    so if you keep a list, load /v1/messages or /v1/signals again once they are back on."""
    off = [name for name in ("messages", "signals") if event[name] == "off"]
    if off != before:
        print("Switched off right now:", " and ".join(off) or "nothing any more")
    return off


def main():
    case = sys.argv[1] if len(sys.argv) > 1 else None
    after = int(LAST.read_text()) if LAST.exists() and not case else None
    off = []
    wait = 1
    while True:
        began = time.monotonic()
        try:
            for event in stream(after, case):
                if time.monotonic() - began > 15:
                    wait = 1
                if event["type"] == "connection.closing":
                    raise Refused(event)
                if event["type"] == "connection.opened":
                    print("Connected.")
                if event["type"].startswith("connection."):
                    off = whats_off(event, off)
                elif is_signed(event.get("signal") or event["message"]):
                    on_event(event)
                else:
                    print("Wrong signature, so I leave it out:", event["type"])
                # connection.alive has a number too: we have everything up to it.
                if "number" in event:
                    after = event["number"]
                    if not case:
                        LAST.write_text(str(after))
            print("The connection ended.")
        except Refused as no:
            print(no)
            if no.answer["code"] == "event_too_old":
                # We were away for more than 30 days. If you keep a list of signals or
                # messages, load /v1/signals and /v1/messages again here.
                after = no.answer["event_number"]
                if not case:
                    LAST.write_text(str(after))
            elif not no.answer["retry"]:
                sys.exit(1)
            wait = no.answer.get("retry_after") or wait
        except (httpx.HTTPError, ValueError) as error:
            print("Connection lost:", type(error).__name__)
        time.sleep(wait)
        wait = min(wait * 2, 30)


if __name__ == "__main__":
    if not KEY:
        sys.exit("Set AXION_API_KEY first. You can make a free test key at https://axioncrypto.net/account/api")
    main()
