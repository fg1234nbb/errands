"""python -m altlab <command>"""
import argparse
import os
import sys

import pandas as pd

from . import models as M, synth
from .common import fmt_metrics
from .schema import spec_markdown, write_template

pd.set_option("display.width", 200)


def _kv(s):
    k, v = s.split("=", 1)
    for cast in (int, float):
        try:
            return k, cast(v)
        except ValueError:
            pass
    return k, {"true": True, "false": False, "none": None}.get(v.lower(), v)


def cmd_list(a):
    for i, m in enumerate(M.ALL, 1):
        print(f"{i}. {m.key:<14} {m.name}   [{m.family}]")
        print(f"   needs: {', '.join(s.name + ('?' if s.optional else '') for s in m.SPECS)}")


def cmd_template(a):
    m = M.get(a.model)
    for s in m.SPECS:
        write_template(a.out, s)
    print(f"wrote {len(m.SPECS)} template file(s) to {a.out} (header + 2 example rows; replace with your data)")


def cmd_demo(a):
    keys = list(synth.GENERATORS) if a.model == "all" else [a.model]
    for k in keys:
        out = os.path.join(a.out, k) if a.model == "all" else a.out
        synth.write(k, out)
        print(f"synthetic demo data for {k} -> {out}   (TEST DATA ONLY)")


def cmd_validate(a):
    m = M.get(a.model)
    issues = m.validate(a.data)
    errs = 0
    for lvl, msg in issues:
        print(f"[{lvl}] {msg}")
        errs += lvl == "ERROR"
    print("\nOK - data contract satisfied" if not errs else f"\n{errs} error(s) - fix before running backtest")
    sys.exit(1 if errs else 0)


def cmd_backtest(a):
    m = M.get(a.model, **dict(_kv(x) for x in a.param))
    res = m.backtest(a.data)
    mt = res.metrics()
    print(f"\n{m.name}\n{fmt_metrics(mt) if mt else 'not enough data for metrics'}")
    for k, v in res.extras.items():
        if isinstance(v, (int, float, np_num)):
            print(f"  {k}: {v:,.4f}" if isinstance(v, float) else f"  {k}: {v}")
    for n in res.notes:
        print(f"  note: {n}")
    if res.trades is not None and len(res.trades):
        print(f"\n{len(res.trades)} trade/event rows; last 5:")
        print(res.trades.tail(5).to_string(index=False))
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        res.returns.rename("return").to_csv(os.path.join(a.out, f"{m.key}_returns.csv"))
        if res.trades is not None:
            res.trades.to_csv(os.path.join(a.out, f"{m.key}_trades.csv"), index=False)
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(10, 4))
        res.equity.plot(ax=ax)
        ax.set_title(m.name); ax.grid(alpha=.3)
        fig.savefig(os.path.join(a.out, f"{m.key}_equity.png"), dpi=110, bbox_inches="tight")
        print(f"saved returns/trades/equity chart to {a.out}")


def cmd_datarequest(a):
    with open(a.out, "w") as f:
        f.write(render_data_request())
    print("wrote", a.out)


def render_data_request():
    out = ["# Data request for altlab models\n",
           "Put the CSV files for each model in its own folder (e.g. `data/merger_arb/deals.csv`). Check them with "
           "`python -m altlab validate <model> --data <folder>`. Templates: `python -m altlab template <model> --out <folder>`.\n",
           "General rules: UTF-8 CSV with a header row, ISO dates (`YYYY-MM-DD`), `.` as decimal separator, no thousands separators, "
           "one currency and unit scale per file, empty cell for missing (never 0). Prices must be real historical data including delisted/dead names "
           "wherever relevant. Everything you supply must have been knowable on its date (no restated or back-filled numbers).\n",
           "## Priority order (easiest/cheapest to hardest)\n",
           "1. **fx_carry** - free (FRED / central banks)\n2. **value_quality** - free via SEC EDGAR + a price source; cleanest to test first\n"
           "3. **etf_arb** - issuer websites give NAV history for free\n4. **swap_spread** - Treasury yields free; swap rates need a vendor\n"
           "5. **warrant_hedge** - SPAC warrants are the accessible universe\n6. **convert_arb** - needs bond prices (vendor/TRACE)\n"
           "7. **merger_arb** - needs a deal database that INCLUDES failed deals\n8. **futures_basis** - needs futures settlements + dividend yield\n"
           "9. **market_making** - needs L1 quotes + trades (paid tick data)\n"]
    for m in M.ALL:
        out.append(f"\n---\n\n## {m.name}  (`{m.key}`)\n")
        out.append(f"**Idea.** {m.concept}\n")
        out.append(f"**What it leaves out.** {m.simplifications}\n")
        out.append(f"**Parameters you can tune** (`-p name=value`): " + ", ".join(f"`{k}`={v}" for k, v in m.DEFAULTS.items()) + "\n")
        out.append("### Files needed\n")
        for s in m.SPECS:
            out.append(spec_markdown(s))
    return "\n".join(out)


try:
    import numpy as _np
    np_num = (_np.integer, _np.floating)
except Exception:  # noqa: BLE001
    np_num = ()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="altlab", description="Models for strategies that need non-price data")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    p = sub.add_parser("template"); p.add_argument("model"); p.add_argument("--out", required=True); p.set_defaults(fn=cmd_template)
    p = sub.add_parser("demo-data"); p.add_argument("model"); p.add_argument("--out", required=True); p.set_defaults(fn=cmd_demo)
    p = sub.add_parser("validate"); p.add_argument("model"); p.add_argument("--data", required=True); p.set_defaults(fn=cmd_validate)
    p = sub.add_parser("backtest"); p.add_argument("model"); p.add_argument("--data", required=True)
    p.add_argument("--param", "-p", action="append", default=[]); p.add_argument("--out"); p.set_defaults(fn=cmd_backtest)
    p = sub.add_parser("data-request"); p.add_argument("--out", default="DATA_REQUEST.md"); p.set_defaults(fn=cmd_datarequest)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
