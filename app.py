"""Run the locally trained winner in a Gradio web app."""

import json
from pathlib import Path

import joblib

from web_ui import build_app

ROOT = Path(__file__).resolve().parent


def create_app():
    results = ROOT / "results"
    summary = json.loads((results / "results.json").read_text(encoding="utf-8"))
    bundle = joblib.load(results / "winner.joblib")

    def score(values):
        scaled = bundle["scaler"].transform([values])
        return float(bundle["model"].predict_proba(scaled)[0, 1])

    return build_app(summary, score, bundle["result"])


if __name__ == "__main__":
    create_app().launch(server_name="127.0.0.1", share=False)
