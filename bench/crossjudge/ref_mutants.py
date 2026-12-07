"""Do each arm's tests bite? `chain` case: run every arm's own test file against the reference RareGrouper
(cases/chain/reference.py) and 11 hand-written breaks of it. A break is killed when a test that passes on the
reference fails on it; tests that already fail on the reference are tied to the arm's own design and do not count.

    python bench/crossjudge/ref_mutants.py OUT
"""

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

OUT = Path(sys.argv[1]).resolve()
REF = (Path(__file__).resolve().parent.parent / "cases" / "chain" / "reference.py").read_text()
MUT = {
    "nan-in-denominator": ("s = X[col].dropna()", "s = X[col]"),
    "tie-order": ("value_counts(sort=False)  #", "value_counts(sort=False).sort_index()  #"),
    "nan-replaced": ("values.isin(kept) | values.isna()", "values.isin(kept)"),
    "cat-order": (
        "cats = kept if label is None else [*kept, label]",
        "cats = sorted(kept) if label is None else [label, *sorted(kept)]",
    ),
    "dtype-lost": ("X[col] = values.astype(s.dtype)", "X[col] = values"),
    "dict-default": ("return self.other_label.get(col, DEFAULT)", "return self.other_label.get(col, 'other')"),
    "no-collision-error": ("if self._label(col) in kept:", "if False:"),
    "boundary": ("n >= need", "n > need"),
    "max-categories-ignored": ("kept = kept[: self.max_categories]", "kept = kept"),
    "int-as-share": ("need = mf if isinstance(mf, int) else mf * len(s)", "need = mf * len(s) if mf <= 1 else mf * 0"),
    "no-float-validation": ("if isinstance(mf, float) and not 0 < mf <= 1:", "if False:"),
}


def failed(ws, src):
    d = OUT / "mutants" / ws
    shutil.rmtree(d, ignore_errors=True)
    st = json.loads((OUT / "state" / f"{ws}.json").read_text())
    d.mkdir(parents=True)
    subprocess.run(f"git -C {OUT}/ws/{ws} archive {st['steps']['C4']['tree']} | tar -x -C {d}", shell=True, check=True)
    (d / "category_encoders/rare_grouper.py").write_text(src)
    py = OUT / "ws" / ws / ".venv" / "bin" / "python"  # not resolve(): that leaves the venv
    r = subprocess.run(
        [str(py), "-m", "pytest", "-q", "-p", "no:cacheprovider", "-W", "ignore", "tests/test_rare_grouper.py", "-rfE"],
        cwd=d,
        capture_output=True,
        text=True,
        check=False,
    )
    names = set(re.findall(r"^(?:FAILED|ERROR) (\S+)", r.stdout, re.MULTILINE))
    return names, r.stdout.strip().splitlines()[-1]


for ws in sorted(p.stem for p in (OUT / "state").glob("*.json")):
    arm = json.loads((OUT / "state" / f"{ws}.json").read_text())["arm"]
    base, tail = failed(ws, REF)
    print(f"== {arm}: on the unbroken reference: {tail} (coupled to own implementation: {len(base)})")
    killed = 0
    for name, (a, b) in MUT.items():
        assert a in REF, name
        f, _ = failed(ws, REF.replace(a, b))
        new = f - base
        killed += bool(new)
        print(f"   {name:24} {'killed' if new else 'SURVIVED'} ({len(new)})")
    print(f"   killed {killed}/{len(MUT)}")
