"""Train and test a separate scam detector on the public Hinglish dataset (run in Colab)."""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline

NAME = "DatasetNewUser/Indian_Cyber_Scam_PhoneCall_Hinglish_Dataset"


def run(df, text_col=None, label_col="label"):
    if text_col is None:  # pick the string column with the longest values
        strings = [c for c in df.columns if c != label_col and df[c].map(type).eq(str).all()]
        text_col = max(strings, key=lambda c: df[c].str.len().mean())
    print("rows:", len(df), "| columns:", list(df.columns), "| text column:", text_col)
    # remove near-copies (case, digits, punctuation) BEFORE splitting, to limit leakage
    key = df[text_col].str.lower().map(lambda s: " ".join(re.sub(r"[\d\W_]+", " ", s).split()))
    mixed = df.groupby(key)[label_col].transform("nunique") > 1
    print("rows whose text has conflicting labels (dropped):", int(mixed.sum()))
    clean = df[~mixed & ~key.duplicated()]
    print("unique rows left:", len(clean), "| labels:", clean[label_col].value_counts().to_dict())
    xtr, xte, ytr, yte = train_test_split(clean[text_col], clean[label_col], test_size=0.25,
                                          stratify=clean[label_col], random_state=7)
    model = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True),
                          LogisticRegression(max_iter=2000, class_weight="balanced"))
    model.fit(xtr, ytr)
    pred = model.predict(xte)
    print(confusion_matrix(yte, pred))
    print(classification_report(yte, pred, digits=3))
    return model


if __name__ == "__main__":
    from datasets import load_dataset
    run(load_dataset(NAME, split="train").to_pandas())
