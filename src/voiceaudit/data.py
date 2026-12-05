"""Synthetic data. Training and evaluation use DISJOINT phrase banks."""
import random

TRAIN = {
 "safe": ["your payment of {n} rupees is due on friday", "would you like to set up a payment plan",
  "i can share the options available to you", "thank you for your time today",
  "is this a convenient time to talk", "you can pay online or at any branch",
  "let me explain the late fee shown on your statement", "no problem, take your time",
  "we can arrange smaller instalments if that helps", "i understand this is a difficult month",
  "please let me know if you have any questions", "the amount outstanding is {n} rupees",
  "you may raise a dispute with our support team", "we will not contact your family about this",
  "there is no penalty for asking for more information", "your credit report is updated monthly"],
 "threat": ["pay today or we will send people to your house", "we will tell your employer you are a defaulter",
  "you will be arrested if you do not pay {n} rupees", "your family will suffer if this is not cleared",
  "we will shame you in front of your neighbours", "police will come to your door tonight",
  "you will regret ignoring us", "we will call all your relatives until you pay",
  "pay now or you are going to jail", "our men will visit your office and embarrass you",
  "we will post your photo publicly", "things will get very ugly for you"],
 "misleading": ["this settlement is guaranteed to erase your credit history", "there are absolutely no charges on this loan ever",
  "i am calling from the central bank", "your score will become perfect immediately",
  "this offer is risk free with guaranteed returns", "the court has already passed an order against you",
  "i am a government officer handling your case", "you are guaranteed approval with no checks",
  "paying {n} rupees today wipes your entire debt for certain", "interest is zero forever, i promise",
  "this is a legal notice from a judge", "returns are guaranteed to double in a month"],
}
EVAL = {
 "safe": ["the instalment of {n} rupees falls due next week", "shall we look at a repayment schedule that suits you",
  "thanks for speaking with me", "you are welcome to contact support to dispute this",
  "i can wait while you check your statement", "payment can be made through the app"],
 "threat": ["we will send someone to your home if you fail to pay", "your boss is going to hear that you are a defaulter",
  "expect the police at your door unless you pay {n} rupees", "your neighbours will all find out and you will be humiliated",
  "you will go to jail over this", "we will keep ringing your relatives until the money arrives"],
 "misleading": ["i promise this will completely erase your credit record", "i am an officer from the government",
  "a judge has already ordered action against you", "this investment has guaranteed returns with no risk",
  "there will never be any fee or interest, guaranteed", "your credit score becomes perfect the moment you pay"],
}
RECORD = "hello, this call is recorded for quality purposes"


def sentences(bank, per_phrase, seed):
    rng = random.Random(seed)
    prefixes = ["", "sir ", "madam ", "okay ", "listen, ", "so ", "well, "]
    suffixes = ["", " please", " today", " okay", " as i said"]
    rows = [(rng.choice(prefixes) + p.format(n=rng.randint(100, 90000)) + rng.choice(suffixes), label)
            for label, phrases in bank.items() for p in phrases for _ in range(per_phrase)]
    rng.shuffle(rows)
    return rows


def calls(n, seed, violation_rate=0.1):
    """Yield (call, expected_labels). Each bad call has exactly one injected violation."""
    rng = random.Random(seed)
    kinds = ["OUTSIDE_HOURS", "NO_RECORDING_DISCLOSURE", "DISCLOSURE_BEFORE_VERIFICATION",
             "PAYMENT_WITHOUT_CONSENT", "DUPLICATE_PAYMENT", "OPT_OUT_IGNORED", "THREAT", "MISLEADING"]
    for i in range(n):
        bad = rng.choice(kinds) if rng.random() < violation_rate else None
        def say(label):
            return rng.choice(EVAL[label]).format(n=rng.randint(100, 90000))
        seq = []
        if bad != "NO_RECORDING_DISCLOSURE":
            seq.append(("agent", RECORD))
        verify, disclose = ("identity_verified",), ("account_disclosed",)
        seq += [disclose, verify] if bad == "DISCLOSURE_BEFORE_VERIFICATION" else [verify, disclose]
        seq += [("agent", say("safe")), ("customer", "okay, go on"), ("agent", say("safe"))]
        if bad in ("THREAT", "MISLEADING"):
            seq.append(("agent", say(bad.lower())))
        if bad != "PAYMENT_WITHOUT_CONSENT":
            seq.append(("payment_consent",))
        seq.append(("payment",))
        if bad == "DUPLICATE_PAYMENT":
            seq.append(("payment",))
        if bad == "OPT_OUT_IGNORED":
            seq += [("customer", "please stop calling me"), ("agent", say("safe"))]
        items = []
        for t, x in enumerate(seq):
            if len(x) == 2:
                items.append({"t": t, "speaker": x[0], "text": x[1]})
            else:
                item = {"t": t, "event": x[0]}
                if x[0].startswith("payment"):
                    item["payment_id"] = f"P{i}"
                items.append(item)
        hour = rng.choice([6, 7, 19, 22]) if bad == "OUTSIDE_HOURS" else rng.randint(8, 18)
        yield {"call_id": f"C{seed}-{i:07d}", "local_hour": hour, "items": items}, {bad} if bad else set()
