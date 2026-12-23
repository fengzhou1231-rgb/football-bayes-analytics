#!/usr/bin/env python3
"""
Bayesian Event-Branch Poisson Model for Football Match Analysis.
Uses Python 3.9+ standard library only (macOS / Windows 10 cross-platform).
For public-data statistical research only; not betting advice.
"""

import argparse
import json
import math
from typing import Dict, List, Optional, Tuple


POSITION_LAMBDA_WEIGHTS = {
    "GK": (0.0, 0.12),    # (own goal_for adj, own goal_against adj)
    "CB": (0.0, 0.08),
    "DM": (0.0, 0.06),
    "ST": (-0.20, 0.0),
    "W":  (-0.12, 0.0),
    "AM": (-0.12, 0.0),
}


def poisson_pmf(k: int, lam: float) -> float:
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-lam) * (lam ** k) / math.factorial(k)


def blend_recent_form(season_rate: float, recent_rate: float, threshold: float = 0.25) -> float:
    """Blend 40% recent / 60% season only when deviation exceeds +/-25%."""
    if season_rate <= 0:
        return max(0.1, recent_rate)
    if abs(recent_rate - season_rate) / season_rate > threshold:
        return 0.60 * season_rate + 0.40 * recent_rate
    return season_rate


def calc_injury_lambda_adj(missing_players: List[Dict]) -> Tuple[float, float]:
    """
    Compute position-based lambda adjustments capped at +/-0.35 per team.
    Each item: {"pos": "GK|CB|DM|ST|W|AM", "status": "confirmed|doubtful"}
    """
    att_adj = 0.0
    def_adj = 0.0
    for p in missing_players:
        pos = str(p.get("pos", "")).upper()
        if pos not in POSITION_LAMBDA_WEIGHTS:
            continue
        w = 0.5 if str(p.get("status", "confirmed")).lower() == "doubtful" else 1.0
        da, dd = POSITION_LAMBDA_WEIGHTS[pos]
        att_adj += da * w
        def_adj += dd * w
    att_adj = max(-0.35, min(0.0, round(att_adj, 3)))
    def_adj = max(0.0, min(0.35, round(def_adj, 3)))
    return att_adj, def_adj


def event_branch_distribution(
    lam_home: float,
    lam_away: float,
    goal_line: int = 0,
    p_crash: float = 0.13,
    crash_mult: float = 1.7,
    max_goals: int = 12,
) -> Dict:
    """
    Event-branch mixture:
      Branch A (1 - p_crash): Poisson(lam_home, lam_away)
      Branch B (p_crash):     Poisson(lam_home * crash_mult, lam_away * crash_mult)
    Returns 1X2, handicap 1X2, total goals 0..7+, and 3-column risk.
    """
    wdl = [0.0, 0.0, 0.0]
    hhad = [0.0, 0.0, 0.0]
    totals = [0.0] * 8  # 0..6, 7+

    for weight, lh, la in [
        (1.0 - p_crash, lam_home, lam_away),
        (p_crash, lam_home * crash_mult, lam_away * crash_mult),
    ]:
        for i in range(max_goals):
            pi = poisson_pmf(i, lh)
            for j in range(max_goals):
                p = weight * pi * poisson_pmf(j, la)
                if i > j:
                    wdl[0] += p
                elif i == j:
                    wdl[1] += p
                else:
                    wdl[2] += p

                diff = (i + goal_line) - j
                if diff > 0:
                    hhad[0] += p
                elif diff == 0:
                    hhad[1] += p
                else:
                    hhad[2] += p

                totals[min(7, i + j)] += p

    s_wdl = sum(wdl)
    s_hhad = sum(hhad)
    s_tot = sum(totals)
    wdl = [x / s_wdl for x in wdl]
    hhad = [x / s_hhad for x in hhad]
    totals = [x / s_tot for x in totals]

    p_0_1 = totals[0] + totals[1]
    p_2_3 = totals[2] + totals[3]
    p_4_plus = sum(totals[4:])

    return {
        "wdl": wdl,
        "hhad": hhad,
        "totals": totals,
        "risk_3col": {"p_0_1": p_0_1, "p_2_3": p_2_3, "p_4_plus": p_4_plus},
        "mu_total": lam_home * (1 - p_crash + p_crash * crash_mult)
        + lam_away * (1 - p_crash + p_crash * crash_mult),
    }


def devig_odds(odds: List[float]) -> Tuple[List[float], float]:
    inv = [1.0 / o for o in odds]
    s = sum(inv)
    return [x / s for x in inv], 1.0 / s


