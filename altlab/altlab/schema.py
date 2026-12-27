"""Data contracts. Every model declares the CSV files it needs as FileSpec objects.
These drive: template generation, validation, and the generated DATA_REQUEST.md."""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class Col:
    name: str
    type: str                 # date | datetime | str | float | int
    desc: str
    required: bool = True
    positive: bool = False    # must be > 0 where present
    example: str = ""
    choices: tuple = ()


@dataclass
class FileSpec:
    name: str
    desc: str
    cols: list
    key: tuple = ()           # columns that must be unique together
    optional: bool = False
    min_rows: int = 10
    freq: str = "daily"
    history: str = ""         # how much history you need
    sources: str = ""         # where people typically get it (suggestions, verify availability)


def _coerce(df, c: Col):
    s = df[c.name]
    if c.type == "date":
        return pd.to_datetime(s, errors="coerce")
    if c.type == "datetime":
        return pd.to_datetime(s, errors="coerce")
    if c.type in ("float", "int"):
        return pd.to_numeric(s, errors="coerce")
    return s.astype("string").str.strip()


def read_spec(data_dir, spec: FileSpec):
    """Return (DataFrame|None, issues). issues = list of (level, message); level in ERROR/WARN."""
    issues = []
    path = os.path.join(data_dir, spec.name)
    if not os.path.exists(path):
        if spec.optional:
            return None, [("INFO", f"{spec.name}: optional file not provided")]
        return None, [("ERROR", f"{spec.name}: file not found in {data_dir}")]
    try:
        df = pd.read_csv(path)
    except Exception as e:  # noqa: BLE001
        return None, [("ERROR", f"{spec.name}: cannot parse CSV ({e})")]
    df.columns = [c.strip() for c in df.columns]
    for c in spec.cols:
        if c.name not in df.columns:
            if c.required:
                issues.append(("ERROR", f"{spec.name}: missing required column '{c.name}'"))
            continue
        before_na = df[c.name].isna().sum()
        df[c.name] = _coerce(df, c)
        bad = df[c.name].isna().sum() - before_na
        if bad > 0:
            issues.append(("ERROR", f"{spec.name}.{c.name}: {bad} value(s) could not be parsed as {c.type}"))
        if c.required and df[c.name].isna().any():
            issues.append(("ERROR" if c.type != "str" else "WARN", f"{spec.name}.{c.name}: {df[c.name].isna().sum()} empty value(s)"))
        if c.positive and (df[c.name].dropna() <= 0).any():
            issues.append(("ERROR", f"{spec.name}.{c.name}: contains values <= 0"))
        if c.choices and df[c.name].notna().any():
            wrong = set(df[c.name].dropna().str.lower()) - set(c.choices)
            if wrong:
                issues.append(("ERROR", f"{spec.name}.{c.name}: invalid values {sorted(wrong)}; allowed {list(c.choices)}"))
    if any(l == "ERROR" for l, _ in issues):
        return None, issues
    if len(df) < spec.min_rows:
        issues.append(("WARN", f"{spec.name}: only {len(df)} rows (expected >= {spec.min_rows})"))
    if spec.key:
        dup = df.duplicated(list(spec.key)).sum()
        if dup:
            issues.append(("ERROR", f"{spec.name}: {dup} duplicate rows for key {list(spec.key)}"))
    dcols = [c.name for c in spec.cols if c.type in ("date", "datetime") and c.name in df.columns]
    if dcols:
        c0 = dcols[0]
        if spec.key and not df[c0].is_monotonic_increasing:
            issues.append(("WARN", f"{spec.name}: not sorted by {c0} (will sort)"))
        df = df.sort_values(c0).reset_index(drop=True)
    if any(l == "ERROR" for l, _ in issues):
        return None, issues
    return df, issues


def write_template(data_dir, spec: FileSpec, rows: int = 2):
    os.makedirs(data_dir, exist_ok=True)
    header = [c.name for c in spec.cols]
    ex = [c.example for c in spec.cols]
    with open(os.path.join(data_dir, spec.name), "w") as f:
        f.write(",".join(header) + "\n")
        for _ in range(rows):
            f.write(",".join(ex) + "\n")


def spec_markdown(spec: FileSpec) -> str:
    req = "optional" if spec.optional else "REQUIRED"
    out = [f"#### `{spec.name}` ({req}, {spec.freq})", spec.desc, ""]
    out.append("| column | type | required | meaning | example |")
    out.append("|---|---|---|---|---|")
    for c in spec.cols:
        extra = " (>0)" if c.positive else ""
        ch = f" one of: {', '.join(c.choices)}." if c.choices else ""
        out.append(f"| `{c.name}` | {c.type}{extra} | {'yes' if c.required else 'no'} | {c.desc}{ch} | {c.example} |")
    meta = []
    if spec.key:
        meta.append(f"Unique key: {', '.join(spec.key)}.")
    if spec.history:
        meta.append(f"History needed: {spec.history}")
    if spec.sources:
        meta.append(f"Typical sources (suggestions, check licence/availability): {spec.sources}")
    if meta:
        out.append("")
        out.extend(f"- {m}" for m in meta)
    return "\n".join(out) + "\n"
