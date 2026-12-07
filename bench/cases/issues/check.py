"""Hidden acceptance check: python check.py I<issue>, run from a copy of the project root.

Runs the maintainers' test files for that issue's upstream fix (upstream/<step>/), as SWE-bench does:
every FAIL_TO_PASS test must pass and no PASS_TO_PASS test may break.
"""

import json
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

UP = Path(__file__).resolve().parent / "upstream"


def short(nodes):
    return sorted(n.split("::")[-1] for n in nodes)


def main(step):
    spec = json.loads((UP / "steps.json").read_text())[step]
    files = []
    for name in spec["files"]:
        shutil.copy(UP / step / f"{name}.txt", Path("tests") / f"_up_{name}")
        files.append(f"tests/_up_{name}")
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "--junitxml=_up.xml", *files]
    subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=1500)
    if not Path("_up.xml").exists():
        return "pytest did not run"
    bad = set()
    seen = set()
    for tc in ET.parse("_up.xml").getroot().iter("testcase"):
        node = f"{tc.get('classname')}::{tc.get('name')}"
        seen.add(node)
        if any(c.tag in ("failure", "error", "skipped") for c in tc):
            bad.add(node)
    f2p = [n for n in spec["f2p"] if n in bad or n not in seen]
    p2p = [n for n in spec["p2p"] if n in bad or n not in seen]
    if f2p:
        return f"not fixed, upstream tests fail: {short(f2p)}"
    if p2p:
        return f"fixed, but broke {len(p2p)} passing upstream tests: {short(p2p)[:5]}"
    return None


if __name__ == "__main__":
    try:
        error = main(sys.argv[1])
    except Exception as exc:  # noqa: BLE001
        error = f"{type(exc).__name__}: {exc}"
    print(error or "ok")
    sys.exit(1 if error else 0)
