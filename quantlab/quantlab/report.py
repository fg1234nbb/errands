"""HTML report: metrics table, equity curves, drawdowns, strategy correlation heatmap."""
import base64
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .engine import compare

PCT = ["CAGR", "Vol", "MaxDD", "HitRate", "WorstDay", "TotalRet"]


def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=110, bbox_inches="tight")
    plt.close(fig)
    return base64.b64encode(buf.getvalue()).decode()


def _fmt(df):
    out = df.copy().astype(object)
    for c in df.columns:
        for i in df.index:
            v = df.loc[i, c]
            if pd.isna(v):
                out.loc[i, c] = "–"
            elif c in PCT:
                out.loc[i, c] = f"{v*100:.1f}%"
            else:
                out.loc[i, c] = f"{v:.2f}"
    return out


def plot_equity(results, title="Equity curves (log scale)", bench=None):
    fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True, gridspec_kw={"height_ratios": [3, 1.3]})
    for k, r in results.items():
        ax[0].plot(r.equity.index, r.equity.values, lw=1.2, label=k)
        ax[1].plot(r.equity.index, (r.equity / r.equity.cummax() - 1).values, lw=0.8)
    ax[0].set_yscale("log"); ax[0].set_title(title); ax[0].grid(alpha=.3)
    ax[0].legend(ncol=3, fontsize=8, loc="upper left")
    ax[1].set_title("Drawdown"); ax[1].grid(alpha=.3)
    fig.tight_layout()
    return fig


def build_html(results, title, subtitle="", bench=None, notes=""):
    tbl = compare(results, bench)
    cols = ["CAGR", "Vol", "Sharpe", "Sortino", "MaxDD", "Calmar", "HitRate", "Turnover/yr", "Beta", "Skew", "Years"]
    tbl = tbl[[c for c in cols if c in tbl.columns]].sort_values("Sharpe", ascending=False)
    html_tbl = _fmt(tbl).to_html(border=0, classes="t", justify="right")
    eq = _png(plot_equity(results))
    rets = pd.DataFrame({k: r.returns for k, r in results.items()}).dropna(how="all").fillna(0)
    c = rets.corr()
    fig, ax = plt.subplots(figsize=(8, 6.5))
    im = ax.imshow(c.values, vmin=-1, vmax=1, cmap="RdBu_r")
    ax.set_xticks(range(len(c))); ax.set_xticklabels(c.columns, rotation=60, ha="right", fontsize=8)
    ax.set_yticks(range(len(c))); ax.set_yticklabels(c.columns, fontsize=8)
    fig.colorbar(im); ax.set_title("Strategy return correlation"); fig.tight_layout()
    cm = _png(fig)
    return f"""<!doctype html><meta charset=utf-8><title>{title}</title>
<style>body{{font-family:-apple-system,Segoe UI,Arial;max-width:1100px;margin:30px auto;padding:0 16px;color:#222}}
.t{{border-collapse:collapse;font-size:13px}}.t td,.t th{{padding:4px 10px;border-bottom:1px solid #ddd;text-align:right}}
.t th:first-child,.t td:first-child{{text-align:left;font-weight:600}}.warn{{background:#fff4e5;border-left:4px solid #f5a623;padding:10px 14px;margin:14px 0}}
img{{max-width:100%}}</style>
<h1>{title}</h1><p>{subtitle}</p><div class=warn>{notes}</div>
<h2>Performance (net of costs)</h2>{html_tbl}
<h2>Equity & drawdown</h2><img src="data:image/png;base64,{eq}">
<h2>Diversification</h2><img src="data:image/png;base64,{cm}">"""
