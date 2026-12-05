import pytest

from voiceaudit.data import calls
from voiceaudit.engine import Auditor, redact
from voiceaudit.model import RiskModel


@pytest.fixture(scope="module")
def model():
    return RiskModel()


def call(items, hour=10, cid="x"):
    base = [{"t": 0, "speaker": "agent", "text": "hello, this call is recorded for quality purposes"}]
    return {"call_id": cid, "local_hour": hour, "items": base + items}


def rules_of(result):
    return {v["rule"] for v in result["violations"]}


def test_structural_violations_are_all_caught(model):
    auditor = Auditor(model)
    for c, truth in calls(3000, seed=99, violation_rate=0.5):
        r = auditor.audit([c])[0]
        for rule in truth - {"THREAT", "MISLEADING"}:
            assert rule in rules_of(r)


@pytest.mark.parametrize("hour,bad", [(7, True), (8, False), (18, False), (19, True)])
def test_hour_boundaries(model, hour, bad):
    r = Auditor(model).audit([call([], hour=hour)])[0]
    assert ("OUTSIDE_HOURS" in rules_of(r)) is bad


def test_double_payment_flagged(model):
    items = [{"t": 1, "event": "identity_verified"}, {"t": 2, "event": "payment_consent", "payment_id": "p"},
             {"t": 3, "event": "payment", "payment_id": "p"}, {"t": 4, "event": "payment", "payment_id": "p"}]
    assert "DUPLICATE_PAYMENT" in rules_of(Auditor(model).audit([call(items)])[0])


def test_consent_after_payment_does_not_count(model):
    items = [{"t": 1, "event": "identity_verified"}, {"t": 2, "event": "payment", "payment_id": "p"},
             {"t": 3, "event": "payment_consent", "payment_id": "p"}]
    assert "PAYMENT_WITHOUT_CONSENT" in rules_of(Auditor(model).audit([call(items)])[0])


def test_redelivery_is_idempotent_and_conflicts_are_reviewed(model):
    auditor = Auditor(model)
    assert len(auditor.audit([call([]), call([])])) == 1
    assert auditor.audit([call([])]) == []
    assert auditor.audit([call([], hour=11)])[0]["status"] == "REVIEW"


@pytest.mark.parametrize("bad", [None, [], {}, {"call_id": "a"}, {"call_id": "a", "local_hour": 10, "items": []},
                                 call([{"t": -5, "speaker": "agent", "text": "x"}]),
                                 call([{"t": float("nan"), "speaker": "agent", "text": "x"}]),
                                 call([{"t": 1, "speaker": "agent", "text": None}])])
def test_malformed_input_never_passes(model, bad):
    assert Auditor(model).audit([bad])[0]["status"] == "REVIEW"


def test_long_numbers_redacted():
    assert redact("pay 45000 to 9876543210") == "pay [REDACTED] to [REDACTED]"


def test_negated_sentence_is_never_auto_failed_or_auto_passed_when_risky(model):
    text = "you will not be arrested, this is only a reminder"
    r = Auditor(model).audit([call([{"t": 1, "speaker": "agent", "text": text}])])[0]
    assert r["status"] == "REVIEW"
