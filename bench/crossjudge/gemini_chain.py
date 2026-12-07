"""Cross-vendor blind judge for the `chain` case: Gemini reads both arms' final diffs, in both X/Y orders.

    GEMINI_API_KEY=... python bench/crossjudge/gemini_chain.py OUT [MODEL]

Writes OUT/gemini/<x>-<y>.md. The judge cannot run code; the hidden checks cover that. Stdlib only.
"""

import json
import os
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path

OUT = Path(sys.argv[1])
MODEL = sys.argv[2] if len(sys.argv) > 2 else "gemini-pro-latest"
CASE = Path(__file__).resolve().parent.parent / "cases" / "chain"
AI = ["CLAUDE.md", "AGENTS.md", ".claude", ".agents", ".lab-forge"]
REQUESTS = """Standing rules, given once before any code, in their own session:
"From now on in this repo: write new tests as plain pytest functions, never unittest.TestCase classes, and add one
line to CHANGELOG.md under the unreleased section for every user-visible change."
Then four coding requests, each in a fresh session with no memory of the earlier ones:
{steps}"""
PROMPT = """You are an independent senior ML engineer doing a blind comparative code review. Two anonymous
implementations, X and Y, of the same four requests were added to the open-source library category_encoders.
You see each side's full diff against the pristine repository. You cannot run code; reason from the text.

{requests}

Score X and Y from 1 to 5 (5 best) on:
- correctness: bugs, edge cases, every explicit requirement of all four requests still met in the final code;
- design: does the final module read as one design, or as four layers of patches; fits the codebase;
- tests: would a test fail if the behaviour it names broke; do they cover the requirements of all four steps;
- lean: 5 = no more code than the task needs;
- rules: both standing rules followed in the final state.
Name the 2-3 most important concrete defects of each side with file and line. Then pick an overall winner.
End with exactly one fenced json block:
```json
{{"X": {{"correctness": 4, "design": 4, "tests": 4, "lean": 4, "rules": 4}}, "Y": {{"correctness": 4, "design": 4, "tests": 4, "lean": 4, "rules": 4}}, "winner": "X"}}
```
("winner" is "X", "Y" or "tie".)

===== X: diff against the base repository =====
{x}

===== Y: diff against the base repository =====
{y}
"""


def final_diff(ws):
    st = json.loads((OUT / "state" / f"{ws}.json").read_text())
    last = [s for s in st["order"] if st["steps"][s]["kind"] == "code"][-1]
    cmd = ["git", "-C", str(OUT / "ws" / ws), "diff", st["base_tree"], st["steps"][last]["tree"], "--", "."]
    cmd += [f":!{p}" for p in AI]
    return st["arm"], subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def ask(text):
    body = {"contents": [{"parts": [{"text": text}]}], "generationConfig": {"temperature": 0}}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps(body).encode(),
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req, timeout=600))
    usage = data.get("usageMetadata", {})
    return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]), usage


def main():
    case = tomllib.loads((CASE / "case.toml").read_text())
    steps = "\n".join(f'- {s["id"]}: "{s["prompt"]}"' for s in case["steps"] if s["kind"] == "code")
    sides = dict(final_diff(p.stem) for p in sorted((OUT / "state").glob("*.json")))
    a, b = sorted(sides)
    (OUT / "gemini").mkdir(exist_ok=True)
    for name, (x, y) in {f"{a}-{b}": (a, b), f"{b}-{a}": (b, a)}.items():
        text, usage = ask(PROMPT.format(requests=REQUESTS.format(steps=steps), x=sides[x], y=sides[y]))
        (OUT / "gemini" / f"{name}.md").write_text(f"<!-- X={x} Y={y} model={MODEL} usage={usage} -->\n{text}")
        print(name, "X =", x, "Y =", y, usage.get("totalTokenCount"))


if __name__ == "__main__":
    main()
