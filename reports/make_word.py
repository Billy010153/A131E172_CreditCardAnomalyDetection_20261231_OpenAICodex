"""Generate the Word report from the measured experiment results."""

import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]


def table(doc, headings, rows, widths):
    grid = doc.add_table(rows=1, cols=len(headings))
    grid.style = "Table Grid"
    grid.autofit = False
    for col, width in zip(grid.columns, widths):
        col.width = Inches(width)
    for index, row in enumerate([headings, *rows]):
        cells = grid.rows[0].cells if index == 0 else grid.add_row().cells
        for cell, value, width in zip(cells, row, widths):
            cell.width = Inches(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell.text = str(value)
            para = cell.paragraphs[0]
            para.paragraph_format.space_after = Pt(3)
            para.paragraph_format.space_before = Pt(3)
            para.runs[0].font.size = Pt(10)
            if index == 0:
                para.runs[0].bold = True
            shade = OxmlElement("w:shd")
            shade.set(qn("w:fill"), "DDEAEF" if index == 0 else ("F3F7F8" if index % 2 == 0 else "FFFFFF"))
            cell._tc.get_or_add_tcPr().append(shade)
    repeat = OxmlElement("w:tblHeader")
    grid.rows[0]._tr.get_or_add_trPr().append(repeat)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        item = OxmlElement(f"w:{edge}")
        item.set(qn("w:val"), "single")
        item.set(qn("w:color"), "D9D9D9")
        item.set(qn("w:sz"), "4")
        borders.append(item)
    grid._tbl.tblPr.append(borders)


def build():
    data = json.loads((ROOT / "results/results.json").read_text(encoding="utf-8"))
    results, winner, browser = (data[key] for key in ("results", "winner", "browser_model"))
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Inches(0.8)
    sec.top_margin = sec.bottom_margin = Inches(0.75)
    for name in ("Normal", "Title", "Subtitle", "Heading 1", "Heading 2"):
        style = doc.styles[name]
        style.font.name = "Microsoft JhengHei"
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "Microsoft JhengHei")
    doc.styles["Normal"].font.size = Pt(11)
    doc.styles["Normal"].paragraph_format.line_spacing = 1.22
    doc.styles["Title"].font.size = Pt(27)
    doc.styles["Heading 1"].font.size = Pt(17)
    footer = sec.footer.paragraphs[0]
    footer.add_run("A131E172    信用卡交易異常偵測    ").font.size = Pt(9)
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    footer._p.append(field)
    doc.add_paragraph("信用卡交易異常偵測專案報告", "Title")
    doc.add_paragraph("A131E172　2026 年 12 月 31 日", "Subtitle")
    doc.add_heading("研究結果", 1)
    doc.add_paragraph(
        f"本專案使用信用卡交易的既有詐欺標籤，評估 10 種分類器在三種訓練取樣設定下的表現。"
        f"{winner['algorithm']} 搭配 {winner['sampling']} 在驗證集的 AP 最高（{winner['validation_ap']:.4f}）。"
        f"它在獨立測試集的 AP 為 {winner['test_ap']:.4f}，召回率為 {winner['recall']:.2%}，"
        f"標記出 {winner['tp']} 筆詐欺，產生 {winner['fp']} 筆誤報及 {winner['fn']} 筆漏報。"
    )
    doc.add_heading("資料與前處理", 1)
    doc.add_paragraph(
        f"原始資料包含 {data['raw_rows']:,} 筆交易及 {data['raw_fraud']:,} 筆詐欺。"
        f"移除 {data['raw_rows'] - data['unique_rows']:,} 筆完全重複列後，保留 {data['unique_rows']:,} 筆。"
        "特徵為 Time、V1 至 V28 與 Amount，標籤 Class 的 1 代表詐欺。"
        "同特徵互斥標籤與非有限數值會使訓練停止。"
    )
    table(doc, ["資料切分", "交易筆數", "詐欺筆數", "詐欺比例"], [
        (name, f"{split['rows']:,}", split['fraud'], f"{split['fraud']/split['rows']:.3%}")
        for name, split in zip(["訓練", "驗證", "測試"], data["split"].values())
    ], [1.7, 1.7, 1.7, 1.7])
    doc.add_heading("實驗設計與評估", 1)
    doc.add_paragraph(
        "以亂數種子 42 依類別分層分出 60% 訓練、20% 驗證及 20% 測試。"
        "StandardScaler 的平均數與標準差只從訓練資料估計，並用同一轉換處理三個分割。"
        "SMOTE 以少數類近鄰內插生成交易。ADASYN 依鄰域中多數類所占比重分配合成量。"
        "兩種取樣方法限定在訓練集，目標詐欺／正常比例為 0.25。"
    )
    table(doc, ["訓練設定", "交易筆數", "詐欺筆數"], [
        (method, f"{vals['rows']:,}", f"{vals['fraud']:,}") for method, vals in data["sampled_training"].items()
    ], [2.3, 2.25, 2.25])
    doc.add_paragraph(
        "AP 以召回率增量加權精確率，用於比較詐欺交易的排序。以驗證 AP 最高的模型作為本機模型。"
        "每組從驗證集選擇 F1 最高的分數門檻，同分時採用較高門檻。"
        "測試集維持自然類別比例，據此報告 ROC AUC、Precision、Recall、F1 與混淆矩陣。"
    )
    doc.add_page_break()
    doc.add_heading("各取樣設定的最佳組合", 1)
    leading = [next(row for row in results if row["sampling"] == label) for label in data["sampled_training"]]
    table(doc, ["取樣", "分類器", "驗證 AP", "測試 AP", "測試 F1"], [
        (r["sampling"], r["algorithm"], *(f"{r[m]:.4f}" for m in ("validation_ap", "test_ap", "f1"))) for r in leading
    ], [1.0, 2.5, 1.1, 1.1, 1.1])
    doc.add_heading("測試結果的解讀", 1)
    doc.add_paragraph(
        f"入選模型的 F1 門檻為 {winner['threshold']:.6f}。模型測試精確率為 {winner['precision']:.2%}，"
        f"表示每 100 筆被標記的交易中約有 {winner['precision'] * 100:.0f} 筆詐欺。"
        f"測試集共有 {data['split']['test']['fraud']} 筆詐欺，故每一筆漏報都會改變約 "
        f"{100 / data['split']['test']['fraud']:.1f} 個百分點的召回率。"
    )
    table(doc, ["實際類別", "判定正常", "判定詐欺"], [
        ("正常", f"{winner['tn']:,}", winner["fp"]), ("詐欺", winner["fn"], winner["tp"]),
    ], [2.3, 2.25, 2.25])
    doc.add_heading("網站與重現方式", 1)
    doc.add_paragraph(
        f"本機 Gradio 使用入選模型。GitHub Pages 使用 Gradio Lite 在瀏覽器內計算 "
        f"Logistic Regression（{browser['sampling']}）的分數，該組測試 AP 為 {browser['test_ap']:.4f}。"
        "兩個介面皆可依取樣方式篩選 30 組成果，或輸入同一格式的 Time、V1 至 V28 及 Amount 進行單筆推論。"
    )
    doc.add_paragraph(
        "以 64 位元 Python 3.12 安裝 requirements.txt，將 creditcard.csv 放在專案根目錄，"
        "依序執行 train.py 和 build_pages.py。執行 app.py 後，在瀏覽器開啟 127.0.0.1:7860。"
        "GitHub Pages 的發布內容位於 docs。完整分數、耗時及門檻列在 results/results.csv。"
    )
    doc.add_heading("適用範圍", 1)
    doc.add_paragraph(
        "單次隨機切分只能反映此資料的同分布表現。資料來源、正例數量和 V 特徵的可取得性會限制部署。"
        "過取樣會改變訓練類別比例，故分數用作排序與門檻判斷，未校準成實際詐欺機率。"
        "部署至交易流程前需要依時間驗證、估計金額與人工複核成本，並在新資料上檢查分數校準。"
    )
    doc.add_page_break()
    doc.add_heading("三十組實驗分數", 1)
    doc.add_paragraph("以下依驗證 AP 由高至低排列。AP 使用連續分數，F1 使用各組在驗證集選出的門檻。")
    table(doc, ["分類器", "取樣", "驗證 AP", "測試 AP", "測試 F1"], [
        (r["algorithm"], r["sampling"], *(f"{r[m]:.4f}" for m in ("validation_ap", "test_ap", "f1")))
        for r in results
    ], [2.65, 0.95, 1.05, 1.05, 1.1])
    doc.core_properties.title = "信用卡交易異常偵測專案報告"
    doc.core_properties.author = "A131E172"
    doc.save(ROOT / "reports/project.docx")


if __name__ == "__main__":
    build()
