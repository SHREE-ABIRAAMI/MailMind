"""Training and leakage-free evaluation for 14-intent hierarchical recruitment classifier."""

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.svm import LinearSVC

from app.ml.email_classifier.features import EmailTextSelector
from app.ml.recruitment_classifier.dataset import (
    INTENT_HIERARCHY,
    RECRUITMENT_DATASET_PATH,
    ensure_recruitment_dataset_csv,
    load_recruitment_dataset,
)

ROOT_DIR = Path(__file__).resolve().parents[4]
ARTIFACTS_DIR = ROOT_DIR / "ml_artifacts"
RECRUITMENT_BUNDLE_PATH = ARTIFACTS_DIR / "recruitment_classifier_bundle.joblib"
RECRUITMENT_EVAL_PATH = ARTIFACTS_DIR / "recruitment_classifier_eval.json"


def build_recruitment_feature_union() -> FeatureUnion:
    return FeatureUnion(
        transformer_list=[
            (
                "subject_tfidf",
                Pipeline(
                    [
                        ("select", EmailTextSelector("subject_meta")),
                        (
                            "tfidf",
                            TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=3000, sublinear_tf=True),
                        ),
                    ]
                ),
            ),
            (
                "body_word_tfidf",
                Pipeline(
                    [
                        ("select", EmailTextSelector("body")),
                        (
                            "tfidf",
                            TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=4000, sublinear_tf=True),
                        ),
                    ]
                ),
            ),
            (
                "body_char_tfidf",
                Pipeline(
                    [
                        ("select", EmailTextSelector("body")),
                        (
                            "tfidf",
                            TfidfVectorizer(
                                analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=3500, sublinear_tf=True
                            ),
                        ),
                    ]
                ),
            ),
        ],
        transformer_weights={"subject_tfidf": 1.6, "body_word_tfidf": 1.3, "body_char_tfidf": 0.7},
    )


def train_and_evaluate_recruitment_classifier(
    dataset_path: Path = RECRUITMENT_DATASET_PATH,
    bundle_path: Path = RECRUITMENT_BUNDLE_PATH,
    eval_path: Path = RECRUITMENT_EVAL_PATH,
) -> Dict[str, Any]:
    ensure_recruitment_dataset_csv(dataset_path)
    records = load_recruitment_dataset(dataset_path)
    classes = list(INTENT_HIERARCHY.keys())

    y = [r["intent"] for r in records]
    groups = [r["group_id"] for r in records]

    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    train_idx, test_idx = next(splitter.split(records, y, groups))
    assert {groups[i] for i in train_idx}.isdisjoint({groups[i] for i in test_idx})

    X_train = [records[i] for i in train_idx]
    y_train = [y[i] for i in train_idx]
    X_test = [records[i] for i in test_idx]
    y_test = [y[i] for i in test_idx]

    candidates = [
        ("ComplementNB", ComplementNB(alpha=0.5)),
        ("LogisticRegression", LogisticRegression(C=4.0, max_iter=1500, class_weight="balanced", random_state=42)),
        (
            "CalibratedLinearSVC",
            CalibratedClassifierCV(LinearSVC(C=1.2, class_weight="balanced", random_state=42), cv=3),
        ),
    ]

    evaluated: List[Tuple[Pipeline, Dict[str, Any]]] = []
    for name, est in candidates:
        pipe = Pipeline([("features", build_recruitment_feature_union()), ("clf", est)])
        pipe.fit(X_train, y_train)
        y_pred = list(pipe.predict(X_test))

        # Hierarchical family accuracy
        y_test_fam = [INTENT_HIERARCHY[lbl]["family"] for lbl in y_test]
        y_pred_fam = [INTENT_HIERARCHY[lbl]["family"] for lbl in y_pred]

        rep = classification_report(y_test, y_pred, labels=classes, output_dict=True, zero_division=0)
        cm = confusion_matrix(y_test, y_pred, labels=classes)

        metrics = {
            "model_name": name,
            "test_samples": len(X_test),
            "intent_accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "family_accuracy": round(float(accuracy_score(y_test_fam, y_pred_fam)), 4),
            "macro_precision": round(float(precision_score(y_test, y_pred, average="macro", zero_division=0)), 4),
            "macro_recall": round(float(recall_score(y_test, y_pred, average="macro", zero_division=0)), 4),
            "macro_f1": round(float(f1_score(y_test, y_pred, average="macro", zero_division=0)), 4),
            "per_intent_report": {
                cls: {
                    "precision": round(float(rep[cls]["precision"]), 4),
                    "recall": round(float(rep[cls]["recall"]), 4),
                    "f1_score": round(float(rep[cls]["f1-score"]), 4),
                    "support": int(rep[cls]["support"]),
                }
                for cls in classes
            },
            "confusion_matrix": cm.tolist(),
        }
        evaluated.append((pipe, metrics))

    best_pipe, best_metrics = max(evaluated, key=lambda item: (item[1]["macro_f1"], item[1]["family_accuracy"]))
    model_version = "mailmind-recruit-clf-v1.0"

    bundle = {
        "model_version": model_version,
        "selected_model": best_metrics["model_name"],
        "classes": list(best_pipe.classes_),
        "hierarchy": INTENT_HIERARCHY,
        "pipeline": best_pipe,
        "evaluation": best_metrics,
    }
    bundle_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, bundle_path)

    eval_summary = {
        "model_version": model_version,
        "dataset_path": str(dataset_path),
        "total_samples": len(records),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "split_strategy": "StratifiedGroupKFold(n_splits=5, group_id_disjoint=True)",
        "selected_model": best_metrics["model_name"],
        "classes": classes,
        "baseline_comparison": [m for _, m in evaluated],
        "selected_model_metrics": best_metrics,
    }
    eval_path.parent.mkdir(parents=True, exist_ok=True)
    eval_path.write_text(json.dumps(eval_summary, indent=2), encoding="utf-8")
    return eval_summary


if __name__ == "__main__":
    summary = train_and_evaluate_recruitment_classifier()
    print("Selected recruitment model:", summary["selected_model"])
    for m in summary["baseline_comparison"]:
        print(f"  {m['model_name']}: intent_acc={m['intent_accuracy']}, family_acc={m['family_accuracy']}, macro_f1={m['macro_f1']}")

