"""Cross-vendor blind judge for the `issues` case: Gemini compares both arms' patches per issue, with the
maintainers' fix as the reference. One call per X/Y order, all issues in one prompt.

    GEMINI_API_KEY=... python bench/crossjudge/gemini_issues.py OUT [MODEL]

Writes OUT/gemini/<x>-<y>.md. The judge cannot run code; the maintainers' tests cover that. Stdlib only.
"""

import json
import os
import sys
import tomllib
import urllib.request
from pathlib import Path

OUT = Path(sys.argv[1])
MODEL = sys.argv[2] if len(sys.argv) > 2 else "gemini-pro-latest"
CASE = Path(__file__).resolve().parent.parent / "cases" / "issues"
PROMPT = """You are an independent senior ML engineer doing a blind comparative code review. For each of {n} real
bug reports from the tracker of the open-source library category_encoders you see: the report, the fix the
maintainers merged (source files only), and two anonymous patches, X and Y, written by two coding agents that did
not see that fix. X is the same agent in every issue, and so is Y. You cannot run code; reason from the text.

For each issue score X and Y from 1 to 5 (5 best) on:
- fix: does it fix the reported bug at the right place, for the right reason, without breaking other behaviour;
- minimal: 5 = no larger than the problem needs (the maintainers' fix shows the scale), nothing unrequested;
- test: would its regression test fail if the bug came back, and does it fit the existing tests.
Then name a winner per issue ("X", "Y" or "tie") and overall. Give one sentence per issue on the main difference.
End with exactly one fenced json block:
```json
{{"issues": {{"I530": {{"X": {{"fix": 4, "minimal": 4, "test": 4}}, "Y": {{"fix": 4, "minimal": 4, "test": 4}}, "winner": "tie"}}}}, "overall": "X"}}
```
{body}
"""


def ask(text):
    body = {"contents": [{"parts": [{"text": text}]}], "generationConfig": {"temperature": 0}}
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        data=json.dumps(body).encode(),
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req, timeout=900))
    return "".join(p.get("text", "") for p in data["candidates"][0]["content"]["parts"]), data.get("usageMetadata", {})


case = tomllib.loads((CASE / "case.toml").read_text())
ws = {json.loads(p.read_text())["arm"]: p.stem for p in (OUT / "state").glob("*.json")}
(OUT / "gemini").mkdir(exist_ok=True)
a, b = sorted(ws)
for name, (x, y) in {f"{a}-{b}": (a, b), f"{b}-{a}": (b, a)}.items():
    parts = []
    for s in case["steps"]:
        sid = s["id"]
        issue = s["prompt"].split("\n\n", 1)[1]
        parts.append(
            f"\n################ {sid}\n===== Report\n{issue}\n\n===== Maintainers' fix (reference)\n{(CASE / 'upstream' / sid / 'upstream-fix.diff').read_text()}"
            f"\n===== Patch X\n{(OUT / 'logs' / ws[x] / f'{sid}.patch').read_text()}\n===== Patch Y\n{(OUT / 'logs' / ws[y] / f'{sid}.patch').read_text()}"
        )
    text, usage = ask(PROMPT.format(n=len(case["steps"]), body="".join(parts)))
    (OUT / "gemini" / f"{name}.md").write_text(f"<!-- X={x} Y={y} model={MODEL} usage={usage} -->\n{text}")
    print(name, "X =", x, "Y =", y, usage.get("totalTokenCount"))
