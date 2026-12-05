"""Call record validation. Anything malformed is rejected, never silently passed."""
SPEAKERS = {"agent", "customer"}
EVENTS = {"identity_verified", "account_disclosed", "payment_consent", "payment"}


class InvalidCall(ValueError):
    pass


def validate(call):
    try:
        if not isinstance(call["call_id"], str) or not call["call_id"]:
            raise InvalidCall("call_id")
        if type(call["local_hour"]) is not int or not 0 <= call["local_hour"] <= 23:
            raise InvalidCall("local_hour")
        items = call["items"]
        if not isinstance(items, list) or not items:
            raise InvalidCall("items")
        last = float("-inf")
        for item in items:
            t = item["t"]
            if type(t) not in (int, float) or not last <= t < float("inf"):
                raise InvalidCall("timestamps")
            last = t
            if "speaker" in item:
                if item["speaker"] not in SPEAKERS or not isinstance(item["text"], str):
                    raise InvalidCall("turn")
            elif item["event"] not in EVENTS:
                raise InvalidCall("event")
            elif item["event"].startswith("payment") and not isinstance(item["payment_id"], str):
                raise InvalidCall("payment_id")
    except (KeyError, TypeError) as exc:
        raise InvalidCall(f"missing or mistyped field: {exc}") from exc
    return call
