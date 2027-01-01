#!/usr/bin/env python3
"""Aggregate surviving strategies & cycle stats across all 11 public research repos."""

import csv
import io
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OWNER = "ab3rration"
REPOS = [
    ("pre-earnings-research", "Pre-Earnings Drift & Vol"),
    ("sec-catalyst-research", "SEC Catalyst & Insider Filings"),
    ("microcap-float-shock-research", "Micro-Cap Float & Supply Shocks"),
    ("etf-macro-seasonality-research", "ETF & Macro Seasonality"),
    ("post-earnings-pead-research", "Post-Earnings PEAD"),
    ("dividend-split-calendar-research", "Dividend & Split Calendars"),
    ("ipo-lockup-expiration-research", "IPO & Lockup Expirations"),
    ("index-rebalance-flow-research", "Index Rebalance Flows"),
    ("sector-pair-dispersion-research", "Sector Pair & Dispersion"),
    ("credit-rates-volatility-research", "Credit, Rates & Volatility"),
    ("contractual-arb-scanner-research", "Contractual Arb & CEF Spreads"),
]


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "research-survivors-hub/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_survivors(md_text: str, repo: str) -> list[list[str]]:
    rows = []
    for line in md_text.splitlines():
        s = line.strip()
        if not s.startswith("|"):
            continue
        parts = [p.strip() for p in s.strip("|").split("|")]
        if len(parts) < 9:
            continue
        if parts[0].lower() == "date" or set(parts[0]) <= {"-"}:
            continue
        script_cell = parts[8]
        script_path = script_cell.strip("`")
        if script_path.startswith("reports/"):
            script_link = f"[{script_path.split('/')[-1]}](https://github.com/{OWNER}/{repo}/blob/main/{script_path})"
        else:
            script_link = script_cell
        rows.append([repo] + parts[:8] + [script_link])
    return rows


def parse_csv_stats(csv_text: str) -> tuple[int, str, str]:
    reader = list(csv.DictReader(io.StringIO(csv_text)))
    if not reader:
        return 0, "—", "—"
    last = reader[-1]
    return len(reader), last.get("timestamp_utc", "—"), last.get("hypothesis_id", "—")


def main() -> int:
    all_survivors = []
    fleet_rows = []

    for repo, label in REPOS:
        base_raw = f"https://raw.githubusercontent.com/{OWNER}/{repo}/main"
        try:
            surv_md = fetch_text(f"{base_raw}/reports/survivors.md")
            surv_rows = parse_survivors(surv_md, repo)
        except Exception:
            surv_rows = []

        try:
            csv_txt = fetch_text(f"{base_raw}/reports/cycle_history.csv")
            cycles, last_ts, last_hyp = parse_csv_stats(csv_txt)
        except Exception:
            cycles, last_ts, last_hyp = 0, "error", "—"

        all_survivors.extend(surv_rows)
        base_gh = f"https://github.com/{OWNER}/{repo}"
        fleet_rows.append(
            f"| [{repo}]({base_gh}) | {label} | {cycles} | {len(surv_rows)} | {last_ts} | `{last_hyp}` | "
            f"[Actions]({base_gh}/actions) · [CSV]({base_gh}/blob/main/reports/cycle_history.csv) · "
            f"[Rejected]({base_gh}/blob/main/reports/rejected_log.md) · [Survivors]({base_gh}/blob/main/reports/survivors.md) |"
        )

    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Autonomous Research Fleet — Survivors Hub",
        "",
        f"Auto-synced across all **{len(REPOS)}** autonomous research repositories. Last sync: **{now_utc}**",
        "",
        f"## Surviving Strategies ({len(all_survivors)} Total)",
        "",
    ]

    if all_survivors:
        lines.extend([
            "| Repo | Date | Hypothesis ID | Title | OOS Events | OOS PF | OOS Exp | OOS t-stat | Control Diff | Script |",
            "|------|------|---------------|-------|------------|--------|---------|------------|--------------|--------|",
        ])
        for r in all_survivors:
            repo_link = f"[{r[0]}](https://github.com/{OWNER}/{r[0]})"
            lines.append("| " + " | ".join([repo_link] + r[1:]) + " |")
    else:
        lines.append("_No strategies have cleared all hard OOS kill gates yet. Check back as cycles complete._")

    lines.extend([
        "",
        "## Fleet Scoreboard (All 11 Repos)",
        "",
        "| Repository | Domain | Cycles Run | Survivors | Last Cycle (UTC) | Latest Hypothesis | Quick Links |",
        "|------------|--------|------------|-----------|------------------|-------------------|-------------|",
        *fleet_rows,
        "",
    ])

    Path("README.md").write_text("\n".join(lines))
    print(f"Updated README.md: {len(all_survivors)} survivors across {len(REPOS)} repos.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
