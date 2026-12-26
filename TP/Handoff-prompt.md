# Handoff: Trading Strategy Map (paste this into a new AI chat)

You are taking over a project in progress. Read all of this first, then ask me what I want to work on. Do not start rebuilding anything until I answer.

## 1. What this project is

I am building an **interactive, visual web tool, the "Trading strategy map"**. It shows how the market actually trades and invests: **asset class, then approach, then method**.

- **Audience: working professionals, not CFA candidates.** The idea started from the breadth of the CFA curriculum, but the goal is to let anyone in finance see the whole picture. Example: "If I want to trade equities, my options include pattern, momentum, or fundamentals only. If I want to trade fixed income, I can trade the yield curve, or short Treasuries."
- It is one self-contained HTML page (about 115 KB, no build step, no external libraries). IBM Plex fonts with system fallbacks. Light and dark mode.

## 2. What exists today

- **125 methods** across **14 areas**:
  - Trade-by-asset-class areas: fixed income, equity, alternatives, FX, commodities, M&A, exchange/market structure, digital assets.
  - Cross-cutting tools: valuation, portfolio management, derivatives, options, capital markets, wealth.
- **14 approaches**: fundamental, technical, quantitative, macro, relative value, carry, event-driven, passive, hedging, execution, risk, private markets, planning, emerging.
- **Maturity tiers**: 1 Foundational (65), 2 At scale in 2026 (41), 3 Cradle (19).
- **Commonness stars** per method, with a one-line basis and a source link where one exists.
- **Evidence**: 29 methods carry a named-firm tag (J.P. Morgan, Goldman Sachs, BlackRock, Fidelity, Morgan Stanley, Brandywine, AQR, Citadel, Jane Street, Ares). 59 methods have market evidence with links. 82 unique source URLs.
- **60 combination playbooks**: one for each area x approach pair, each with a heading, description, "what it takes" (who can do it, capital, data, team), and a "what usually goes wrong" note.
- **Three views**: Tree (default, SVG), Map, Table.
- **Filters**: area, tier, skill, approach, who can do it, capital.
- **Search** with about 45 aliases, so "factor model" jumps to the right method.
- **Live artifact (private)**: https://claude.ai/artifact/Sb2eUCawZgAJz3dhURH6Pe (slug `cf34c4e1-ffdc-4068-a566-0362c2cbe6b5`, live version `1798208763-6dd5`).

## 3. Files I will attach alongside this prompt

| File | Use |
|---|---|
| `Trading-Strategy-Map-source.html` | The full page source. **Too large to paste; attach it.** |
| `strategies.json` | All 125 methods with plain-English text, example, evidence, who/capital/data/team. |
| `playbooks.json` | The 60 area x approach playbooks. |
| `strategies.csv` | Spreadsheet view of the methods. |
| `Trading-Strategy-Map-Guide.pdf` / `.html` | 53-page guide: what the tool does, how it is built, limits, improvement list, plain-English explanation of every strategy, glossary, sources. |

If a file is missing, say so and work from what you have. Do not invent its contents.

## 4. How the page is built

Everything is in one HTML file with a JS block of data arrays, then rendering code.

**Data arrays**
- `ROWS`: the 14 areas. Group headers are "What do you want to trade?" and "Tools that apply across asset classes".
- `TIERS`: 1 Foundational, 2 At scale in 2026, 3 Cradle.
- `SK`: 6 skills.
- `FIRMS`: the 10 firms. `STARW`: star weights.
- `U`: the 82 source URLs. Methods point to them by index.
- `APP`: the 14 approaches. `ROWINFO` and `APPINFO`: short descriptions.
- `S`: the 125 methods. Fields:
  - `r` area key, `t` tier, `a` approach key, `n` name, `d` description.
  - `c`: an old CFA-topic field, **now unused**. Leave it or remove it, but do not rely on it.
  - `p` = [stars, basis, url index].
  - `s` skills, `f` = [[firm, text, url]], `e` = [[text, url]].
  - Derived at load: `id`, `stars`, and resolved `f` and `e`.
- `COMBO`: 60 keys of the form `"area|approach"` mapping to `{h, d, w, who, cap, dc, tm}`.
- `WHO_OVR`: 15 method-level overrides of `who`.
- `SYN`: search aliases.

**Labels**
- Capital: Small = an individual account can do it; Moderate = a fund-sized pool; Large = large fund or dealer balance sheet.
- Data: Low, Medium, High. Team: Solo, Small (2-10), Large (10+).
- These are **my judgment**, not sourced.

**State and rendering**
- A single state object `st` holds the view mode (row, playbook, leaf), the open-branch map, and the filters (`cfa` is the **approach** filter, despite the name; plus `who`, `cap`, `hits`).
- `render()` redraws from `st`. Clicking a branch selects it first; a second click toggles it.
- `#qres[hidden]{display:none}` is needed because `#qres` uses `display:flex`.

**How to add a method**
1. Add an entry to `S` with area, tier, approach, name, description, `p`, skills.
2. Add firm or market evidence if there is a real link; add the URL to `U` once.
3. Check the `COMBO` entry for that area and approach exists.
4. Add search aliases to `SYN` if people call it by other names.
5. Re-run the count checks and the page's own sanity check in the browser console.

## 5. Honest limits (keep these visible; do not oversell)

- Stars and maturity tiers are mostly **my judgment** with light evidence behind them.
- Firm tags are uneven. They show only what I could find public evidence for.
- Playbooks and "what it takes" are my own summary and are **unsourced**.
- Facts dated 2025 to 2026 go stale.
- **No practitioner has reviewed the page yet.**
- This is a map for orientation, **not investment advice**.

## 6. Improvement list, in priority order

1. **Practitioner review**: get people from each area to correct tiers, stars, and playbooks. *(top pick)*
2. **Data behind the stars**: replace judgment with sourced measures, with as-of dates. *(top pick)*
3. **Per-method tags**: capital, data, team and who-can-do-it at method level, not just per combination. *(top pick)*
4. **Coverage gaps**: short selling and market-neutral, volatility ETPs, REITs and listed real assets, insurance and ALM, EM debt, municipal bonds, securities lending and financing, structured products, regional differences.
5. **Learning paths and relationships**: "if you know X, look at Y", and quick-start questions.
6. **Shareable URL state, compare view, export.**
7. **Mobile and accessibility**: the SVG tree needs an outline alternative; the sticky panel covers the screen on phones.
8. **Separate data from code**: JSON files, a schema, a link checker, a refresh checklist.
9. **Broader firm evidence and primary sources.**
10. **User testing.**

## 7. Design decisions to preserve

- Professionals first. No exam jargon in the UI.
- Tree view is the default. The Map and Table views are alternatives, not replacements.
- Every claim of "common" or "at scale" should have a basis line, even if it is just "my judgment".
- Plain English first. Each method has a plain explanation and a concrete example.
- Keep it one file unless we deliberately move to a data-plus-code split (item 8).

## 8. How to work with me

- Be direct and data-driven. Do not hedge.
- Show me what changed and why in a few lines, not a long recap.
- Before any big change (new views, restructuring the data), tell me the plan in a few lines and wait.
- Test in a real browser after changes: tree overlap, click behaviour, search, filters, dark mode, narrow width.

## 9. First message to me

Reply with: (a) one paragraph confirming what you understand the project to be, (b) which attached files you can see, and (c) a short menu of the next steps from section 6, asking which I want. Recommended first step: item 1 or 2, because everything else rests on trust in the content.
