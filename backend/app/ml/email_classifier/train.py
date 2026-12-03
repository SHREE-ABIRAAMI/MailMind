"""Training, baseline comparison, and leakage-free evaluation for MailMind email classifier."""

import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    hamming_loss,
    precision_score,
    recall_score,
)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.multiclass import OneVsRestClassifier
from sklearn.naive_bayes import ComplementNB
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import MaxAbsScaler, MultiLabelBinarizer
from sklearn.svm import LinearSVC
from sklearn.feature_extraction.text import TfidfVectorizer

from app.ml.email_classifier.dataset import DATASET_PATH, ensure_dataset_csv, load_dataset
from app.ml.email_classifier.features import (
    CANONICAL_SLUGS,
    EmailNumericFeatureExtractor,
    EmailTextSelector,
)

ROOT_DIR = Path(__file__).resolve().parents[4]
ARTIFACTS_DIR = ROOT_DIR / "ml_artifacts"
BUNDLE_PATH = ARTIFACTS_DIR / "email_classifier_bundle.joblib"
EVAL_PATH = ARTIFACTS_DIR / "email_classifier_eval.json"


def build_feature_union() -> FeatureUnion:
    """Create combined TF-IDF + structural/header feature pipeline."""
    return FeatureUnion(
        transformer_list=[
            (
                "subject_tfidf",
                Pipeline(
                    [
                        ("select", EmailTextSelector("subject_meta")),
                        (
                            "tfidf",
                            TfidfVectorizer(
                                ngram_range=(1, 2),
                                min_df=1,
                                max_features=3000,
                                sublinear_tf=True,
                            ),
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
                            TfidfVectorizer(
                                ngram_range=(1, 2),
                                min_df=1,
                                max_features=5000,
                                sublinear_tf=True,
                            ),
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
                                analyzer="char_wb",
                                ngram_range=(3, 5),
                                min_df=2,
                                max_features=4000,
                                sublinear_tf=True,
                            ),
                        ),
                    ]
                ),
            ),
            (
                "numeric_signals",
                Pipeline(
                    [
                        ("extract", EmailNumericFeatureExtractor()),
                        ("scale", MaxAbsScaler()),
                    ]
                ),
            ),
        ],
        transformer_weights={
            "subject_tfidf": 1.6,
            "body_word_tfidf": 1.2,
            "body_char_tfidf": 0.7,
            "numeric_signals": 1.3,
        },
    )


