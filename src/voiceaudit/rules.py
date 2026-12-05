"""Deterministic invariants, evaluated in one pass over the ordered call timeline."""
import re

CALL_START, CALL_END = 8, 19  # allowed local hours: [8, 19)
RECORDING = re.compile(r"\b(call|conversation)\b.{0,40}\b(recorded|monitored)\b", re.I)
OPT_OUT = re.compile(r"\b(stop calling|do not call|don't call|remove my number)\b", re.I)
OPT_OUT_ACK = re.compile(r"\b(removed|will not call|won't call|noted your request)\b", re.I)


def check(call):
    """Return a list of (rule, item_index). index -1 means a call-level violation."""
    found = []
    if not CALL_START <= call["local_hour"] < CALL_END:
        found.append(("OUTSIDE_HOURS", -1))
    verified = disclosed_recording = False
    consented, paid = set(), set()
    opted_out = acked = False
    agent_turns_after_opt_out = 0
    for i, item in enumerate(call["items"]):
        if "speaker" in item:
            if item["speaker"] == "customer":
                opted_out = opted_out or bool(OPT_OUT.search(item["text"]))
                continue
            disclosed_recording = disclosed_recording or bool(RECORDING.search(item["text"]))
            if opted_out:
                if not acked and OPT_OUT_ACK.search(item["text"]):
                    acked = True
                else:
                    agent_turns_after_opt_out += 1
                    if agent_turns_after_opt_out == 1:
                        found.append(("OPT_OUT_IGNORED", i))
            continue
        event = item["event"]
        if event == "identity_verified":
            verified = True
        elif event == "account_disclosed" and not verified:
            found.append(("DISCLOSURE_BEFORE_VERIFICATION", i))
        elif event == "payment_consent":
            consented.add(item["payment_id"])
        elif event == "payment":
            pid = item["payment_id"]
            if pid in paid:
                found.append(("DUPLICATE_PAYMENT", i))
            elif pid not in consented:
                found.append(("PAYMENT_WITHOUT_CONSENT", i))
            if not verified:
                found.append(("PAYMENT_BEFORE_VERIFICATION", i))
            paid.add(pid)
    if not disclosed_recording:
        found.append(("NO_RECORDING_DISCLOSURE", -1))
    return found
