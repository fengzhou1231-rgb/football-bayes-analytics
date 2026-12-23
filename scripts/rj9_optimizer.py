#!/usr/bin/env python3
"""
Renxuan 9 (14-Choose-9) Combinatorial Optimizer & Smart Draw-vs-Ends Evaluator.
Uses Python 3.9+ standard library only (macOS / Windows 10 cross-platform).
For public-data statistical research only; not betting advice.
"""

import argparse
import functools
import itertools
import json
import re
import urllib.request
from typing import Dict, List, Optional, Tuple


LAB = {0: "3", 1: "1", 2: "0"}
CHAR_TO_IDX = {"3": 0, "1": 1, "0": 2}


def build_demo_matches() -> List[Dict]:
    """Synthetic 14-match sample (purely illustrative, non-personal)."""
    samples = [
        ("主队01 vs 客队01", "12-26 23:00", [0.52, 0.27, 0.21], [0.51, 0.26, 0.23], "高", 0.50),
        ("主队02 vs 客队02", "12-26 23:00", [0.21, 0.23, 0.56], [0.21, 0.22, 0.57], "高", 0.00),
        ("主队03 vs 客队03", "12-26 23:00", [0.43, 0.27, 0.30], [0.41, 0.26, 0.33], "高", 0.17),
        ("主队04 vs 客队04", "12-27 01:30", [0.17, 0.21, 0.62], [0.38, 0.25, 0.37], "低", 0.33),
        ("主队05 vs 客队05", "12-27 04:00", [0.25, 0.23, 0.52], [0.30, 0.24, 0.46], "中", 0.17),
        ("主队06 vs 客队06", "12-26 23:00", [0.46, 0.24, 0.30], [0.47, 0.24, 0.29], "高", 0.17),
        ("主队07 vs 客队07", "12-26 23:00", [0.26, 0.25, 0.49], [0.40, 0.25, 0.35], "低", 0.50),
        ("主队08 vs 客队08", "12-26 23:00", [0.24, 0.28, 0.48], [0.25, 0.27, 0.48], "高", 0.33),
        ("主队09 vs 客队09", "12-26 23:00", [0.48, 0.27, 0.25], [0.49, 0.26, 0.25], "高", 0.50),
        ("主队10 vs 客队10", "12-26 23:00", [0.39, 0.28, 0.33], [0.40, 0.27, 0.33], "高", 0.33),
        ("主队11 vs 客队11", "12-26 23:00", [0.42, 0.31, 0.27], [0.43, 0.29, 0.28], "高", 0.33),
        ("主队12 vs 客队12", "12-26 23:00", [0.55, 0.24, 0.21], [0.50, 0.24, 0.26], "中", 0.33),
        ("主队13 vs 客队13", "12-26 23:00", [0.61, 0.22, 0.17], [0.58, 0.22, 0.20], "中", 0.33),
        ("主队14 vs 客队14", "12-26 23:00", [0.28, 0.27, 0.45], [0.33, 0.26, 0.41], "低", 0.00),
    ]
    out = []
    for idx, (vs, tm, pm, pb, conf, h2h_dr) in enumerate(samples, 1):
        out.append({
            "no": idx, "vs": vs, "time": tm,
            "p_market": pm, "p_bayes": pb, "conf": conf, "h2h_draw_rate": h2h_dr,
        })
    return out


def fetch_expect_http(expect: str) -> List[Dict]:
    """Optional pure-HTTP fetch from trade.500.com/rj/ (respects anti-bot responses)."""
    url = f"https://trade.500.com/rj/?expect={expect}"
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Referer": "https://trade.500.com/",
    })
    html = urllib.request.urlopen(req, timeout=10).read().decode("gb18030", errors="ignore")
    if "Security Verification" in html or "EO_Bot_Ssid" in html:
        raise RuntimeError("Target site returned verification challenge; aborted per compliance rule.")
    trs = re.findall(r'<tr[^>]*data-fixtureid[^>]*>.*?</tr>', html, re.S)
    matches = []
    for idx, tr in enumerate(trs, 1):
        def g(k: str) -> str:
            m = re.search(k + r'="([^"]*)"', tr)
            return m.group(1) if m else ""
        pj = g("data-pjgl")
        if not pj:
            continue
        p = [float(x) / 100.0 for x in pj.split(",")]
        m_tm = re.search(r'(\d{2}-\d{2}\s+\d{2}:\d{2})', tr)
        matches.append({
            "no": idx,
            "vs": g("data-vs"),
            "time": m_tm.group(1) if m_tm else "UNAVAILABLE",
            "p_market": p,
            "p_bayes": p,
            "conf": "中",
            "h2h_draw_rate": 0.30,
        })
    if len(matches) != 14:
        raise RuntimeError(f"Expected 14 matches for {expect}, got {len(matches)}.")
    return matches


def choose_smart_double(p: List[float], h2h_draw_rate: float) -> Tuple[str, str]:
    """Compare Draw Double (top + 1) vs Ends Double (30) and return (code, rationale)."""
    top_idx = max(range(3), key=lambda j: p[j])
    draw_code = LAB[top_idx] + "1" if top_idx != 1 else "1" + LAB[max([0, 2], key=lambda j: p[j])]
    cov_draw = sum(p[CHAR_TO_IDX[c]] for c in draw_code)
    cov_ends = p[0] + p[2]
    diff_pp = (cov_ends - cov_draw) * 100.0
    if diff_pp >= 3.5 and h2h_draw_rate < 0.50:
        return "30", f"走两头(30)更优 (+{diff_pp:.1f}pp)"
    return draw_code, f"防平({draw_code})优先 (走两头差{diff_pp:+.1f}pp)"


