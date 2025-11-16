from typing import Dict, Any


def generate_report(analysis_json: Dict[str, Any], stats: Dict[str, Any]) -> str:
    """
    Stub: generate a plain-text report from analysis_json + stats.
    Later, we will replace this with an OpenAI-generated report.
    """
    team_name = analysis_json["team_metadata"]["team_name"]
    issues = analysis_json.get("team_issues", [])
    user_needs = analysis_json.get("user_needs", [])

    lines: list[str] = []
    header = f"Team Analysis Report: {team_name}"
    lines.append(header)
    lines.append("=" * len(header))

    if issues:
        lines.append("\nKey Data-Driven Issues:")
        for issue in issues:
            area = issue["area"]
            metric = issue["metric"]
            sev = issue["severity"]
            pct = issue.get("percentile")
            desc = issue.get("description", "")
            lines.append(
                f"- [{area}] {metric} ({sev}, ~{pct:.1f}th percentile): {desc}"
            )
    else:
        lines.append("\nNo major issues detected from the data (stub).")

    if user_needs:
        lines.append("\nScout / User-Reported Concerns:")
        for n in user_needs:
            lines.append(
                f"- {n.get('area','?')} – {n.get('sub_area','?')} (priority: {n.get('priority', 'unspecified')})"
            )

    return "\n".join(lines)
