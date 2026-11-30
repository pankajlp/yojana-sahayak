#!/usr/bin/env python3
"""Chat with the bot in the terminal, without WhatsApp.

    python3 bot/simulate.py
Type replies as a user would. Start a line with "v:" to pretend it was a voice note
(e.g. "v: सुनीता देवी"), so you can try the spoken read-back and confirmation.
Buttons show as [id] title — type the id, the title, or anything a user might say.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import data  # noqa: E402
from engine import Engine  # noqa: E402


def show(messages):
    for m in messages:
        print("\n🤖 " + m["body"].replace("\n", "\n   "))
        if m["type"] == "buttons":
            print("   " + "   ".join(f"[{b['id']}] {b['title']}" for b in m["buttons"]))


def main():
    engine, sess = Engine(data.load()), {"wa": "919800000000"}
    print("Yojana Sahayak simulator — Ctrl+C to quit. Prefix with 'v:' to simulate a voice note.")
    show(engine.handle(sess, "नमस्ते"))
    while True:
        try:
            line = input("\n👤 ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        voice = line.lower().startswith("v:")
        show(engine.handle(sess, line[2:].strip() if voice else line, voice=voice))


if __name__ == "__main__":
    main()