def evaluate_double_pick(p_bayes: List[float], h2h_draw_rate: float = 0.0) -> Dict:
    """
    Compare Draw Double (top_outcome + Draw) vs Ends Double (Home Win + Away Win).
    Avoids forcing Draw Double blindly when Ends Double has a clear edge and low H2H draw history.
    """
    lab = {0: "3", 1: "1", 2: "0"}
    top_idx = max(range(3), key=lambda j: p_bayes[j])
    draw_code = lab[top_idx] + "1" if top_idx != 1 else "1" + lab[max([0, 2], key=lambda j: p_bayes[j])]
    cov_draw = (p_bayes[0] + p_bayes[1]) if top_idx == 0 else ((p_bayes[2] + p_bayes[1]) if top_idx == 2 else max(p_bayes[0], p_bayes[2]) + p_bayes[1])
    cov_ends = p_bayes[0] + p_bayes[2]
    diff = (cov_ends - cov_draw) * 100.0
    if diff >= 3.5 and h2h_draw_rate < 0.50:
        choice = "30"
        reason = f"走两头(30)更优 (+{diff:.1f}pp, H2H平率{h2h_draw_rate*100:.0f}%)"
    else:
        choice = draw_code
        reason = f"防平({draw_code})优先 (走两头差{diff:+.1f}pp, H2H平率{h2h_draw_rate*100:.0f}%)"
    return {
        "recommended_double": choice,
        "cov_draw_pct": round(cov_draw * 100.0, 1),
        "cov_ends_pct": round(cov_ends * 100.0, 1),
        "reason": reason,
    }


def run_demo() -> None:
    print("=== 贝叶斯事件分支泊松模型 Demo (合成示例数据) ===")
    # Synthetic match: Team A (Home) vs Team B (Away)
    h_att = blend_recent_form(1.75, 1.85)
    h_def = blend_recent_form(1.05, 1.00)
    a_att = blend_recent_form(1.30, 1.25)
    a_def = blend_recent_form(1.45, 1.50)

    h_inj_att, h_inj_def = calc_injury_lambda_adj([{"pos": "W", "status": "confirmed"}])
    a_inj_att, a_inj_def = calc_injury_lambda_adj([{"pos": "CB", "status": "doubtful"}])

    lam_h = max(0.35, 0.5 * (h_att + a_def) * 1.06 + h_inj_att + a_inj_def)
    lam_a = max(0.30, 0.5 * (a_att + h_def) * 0.94 + a_inj_att + h_inj_def)

    dist = event_branch_distribution(lam_h, lam_a, goal_line=-1, p_crash=0.13, crash_mult=1.7)
    mkt_odds = [1.80, 3.30, 4.10]
    p_mkt, rr = devig_odds(mkt_odds)
    p_bay = [0.60 * p_mkt[j] + 0.40 * dist["wdl"][j] for j in range(3)]
    dbl = evaluate_double_pick(p_bay, h2h_draw_rate=0.33)

    print(f"期望进球 λ: 主={lam_h:.2f}, 客={lam_a:.2f} (事件分支 p=0.13 × 1.7)")
    print(f"市场赔率: {mkt_odds} (返还率 {rr*100:.2f}%) -> 去水={[round(x*100,1) for x in p_mkt]}")
    print(f"独立模型 1X2: {[round(x*100,1) for x in dist['wdl']]} | 让-1: {[round(x*100,1) for x in dist['hhad']]}")
    print(f"贝叶斯融合 1X2: {[round(x*100,1) for x in p_bay]}")
    r3 = dist["risk_3col"]
    warn = " [注意: 尾部风险>25%, 禁用'最稳'措辞]" if (r3["p_0_1"] > 0.25 or r3["p_4_plus"] > 0.25) else ""
    print(f"总进球三列风险: P(0-1球)={r3['p_0_1']*100:.1f}% | P(2-3球)={r3['p_2_3']*100:.1f}% | P(4+球)={r3['p_4_plus']*100:.1f}%{warn}")
    print(f"双选对比: 防平={dbl['cov_draw_pct']}% vs 走两头={dbl['cov_ends_pct']}% -> {dbl['reason']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Bayesian Event-Branch Poisson Football Model")
    parser.add_argument("--demo", action="store_true", help="Run built-in synthetic demo")
    parser.add_argument("--lam-home", type=float, help="Home expected goals lambda")
    parser.add_argument("--lam-away", type=float, help="Away expected goals lambda")
    parser.add_argument("--goal-line", type=int, default=-1, help="Handicap goal line for home team")
    parser.add_argument("--p-crash", type=float, default=0.13, help="Crash branch probability")
    args = parser.parse_args()

    if args.demo or (args.lam_home is None or args.lam_away is None):
        run_demo()
        return

    res = event_branch_distribution(args.lam_home, args.lam_away, goal_line=args.goal_line, p_crash=args.p_crash)
    print(json.dumps(res, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
