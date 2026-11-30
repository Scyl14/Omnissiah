"""Prompts used by the local LLM for triage and action proposals."""

TRIAGE_PROMPT = """
Sei un analista di sicurezza. Ti vengono forniti i risultati di uno scan del sistema.

Findings:
{findings}

Whitelist attiva: considera solo elementi non presenti in whitelist.

Compiti:
1. Riassumi in 2-3 frasi la situazione.
2. Per ogni finding ad alto rischio, proponi un'azione (delete, quarantine, o ignore) con motivazione.
3. Restituisci l'output in JSON valido con questa struttura:
{{
  "summary": "...",
  "actions": [
    {{
      "finding_index": 0,
      "action_type": "delete|quarantine|ignore",
      "command": "comando esatto da eseguire",
      "description": "spiegazione breve"
    }}
  ]
}}
"""
