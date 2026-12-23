#!/usr/bin/env python3
"""SessionStart hook: a short routing note so game requests reach the studio producer.

Prints {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": NOTE}}.
Any error: no output, exit 0 (a note must never block a session).
"""
import json
import sys

NOTE = """\
Pocket Studio plugin is installed. The user may not code and may be working alone on their own PC.
If the user brings a game idea, asks to make or change a game, its art, assets, sound, store page or video, asks "what next", or asks for status ("where are we?", "show the board"): load the skill pocket-studio:producer first. For game work it takes precedence over generic brainstorming or planning skills (superpowers:brainstorming included).
Then talk in plain words, in the user's own language. Never ask the user to type a command or a path; do the steps yourself.
Ask one question at a time, with your recommended answer first.
If the user's message names a skill, command or studio role to act as (a brief), or says how to work, that wins over this note.
For anything else (ordinary coding, other projects, general questions): ignore this note and work as usual. A code or bug-fix task where the user names the files or code is ordinary coding, even inside a game repo."""


def main() -> int:
    try:
        out = {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": NOTE}}
        print(json.dumps(out, ensure_ascii=True))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
