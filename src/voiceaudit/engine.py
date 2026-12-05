"""Batch audit: validate, deduplicate, apply invariants, score agent speech."""
import hashlib
import json
import re

from .rules import check
from .schema import InvalidCall, validate

DIGITS = re.compile(r"\d{4,}")


def redact(text):
    return DIGITS.sub("[REDACTED]", text)


class Auditor:
    def __init__(self, model):
        self.model = model
        self.seen = {}  # call_id -> content hash

    def audit(self, batch):
        results, pending, texts = [], [], []
        for call in batch:
            try:
                validate(call)
                digest = hashlib.sha256(json.dumps(call, sort_keys=True).encode()).hexdigest()
            except (InvalidCall, TypeError, ValueError) as exc:
                cid = call.get("call_id") if isinstance(call, dict) else None
                results.append({"call_id": cid, "status": "REVIEW", "violations": [], "reason": f"invalid: {exc}"})
                continue
            cid = call["call_id"]
            if cid in self.seen:
                if self.seen[cid] != digest:
                    results.append({"call_id": cid, "status": "REVIEW", "violations": [],
                                    "reason": "same call_id, different content"})
                continue  # exact redelivery: never counted twice
            self.seen[cid] = digest
            result = {"call_id": cid, "status": "PASS",
                      "violations": [{"rule": r, "item": i} for r, i in check(call)]}
            results.append(result)
            for i, item in enumerate(call["items"]):
                if item.get("speaker") == "agent":
                    pending.append((result, i, item["text"]))
                    texts.append(item["text"].lower())
        # score each distinct sentence once per batch
        unique = list(dict.fromkeys(texts))
        scores = dict(zip(unique, self.model.score(unique)))
        needs_review = set()
        for (result, i, raw), text in zip(pending, texts):
            label, risk, decision = scores[text]
            if decision == "violation":
                result["violations"].append({"rule": label, "item": i, "risk": round(risk, 3), "text": redact(raw)})
            elif decision == "review":
                needs_review.add(result["call_id"])
        for result in results:
            if "reason" not in result:
                if result["violations"]:
                    result["status"] = "FAIL"
                elif result["call_id"] in needs_review:
                    result["status"] = "REVIEW"
        return results
