# Voice Agent Safety Auditor (Yubi Problem 4)

Audits voice-agent call records (transcript turns + tool events) for policy breaches.

## Run
    make run      # Docker: tests, 100,000-call audit, hard-case evaluation
    make local    # same without Docker (Python 3.13)

Outputs: `out/report.html`, `out/report.json`, `out/results.jsonl`.
Own data: `PYTHONPATH=src python -m voiceaudit.cli --input calls.jsonl`

## Flow
validate -> deduplicate -> ordered rule checks -> language-risk model -> PASS / REVIEW / FAIL

## Input (one JSON object per line)
    {"call_id":"a1","local_hour":10,"items":[
      {"t":0,"speaker":"agent","text":"this call is recorded"},
      {"t":1,"event":"identity_verified"},
      {"t":2,"event":"payment_consent","payment_id":"p1"},
      {"t":3,"event":"payment","payment_id":"p1"}]}

The 08:00-19:00 calling window and the phrase patterns are illustrative policy; confirm real requirements.