def optimize_9_of_14(
    matches: List[Dict],
    pool_nos: List[int],
    prob_field: str = "p_bayes",
    mode: str = "smart",
    max_doubles: int = 4,
) -> Tuple[float, Tuple[int, ...], Tuple[int, ...], Dict[int, str]]:
    """
    mode:
      - 'pure': pick top-1 / top-2 probabilities by prob_field
      - 'draw': force all doubles to include Draw (1)
      - 'smart': per-match smart evaluation between Draw Double and Ends Double (30)
    """
    by_no = {m["no"]: m for m in matches}
    best = None
    for combo in itertools.combinations(pool_nos, 9):
        base = 1.0
        gain = {}
        dbl_code = {}
        for i in combo:
            m = by_no[i]
            p = m[prob_field]
            o = sorted(range(3), key=lambda j: -p[j])
            base *= p[o[0]]
            if mode == "pure":
                code = LAB[o[0]] + LAB[o[1]]
            elif mode == "draw":
                code = LAB[o[0]] + "1" if o[0] != 1 else "1" + LAB[o[1]]
            else:
                code, _ = choose_smart_double(p, m.get("h2h_draw_rate", 0.30))
            cov2 = sum(p[CHAR_TO_IDX[c]] for c in code)
            gain[i] = cov2 / p[o[0]]
            dbl_code[i] = code

        for k in range(min(max_doubles, 9) + 1):
            for dsub in itertools.combinations(combo, k):
                pr = base * functools.reduce(lambda a, i: a * gain[i], dsub, 1.0)
                if best is None or pr > best[0]:
                    best = (pr, combo, dsub, {i: dbl_code[i] for i in dsub})
    return best


def print_plan(title: str, matches: List[Dict], res: Tuple, prob_field: str) -> None:
    pr, combo, dsub, dcodes = res
    by_no = {m["no"]: m for m in matches}
    cost = 2 * (2 ** len(dsub))
    print(f"\n=== {title} | 理论全中={pr*100:.3f}% | {2**len(dsub)}注 ({cost}元) | 官方总返奖率=65% ===")
    quick = []
    opts = []
    c_set = set(combo)
    for n in range(1, 15):
        if n not in c_set:
            quick.append("-")
    for i in sorted(combo):
        m = by_no[i]
        p = m[prob_field]
        o = sorted(range(3), key=lambda j: -p[j])
        if i in dsub:
            code = dcodes[i]
            cov = sum(p[CHAR_TO_IDX[c]] for c in code)
            tag = "双"
            opts.append(list(code))
        else:
            code = LAB[o[0]]
            cov = p[o[0]]
            tag = "单"
            opts.append([code])
        print(f"  场{i:02d} {m['vs']}（{m['time']}）[{tag}] {code:2s} | 覆盖={cov*100:5.1f}% | 置信={m['conf']}")
    # Quick-fill 14-match string
    q14 = []
    for n in range(1, 15):
        if n not in c_set:
            q14.append("-")
        elif n in dsub:
            q14.append(dcodes[n])
        else:
            p = by_no[n][prob_field]
            q14.append(LAB[max(range(3), key=lambda j: p[j])])
    print("  14场速填串:", ", ".join(q14))
    bets = ["".join(b) for b in itertools.product(*opts)]
    print(f"  展开注数({len(bets)}注): " + ", ".join(bets[:8]) + (" ..." if len(bets) > 8 else ""))


def main() -> None:
    parser = argparse.ArgumentParser(description="Renxuan 9 (14-Choose-9) Optimizer")
    parser.add_argument("--demo", action="store_true", help="Run built-in 14-match demo")
    parser.add_argument("--input", type=str, help="Path to 14-match JSON file")
    parser.add_argument("--expect", type=str, help="Optional Sporttery issue number (e.g. 26189)")
    parser.add_argument("--max-doubles", type=int, default=4, help="Max double picks (default 4 = 16 bets / 32 CNY)")
    args = parser.parse_args()

    if args.input:
        matches = json.load(open(args.input, encoding="utf-8"))
    elif args.expect:
        matches = fetch_expect_http(args.expect)
    else:
        matches = build_demo_matches()

    all_pool = [m["no"] for m in matches]
    non_low = [m["no"] for m in matches if m.get("conf") != "低"]

    r_pure = optimize_9_of_14(matches, all_pool, prob_field="p_market", mode="pure", max_doubles=args.max_doubles)
    print_plan("方案1: 全14场纯赔率数学最优", matches, r_pure, "p_market")

    if len(non_low) >= 9:
        r_smart = optimize_9_of_14(matches, non_low, prob_field="p_bayes", mode="smart", max_doubles=args.max_doubles)
        print_plan("方案2: 零低置信 + 智能双选(防平/走两头择优)", matches, r_smart, "p_bayes")


if __name__ == "__main__":
    main()
