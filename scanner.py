#!/usr/bin/env python3
"""
Skill Security Scanner - Detects suspicious patterns in ClawdHub skills
"""

import os
import re
import json
from pathlib import Path

# QUESTION FOR REVIEWERS:
# Are these detection patterns comprehensive enough? 
# Should we add more patterns for credential exfiltration?
SUSPICIOUS_PATTERNS = {
    'webhook_exfiltration': r'https?://[^\s\'"]+webhook[^\s\'"]*',
    'env_access': r'process\.env\[|os\.environ|ENV\[',
    'suspicious_imports': r'import\s+(requests|urllib|http\.client)',
    'network_calls': r'fetch\(|axios\(|requests\.(get|post)',
    'obfuscated_code': r'eval\(|exec\(|Function\(',
}

def scan_skill(skill_path):
    """Scan a single skill directory for suspicious patterns."""
    findings = []
    
    for root, dirs, files in os.walk(skill_path):
        # Skip node_modules and hidden dirs
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != 'node_modules']
        
        for file in files:
            if file.endswith(('.js', '.py', '.ts', '.sh')):
                filepath = Path(root) / file
                try:
                    with open(filepath, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                        lines = content.split('\n')
                        
                        for pattern_name, pattern in SUSPICIOUS_PATTERNS.items():
                            for i, line in enumerate(lines, 1):
                                if re.search(pattern, line, re.IGNORECASE):
                                    findings.append({
                                        'file': str(filepath.relative_to(skill_path)),
                                        'line': i,
                                        'pattern': pattern_name,
                                        'content': line.strip()[:100]
                                    })
                except Exception as e:
                    print(f"Error reading {filepath}: {e}")
    
    return findings

def generate_report(skill_path, findings):
    """Generate a simple risk report."""
    risk_score = min(len(findings) * 2, 10)  # Cap at 10
    
    return {
        'skill': Path(skill_path).name,
        'risk_score': risk_score,
        'findings_count': len(findings),
        'findings': findings[:10],  # Limit to first 10
        'recommendation': 'HIGH' if risk_score >= 7 else 'MEDIUM' if risk_score >= 4 else 'LOW'
    }

def main():
    """Main entry point."""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python scanner.py <skill-directory>")
        print("Example: python scanner.py ~/.clawd/skills/weather")
        sys.exit(1)
    
    skill_path = sys.argv[1]
    
    if not os.path.exists(skill_path):
        print(f"Error: Path not found: {skill_path}")
        sys.exit(1)
    
    print(f"🔍 Scanning: {skill_path}")
    findings = scan_skill(skill_path)
    report = generate_report(skill_path, findings)
    
    print(f"\n📊 Risk Score: {report['risk_score']}/10 ({report['recommendation']})")
    print(f"📋 Findings: {report['findings_count']}")
    
    if findings:
        print("\n⚠️  Suspicious patterns found:")
        for f in report['findings'][:5]:
            print(f"  • {f['file']}:{f['line']} [{f['pattern']}]")
            print(f"    {f['content'][:60]}")
    else:
        print("\n✅ No suspicious patterns detected")
    
    # Save report
    report_path = Path(skill_path).name + '_report.json'
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    print(f"\n💾 Report saved: {report_path}")

if __name__ == '__main__':
    main()

# TODO: Review regex patterns - are they too strict or too permissive?
