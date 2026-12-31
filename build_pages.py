"""Produce the serverless Gradio Lite build for GitHub Pages."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = "A131E172_CreditCardAnomalyDetection_20261231_OpenAICodex"
# The Gradio maintainers published this build to pin the Pyodide Hub dependency.
# https://github.com/gradio-app/gradio/issues/12262
LITE = "https://gradio-lite-previews.s3.amazonaws.com/PINNED_HF_HUB/dist"


def synthetic_results():
    import numpy as np
    import pandas as pd

    from train import FEATURES, train

    work = ROOT / ".build" / "synthetic"
    work.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(319)
    labels = np.zeros(6300, dtype=int)
    labels[rng.choice(len(labels), size=300, replace=False)] = 1
    features = rng.normal(size=(len(labels), len(FEATURES)))
    features[:, 0] = rng.uniform(0, 172800, len(labels))
    features[:, -1] = rng.lognormal(3.2 + labels * 0.25, 1.15)
    features[:, 1] += labels * 1.9
    features[:, 3] -= labels * 1.4
    features[:, 6] += labels * np.where(rng.random(len(labels)) < 0.6, 1.8, -1.3)
    frame = pd.DataFrame(features, columns=FEATURES)
    frame["Class"] = labels
    dataset = work / "synthetic.csv"
    frame.to_csv(dataset, index=False)
    results = work / "results"
    train(dataset, results)
    return results


def build(synthetic=False):
    source = (ROOT / "web_ui.py").read_text(encoding="utf-8")
    results = synthetic_results() if synthetic else ROOT / "results"
    notice = ""
    if synthetic:
        notice = "<p><strong>合成資料示範</strong>　本站的模型與 30 組指標均來自人工生成的交易資料。實際專案資料的結果另行備份。</p>"
        source = source.replace("10 種分類器 × 3 種取樣設定。", "人工生成資料的 10 種分類器 × 3 種取樣比較。")
    summary = json.loads((results / "results.json").read_text(encoding="utf-8"))
    model = json.loads((results / "browser_model.json").read_text(encoding="utf-8"))
    code = source + f"\n\nsummary = {summary!r}\nmodel = {model!r}\n"
    code += "build_app(summary, lambda values: logistic_score(values, model), model['result']).launch()\n"
    # Keep the embedded source as text inside the custom element.
    if "<" in code:
        raise ValueError("Embedded Gradio source contains an HTML tag opener.")
    output = ROOT / "docs"
    output.mkdir(exist_ok=True)
    (output / ".nojekyll").touch()
    (output / "index.html").write_text(f"""<!doctype html>
<html lang="zh-Hant">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{PROJECT}</title>
  <link rel="stylesheet" href="{LITE}/lite.css">
  <script type="module" src="lite-loader.js"></script>
  <style>
    body {{margin: 0; background: #f2f7f7; color: #163037; font-family: system-ui, sans-serif}}
    header {{padding: .9rem max(1rem, calc((100vw - 1160px) / 2)); background: #15333b; color: #fff}}
    header p {{margin: 0}} main {{max-width: 1200px; margin: auto; padding: 1rem}}
  </style>
</head>
<body>
  <header><p>信用卡交易異常偵測 · A131E172</p></header>
  <main>
    {notice}
    <p><a href="results.csv" download>下載 30 組模型比較 CSV</a></p>
    <p id="gradio-status" role="status" hidden></p>
    <noscript>請啟用 JavaScript，以便在瀏覽器中執行 Gradio Lite。</noscript>
    <gradio-lite>
{code}</gradio-lite>
  </main>
</body>
</html>
""", encoding="utf-8")
    (output / "results.csv").write_bytes((results / "results.csv").read_bytes())
    (output / "lite-loader.js").write_bytes((ROOT / "lite-loader.js").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic", action="store_true", help="Use a reproducible demo dataset for public Pages.")
    build(synthetic=parser.parse_args().synthetic)
