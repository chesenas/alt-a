#!/usr/bin/env python3
"""Monitor alt.fun MARKETS underlyings and notify on Telegram when new symbols appear."""

import json
import logging
import os
import sys
import time
from pathlib import Path

import httpx
import telebot
from dotenv import load_dotenv

API_URL = "https://api.alt.fun/api/v1/assets"
POLL_INTERVAL_SEC = 15
STATE_FILE = Path(__file__).resolve().parent / "known_symbols.json"


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )


def load_known_symbols() -> set[str]:
    if not STATE_FILE.exists():
        return set()
    try:
        with STATE_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return set(data)
        logging.warning("Invalid state file format, starting fresh")
        return set()
    except (json.JSONDecodeError, OSError) as exc:
        logging.warning("Could not read state file (%s), starting fresh", exc)
        return set()


def save_known_symbols(symbols: set[str]) -> None:
    with STATE_FILE.open("w", encoding="utf-8") as f:
        json.dump(sorted(symbols), f, ensure_ascii=False, indent=2)


def fetch_underlying_symbols(client: httpx.Client) -> set[str]:
    response = client.get(API_URL)
    response.raise_for_status()
    payload = response.json()

    if payload.get("status") != "success":
        raise ValueError(f"API returned non-success status: {payload.get('status')}")

    underlying = payload["data"]["underlying"]
    return {item["symbol"] for item in underlying}


def format_new_symbol_message(symbol: str) -> str:
    return (
        "alt 🚨 【新底池上线！】可以立刻创建 altcoin\n"
        f"Symbol: {symbol}"
    )


def notify_new_symbols(bot: telebot.TeleBot, chat_id: str, symbols: list[str]) -> None:
    for symbol in sorted(symbols):
        text = format_new_symbol_message(symbol)
        bot.send_message(chat_id, text)
        logging.info("Sent alert for new symbol: %s", symbol)


def main() -> None:
    setup_logging()
    load_dotenv()

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token:
        logging.error("TELEGRAM_BOT_TOKEN is not set")
        sys.exit(1)
    if not chat_id:
        logging.error("TELEGRAM_CHAT_ID is not set")
        sys.exit(1)

    bot = telebot.TeleBot(token)
    known = load_known_symbols()
    is_first_run = len(known) == 0

    if is_first_run:
        logging.info("No saved symbols yet — first poll will seed baseline without alerts")

    logging.info("Starting alt.fun underlying monitor (poll every %ss)", POLL_INTERVAL_SEC)

    with httpx.Client(timeout=30.0) as client:
        while True:
            try:
                current = fetch_underlying_symbols(client)
                new_symbols = current - known

                if new_symbols:
                    if is_first_run:
                        logging.info(
                            "Baseline seeded with %d symbol(s), no alerts on first run",
                            len(current),
                        )
                        is_first_run = False
                    else:
                        notify_new_symbols(bot, chat_id, list(new_symbols))

                    known |= new_symbols
                    save_known_symbols(known)
                    logging.info("Known symbols: %d", len(known))
                else:
                    logging.debug("No new symbols (%d tracked)", len(known))

            except httpx.HTTPError as exc:
                logging.error("HTTP request failed: %s", exc)
            except (KeyError, TypeError, ValueError) as exc:
                logging.error("Unexpected API response shape: %s", exc)
            except telebot.apihelper.ApiException as exc:
                logging.error("Telegram API error: %s", exc)
            except Exception as exc:
                logging.exception("Unhandled error: %s", exc)

            time.sleep(POLL_INTERVAL_SEC)


if __name__ == "__main__":
    main()
