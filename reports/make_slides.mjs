import fs from 'node:fs/promises';
import path from 'node:path';
import { Presentation, PresentationFile } from '@oai/artifact-tool';

const root = path.resolve(process.argv[2] || '.');
const d = JSON.parse(await fs.readFile(path.join(root, 'results/results.json'), 'utf8'));
const { results, winner: w, browser_model: browser, split, sampled_training: counts } = d;
const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });
const font = 'Microsoft JhengHei';
const dark = '#12333B';
const ink = '#163039';
const teal = '#176D67';
const muted = '#526970';
const background = '#F1F7F6';
const fmt = (v) => v.toFixed(4);
const pct = (v) => `${(v * 100).toFixed(2)}%`;
const whole = (v) => v.toLocaleString('en-US');
const modelName = (r) => `${r.algorithm} · ${r.sampling}`;
const short = {
  'Linear Discriminant Analysis': 'LDA', 'Quadratic Discriminant Analysis': 'QDA',
  'Histogram Gradient Boosting': 'HistGradientBoosting', 'Gaussian Naive Bayes': 'Gaussian NB',
};

function text(slide, value, x, y, width, height, fontSize, options = {}) {
  const box = slide.shapes.add({
    geometry: 'textbox', position: { left: x, top: y, width, height }, fill: 'none',
    line: { fill: 'none', width: 0 },
  });
  box.text = value;
  box.text.style = { typeface: font, fontSize, color: ink, verticalAlignment: 'middle',
    insets: { left: 0, right: 0, top: 0, bottom: 0 }, ...options };
}

function page(title, section, note = '資料來源：本專案 creditcard.csv 及 results/results.json。') {
  const slide = deck.slides.add();
  slide.background.fill = background;
  text(slide, title, 88, 84, 1104, 95, 52, { bold: true });
  text(slide, section, 88, 43, 1060, 30, 20, { bold: true, color: teal });
  text(slide, 'A131E172   信用卡交易異常偵測', 88, 654, 990, 30, 18, { color: muted });
  text(slide, String(deck.slides.items.length).padStart(2, '0'), 1110, 654, 80, 30, 18, { color: muted, alignment: 'right' });
  slide.speakerNotes.text = note;
  return slide;
}

function prose(title, section, lines, note) {
  const slide = page(title, section, note);
  lines.forEach((line, index) => text(slide, line, 91, 199 + index * 91, 1060, 77, 30));
  return slide;
}

function table(slide, headings, rows, widths, top, rowHeight = 62) {
  const values = [headings, ...rows];
  const t = slide.tables.add({ rows: values.length, columns: headings.length, left: 88, top,
    width: widths.reduce((sum, width) => sum + width, 0), height: values.length * rowHeight,
    columnWidths: widths, values });
  values.forEach((row, r) => {
    t.rows[r].height = rowHeight;
    row.forEach((_, c) => {
      const cell = t.getCell(r, c);
      cell.fill = r === 0 ? dark : (r % 2 === 0 ? '#E2EFEE' : '#FFFFFF');
      cell.text.style = { typeface: font, fontSize: 24, bold: r === 0, color: r === 0 ? '#FFFFFF' : ink };
    });
  });
  t.borders.assign({ style: 'solid', fill: '#D0DFDF', width: 1 });
}

const title = deck.slides.add();
title.background.fill = dark;
text(title, '專案成果報告', 88, 103, 1000, 50, 24, { color: '#A2DDD5' });
text(title, '信用卡交易異常偵測', 88, 185, 1100, 130, 76, { bold: true, color: '#FFFFFF' });
text(title, '10 種分類器與 3 種訓練取樣設定的實測比較', 91, 345, 1040, 75, 32, { color: '#DBEEEA' });
text(title, 'A131E172   2026 年 12 月 31 日', 91, 548, 1000, 55, 25, { color: '#A2DDD5' });

