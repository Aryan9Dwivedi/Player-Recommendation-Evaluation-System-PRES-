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
