from typing import Dict, Any, List
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA


def compute_team_style_profile(
    features: pd.DataFrame,
    team_name: str,
    n_clusters: int = 4,
) -> Dict[str, Any]:
    """
    Given a team feature matrix and a team name (Squad index),
    compute:
      - cluster assignment
      - PCA embedding
      - nearest neighbors in same cluster
    """
    if team_name not in features.index:
        raise ValueError(f"Team '{team_name}' not found in feature matrix.")

    # Standardize features
    scaler = StandardScaler()
    X = scaler.fit_transform(features.values)

    # K-means clustering on standardized features
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
    cluster_labels = kmeans.fit_predict(X)

    # PCA to 2D for visualization / mapping
    pca = PCA(n_components=2, random_state=42)
    X_pca = pca.fit_transform(X)

    # Build a DataFrame for convenience
    df_profiles = features.copy()
    df_profiles["cluster_id"] = cluster_labels
    df_profiles["pc1"] = X_pca[:, 0]
    df_profiles["pc2"] = X_pca[:, 1]

    team_row = df_profiles.loc[team_name]
    team_cluster = int(team_row["cluster_id"])
    team_pc1 = float(team_row["pc1"])
    team_pc2 = float(team_row["pc2"])

    # Nearest neighbors within same cluster (by Euclidean distance in PCA space)
    same_cluster = df_profiles[df_profiles["cluster_id"] == team_cluster].copy()
    same_cluster["dist"] = np.sqrt(
        (same_cluster["pc1"] - team_pc1) ** 2 + (same_cluster["pc2"] - team_pc2) ** 2
    )
    same_cluster = same_cluster.sort_values("dist")

    neighbors: List[str] = [
        idx for idx in same_cluster.index if idx != team_name
    ][:3]  # up to 3 neighbors

    # Simple textual label for cluster (can refine later)
    cluster_label = _describe_cluster(df_profiles, team_cluster)

    return {
        "cluster_id": team_cluster,
        "cluster_label": cluster_label,
        "cluster_neighbors": neighbors,
        "pca_coordinates": {
            "pc1": team_pc1,
            "pc2": team_pc2,
        },
        "pca_explained_variance": {
            "pc1": float(pca.explained_variance_ratio_[0]),
            "pc2": float(pca.explained_variance_ratio_[1]),
        },
    }

def _describe_cluster(df_profiles: pd.DataFrame, cluster_id: int) -> str:
    """
    Produce a human-readable label for a cluster based on average feature values
    in that cluster vs league-wide averages.
    """
    cluster_df = df_profiles[df_profiles["cluster_id"] == cluster_id]
    if cluster_df.empty:
        return f"Cluster {cluster_id}"

    # Only look at the core feature columns we care about
    core_cols = [
        "goals_per_90",
        "xg_per_90",
        "gca_per_90",
        "errors_per_90",
        "poss_pct",
    ]
    # Filter to columns that actually exist
    core_cols = [c for c in core_cols if c in cluster_df.columns]

    cluster_means = cluster_df[core_cols].mean()
    league_means = df_profiles[core_cols].mean()

    label_parts = []

    # Helper to avoid overreacting to tiny differences
    def is_significantly_higher(a, b, rel=0.05):
        """Return True if a is > b by at least 5% (default)."""
        if pd.isna(a) or pd.isna(b) or b == 0:
            return False
        return a > b * (1 + rel)

    def is_significantly_lower(a, b, rel=0.05):
        if pd.isna(a) or pd.isna(b) or b == 0:
            return False
        return a < b * (1 - rel)

    # Attack / finishing
    if "goals_per_90" in cluster_means and "xg_per_90" in cluster_means:
        g = cluster_means["goals_per_90"]
        xg = cluster_means["xg_per_90"]
        if is_significantly_higher(g, xg):
            label_parts.append("overperforming finishers")
        elif is_significantly_lower(g, xg):
            label_parts.append("underperforming finishers")
        else:
            label_parts.append("average finishing")

    # Chance creation
    if "gca_per_90" in cluster_means:
        gca_c = cluster_means["gca_per_90"]
        gca_l = league_means["gca_per_90"]
        if is_significantly_higher(gca_c, gca_l):
            label_parts.append("high chance creation")
        elif is_significantly_lower(gca_c, gca_l):
            label_parts.append("low chance creation")

    # Defensive errors
    if "errors_per_90" in cluster_means:
        err_c = cluster_means["errors_per_90"]
        err_l = league_means["errors_per_90"]
        if is_significantly_higher(err_c, err_l):
            label_parts.append("error-prone defense")
        elif is_significantly_lower(err_c, err_l):
            label_parts.append("more stable defense")

    # Possession
    if "poss_pct" in cluster_means:
        poss_c = cluster_means["poss_pct"]
        poss_l = league_means["poss_pct"]
        if is_significantly_higher(poss_c, poss_l):
            label_parts.append("higher possession")
        elif is_significantly_lower(poss_c, poss_l):
            label_parts.append("lower possession")

    if not label_parts:
        return f"Cluster {cluster_id}"

    return ", ".join(label_parts)
