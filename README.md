# 信用卡交易異常偵測

學號 A131E172 · 2026 年 12 月 31 日

本專案用 `creditcard.csv` 比較 10 種監督式分類器與 3 種取樣設定，共 30 組。完整設計與程式碼片段在 [演算法說明](algorithms/experiment.md)。重訓後，`results/results.csv` 會列出實驗指標，`reports` 中的原始碼可用於產生簡報和 Word 報告。

## 本機操作

使用 64 位元 Python 3.12。將自己的 `creditcard.csv` 放在專案根目錄後，在 PowerShell 執行下列命令。

```powershell
python -m venv .venv64
.\.venv64\Scripts\python.exe -m pip install -r requirements.txt
.\.venv64\Scripts\python.exe train.py
.\.venv64\Scripts\python.exe build_pages.py
.\.venv64\Scripts\python.exe app.py
```

瀏覽 `http://127.0.0.1:7860` 後，可查閱比較表或填入合成範例執行單筆推論。本機載入 `results/winner.joblib`，使用驗證 AP 最高的模型。測試 AP 反映排名品質，Precision／Recall／F1 使用驗證集選出的分數門檻。ROC AUC 及混淆矩陣已隨 CSV 提供。

## GitHub Pages

專案名稱為 `A131E172_CreditCardAnomalyDetection_20261231_OpenAICodex`。`build_pages.py` 產出 `docs/index.html` 和可下載的結果 CSV。GitHub Pages 可用 GitHub Actions 發布，或指定 `main` 分支的 `/docs` 作為發布來源。網站使用 Gradio Lite 在瀏覽器內執行，使用驗證 AP 最高的 Logistic Regression 取樣設定。比較表列出全 30 組，推論標籤會顯示實際使用的模型。

第一次載入會向 jsDelivr 等公開資源取得 Gradio Lite 與 Python 瀏覽器執行環境。預測在瀏覽器內執行。請在本機保管 `creditcard.csv` 與訓練後產生的模型檔。

- [Gradio Lite 官方指南](https://www.gradio.app/4.44.1/guides/gradio-lite)
- [GitHub Pages 發布設定](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
