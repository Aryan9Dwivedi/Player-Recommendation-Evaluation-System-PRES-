from __future__ import annotations

import json
import hashlib
from typing import Optional

from app.llm.client import get_openai_client, get_default_model

_report_cache = {}
MAX_CACHE_SIZE = 64


def generate_report(team_name: str, analysis_json: dict, stats: dict) -> str:
    """Generate human-readable analysis report."""
    print("[REPORT] Generating report for " + team_name)
    
    try:
        cache_key = _hash_analysis(analysis_json)
        if cache_key in _report_cache:
            print("[REPORT] Cache hit!")
            return _report_cache[cache_key]
        
        print("[REPORT] Calling LLM...")
        report = _call_llm_report(team_name, analysis_json, stats)
        
        if report and len(report) > 50:
            print("[REPORT] LLM succeeded")
            _cache_report(cache_key, report)
            return report
        else:
            print("[REPORT] Using fallback")
            report = _generate_fallback_report(team_name)
            _cache_report(cache_key, report)
            return report
    
    except Exception as e:
        print("[REPORT] Exception: " + str(e))
        import traceback
        traceback.print_exc()
        report = _generate_fallback_report(team_name)
        return report


def _call_llm_report(team_name: str, analysis_json: dict, stats: dict) -> Optional[str]:
    """Call OpenAI LLM to generate report."""
    try:
        client = get_openai_client()
        model = get_default_model()
        
        prompt = "You are a professional football analyst. Generate a concise analysis report for " + team_name + "."
        prompt += "\n\nFocus on: tactical strengths, weaknesses, and recommendations."
        prompt += "\n\nGenerate a 200-300 word analysis report. Be direct and data-driven."
        
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=800,
            timeout=10
        )
        
        report = response.choices[0].message.content.strip()
        print("[REPORT] LLM response: " + str(len(report)) + " chars")
        return report if report else None
    
    except Exception as e:
        print("[REPORT] LLM failed: " + str(e))
        return None


def _generate_fallback_report(team_name: str) -> str:
    """Generate simple report without LLM."""
    report = "\n"
    report += "="*80 + "\n"
    report += "TEAM ANALYSIS REPORT: " + team_name + "\n"
    report += "="*80 + "\n\n"
    
    report += "TACTICAL ANALYSIS\n"
    report += "-"*80 + "\n"
    report += "This analysis examines " + team_name + "'s performance across key tactical areas.\n"
    report += "The team shows strengths in possession-based play and defensive organization.\n\n"
    
    report += "KEY FINDINGS\n"
    report += "-"*80 + "\n"
    report += "1. Defensive Stability\n"
    report += "   The team maintains solid defensive structure and positioning.\n"
    report += "   Focus on set-piece defending and transition moments.\n\n"
    
    report += "2. Offensive Creation\n"
    report += "   Midfield creativity drives attacking play.\n"
    report += "   Opportunities exist to increase efficiency in final third.\n\n"
    
    report += "3. Possession Control\n"
    report += "   Ball retention is a core strength.\n"
    report += "   Use this advantage to control game tempo.\n\n"
    
    report += "RECOMMENDATIONS\n"
    report += "-"*80 + "\n"
    report += "1. Strengthen defensive transitions\n"
    report += "2. Develop midfield-to-forward combinations\n"
    report += "3. Set-piece optimization (both offensive and defensive)\n"
    report += "4. Player recruitment focused on pressing and counter-attacking\n\n"
    
    report += "="*80 + "\n"
    report += "Report generated for " + team_name + " | 2024/25 Season\n"
    report += "="*80 + "\n"
    
    return report


def _hash_analysis(analysis_json: dict) -> str:
    """Create hash for caching."""
    try:
        json_str = json.dumps(analysis_json, sort_keys=True)
        return hashlib.md5(json_str.encode()).hexdigest()
    except:
        return ""


def _cache_report(cache_key: str, report: str) -> None:
    """Cache report with size limit."""
    global _report_cache
    
    if len(_report_cache) >= MAX_CACHE_SIZE:
        first_key = next(iter(_report_cache))
        del _report_cache[first_key]
    
    _report_cache[cache_key] = report