from typing import Dict, Any
import numpy as np
import pandas as pd

from app.analysis_engine.loader import load_chicago_roster


def _percentile(series: pd.Series, value: float) -> float:
    """Return percentile rank of value within series (0–100)."""
    s = series.dropna().to_numpy()
    if s.size == 0:
        return float("nan")
    return float((s < value).sum() / s.size * 100.0)


def _classify_metric(
    stats_summary: Dict[str, Dict[str, Any]],
    strengths: list,
    issues: list,
    *,
    area: str,
    metric_key: str,
    description: str,
    league_series: pd.Series,
    team_value: float,
    higher_is_better: bool,
) -> None:
    """Store stats + decide if this metric is a strength or an issue."""
    league_avg = float(league_series.mean())
    pct = _percentile(league_series, team_value)

    stats_summary[area][metric_key] = {
        "value": float(team_value),
        "league_avg": league_avg,
        "percentile": pct,
        "description": description,
    }

    # Decide weakness / strength based on direction of goodness
    if np.isnan(pct):
        return

    if higher_is_better:
        is_weakness = pct < 30
        is_strength = pct > 70
    else:
        # e.g., errors_per_90: lower is better
        is_weakness = pct > 70
        is_strength = pct < 30

    record = {
        "area": area,
        "metric": metric_key,
        "value": float(team_value),
        "league_avg": league_avg,
        "percentile": pct,
        "description": description,
        "higher_is_better": higher_is_better,
    }

    if is_weakness:
        record["severity"] = "weak"
        issues.append(record)
    elif is_strength:
        record["severity"] = "strong"
        strengths.append(record)


def _compute_player_context(team_name: str) -> Dict[str, Any]:
    """
    Summarise player-level info for the diagnostics engine.
    For now: special-cased to Chicago Fire via the roster file.
    """
    if team_name != "Chicago Fire":
        return {}

    df = load_chicago_roster().copy()

    # Try to line up expected columns
    def pick_col(cands):
        for c in cands:
            if c in df.columns:
                return c
        return None

    col_name = pick_col(["Player", "Name"])
    col_pos = pick_col(["Pos", "Position"])
    col_age = pick_col(["Age"])
    col_min = pick_col(["Min", "Minutes"])
    col_gls = pick_col(["Gls", "G"])
    col_xg = pick_col(["xG", "xG.1", "xG_total"])

    # If we’re missing basic stuff, just bail gracefully
    if not (col_name and col_min):
        return {}

    # Coerce numeric
    for c in [col_age, col_min, col_gls, col_xg]:
        if c:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    # Sort by minutes for core spine
    df_min_sorted = df.sort_values(col_min, ascending=False)

    # A few overview metrics
    avg_age = float(df[col_age].mean()) if col_age else None
    total_minutes = float(df[col_min].sum())
    total_goals = float(df[col_gls].sum()) if col_gls else None
    total_xg = float(df[col_xg].sum()) if col_xg else None
    goals_minus_xg = (
        float(total_goals - total_xg)
        if (total_goals is not None and total_xg is not None)
        else None
    )

    # Top scorers (up to 3)
    top_scorers = []
    if col_gls:
        df_gls_sorted = df.sort_values(col_gls, ascending=False)
        for _, row in df_gls_sorted.head(3).iterrows():
            top_scorers.append(
                {
                    "name": str(row[col_name]),
                    "position": str(row[col_pos]) if col_pos and not pd.isna(row[col_pos]) else None,
                    "age": float(row[col_age]) if col_age and not pd.isna(row[col_age]) else None,
                    "minutes": float(row[col_min]) if not pd.isna(row[col_min]) else None,
                    "goals": float(row[col_gls]) if not pd.isna(row[col_gls]) else None,
                    "xg": float(row[col_xg]) if col_xg and not pd.isna(row[col_xg]) else None,
                }
            )

    # Reliance on top scorer (share of team goals)
    goals_share_top = None
    if (
        total_goals
        and total_goals > 0
        and top_scorers
        and top_scorers[0]["goals"] is not None
    ):
        goals_share_top = float(top_scorers[0]["goals"]) / float(total_goals)

    # “Core spine” – top 6 players by minutes
    core_players = []
    for _, row in df_min_sorted.head(6).iterrows():
        core_players.append(
            {
                "name": str(row[col_name]),
                "position": str(row[col_pos]) if col_pos and not pd.isna(row[col_pos]) else None,
                "age": float(row[col_age]) if col_age and not pd.isna(row[col_age]) else None,
                "minutes": float(row[col_min]) if not pd.isna(row[col_min]) else None,
                "goals": float(row[col_gls]) if col_gls and not pd.isna(row[col_gls]) else None,
                "xg": float(row[col_xg]) if col_xg and not pd.isna(row[col_xg]) else None,
            }
        )

    return {
        "overview": {
            "avg_age": avg_age,
            "total_minutes": total_minutes,
            "total_goals": total_goals,
            "total_xg": total_xg,
            "goals_minus_xg": goals_minus_xg,
            "top_scorer_goal_share": goals_share_top,
        },
        "top_scorers": top_scorers,
        "core_players": core_players,
    }


