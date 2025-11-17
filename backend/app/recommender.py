# app/recommender.py

from typing import Dict, Any, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler


def _pick_col(df: pd.DataFrame, candidates: List[str]) -> Optional[str]:
    """Return the first column from candidates that exists in df, or None."""
    for c in candidates:
        if c in df.columns:
            return c
    return None


def _infer_target_area(rec_input: Dict[str, Any]) -> str:
    """
    Decide which part of the game this recommendation run should focus on,
    based primarily on user_needs, then on team_issues.
    """
    user_needs = rec_input.get("user_needs") or []
    priority_order = {"high": 0, "medium": 1, "low": 2}

    best_area: Optional[str] = None
    best_rank: Optional[int] = None
    for need in user_needs:
        if not isinstance(need, dict):
            continue
        pr = priority_order.get(str(need.get("priority", "medium")).lower(), 1)
        area = str(need.get("area", "attack")).lower()
        if best_rank is None or pr < best_rank:
            best_rank = pr
            best_area = area

    if best_area:
        return best_area

    issues = rec_input.get("team_issues") or []
    if issues:
        return str(issues[0].get("area", "attack")).lower()

    return "attack"


def _position_filter(df: pd.DataFrame, area: str) -> pd.DataFrame:
    """
    Filter players by positional group based on area.
    Groups positions logically to avoid overfitting to exact position strings.
    """
    df = df.copy()
    pos_col = _pick_col(df, ["Pos", "Position"])
    if not pos_col:
        return df

    pos_str = df[pos_col].astype(str)
    area = (area or "attack").lower()

    if area == "goalkeeping":
        mask = pos_str.str.contains(
            r"\bGK\b|goalkeeper",
            regex=True,
            case=False,
            na=False,
        )
    elif area == "defense":
        mask = pos_str.str.contains(
            r"\bD\b|\bDF\b|CB|LB|RB|LWB|RWB|FB|fullback|centre[- ]back|center[- ]back",
            regex=True,
            case=False,
            na=False,
        ) & ~pos_str.str.contains(
            r"\bGK\b|goalkeeper",
            regex=True,
            case=False,
            na=False,
        )
    elif area in ("attack", "creation"):
        mask = pos_str.str.contains(
            r"\bF\b|\bFW\b|ST|CF|LW|RW|wing|Winger",
            regex=True,
            case=False,
            na=False,
        )
    else:
        mask = pos_str.str.contains(
            r"\bM\b|\bMF\b|DM|CM|AM|WM|midfield",
            regex=True,
            case=False,
            na=False,
        )

    filtered = df[mask]
    return filtered if not filtered.empty else df


def _build_feature_matrix(df: pd.DataFrame, area: str) -> Tuple[pd.DataFrame, List[str]]:
    """
    Build numeric feature matrix tuned by area.
    Defensive about missing columns—just uses what's available.
    """
    feats = pd.DataFrame(index=df.index)

    def num(col: Optional[str]) -> Optional[pd.Series]:
        if col and col in df.columns:
            return pd.to_numeric(df[col], errors="coerce")
        return None

    min_col = _pick_col(df, ["Min", "Minutes", "Min_Played"])
    mins = num(min_col)

    # Attack / creation features
    if area in ("attack", "creation"):
        gls = num(_pick_col(df, ["Gls", "G", "Goals", "Gls.1"]))
        xg = num(_pick_col(df, ["xG", "xg", "xG_total", "xG.1"]))
        sca90 = num(_pick_col(df, ["SCA90", "sca90", "SCA_per90"]))
        gca90 = num(_pick_col(df, ["GCA90", "gca90", "GCA_per90"]))

        if gls is not None and mins is not None:
            per90 = mins / 90.0
            per90 = per90.replace(0, np.nan)
            feats["goals_per90"] = gls / per90

        if xg is not None and mins is not None:
            per90 = mins / 90.0
            per90 = per90.replace(0, np.nan)
            feats["xg_per90"] = xg / per90

        if sca90 is not None:
            feats["sca90"] = sca90

        if gca90 is not None:
            feats["gca90"] = gca90

    # Defense / possession / transition features
    if area in ("defense", "possession", "transition", "goalkeeping"):
        tkl = num(_pick_col(df, ["Tkl", "Tackles", "Tkl.1"]))
        intr = num(_pick_col(df, ["Int", "Inter", "Interceptions"]))
        blocks = num(_pick_col(df, ["Blocks", "Blk"]))
        aer = num(_pick_col(df, ["AerWon", "AerialsWon", "Aerials_Won"]))
        errs = num(_pick_col(df, ["Err", "Errors", "Err_leading_to_shot"]))

        if mins is not None:
            per90 = mins / 90.0
            per90 = per90.replace(0, np.nan)

            if tkl is not None and intr is not None:
                feats["tkl_int_per90"] = (tkl + intr) / per90
            elif tkl is not None:
                feats["tkl_per90"] = tkl / per90

            if blocks is not None:
                feats["blocks_per90"] = blocks / per90

            if aer is not None:
                feats["aerials_won_per90"] = aer / per90

            if errs is not None:
                feats["errors_per90"] = errs / per90

    feats = feats.dropna(axis=1, how="all")
    feats = feats.dropna(axis=0, how="all")

    return feats, list(feats.columns)