prose('實驗結論', '研究摘要', [
  `${modelName(w)} 的驗證 AP 最高。`,
  `保留測試集 AP 為 ${fmt(w.test_ap)}，召回率為 ${pct(w.recall)}。`,
  `共辨識 ${w.tp} 筆詐欺，另有 ${w.fp} 筆誤報與 ${w.fn} 筆漏報。`,
]);
prose('交易詐欺的偵測目標', '資料與方法', [
  '以歷史交易的 Class 標籤訓練二元分類器。',
  '以連續分數排列交易風險，再依驗證門檻產生警示。',
  '將排名品質與操作門檻成效分開衡量。',
]);
prose('資料來源與標籤', '資料與方法', [
  `工作目錄的 creditcard.csv 含 ${whole(d.raw_rows)} 筆交易。`,
  `Class＝1 有 ${whole(d.raw_fraud)} 筆，占 ${pct(d.raw_fraud / d.raw_rows)}。`,
  'Class＝0 為正常交易，Class＝1 為詐欺交易。',
]);
prose('模型輸入欄位', '資料與方法', [
  '每筆交易有 30 個輸入欄位。',
  '欄位順序為 Time、V1 至 V28，再接 Amount。',
  '上線推論須沿用資料集的特徵轉換及欄位順序。',
]);
prose('資料清理', '資料與方法', [
  `去除 ${whole(d.raw_rows - d.unique_rows)} 筆完全重複列，保留 ${whole(d.unique_rows)} 筆。`,
  `去重後保留 ${d.unique_fraud} 筆詐欺交易。`,
  '程式檢查缺值、無限值、類別與同特徵互斥標籤。',
]);
{
  const slide = page('分層資料切分', '資料與方法');
  table(slide, ['資料', '筆數', '詐欺', '詐欺占比'], Object.entries(split).map(([k, s]) =>
    [{ train: '訓練', validation: '驗證', test: '測試' }[k], whole(s.rows), s.fraud, pct(s.fraud / s.rows)]),
    [300, 260, 260, 284], 220);
  text(slide, '分割比例 60%／20%／20%，隨機種子 42。', 90, 515, 1100, 66, 28);
}
prose('標準化與資料洩漏控制', '資料與方法', [
  'StandardScaler 只從訓練集估計平均數與尺度。',
  '先標準化訓練資料，再執行該組設定的取樣程序。',
  '驗證與測試集使用同一尺度並維持自然詐欺比例。',
]);
prose('原始比例設定', '取樣策略', [
  `直接使用 ${whole(counts.Original.rows)} 筆標準化訓練樣本。`,
  `其中 ${counts.Original.fraud} 筆是正例，保留原有的類別比例。`,
  '此設定提供相同分類器的基準表現。',
]);
prose('SMOTE 取樣', '取樣策略', [
  '以少數類樣本與其近鄰之間的線性內插合成正例。',
  `訓練正例從 ${counts.Original.fraud} 筆增加到 ${whole(counts.SMOTE.fraud)} 筆。`,
  '少數類與多數類的目標比例為 0.25。',
]);
prose('ADASYN 取樣', '取樣策略', [
  '依少數類樣本周圍的多數類占比分配合成數量。',
  `此組最後有 ${whole(counts.ADASYN.fraud)} 筆訓練正例。`,
  '離散分配會讓實際取樣比略微偏離 0.25。',
]);
prose('模型選擇與門檻', '評估方法', [
  '以驗證集 AP 對全部 30 組設定排序。',
  '每組自行搜尋驗證 F1 最高的警示門檻。',
  '多個門檻取得同分時，採用較高的分數門檻。',
]);
prose('AP 與 ROC AUC', '評估方法', [
  'AP 以召回率增量加權精確率，評估詐欺排序。',
  `測試集詐欺占比為 ${pct(split.test.fraud / split.test.rows)}，可作隨機排名的 AP 參考。`,
  'ROC AUC 描述模型分數在正例和負例間的區辨程度。',
]);
prose('Precision Recall 與 F1', '評估方法', [
  'Precision 是警示中實為詐欺的比例。',
  'Recall 是實際詐欺中產生警示的比例。',
  'F1 是 Precision 和 Recall 的調和平均。',
]);

const methods = [
  ['Logistic Regression', '線性 log-odds 使用 L2 正則化。'],
  ['SGD Logistic', '用隨機梯度更新逐步最小化 log loss。'],
  ['Gaussian Naive Bayes', '各類別的每項特徵以常態分布估計。'],
  ['Linear Discriminant Analysis', '正負類共用共變異數，形成線性邊界。'],
  ['Quadratic Discriminant Analysis', '各類別使用自己的共變異數，正則化係數為 0.1。'],
  ['Decision Tree', '依不純度下降分枝，最大深度 8，葉節點至少 8 筆。'],
  ['Random Forest', '60 棵樹以 bootstrap 資料和隨機特徵分裂。'],
  ['Extra Trees', '60 棵樹採隨機候選切點，最大深度 16。'],
  ['Histogram Gradient Boosting', '以分箱樹逐步更新梯度，最多 100 輪。'],
  ['AdaBoost', '最多合併 35 棵淺樹，加強前輪較難分類的資料。'],
];
for (const [name, description] of methods) {
  const group = results.filter((r) => r.algorithm === name);
  const slide = page(name, '單一分類器比較');
  text(slide, description, 89, 178, 1100, 55, 28);
  table(slide, ['取樣', '驗證 AP', '測試 AP', '測試召回', '測試 F1'],
    Object.keys(counts).map((key) => {
      const r = group.find((item) => item.sampling === key);
      return [key, fmt(r.validation_ap), fmt(r.test_ap), pct(r.recall), fmt(r.f1)];
    }), [220, 221, 221, 221, 221], 252);
  text(slide, `本分類器的驗證 AP 最佳設定為 ${group[0].sampling}。`, 90, 522, 1100, 60, 27, { color: teal });
}

