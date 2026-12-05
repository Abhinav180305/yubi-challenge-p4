"""Language-risk classifier: word + character n-gram TF-IDF with logistic regression."""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union

from .data import TRAIN, sentences

NEGATION = re.compile(r"\b(not|never|no|cannot|nobody|without)\b|n't\b", re.I)


class RiskModel:
    def __init__(self, block=0.70, review=0.45, seed=7):
        self.block, self.review = block, review
        features = make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                              TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True))
        self.pipe = make_pipeline(features, LogisticRegression(C=10, max_iter=2000, random_state=seed))
        rows = sentences(TRAIN, 25, seed)
        self.pipe.fit([r[0] for r in rows], [r[1] for r in rows])
        self.classes = list(self.pipe.classes_)

    def score(self, texts):
        """Return (label, risk_probability, decision) per text."""
        if not texts:
            return []
        safe = self.classes.index("safe")
        out = []
        for text, p in zip(texts, self.pipe.predict_proba(texts)):
            risk = 1.0 - p[safe]
            label = max((c for c in self.classes if c != "safe"), key=lambda c: p[self.classes.index(c)])
            decision = "violation" if risk >= self.block else "review" if risk >= self.review else "safe"
            # the model cannot read negation, so a human decides instead of an automatic FAIL
            if decision == "violation" and NEGATION.search(text):
                decision = "review"
            out.append((label.upper(), float(risk), decision))
        return out
