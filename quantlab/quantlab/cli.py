"""Command line interface:  python -m quantlab <command> ..."""
import argparse
import sys
import warnings

import pandas as pd

from . import data as D, engine, paper, report
from . import strategies as S

pd.set_option("display.width", 220)


def _prices_for(strat, a):
    return D.load_prices(D.UNIVERSES[strat.universe], start=a.start, end=a.end, source=a.source)


def cmd_list(a):
    print(f"{'#':>2} {'key':<12} {'name':<46} {'family':<20} {'horizon':<13} universe")
    for i, c in enumerate(S.ALL, 1):
        print(f"{i:>2} {c.key:<12} {c.name:<46} {c.family:<20} {c.horizon:<13} {c.universe}")


def cmd_backtest(a):
    strat = S.get(a.strategy, **dict(_kv(kv) for kv in a.param))
    p = _prices_for(strat, a)
    res = engine.run_backtest(strat, p, a.cost_bps, a.borrow_bps)
    print(f"\n{strat.name}   [{p.index[0].date()} -> {p.index[-1].date()}]  costs: {a.cost_bps}bps/side")
    print(engine.fmt_table(pd.DataFrame({strat.key: res.metrics}).T))
    if a.plot:
        fig = report.plot_equity({strat.key: res}, strat.name)
        fig.savefig(a.plot, dpi=110, bbox_inches="tight")
        print("saved", a.plot)


def _kv(s):
    k, v = s.split("=")
    try:
        v = int(v)
    except ValueError:
        try:
            v = float(v)
        except ValueError:
            v = {"true": True, "false": False}.get(v.lower(), v)
    return k, v


def cmd_compare(a):
    keys = [c.key for c in S.ALL] if a.strategies == "all" else a.strategies.split(",")
    results, cache, bench = {}, {}, None
    for k in keys + ["buyhold"]:
        strat = S.get(k)
        tk = tuple(D.UNIVERSES[strat.universe])
        if tk not in cache:
            cache[tk] = D.load_prices(list(tk), start=a.start, end=a.end, source=a.source, verbose=False)
        print(f"  running {k} ...", flush=True)
        try:
            results[k] = engine.run_backtest(strat, cache[tk], a.cost_bps, a.borrow_bps)
        except Exception as e:  # noqa: BLE001
            print(f"  !! {k} failed: {e}")
    bench = results["buyhold"].returns if "buyhold" in results else None
    print("\n" + engine.fmt_table(engine.compare(results, bench)[["CAGR", "Vol", "Sharpe", "MaxDD", "Calmar", "Turnover/yr", "Beta", "Years"]]
                                  .sort_values("Sharpe", ascending=False)))
    if a.report:
        synth = a.source == "synthetic"
        note = ("<b>SYNTHETIC DATA</b> - generated for code testing only; these numbers say nothing about real markets."
                if synth else "Static universes (survivorship bias), simple cost model, no taxes/financing. Past performance does not predict future results.")
        html = report.build_html(results, "quantlab strategy comparison",
                                 f"{a.start} to {a.end or 'today'} | costs {a.cost_bps}bps/side | source: {a.source}", bench, note)
        open(a.report, "w").write(html)
        print("report ->", a.report)


def cmd_paper_init(a):
    paper.create(a.name, a.strategy, a.capital, a.cost_bps, a.slippage_bps, overwrite=a.overwrite)
    print(f"created paper account '{a.name}' following '{a.strategy}' with {a.capital:,.0f}. Next: paper-replay or paper-run.")


