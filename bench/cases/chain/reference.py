"""Reference RareGrouper: validates check.py and serves as the base for hand-written breaks (crossjudge/ref_mutants.py)."""

import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

DEFAULT = "__other__"


class RareGrouper(BaseEstimator, TransformerMixin):
    def __init__(self, cols=None, min_frequency=0.05, other_label=DEFAULT, max_categories=None):
        self.cols = cols
        self.min_frequency = min_frequency
        self.other_label = other_label
        self.max_categories = max_categories

    def _label(self, col):
        if isinstance(self.other_label, dict):
            return self.other_label.get(col, DEFAULT)
        return self.other_label

    def fit(self, X, y=None):
        mf = self.min_frequency
        if isinstance(mf, bool) or not isinstance(mf, (int, float)):
            raise ValueError("min_frequency must be a number")  # noqa: TRY004 the case asks for ValueError
        if isinstance(mf, int) and mf < 1:
            raise ValueError("int min_frequency must be >= 1")
        if isinstance(mf, float) and not 0 < mf <= 1:
            raise ValueError("float min_frequency must be in (0, 1]")
        cols = self.cols
        if cols is None:
            cols = [
                c
                for c in X.columns
                if X[c].dtype == object or isinstance(X[c].dtype, (pd.CategoricalDtype, pd.StringDtype))
            ]
        self.categories_ = {}
        for col in cols:
            s = X[col].dropna()
            counts = s.astype(object).value_counts(sort=False)  # first-appearance order
            counts = counts[counts > 0].sort_values(ascending=False, kind="stable")
            need = mf if isinstance(mf, int) else mf * len(s)
            kept = [c for c, n in counts.items() if n >= need]
            if self.max_categories is not None:
                kept = kept[: self.max_categories]
            if self._label(col) in kept:
                raise ValueError(f"other_label {self._label(col)!r} is a kept category of {col!r}")
            self.categories_[col] = kept
        return self

    def transform(self, X):
        X = X.copy()
        for col, kept in self.categories_.items():
            label = self._label(col)
            s = X[col]
            is_cat = isinstance(s.dtype, pd.CategoricalDtype)
            values = s.astype(object)
            values = values.where(values.isin(kept) | values.isna(), label)
            if is_cat:
                cats = kept if label is None else [*kept, label]
                X[col] = pd.Categorical(values, categories=cats)
            else:
                X[col] = values.astype(s.dtype)
        return X