for (const sampling of Object.keys(counts)) {
  const group = results.filter((r) => r.sampling === sampling).slice(0, 5);
  const slide = page(`${sampling} 驗證排名前五`, '整體結果');
  table(slide, ['分類器', '驗證 AP', '測試 AP', '測試 F1'], group.map((r) =>
    [short[r.algorithm] || r.algorithm, fmt(r.validation_ap), fmt(r.test_ap), fmt(r.f1)]),
    [476, 208, 208, 212], 185, 65);
}
{
  const slide = page('三種取樣的最佳組合', '整體結果');
  table(slide, ['取樣', '分類器', '驗證 AP', '測試 AP'], Object.keys(counts).map((sampling) => {
    const r = results.find((item) => item.sampling === sampling);
    return [sampling, short[r.algorithm] || r.algorithm, fmt(r.validation_ap), fmt(r.test_ap)];
  }), [200, 486, 207, 211], 220);
  text(slide, '取樣的收益依分類器而異，以驗證 AP 比較前三組。', 88, 514, 1104, 66, 28);
}
{
  const slide = page('入選模型的測試混淆矩陣', '整體結果');
  table(slide, ['實際類別', '判為正常', '判為詐欺'], [ ['正常', whole(w.tn), w.fp], ['詐欺', w.fn, w.tp] ],
    [370, 366, 368], 229, 77);
  text(slide, `分數達 ${w.threshold.toFixed(6)} 時標記為詐欺。`, 88, 499, 1104, 70, 29);
}
prose('警示複核與漏報', '整體結果', [
  `測試集共收到 ${w.tp + w.fp} 筆警示，其中 ${w.tp} 筆為詐欺。`,
  `測試 Precision 為 ${pct(w.precision)}，測試 F1 為 ${fmt(w.f1)}。`,
  '實務門檻仍需納入交易金額、漏報成本及複核量能。',
]);
prose('本機 Gradio 網站', '實作與部署', [
  '比較頁面呈現全部 30 組成果及取樣篩選。',
  `本機單筆推論使用 ${modelName(w)}。`,
  '輸入一列 30 個數值，即可查看異常分數與警示門檻。',
]);
prose('GitHub Pages 網站', '實作與部署', [
  'Gradio Lite 於瀏覽器載入 Python 並執行推論。',
  `瀏覽器模型使用 ${modelName(browser)}。`,
  '網站提供同一份實驗比較表及可下載的結果 CSV。',
], 'https://www.gradio.app/4.44.1/guides/gradio-lite\nhttps://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site');
prose('重現訓練與網站', '實作與部署', [
  '使用 64 位元 Python 3.12 安裝 requirements.txt。',
  '將 creditcard.csv 放在根目錄後執行 train.py。',
  'app.py 啟動本機介面，build_pages.py 重建靜態網站。',
]);
prose('實驗的適用範圍', '結論', [
  '隨機分層切分反映同一資料集內的表現。',
  '少數測試正例的變動會影響召回率與 AP。',
  '分數未校準，過取樣模型仍須在實際資料上檢驗。',
]);
prose('部署前的驗證', '結論', [
  '以較晚交易建立時間外測試，量化分布變動。',
  '依業務誤報與漏報成本重新設定警示門檻。',
  '確認推論端可重現 V1 至 V28 的特徵轉換。',
]);

const out = path.join(root, 'reports/project.pptx');
await (await PresentationFile.exportPptx(deck)).save(out);
const previews = path.join(root, '.build/slides');
await fs.mkdir(previews, { recursive: true });
for (const [index, slide] of deck.slides.items.entries()) {
  const preview = await deck.export({ slide, format: 'png', scale: 0.65 });
  await fs.writeFile(path.join(previews, `slide-${String(index + 1).padStart(2, '0')}.png`),
    new Uint8Array(await preview.arrayBuffer()));
}
console.log(`${deck.slides.items.length} slides: ${out}`);
