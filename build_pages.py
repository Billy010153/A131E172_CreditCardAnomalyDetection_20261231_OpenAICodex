"""Produce the serverless Gradio Lite build for GitHub Pages."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = "A131E172_CreditCardAnomalyDetection_20261231_OpenAICodex"
LITE = "https://cdn.jsdelivr.net/npm/@gradio/lite@5.45.0/dist"


def build():
    source = (ROOT / "web_ui.py").read_text(encoding="utf-8")
    results = ROOT / "results"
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
  <script type="module" crossorigin src="{LITE}/lite.js"></script>
  <style>
    body {{margin: 0; background: #f2f7f7; color: #163037; font-family: system-ui, sans-serif}}
    header {{padding: .9rem max(1rem, calc((100vw - 1160px) / 2)); background: #15333b; color: #fff}}
    header p {{margin: 0}} main {{max-width: 1200px; margin: auto; padding: 1rem}}
  </style>
</head>
<body>
  <header><p>信用卡交易異常偵測 · A131E172</p></header>
  <main>
    <p><a href="results.csv" download>下載 30 組模型比較 CSV</a></p>
    <noscript>請啟用 JavaScript，以便在瀏覽器中執行 Gradio Lite。</noscript>
    <gradio-lite>
{code}</gradio-lite>
  </main>
</body>
</html>
""", encoding="utf-8")
    (output / "results.csv").write_bytes((results / "results.csv").read_bytes())


if __name__ == "__main__":
    build()
