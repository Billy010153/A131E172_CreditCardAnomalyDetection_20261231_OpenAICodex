"""Gradio components shared by the local server and the Gradio Lite site."""

import csv
import math

import gradio as gr


def parse_transaction(text, features):
    try:
        rows = list(csv.reader(text.strip().splitlines()))
        if len(rows) != 1 or len(rows[0]) != len(features):
            raise ValueError(f"請輸入一列，共 {len(features)} 個以逗號分隔的數值。")
        values = [float(value) for value in rows[0]]
    except (ValueError, csv.Error) as error:
        raise ValueError("請依照欄位順序輸入一列完整的數字 CSV。") from error
    if any(not math.isfinite(value) or abs(value) > 1e9 for value in values):
        raise ValueError("請使用絕對值不超過 10 億的有限數值。")
    return values


def logistic_score(values, model):
    margin = model["intercept"] + math.fsum(
        (value - mean) / scale * coefficient
        for value, mean, scale, coefficient in zip(
            values, model["mean"], model["scale"], model["coefficients"], strict=True,
        )
    )
    inverse = math.exp(-abs(margin))
    return 1 / (1 + inverse) if margin >= 0 else inverse / (1 + inverse)


def build_app(summary, predictor, model):
    features = summary["features"]
    metrics = ["validation_ap", "test_ap", "test_roc_auc", "precision", "recall", "f1"]
    winner = summary["winner"]

    def ranking(method):
        return [
            [row["algorithm"], row["sampling"], *(round(row[metric], 4) for metric in metrics), row["fp"], row["fn"]]
            for row in summary["results"] if method == "全部" or row["sampling"] == method
        ]

    def assess(text):
        try:
            score = predictor(parse_transaction(text, features))
        except ValueError as error:
            raise gr.Error(str(error)) from error
        threshold = model["threshold"]
        label = "異常，建議複核" if score >= threshold else "低於模型警示門檻"
        return label, f"{score:.6f} / {threshold:.6f}"

    with gr.Blocks(title="信用卡交易異常偵測", theme=gr.themes.Soft(primary_hue="teal")) as app:
        gr.Markdown(
            f"# 信用卡交易異常偵測\n"
            f"10 種分類器 × 3 種取樣設定。驗證 AP 最高為 **{winner['algorithm']} · {winner['sampling']}**，"
            f"其保留測試集 AP 為 **{winner['test_ap']:.4f}**。"
        )
        with gr.Tab("模型比較"):
            method = gr.Dropdown(["全部", "Original", "SMOTE", "ADASYN"], value="全部", label="取樣方式")
            table = gr.Dataframe(
                value=ranking("全部"), interactive=False,
                headers=["分類器", "取樣", "驗證 AP", "測試 AP", "測試 ROC AUC", "精確率", "召回率", "F1", "誤報 FP", "漏報 FN"],
                datatype=["str", "str", *(["number"] * 8)],
            )
            method.change(ranking, method, table)
        with gr.Tab("單筆推論"):
            gr.Markdown(
                f"本頁推論模型為 **{model['algorithm']} · {model['sampling']}**。"
                "輸入與訓練資料採相同轉換的特徵。分數未校準為詐欺機率。\n\n"
                "欄位順序為 `Time, V1, V2, …, V28, Amount`。請省略標題與 Class。"
            )
            row = gr.Textbox(label="交易特徵 CSV", lines=3, placeholder="30 個以逗號分隔的數字")
            with gr.Row():
                example = gr.Button("填入合成範例")
                score_button = gr.Button("計算異常分數", variant="primary")
            verdict = gr.Textbox(label="判定", interactive=False)
            score = gr.Textbox(label="模型分數 / 警示門檻", interactive=False)
            example.click(lambda: ",".join(["0"] * 29 + ["100"]), outputs=row, api_name=False)
            score_button.click(assess, row, [verdict, score], api_name="assess")
    return app
