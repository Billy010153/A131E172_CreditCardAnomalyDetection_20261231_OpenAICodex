"""Train and evaluate 10 classifiers under three sampling strategies."""

import argparse
import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import ADASYN, SMOTE
from sklearn.base import clone
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis, QuadraticDiscriminantAnalysis
from sklearn.ensemble import AdaBoostClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, precision_recall_curve, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from threadpoolctl import threadpool_limits

SEED = 42
RATIO = 0.25
FEATURES = ["Time", *(f"V{i}" for i in range(1, 29)), "Amount"]


def estimators():
    return {
        "Logistic Regression": LogisticRegression(max_iter=500, random_state=SEED),
        "SGD Logistic": SGDClassifier(loss="log_loss", max_iter=1000, random_state=SEED),
        "Gaussian Naive Bayes": GaussianNB(),
        "Linear Discriminant Analysis": LinearDiscriminantAnalysis(),
        "Quadratic Discriminant Analysis": QuadraticDiscriminantAnalysis(reg_param=0.1),
        "Decision Tree": DecisionTreeClassifier(max_depth=8, min_samples_leaf=8, random_state=SEED),
        "Random Forest": RandomForestClassifier(n_estimators=60, max_depth=13, min_samples_leaf=2, max_features="sqrt", random_state=SEED, n_jobs=4),
        "Extra Trees": ExtraTreesClassifier(n_estimators=60, max_depth=16, min_samples_leaf=2, random_state=SEED, n_jobs=4),
        "Histogram Gradient Boosting": HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=15, early_stopping=False, random_state=SEED),
        "AdaBoost": AdaBoostClassifier(n_estimators=35, learning_rate=0.5, random_state=SEED),
    }


def best_f1_threshold(labels, scores):
    precision, recall, thresholds = precision_recall_curve(labels, scores)
    numerator = 2 * precision[:-1] * recall[:-1]
    denominator = precision[:-1] + recall[:-1]
    f1 = np.divide(numerator, denominator, out=np.zeros_like(numerator), where=denominator > 0)
    return float(thresholds[np.flatnonzero(f1 == f1.max())[-1]])


def evaluate(name, method, y_val, val_scores, y_test, test_scores, threshold):
    predicted = test_scores >= threshold
    tn, fp, fn, tp = confusion_matrix(y_test, predicted, labels=[0, 1]).ravel()
    return {
        "algorithm": name,
        "sampling": method,
        "validation_ap": float(average_precision_score(y_val, val_scores)),
        "threshold": threshold,
        "test_ap": float(average_precision_score(y_test, test_scores)),
        "test_roc_auc": float(roc_auc_score(y_test, test_scores)),
        "precision": float(precision_score(y_test, predicted, zero_division=0)),
        "recall": float(recall_score(y_test, predicted, zero_division=0)),
        "f1": float(f1_score(y_test, predicted, zero_division=0)),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
    }


def train(dataset, output):
    source = pd.read_csv(dataset, usecols=[*FEATURES, "Class"], dtype="float64")
    if not np.isfinite(source.to_numpy()).all() or set(source["Class"].unique()) != {0, 1}:
        raise ValueError("Expected finite numeric values and both binary labels 0 and 1.")
    frame = source.drop_duplicates()
    if frame.duplicated(subset=FEATURES).any():
        raise ValueError("Conflicting labels for identical transaction features.")
    features = frame[FEATURES].to_numpy()
    labels = frame["Class"].to_numpy(dtype=np.int8)
    x_train, x_hold, y_train, y_hold = train_test_split(
        features, labels, test_size=0.4, stratify=labels, random_state=SEED,
    )
    x_val, x_test, y_val, y_test = train_test_split(
        x_hold, y_hold, test_size=0.5, stratify=y_hold, random_state=SEED,
    )
    scaler = StandardScaler().fit(x_train)
    x_train, x_val, x_test = (scaler.transform(split) for split in (x_train, x_val, x_test))
    samplers = {
        "Original": None,
        "SMOTE": SMOTE(sampling_strategy=RATIO, random_state=SEED),
        "ADASYN": ADASYN(sampling_strategy=RATIO, random_state=SEED),
    }
    results, counts = [], {}
    winner, browser = None, None
    with threadpool_limits(limits=4):
        for method, sampler in samplers.items():
            sampled_x, sampled_y = (x_train, y_train) if sampler is None else sampler.fit_resample(x_train, y_train)
            counts[method] = {"rows": len(sampled_y), "fraud": int(sampled_y.sum())}
            for name, estimator in estimators().items():
                started = perf_counter()
                model = clone(estimator).fit(sampled_x, sampled_y)
                val_scores = model.predict_proba(x_val)[:, 1]
                threshold = best_f1_threshold(y_val, val_scores)
                result = evaluate(name, method, y_val, val_scores, y_test, model.predict_proba(x_test)[:, 1], threshold)
                result["fit_and_score_seconds"] = round(perf_counter() - started, 3)
                results.append(result)
                if winner is None or result["validation_ap"] > winner["result"]["validation_ap"]:
                    winner = {"scaler": scaler, "model": model, "result": result, "features": FEATURES}
                if name == "Logistic Regression" and (browser is None or result["validation_ap"] > browser["result"]["validation_ap"]):
                    browser = {
                        "features": FEATURES, "mean": scaler.mean_.tolist(), "scale": scaler.scale_.tolist(),
                        "coefficients": model.coef_[0].tolist(), "intercept": float(model.intercept_[0]),
                        "result": result,
                    }
                print(f"{len(results):02d}/30 {method:<8} {name:<29} validation AP={result['validation_ap']:.4f}", flush=True)
    summary = {
        "seed": SEED, "sampling_ratio": RATIO, "features": FEATURES,
        "raw_rows": len(source), "raw_fraud": int(source["Class"].sum()),
        "unique_rows": len(frame), "unique_fraud": int(labels.sum()),
        "split": {name: {"rows": len(y), "fraud": int(y.sum())} for name, y in [("train", y_train), ("validation", y_val), ("test", y_test)]},
        "sampled_training": counts, "winner": winner["result"], "browser_model": browser["result"],
        "results": sorted(results, key=lambda row: -row["validation_ap"]),
    }
    output.mkdir(parents=True, exist_ok=True)
    (output / "results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (output / "browser_model.json").write_text(json.dumps(browser, indent=2), encoding="utf-8")
    pd.DataFrame(summary["results"]).to_csv(output / "results.csv", index=False)
    joblib.dump(winner, output / "winner.joblib", compress=3)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path("creditcard.csv"))
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    train(args.data, args.output)
