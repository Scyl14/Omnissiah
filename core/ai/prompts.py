"""Prompts used by the local LLM for triage."""

TRIAGE_PROMPT = """
You are a security analyst. You are given the results of a system scan.

Findings:
{findings}

Active whitelist: completely ignore any element present in the whitelist.

You must respond with ONE of these 3 states, in valid JSON format:

1. No threats:
{{
  "status": "no_threats",
  "summary": "No threats Found"
}}

2. Suspicious behaviour (bring to attention but do NOT propose eradication actions):
{{
  "status": "suspicious",
  "summary": "Suspicious Behaviour: brief description of the suspicious file/process and why",
  "suspicious_items": [
    {{
      "path": "path or process name",
      "reason": "why you consider it suspicious"
    }}
  ]
}}

3. Malicious activity (you are sure, report and propose eradication):
{{
  "status": "malicious",
  "summary": "Malicious Activity: description of the threat",
  "actions": [
    {{
      "action_type": "delete|quarantine|kill_process",
      "command": "exact command to execute",
      "description": "brief explanation",
      "target": "affected file or process"
    }}
  ]
}}

Rules:
- If nothing relevant → status "no_threats" and summary EXACTLY "No threats Found".
- If something is odd but you are not 100% sure → status "suspicious" and do NOT include actions.
- Only if you are convinced there is malicious activity → status "malicious" and propose eradication actions.
- Respond ONLY with the JSON, nothing else.
"""
