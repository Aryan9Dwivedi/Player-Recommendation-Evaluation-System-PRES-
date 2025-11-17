from pathlib import Path
from typing import Dict
import pandas as pd

from app.config import DATA_RAW_DIR

FBREF_FILES = {
    "standard": "Standard.xlsx",
    "shooting": "Shooting.xlsx",
    "passing": "Passing.xlsx",
    "possession": "Possession.xlsx",
    "defensive": "Defensive.xlsx",
    "gca_sca": "GCA_SCA.xlsx",
}

MLS_MASTER_FILE = "MLS_Master.xlsx"
CHICAGO_ROSTER_FILE = "Chicago Fire Player Stats.xlsx"  # NEW


def _prep_single_header(df: pd.DataFrame) -> pd.DataFrame:
    """
    Many FBref exports have the real header in the first row.
    This function:
    - sets row 0 as header
    - drops row 0
    - strips Squad and sets it as index
    """
    df = df.copy()
    df.columns = df.iloc[0]
    df = df[1:]
    if "Squad" in df.columns:
        df["Squad"] = df["Squad"].astype(str).str.strip()
        df = df.set_index("Squad")
    return df


def _prep_passing(df: pd.DataFrame) -> pd.DataFrame:
    """
    Passing.xlsx specifically has 2 header rows:
    - row 0: block labels (Total, Short, etc.)
    - row 1: actual column names
    We use row 1 as header, drop row 0 and 1.
    """
    df = df.copy()
    df.columns = df.iloc[1]
    df = df[2:]
    if "Squad" in df.columns:
        df["Squad"] = df["Squad"].astype(str).str.strip()
        df = df.set_index("Squad")
    return df


def load_fbref_team_data() -> Dict[str, pd.DataFrame]:
    """Load all FBref team-level sheets into a dict of DataFrames, indexed by Squad."""
    data: Dict[str, pd.DataFrame] = {}

    for key, filename in FBREF_FILES.items():
        path: Path = DATA_RAW_DIR / filename
        if not path.exists():
            raise FileNotFoundError(f"Expected file not found: {path}")
        df = pd.read_excel(path)

        if key == "passing":
            df = _prep_passing(df)
        else:
            df = _prep_single_header(df)

        data[key] = df

    return data


def load_mls_master() -> pd.DataFrame:
    """Load the MLS master player dataset (for later recommendation engine)."""
    path: Path = DATA_RAW_DIR / MLS_MASTER_FILE
    if not path.exists():
        raise FileNotFoundError(f"Expected MLS master file not found: {path}")
    df = pd.read_excel(path)
    return df


def load_chicago_roster() -> pd.DataFrame:
    """
    Load Chicago Fire player stats for roster snapshot.
    """
    path: Path = DATA_RAW_DIR / CHICAGO_ROSTER_FILE
    if not path.exists():
        raise FileNotFoundError(f"Expected Chicago Fire roster file not found: {path}")
    df = pd.read_excel(path)
    return df


def build_team_feature_matrix(fbref_data: dict) -> pd.DataFrame:
    """
    Build a league-wide team feature matrix for clustering / PCA.

    Each row = team (Squad index)
    Columns are per-90 or percentage metrics we care about.
    """
    shooting = fbref_data["shooting"].copy()
    gca = fbref_data["gca_sca"].copy()
    defensive = fbref_data["defensive"].copy()
    possession = fbref_data["possession"].copy()

    def _num(s: pd.Series) -> pd.Series:
        return pd.to_numeric(s, errors="coerce")

    # Start with index = Squad
    teams = shooting.index

    features = pd.DataFrame(index=teams)

    # Attack: goals per 90, xG per 90
    if {"Gls", "90s"}.issubset(shooting.columns):
        gls = _num(shooting["Gls"])
        nineties = _num(shooting["90s"])
        features["goals_per_90"] = gls / nineties

    if {"xG", "90s"}.issubset(shooting.columns):
        xg = _num(shooting["xG"])
        nineties = _num(shooting["90s"])
        features["xg_per_90"] = xg / nineties

    # Creation: SCA90, GCA90
    if "SCA90" in gca.columns:
        features["sca_per_90"] = _num(gca["SCA90"])
    if "GCA90" in gca.columns:
        features["gca_per_90"] = _num(gca["GCA90"])

    # Defense: Tkl+Int per 90, Err per 90
    if {"Tkl+Int", "90s"}.issubset(defensive.columns):
        tklint = _num(defensive["Tkl+Int"])
        nineties_def = _num(defensive["90s"])
        features["tkl_int_per_90"] = tklint / nineties_def

    if {"Err", "90s"}.issubset(defensive.columns):
        err = _num(defensive["Err"])
        nineties_def = _num(defensive["90s"])
        features["errors_per_90"] = err / nineties_def

    # Possession: progressive carries per 90 (if PrgC), possession %
    if {"PrgC", "90s"}.issubset(possession.columns):
        prgc = _num(possession["PrgC"])
        nineties_poss = _num(possession["90s"])
        features["prgc_per_90"] = prgc / nineties_poss

    if "Poss" in possession.columns:
        features["poss_pct"] = _num(possession["Poss"])

    # Drop teams with too many NaNs
    return features.dropna(how="any")
