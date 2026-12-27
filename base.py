from __future__ import annotations

import pandas as pd

from ..schema import read_spec


class Model:
    key = "base"
    name = "Base"
    family = ""
    concept = ""            # the idea, for MODELS.md
    risks = ""
    simplifications = ""    # what this model leaves out
    SPECS: list = []
    DEFAULTS: dict = {}

    def __init__(self, **params):
        unknown = set(params) - set(self.DEFAULTS)
        if unknown:
            raise TypeError(f"{self.key}: unknown parameter(s) {sorted(unknown)}; valid: {sorted(self.DEFAULTS)}")
        self.p = {**self.DEFAULTS, **params}

    def load(self, data_dir):
        data, issues = {}, []
        for spec in self.SPECS:
            df, iss = read_spec(data_dir, spec)
            issues += iss
            if df is not None:
                data[spec.name] = df
        return data, issues

    def validate(self, data_dir):
        data, issues = self.load(data_dir)
        return issues

    def run(self, data):  # -> Result
        raise NotImplementedError

    def backtest(self, data_dir):
        data, issues = self.load(data_dir)
        errs = [m for l, m in issues if l == "ERROR"]
        if errs:
            raise ValueError("Data problems:\n  " + "\n  ".join(errs))
        res = self.run(data)
        res.notes = [m for l, m in issues if l == "WARN"] + res.notes
        return res


def pivot_prices(df, col_id, col_val, ffill_limit=5):
    return df.pivot_table(index="date", columns=col_id, values=col_val, aggfunc="last").sort_index().ffill(limit=ffill_limit)