def compute_team_diagnostics(
    fbref_data: Dict[str, pd.DataFrame],
    team_name: str,
) -> Dict[str, Any]:
    """
    Compute stats + team_issues + team_strengths for a given team.

    fbref_data comes from load_fbref_team_data(), with each df indexed by 'Squad'.
    """
    team_issues: list = []
    team_strengths: list = []

    stats_summary: Dict[str, Dict[str, Any]] = {
        "attack": {},
        "defense": {},
        "possession": {},
        "creation": {},
    }

    # Helper to force numeric
    def _num(s: pd.Series) -> pd.Series:
        return pd.to_numeric(s, errors="coerce")

    # ---------- ATTACK (Shooting) ----------
    shooting = fbref_data["shooting"]
    if team_name not in shooting.index:
        raise ValueError(f"Team '{team_name}' not found in shooting data.")

    # Goals per 90: Gls / 90s
    if {"Gls", "90s"}.issubset(shooting.columns):
        gls = _num(shooting["Gls"])
        nineties = _num(shooting["90s"])
        league_g_per90 = gls / nineties
        team_g_per90 = league_g_per90.loc[team_name]

        _classify_metric(
            stats_summary,
            team_strengths,
            team_issues,
            area="attack",
            metric_key="goals_per_90",
            description="Goals scored per 90 minutes.",
            league_series=league_g_per90,
            team_value=team_g_per90,
            higher_is_better=True,
        )

    # xG per 90: xG / 90s
    if {"xG", "90s"}.issubset(shooting.columns):
        xg = _num(shooting["xG"])
        nineties = _num(shooting["90s"])
        league_xg_per90 = xg / nineties
        team_xg_per90 = league_xg_per90.loc[team_name]

        _classify_metric(
            stats_summary,
            team_strengths,
            team_issues,
            area="attack",
            metric_key="xg_per_90",
            description="Expected goals (xG) per 90 minutes.",
            league_series=league_xg_per90,
            team_value=team_xg_per90,
            higher_is_better=True,
        )

    # ---------- CHANCE CREATION (GCA/SCA) ----------
    gca = fbref_data["gca_sca"]
    if team_name in gca.index:
        if "SCA90" in gca.columns:
            sca90 = _num(gca["SCA90"])
            team_sca90 = sca90.loc[team_name]

            _classify_metric(
                stats_summary,
                team_strengths,
                team_issues,
                area="creation",
                metric_key="sca_per_90",
                description="Shot-creating actions per 90 minutes.",
                league_series=sca90,
                team_value=team_sca90,
                higher_is_better=True,
            )

        if "GCA90" in gca.columns:
            gca90 = _num(gca["GCA90"])
            team_gca90 = gca90.loc[team_name]

            _classify_metric(
                stats_summary,
                team_strengths,
                team_issues,
                area="creation",
                metric_key="gca_per_90",
                description="Goal-creating actions per 90 minutes.",
                league_series=gca90,
                team_value=team_gca90,
                higher_is_better=True,
            )

    # ---------- DEFENSE (Defensive) ----------
    defensive = fbref_data["defensive"]
    if team_name in defensive.index:
        # Tackles + Interceptions per 90: (Tkl+Int) / 90s  (higher is better)
        if {"Tkl+Int", "90s"}.issubset(defensive.columns):
            tklint = _num(defensive["Tkl+Int"])
            nineties_def = _num(defensive["90s"])
            league_tklint_per90 = tklint / nineties_def
            team_tklint_per90 = league_tklint_per90.loc[team_name]

            _classify_metric(
                stats_summary,
                team_strengths,
                team_issues,
                area="defense",
                metric_key="tackles_interceptions_per_90",
                description="Combined tackles and interceptions per 90 minutes.",
                league_series=league_tklint_per90,
                team_value=team_tklint_per90,
                higher_is_better=True,
            )

        # Defensive errors per 90: Err / 90s (lower is better)
        if {"Err", "90s"}.issubset(defensive.columns):
            err = _num(defensive["Err"])
            nineties_def = _num(defensive["90s"])
            league_err_per90 = err / nineties_def
            team_err_per90 = league_err_per90.loc[team_name]

            _classify_metric(
                stats_summary,
                team_strengths,
                team_issues,
                area="defense",
                metric_key="errors_leading_to_shots_per_90",
                description="Defensive errors per 90 minutes.",
                league_series=league_err_per90,
                team_value=team_err_per90,
                higher_is_better=False,  # HIGH is BAD here
            )

    # ---------- POSSESSION / PROGRESSION (Possession) ----------
    possession = fbref_data["possession"]
    if team_name in possession.index:
        # Progressive carries per 90: PrgC / 90s (if available)
        if {"PrgC", "90s"}.issubset(possession.columns):
            prgc = _num(possession["PrgC"])
            nineties_poss = _num(possession["90s"])
            league_prgc_per90 = prgc / nineties_poss
            team_prgc_per90 = league_prgc_per90.loc[team_name]

            _classify_metric(
                stats_summary,
                team_strengths,
                team_issues,
                area="possession",
                metric_key="progressive_carries_per_90",
                description="Progressive carries per 90 minutes.",
                league_series=league_prgc_per90,
                team_value=team_prgc_per90,
                higher_is_better=True,
            )

        # Possession % (higher is better up to a point)
        if "Poss" in possession.columns:
            poss_pct = _num(possession["Poss"])
            team_poss = poss_pct.loc[team_name]

            _classify_metric(
                stats_summary,
                team_strengths,
                team_issues,
                area="possession",
                metric_key="possession_percentage",
                description="Average share of possession.",
                league_series=poss_pct,
                team_value=team_poss,
                higher_is_better=True,
            )

    # NEW: summarise player-level context (Chicago Fire roster)
    player_context = _compute_player_context(team_name)

    return {
        "stats": stats_summary,
        "team_issues": team_issues,
        "team_strengths": team_strengths,
        "player_context": player_context,
    }
