# 本機套件檢查

Windows 預設 Python 為 3.12.9（32 位元）。安裝前，該環境的 `pip list` 僅列出 pip 24.3.1。由於部分科學運算套件缺少相容的 Windows 32 位元 wheel，改用工作區隨附的 Python 3.12.14（64 位元）建立 `.venv64`，並依 `requirements.txt` 安裝建模與 Gradio 套件。

`pip check` 回報無相依性衝突。完整實驗環境可參閱 `requirements-lock.txt`。工作區執行環境已包含用於報告的 python-docx 1.2.0 與 Node.js `@oai/artifact-tool`。