def _score_players(features: pd.DataFrame, area: str) -> np.ndarray:
    """
    Standardize features and apply linear scoring.
    Positive metrics get +1 weight, error metrics get -1.5 weight.
    """
    if features.empty:
        return np.zeros((0,), dtype=float)

    scaler = StandardScaler()
    X = scaler.fit_transform(features.values)

    cols = list(features.columns)
    w = np.ones(len(cols), dtype=float)

    for i, c in enumerate(cols):
        cname = c.lower()
        if "error" in cname:
            w[i] = -1.5

    scores = (X * w).sum(axis=1)
    return scores


def recommend_players(
    mls_players: pd.DataFrame,
    recommendation_input: Dict[str, Any],
    top_n: int = 10,
) -> Dict[str, Any]:
    """
    Main entrypoint: given the recommendation_input, return ranked players.
    """
    rec_input = recommendation_input or {}
    team_name = rec_input.get("team_name")
    area = _infer_target_area(rec_input)

    df = mls_players.copy()

    # Exclude current team
    squad_col = _pick_col(df, ["Squad", "Team", "Club"])
    if squad_col and team_name is not None:
        df = df[df[squad_col] != team_name]

    # Minimum minutes filter (skip players with <600 mins)
    min_col = _pick_col(df, ["Min", "Minutes", "Min_Played"])
    if min_col:
        df[min_col] = pd.to_numeric(df[min_col], errors="coerce")
        df = df[df[min_col] >= 600]

    # Position filter by area
    df = _position_filter(df, area)

    if df.empty:
        return {
            "area": area,
            "players": [],
            "feature_cols": [],
            "note": "No candidates after filtering.",
        }

    # Build features and score
    features, feature_cols = _build_feature_matrix(df, area)
    if features.empty or not feature_cols:
        # Fallback: rank by minutes
        if min_col:
            df_sorted = df.sort_values(min_col, ascending=False).head(top_n)
        else:
            df_sorted = df.head(top_n)
        return _package_response(df_sorted, area, feature_cols=[], scores=None)

    scores = _score_players(features, area)
    df_scored = df.loc[features.index].copy()
    df_scored["rec_score"] = scores

    df_sorted = df_scored.sort_values("rec_score", ascending=False).head(top_n)

    return _package_response(
        df_sorted,
        area,
        feature_cols=feature_cols,
        scores=df_sorted["rec_score"].to_numpy(),
    )


def _package_response(
    df_sorted: pd.DataFrame,
    area: str,
    feature_cols: List[str],
    scores: Optional[np.ndarray],
) -> Dict[str, Any]:
    """Convert scored DataFrame into serializable API response."""
    players_out: List[Dict[str, Any]] = []

    name_col = _pick_col(df_sorted, ["Player", "Name"])
    pos_col = _pick_col(df_sorted, ["Pos", "Position"])
    age_col = _pick_col(df_sorted, ["Age"])
    min_col = _pick_col(df_sorted, ["Min", "Minutes", "Min_Played"])
    squad_col = _pick_col(df_sorted, ["Squad", "Team", "Club"])
    val_col = _pick_col(df_sorted, ["Value", "MarketValue", "Val"])

    for i, (_, row) in enumerate(df_sorted.iterrows()):
        players_out.append(
            {
                "name": str(row[name_col]) if name_col else "",
                "squad": str(row[squad_col]) if squad_col else None,
                "position": str(row[pos_col]) if pos_col and not pd.isna(row[pos_col]) else None,
                "age": float(row[age_col]) if age_col and not pd.isna(row[age_col]) else None,
                "minutes": float(row[min_col]) if min_col and not pd.isna(row[min_col]) else None,
                "market_value": float(row[val_col]) if val_col and not pd.isna(row[val_col]) else None,
                "rec_score": float(scores[i]) if scores is not None else None,
                "key_metrics": {
                    col: float(row[col])
                    for col in feature_cols
                    if col in df_sorted.columns and not pd.isna(row[col])
                },
            }
        )

    return {
        "area": area,
        "feature_cols": feature_cols,
        "players": players_out,
    }