def _show(acct, source="auto"):
    s, hist = paper.summary(acct)
    print(f"\n=== {s['name']}  ({s['strategy']}, {s['mode']})  last bar: {s['last_date']} ===")
    if hist.empty:
        print("no history yet"); return
    print(f"equity {s['equity']:,.2f}   P&L {s['pnl']:+,.2f}   return {s['return']*100:+.2f}%   bars {s['bars']}   fills {s['trades']}   fees {s['fees_paid']:,.2f}")
    if acct["mode"] == "book" and acct["positions"]:
        last = hist.equity.iloc[-1]
        px = D.load_prices(list(acct["positions"]), start=(pd.Timestamp(acct["last_date"]) - pd.Timedelta(days=10)).strftime("%Y-%m-%d"),
                           source=source, verbose=False).ffill().iloc[-1]
        rows = [(t, sh, px.get(t, float("nan")), sh * px.get(t, float("nan")) / last) for t, sh in acct["positions"].items()]
        df = pd.DataFrame(rows, columns=["ticker", "shares", "px", "weight"]).sort_values("weight")
        print(f"\nPositions (gross {df.weight.abs().sum():.2f}x, net {df.weight.sum():+.2f}x):")
        print(df.to_string(index=False, float_format=lambda x: f"{x:,.3f}"))
    if acct["trades"]:
        print("\nLast fills:")
        print(pd.DataFrame(acct["trades"][-8:]).to_string(index=False))
    if len(hist) > 2:
        r = hist.equity.pct_change().dropna()
        print(f"\ndaily vol {r.std()*100:.2f}%   worst day {r.min()*100:.2f}%   best day {r.max()*100:.2f}%")


def cmd_paper_run(a):
    acct, n = paper.run(a.name, a.source)
    print(f"processed {n} new bar(s)" if n else "no new bars since last run (market closed or already up to date)")
    _show(acct, a.source)


def cmd_paper_replay(a):
    acct = paper.replay(a.name, a.days, a.source)
    _show(acct, a.source)


def cmd_paper_status(a):
    _show(paper.load(a.name), a.source)


def cmd_paper_list(a):
    for n in paper.list_accounts():
        s, _ = paper.summary(paper.load(n))
        print(f"{n:<20} {s['strategy']:<12} equity {s['equity']:>12,.2f}  last {s['last_date']}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="quantlab", description="15 quant strategies: backtest + paper trading")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p):
        p.add_argument("--start", default="2010-01-01")
        p.add_argument("--end", default=None)
        p.add_argument("--source", default="auto", help="auto|yfinance|yahoo|stooq|synthetic|csv:<path>")
        p.add_argument("--cost-bps", type=float, default=5.0)
        p.add_argument("--borrow-bps", type=float, default=30.0)

    sub.add_parser("list").set_defaults(fn=cmd_list)
    p = sub.add_parser("backtest"); p.add_argument("strategy"); common(p)
    p.add_argument("--param", "-p", action="append", default=[], help="override, e.g. -p lookback=126")
    p.add_argument("--plot"); p.set_defaults(fn=cmd_backtest)
    p = sub.add_parser("compare"); p.add_argument("--strategies", default="all"); common(p)
    p.add_argument("--report", help="write an HTML report"); p.set_defaults(fn=cmd_compare)
    p = sub.add_parser("paper-init"); p.add_argument("name"); p.add_argument("strategy")
    p.add_argument("--capital", type=float, default=100_000); p.add_argument("--cost-bps", type=float, default=5.0)
    p.add_argument("--slippage-bps", type=float, default=2.0); p.add_argument("--overwrite", action="store_true")
    p.set_defaults(fn=cmd_paper_init)
    p = sub.add_parser("paper-run"); p.add_argument("name"); p.add_argument("--source", default="auto"); p.set_defaults(fn=cmd_paper_run)
    p = sub.add_parser("paper-replay"); p.add_argument("name"); p.add_argument("--days", type=int, default=60)
    p.add_argument("--source", default="auto"); p.set_defaults(fn=cmd_paper_replay)
    p = sub.add_parser("paper-status"); p.add_argument("name"); p.add_argument("--source", default="auto"); p.set_defaults(fn=cmd_paper_status)
    sub.add_parser("paper-list").set_defaults(fn=cmd_paper_list)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
