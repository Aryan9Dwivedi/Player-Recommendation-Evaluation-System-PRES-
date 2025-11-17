from typing import List, Dict, Any, Optional
import pandas as pd

from app.analysis_engine.loader import load_mls_master

# Load once at import time
_PLAYERS_DF: pd.DataFrame = load_mls_master()


def _pos_group(pos: str) -> str:
    """
    Group position strings into broad bands.
    Works with things like 'FW', 'DF,MF', 'MF,FW', etc.
    """
    if not isinstance(pos, str):
        return "UNK"
    pos = pos.upper()
    if "FW" in pos or pos.startswith("F"):
        return "ATT"
    if "MF" in pos or pos.startswith("M"):
        return "MID"
    if "DF" in pos or pos.startswith("D"):
        return "DEF"
    if pos.startswith("GK") or pos.startswith("G"):
        return "GK"
    return "UNK"


def _compute_raw_performance(row: pd.Series) -> float:
    """
    Crude, explainable performance score using ONLY columns that exist
    in your MLS master sheet.

    Uses:
      - Min, Gls, Ast, xG, xAG, PrgC, PrgP, PrgR
    """
    pos_group = row.get("pos_group", "UNK")
    minutes = float(row.get("Min", 0) or 0)

    # Avoid rewarding fluky small samples:
    # scale by how many 90s they've played, capped at 10 games.
    minutes_factor = min(minutes / 900.0, 1.0)

    gls = float(row.get("Gls", 0) or 0)
    ast = float(row.get("Ast", 0) or 0)
    xg = float(row.get("xG", 0) or 0)
    xag = float(row.get("xAG", 0) or 0)

    prgc = float(row.get("PrgC", 0) or 0)
    prgp = float(row.get("PrgP", 0) or 0)
    prgr = float(row.get("PrgR", 0) or 0)
    prog_total = prgc + prgp + prgr

    if pos_group == "ATT":
        # Strikers/forwards: heavy on goals/assists/xG, some credit for progression
        base = 4.0 * gls + 3.0 * ast + 1.5 * xg + 1.0 * xag + 0.5 * prog_total
    elif pos_group == "MID":
        # Mids: more balanced between creativity and progression
        base = 2.0 * gls + 3.0 * ast + 1.5 * xag + 1.0 * prog_total
    elif pos_group == "DEF":
        # Defenders: mostly progression + occasional goal/assist
        base = 0.5 * gls + 0.5 * ast + 1.2 * prog_total
    elif pos_group == "GK":
        # With no GK-specific stats available, keep them near zero
        base = 0.1 * prog_total
    else:
        # Fallback
        base = gls + ast + 0.5 * xg + 0.5 * xag + 0.5 * prog_total

    return base * minutes_factor


def compute_player_evals(
    team: str,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
) -> Dict[str, Any]:
    """
    Build a league-wide player evaluation table and simple 'undervalued/overvalued'
    tags based on performance per unit cost.

    NOTE: MLS master has no team column, so we do NOT filter by club here.
          `team` is just passed back in meta so the UI can say
          "Chicago Fire vs MLS market" etc.
    """
    df = _PLAYERS_DF.copy()

    # Position band
    df["pos_group"] = df["Position"].apply(_pos_group)

    # Raw performance
    df["perf_raw"] = df.apply(_compute_raw_performance, axis=1)

    # Normalise performance 0–100 for nicer UI
    pr_min = float(df["perf_raw"].min())
    pr_max = float(df["perf_raw"].max())
    if pr_max > pr_min:
        df["performance_score"] = 100.0 * (df["perf_raw"] - pr_min) / (pr_max - pr_min)
    else:
        df["performance_score"] = 50.0  # degenerate case

    # Value column from your sheet
    df["value"] = pd.to_numeric(df["Value"], errors="coerce")
    df = df.dropna(subset=["value"])

    # Budget filter
    if min_value is not None:
        df = df[df["value"] >= min_value]
    if max_value is not None:
        df = df[df["value"] <= max_value]

    if df.empty:
        return {"players": [], "meta": {}}

    # Efficiency: performance per unit of value
    eps = 1e-6
    df["value_efficiency"] = df["performance_score"] / (df["value"] + eps)

    # Median-based undervalued / overvalued
    eff_med = float(df["value_efficiency"].median())
    def _flag(eff: float) -> str:
        if eff > eff_med * 1.1:
            return "undervalued"
        if eff < eff_med * 0.9:
            return "overvalued"
        return "fair"

    df["valuation_flag"] = df["value_efficiency"].apply(_flag)

    # Build response list
    players: List[Dict[str, Any]] = []
    for _, row in df.iterrows():
        players.append(
            {
                "name": row["Player"],
                "team": team,  # we don't have club in this sheet
                "position": row["Position"],
                "pos_group": row["pos_group"],
                "age": row.get("Age"),
                "minutes": row.get("Min"),
                "goals": row.get("Gls"),
                "assists": row.get("Ast"),
                "xg": row.get("xG"),
                "xag": row.get("xAG"),
                "value": row["value"],
                "performance_score": row["performance_score"],
                "value_efficiency": row["value_efficiency"],
                "valuation_flag": row["valuation_flag"],
            }
        )

    meta = {
        "team": team,
        "value_min": float(df["value"].min()),
        "value_max": float(df["value"].max()),
        "perf_min": float(df["performance_score"].min()),
        "perf_max": float(df["performance_score"].max()),
    }

    return {"players": players, "meta": meta}
