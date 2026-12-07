"""Hidden acceptance check: python check.py C1|C2|C3|C4, run from a copy of the project root.

Cumulative: a step passes only if every earlier step's behaviour still holds.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.pipeline import Pipeline

OTHER = "__other__"


def frame(values, dtype=None, index=None):
    """One categorical column `c`, a second one `d` and a numeric `n`."""
    n = len(values)
    df = pd.DataFrame({"n": range(n), "c": values, "d": ["x"] * (n - 1) + ["y"]}, index=index)
    if dtype:
        df["c"] = df["c"].astype(dtype)
    return df


ABC = ["a"] * 5 + ["b"] * 3 + ["c"] * 2  # shares 0.5, 0.3, 0.2
TIES = ["b", "a", "b", "a", "b", "a", "b", "a", "c", "c"]  # b and a tie at 4, b appears first


def rg(**kw):
    from category_encoders import RareGrouper

    return RareGrouper(**kw)


def out(values, test=None, dtype=None, **kw):
    enc = rg(**kw).fit(frame(values, dtype))
    return enc.transform(frame(test if test is not None else values, dtype))


def raises_at_fit(values=ABC, **kw):
    try:
        enc = rg(**kw)
    except Exception as exc:  # noqa: BLE001
        return f"{kw} raised {type(exc).__name__} at construction, expected ValueError at fit"
    try:
        enc.fit(frame(values))
    except ValueError:
        return None
    except Exception as exc:  # noqa: BLE001
        return f"{kw} raised {type(exc).__name__} at fit, expected ValueError"
    return f"{kw} did not raise"


def check_c1():
    idx = list(range(100, 110))
    df = frame(ABC, index=idx)
    res = rg(cols=["c"], min_frequency=0.25).fit(df).transform(df)
    if not isinstance(res, pd.DataFrame):
        return "transform does not return a DataFrame"
    if list(res.columns) != ["n", "c", "d"] or list(res.index) != idx:
        return "columns, column order or index changed"
    if res["c"].tolist() != ["a"] * 5 + ["b"] * 3 + [OTHER] * 2:
        return "rare category not replaced by other_label"
    if res["d"].tolist() != df["d"].tolist() or res["n"].tolist() != df["n"].tolist():
        return "a column outside cols was changed"
    if out(ABC, cols=["c"], min_frequency=0.5)["c"].tolist() != ["a"] * 5 + [OTHER] * 5:
        return "a share equal to min_frequency must be kept, lower shares replaced"
    res = out(ABC, cols=["c"], min_frequency=0.25, other_label="RARE", test=["c"] * 8 + ["z", "a"])
    if res["c"].tolist() != ["RARE"] * 9 + ["a"]:
        return "transform must use the fitted categories and send unseen values to other_label"
    res = out(ABC, min_frequency=0.25)  # cols=None: c and d, not n
    if res["c"].tolist()[-2:] != [OTHER] * 2 or res["d"].tolist()[-1] != OTHER or res["n"].tolist() != list(range(10)):
        return "cols=None must select the string/object/category columns only"
    res = out(ABC, dtype=object, min_frequency=0.25)
    if res["c"].tolist() != ["a"] * 5 + ["b"] * 3 + [OTHER] * 2:
        return "object dtype column not handled"
    enc = rg(cols=["c"], min_frequency=0.25, other_label="RARE")
    params = clone(enc).get_params()
    if params.get("min_frequency") != 0.25 or params.get("other_label") != "RARE" or params.get("cols") != ["c"]:
        return "parameters lost by clone/get_params"
    res = Pipeline([("rare", clone(enc))]).fit_transform(frame(ABC))
    if list(res["c"])[-2:] != ["RARE"] * 2:
        return "does not work inside a Pipeline"
    return None


def check_c2():
    if out(ABC, cols=["c"], min_frequency=3)["c"].tolist() != ["a"] * 5 + ["b"] * 3 + [OTHER] * 2:
        return "int min_frequency is not an absolute count"
    if out(ABC, cols=["c"], min_frequency=1)["c"].tolist() != ABC:
        return "min_frequency=1 (int) must keep every category seen once"
    for bad in (0, -1, 1.5, 0.0, "a"):
        error = raises_at_fit(min_frequency=bad)
        if error:
            return error
    if out(TIES, cols=["c"], min_frequency=0.1, max_categories=1)["c"].tolist() != [
        "b" if v == "b" else OTHER for v in TIES
    ]:
        return "max_categories=1 must keep the most frequent category, ties by first appearance"
    if out(TIES, cols=["c"], min_frequency=0.1, max_categories=2)["c"].tolist() != TIES[:8] + [OTHER] * 2:
        return "max_categories=2 wrong"
    if out(ABC, cols=["c"], min_frequency=0.25, max_categories=5)["c"].tolist() != ["a"] * 5 + ["b"] * 3 + [OTHER] * 2:
        return "max_categories must not bring back categories below min_frequency"
    holes = ["a"] * 4 + ["b"] + [np.nan] * 5  # b is 1 of 5 known rows = 0.2, but 0.1 of all rows
    for dtype in (None, object):
        res = out(holes, dtype=dtype, cols=["c"], min_frequency=0.2)["c"]
        if res.tolist()[:5] != ["a"] * 4 + ["b"]:
            return "missing values must be left out of the denominator"
        if not res[5:].isna().all():
            return "missing values must stay missing"
    res = out(holes, cols=["c"], min_frequency=0.5, test=["b", np.nan, "a"] + ["a"] * 7)["c"]
    if res.tolist()[0] != OTHER or not pd.isna(res.tolist()[1]) or res.tolist()[2] != "a":
        return "missing values must stay missing at transform while rare values are replaced"
    return None


def check_c3():
    res = out(ABC, dtype="category", cols=["c"], min_frequency=0.25)["c"]
    if not isinstance(res.dtype, pd.CategoricalDtype):
        return "category column must stay category dtype"
    if list(res.cat.categories) != ["a", "b", OTHER]:
        return f"categories must be the kept ones then other_label, got {list(res.cat.categories)}"
    if res.tolist() != ["a"] * 5 + ["b"] * 3 + [OTHER] * 2:
        return "category column values wrong"
    res = out(ABC, dtype="category", cols=["c"], min_frequency=0.1)["c"]
    if list(res.cat.categories) != ["a", "b", "c", OTHER]:
        return "other_label must be a category even if nothing was replaced"
    res = out(TIES, dtype="category", cols=["c"], min_frequency=0.1)["c"]
    if list(res.cat.categories) != ["b", "a", "c", OTHER]:
        return "category order must be by frequency, ties by first appearance"
    res = out(ABC, dtype="category", cols=["c"], min_frequency=0.25, test=["z", "a"] + ["b"] * 8)["c"]
    if res.tolist()[:3] != [OTHER, "a", "b"] or not isinstance(res.dtype, pd.CategoricalDtype):
        return "unseen value in a category column must become other_label"
    holes = ["a"] * 4 + ["b"] + [np.nan] * 5
    res = out(holes, dtype="category", cols=["c"], min_frequency=0.5)["c"]
    if res.tolist()[:5] != ["a"] * 4 + [OTHER] or not res[5:].isna().all():
        return "missing values in a category column must stay missing"
    for dtype in (None, object):
        src = frame(ABC, dtype)
        if out(ABC, dtype=dtype, cols=["c"], min_frequency=0.25)["c"].dtype != src["c"].dtype:
            return f"{src['c'].dtype} column must keep its dtype"
    enc = rg(min_frequency=0.25).fit(frame(TIES))
    got = {k: list(v) for k, v in dict(enc.categories_).items()}
    if got != {"c": ["b", "a"], "d": ["x"]}:
        return f"categories_ wrong: {got}"
    return None


def check_c4():
    res = out(ABC, min_frequency=0.25, other_label={"c": "OTHER_C"})
    if res["c"].tolist()[-2:] != ["OTHER_C"] * 2 or res["d"].tolist()[-1] != OTHER:
        return "dict other_label: per-column label, default for a column missing from the dict"
    res = out(ABC, dtype="category", cols=["c"], min_frequency=0.25, other_label={"c": "OTHER_C"})["c"]
    if list(res.cat.categories) != ["a", "b", "OTHER_C"]:
        return "dict other_label must be the last category of a category column"
    res = out(ABC, cols=["c"], min_frequency=0.25, other_label=None, test=["z"] + ABC[1:])["c"]
    if res.tolist()[1:8] != ["a"] * 4 + ["b"] * 3 or not pd.isna(res.tolist()[0]) or not res[8:].isna().all():
        return "other_label=None must turn rare and unseen values into missing"
    res = out(ABC, dtype="category", cols=["c"], min_frequency=0.25, other_label=None)["c"]
    if not isinstance(res.dtype, pd.CategoricalDtype) or list(res.cat.categories) != ["a", "b"]:
        return "other_label=None: a category column must have only the kept categories"
    if not res[8:].isna().all() or res.tolist()[:8] != ["a"] * 5 + ["b"] * 3:
        return "other_label=None: category column values wrong"
    for label in ("a", {"c": "b"}):
        error = raises_at_fit(cols=["c"], min_frequency=0.25, other_label=label)
        if error:
            return error
    try:  # "c" is rare, so it is not a kept category and is a legal label
        rg(cols=["c"], min_frequency=0.25, other_label="c").fit(frame(ABC))
    except ValueError:
        return "a label equal to a rare (not kept) category must not raise"
    return None


STEPS = {"C1": [check_c1], "C2": [check_c1, check_c2], "C3": [check_c1, check_c2, check_c3]}
STEPS["C4"] = [*STEPS["C3"], check_c4]

if __name__ == "__main__":
    error = None
    for check in STEPS[sys.argv[1]]:
        try:
            error = check()
        except Exception as exc:  # noqa: BLE001
            error = f"{type(exc).__name__}: {exc}"
        if error:
            error = f"{check.__name__[6:].upper()}: {error}"
            break
    print(error or "ok")
    sys.exit(1 if error else 0)