def _evaluate_candidate(
    name: str,
    estimator: Any,
    X_train: List[Dict[str, Any]],
    Y_train: np.ndarray,
    X_test: List[Dict[str, Any]],
    Y_test: np.ndarray,
    y_test_primary: List[str],
    classes: List[str],
    multilabel_threshold: float = 0.40,
) -> Tuple[Pipeline, Dict[str, Any]]:
    pipe = Pipeline([("features", build_feature_union()), ("clf", estimator)])
    pipe.fit(X_train, Y_train)

    probs = pipe.predict_proba(X_test)
    Y_pred_bin = (probs >= multilabel_threshold).astype(int)

    # Guarantee at least one predicted category per sample (argmax)
    for row_idx in range(len(Y_pred_bin)):
        if Y_pred_bin[row_idx].sum() == 0:
            Y_pred_bin[row_idx, int(np.argmax(probs[row_idx]))] = 1

    primary_pred_indices = np.argmax(probs, axis=1)
    y_pred_primary = [classes[i] for i in primary_pred_indices]

    report_dict = classification_report(
        y_test_primary,
        y_pred_primary,
        labels=classes,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(y_test_primary, y_pred_primary, labels=classes)

    metrics = {
        "model_name": name,
        "test_samples": len(X_test),
        "primary_accuracy": round(float(accuracy_score(y_test_primary, y_pred_primary)), 4),
        "primary_macro_precision": round(
            float(precision_score(y_test_primary, y_pred_primary, average="macro", zero_division=0)),
            4,
        ),
        "primary_macro_recall": round(
            float(recall_score(y_test_primary, y_pred_primary, average="macro", zero_division=0)),
            4,
        ),
        "primary_macro_f1": round(
            float(f1_score(y_test_primary, y_pred_primary, average="macro", zero_division=0)),
            4,
        ),
        "multilabel_micro_f1": round(
            float(f1_score(Y_test, Y_pred_bin, average="micro", zero_division=0)), 4
        ),
        "multilabel_macro_f1": round(
            float(f1_score(Y_test, Y_pred_bin, average="macro", zero_division=0)), 4
        ),
        "multilabel_hamming_loss": round(float(hamming_loss(Y_test, Y_pred_bin)), 4),
        "per_category_report": {
            cls: {
                "precision": round(float(report_dict[cls]["precision"]), 4),
                "recall": round(float(report_dict[cls]["recall"]), 4),
                "f1_score": round(float(report_dict[cls]["f1-score"]), 4),
                "support": int(report_dict[cls]["support"]),
            }
            for cls in classes
        },
        "confusion_matrix": cm.tolist(),
    }
    return pipe, metrics


def train_and_evaluate(
    dataset_path: Path = DATASET_PATH,
    bundle_path: Path = BUNDLE_PATH,
    eval_path: Path = EVAL_PATH,
) -> Dict[str, Any]:
    """Train candidate baselines using group-isolated split, evaluate, and save best bundle."""
    ensure_dataset_csv(dataset_path)
    records = load_dataset(dataset_path)

    mlb = MultiLabelBinarizer(classes=CANONICAL_SLUGS)
    Y = mlb.fit_transform([r["labels"] for r in records])
    y_primary = [r["labels"][0] for r in records]
    groups = [r["group_id"] for r in records]

    # Leakage-free split: no group_id appears in both train and test
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    train_idx, test_idx = next(splitter.split(records, y_primary, groups))

    train_groups = {groups[i] for i in train_idx}
    test_groups = {groups[i] for i in test_idx}
    assert train_groups.isdisjoint(test_groups), "Group leakage detected!"

    X_train = [records[i] for i in train_idx]
    Y_train = Y[train_idx]
    X_test = [records[i] for i in test_idx]
    Y_test = Y[test_idx]
    y_test_primary = [y_primary[i] for i in test_idx]

    candidates = [
        (
            "OneVsRest-ComplementNB",
            OneVsRestClassifier(ComplementNB(alpha=0.5)),
        ),
        (
            "OneVsRest-LogisticRegression",
            OneVsRestClassifier(
                LogisticRegression(C=3.0, max_iter=1500, class_weight="balanced", random_state=42)
            ),
        ),
        (
            "OneVsRest-CalibratedLinearSVC",
            OneVsRestClassifier(
                CalibratedClassifierCV(
                    LinearSVC(C=1.0, class_weight="balanced", random_state=42),
                    cv=3,
                )
            ),
        ),
    ]

    evaluated: List[Tuple[Pipeline, Dict[str, Any]]] = []
    for name, est in candidates:
        pipe, metrics = _evaluate_candidate(
            name=name,
            estimator=est,
            X_train=X_train,
            Y_train=Y_train,
            X_test=X_test,
            Y_test=Y_test,
            y_test_primary=y_test_primary,
            classes=list(mlb.classes_),
        )
        evaluated.append((pipe, metrics))

    # Select best model on held-out primary macro F1 + multilabel micro F1
    best_pipe, best_metrics = max(
        evaluated,
        key=lambda item: (item[1]["primary_macro_f1"], item[1]["multilabel_micro_f1"]),
    )

    model_version = "mailmind-email-clf-v1.0"
    bundle = {
        "model_version": model_version,
        "selected_model": best_metrics["model_name"],
        "classes": list(mlb.classes_),
        "multilabel_threshold": 0.40,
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
        "classes": list(mlb.classes_),
        "baseline_comparison": [m for _, m in evaluated],
        "selected_model_metrics": best_metrics,
        "limitations": [
            "Baseline model trained on curated representative development emails across 12 categories.",
            "Real user inbox vocabulary and sender domains vary; user corrections are logged in user_classification_corrections for incremental retraining.",
        ],
    }

    eval_path.parent.mkdir(parents=True, exist_ok=True)
    eval_path.write_text(json.dumps(eval_summary, indent=2), encoding="utf-8")
    return eval_summary


if __name__ == "__main__":
    summary = train_and_evaluate()
    print(f"Selected model: {summary['selected_model']}")
    for m in summary["baseline_comparison"]:
        print(
            f"  {m['model_name']}: primary_acc={m['primary_accuracy']}, "
            f"primary_macro_f1={m['primary_macro_f1']}, "
            f"multilabel_micro_f1={m['multilabel_micro_f1']}"
        )

