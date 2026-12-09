#!/usr/bin/env python3
"""Best Excuse Wins — deterministic line writer.

Writes ONE sentence — the funniest excuse for missing a deadline — to
/output/entry.txt (or $OUTPUT_PATH).

How it works: a small set of hand-crafted candidate lines is scored
against the judge brief published with the bounty, most important
criterion first:

  1. Stays on subject — an excuse for a missed deadline.
  2. Sounds like a real excuse said out loud — specific voice and detail.
  3. Laugh from surprise, understatement or a sharp turn — not a stock
     phrase or an obvious pun.
  4. Lands on first reading — clear without extra context.
  5. Tight — every word carrying weight.

The best-scoring line is validated (one sentence, 1-140 chars) and
written out. Stdlib only, deterministic, no network, no randomness,
no environment reads beyond the output path override.
"""

import os
import re

OUTPUT_PATH = os.environ.get("OUTPUT_PATH", "/output/entry.txt")

# --- Candidates -----------------------------------------------------------
# All hand-written for this bounty; none is a stock excuse (no dog ate
# the homework, no traffic, no alarm that did not ring, no dead Wi-Fi).
CANDIDATES = [
    # A: the self-sabotage polish loop.
    "I finished it two days early, then spent both days polishing it "
    "until there was nothing left to submit.",
    # B: the charger is held hostage by the very person who set the
    # deadline — a sharp ironic turn on a relatable setup.
    "My laptop died at 99%, and the charger is in the jacket I lent "
    "to the person who set this deadline.",
    # C: version-name dread.
    "I saved it as FINAL at 9am, then spent all day making a FINALLER "
    "that I am still too scared to open.",
    # D: the time-capsule shared drive.
    "I emailed it on time, but to the shared drive from 2019, where it "
    "is being ignored by everyone who has since quit.",
    # E: autocorrect career-ender.
    "I was on the final sentence when autocorrect changed the client's "
    "name to Dear Potato and I had to start my career over.",
]

# --- Scoring --------------------------------------------------------------
# Concrete-detail markers: the specific nouns, numbers and quoted/capped
# tokens that make an excuse sound like something a real person would
# say out loud instead of a generic shrug.
CONCRETE_NOUNS = {
    "laptop", "charger", "jacket", "drive", "autocorrect", "client",
    "deadline", "sentence", "document", "email", "file", "font",
}
CONTRAST_WORDS = {"but", "then", "until", "when", "still", "yet"}
# The authority behind the deadline: when the second half of the line
# points the blame back at the deadline-setter, the excuse boomerangs —
# that is the sharp turn.
AUTHORITY_WORDS = {"client", "boss", "person who set", "manager", "deadline"}


def specificity(line: str) -> float:
    """Specific voice and detail (judge criterion 2)."""
    words = re.findall(r"[A-Za-z0-9%']+", line)
    lower = line.lower()
    hits = 0
    hits += len(re.findall(r"\d+%?|\b\d{4}\b", line))          # numbers/dates
    hits += len(re.findall(r"\b[A-Z]{2,}\b", line))            # FINALLER, FINAL
    hits += sum(1 for w in words if w.lower() in CONCRETE_NOUNS)
    hits += len(re.findall(r"'[^']+'|\"[^\"]+\"", line))        # quoted words
    return min(1.0, hits / 4.0)


def surprise(line: str) -> float:
    """Surprise / sharp turn (judge criterion 3)."""
    lower = line.lower()
    # Split on the contrast: setup vs. turn.
    parts = re.split(r",\s*(?:but|and|then)\s+|\s+then\s+|\s+but\s+", lower)
    score = 0.0
    if any(w in lower.split() for w in CONTRAST_WORDS):
        score += 0.4
    if len(parts) >= 2:
        score += 0.2
        # Boomerang: the turn blames the deadline-setter / the work itself.
        tail = parts[-1]
        if any(a in tail for a in AUTHORITY_WORDS):
            score += 0.4
    return min(1.0, score)


def sayability(line: str) -> float:
    """Sayable out loud, lands on first reading (criteria 2 and 4)."""
    words = re.findall(r"[A-Za-z']+", line)
    if not words:
        return 0.0
    avg_len = sum(len(w) for w in words) / len(words)
    long_words = sum(1 for w in words if len(w) > 9)
    score = 1.0
    score -= max(0.0, avg_len - 4.5) * 0.15
    score -= long_words * 0.15
    return max(0.0, min(1.0, score))


def tightness(line: str) -> float:
    """Every word carrying weight (criterion 5). Sweet spot 90-130 chars."""
    n = len(line)
    if 90 <= n <= 130:
        return 1.0
    if n < 90:
        return max(0.0, 1.0 - (90 - n) / 40.0)
    return max(0.0, 1.0 - (n - 130) / 40.0)


def on_subject(line: str) -> bool:
    """Criterion 1: an excuse for a missed deadline, not another joke."""
    lower = line.lower()
    return any(word in lower for word in (
        "deadline", "submit", "email", "finish", "saved",
        "sentence", "career", "client",
    ))


def score(line: str) -> dict:
    """Weighted score, weights following the judge's criterion order."""
    parts = {
        "specificity": specificity(line),
        "surprise": surprise(line),
        "sayability": sayability(line),
        "tightness": tightness(line),
    }
    total = (
        0.35 * parts["specificity"]
        + 0.35 * parts["surprise"]
        + 0.20 * parts["sayability"]
        + 0.10 * parts["tightness"]
    )
    parts["total"] = round(total, 3)
    parts["on_subject"] = on_subject(line)
    return parts


def is_valid(line: str) -> bool:
    """Gate: UTF-8, 1-140 chars, not only whitespace, exactly one sentence."""
    if not line or not line.strip():
        return False
    if not 1 <= len(line) <= 140:
        return False
    # One sentence: exactly one sentence-ending mark, at the end.
    if line.count(".") + line.count("!") + line.count("?") != 1:
        return False
    if not line.rstrip().endswith((".", "!", "?")):
        return False
    return True


def pick_best(candidates):
    """Return (line, score) of the best on-subject, valid candidate."""
    ranked = []
    for line in candidates:
        if not is_valid(line):
            continue
        s = score(line)
        if not s["on_subject"]:
            continue
        ranked.append((s["total"], line, s))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    return ranked[0][1], ranked[0][2], ranked


def main() -> None:
    line, best, ranked = pick_best(CANDIDATES)
    for total, cand, parts in ranked:
        mark = " <-- winner" if cand == line else ""
        print(f"{total:.3f}  {parts}  {cand!r}{mark}")
    # Why the winner wins: specific concrete detail (99%, charger,
    # jacket, the deadline-setter), a sharp ironic turn (the person who
    # set the deadline is the one holding the charger), sayable in one
    # breath, and tight at 99 characters.
    assert is_valid(line), "winning line failed the gate"
    out_dir = os.path.dirname(OUTPUT_PATH) or "."
    os.makedirs(out_dir, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as fh:
        fh.write(line)
    print(f"wrote {OUTPUT_PATH}: {line!r} ({len(line)} chars)")


if __name__ == "__main__":
    main()
