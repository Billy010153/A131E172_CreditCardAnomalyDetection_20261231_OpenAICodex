# 信用卡異常偵測實驗設計

以 Class＝1 為支付詐欺，Class＝0 為正常。使用工作目錄的 creditcard.csv，特徵為 Time、V1 至 V28 與 Amount。移除完全重複列，先分層切分為 60% 訓練、20% 驗證、20% 測試。若同一組特徵有互斥標籤，停止並要求整理來源資料。

| 分類器 | 原理與本實驗設定 |
| --- | --- |
| Logistic Regression | 線性 log-odds 加 L2 正則化 |
| SGD Logistic | 以隨機梯度更新最小化帶 L2 正則化的 log loss |
| Gaussian Naive Bayes | 透過各類別的單變量常態分布估計後驗 |
| Linear Discriminant Analysis | 以共用共變異數估計線性判別邊界 |
| Quadratic Discriminant Analysis | 以不同共變異數估計二次邊界，加入正則化 |
| Decision Tree | 以不純度下降分裂特徵，限制樹深 |
| Random Forest | 在 bootstrap 樣本與隨機特徵中成長多棵樹並平均 |
| Extra Trees | 對隨機特徵及候選切點建樹並平均 |
| Histogram Gradient Boosting | 將特徵分箱，逐棵樹更新 loss 的梯度方向 |
| AdaBoost | 根據前一輪錯分樣本調整權重，組合淺層決策樹 |

每種模型執行原始分布、SMOTE、ADASYN 三種設定，共 30 組。SMOTE 以少數類鄰居之間的內插生成樣本。ADASYN 依少數類樣本鄰域內的多數類比重分配合成樣本。兩者以 0.25 為目標少數類／多數類比（ADASYN 整數分攤可能略有差異）。

StandardScaler 只在訓練集擬合，重取樣也只用標準化後的訓練集。驗證集與測試集維持自然比例。使用驗證 AP 選模型，另以各模型驗證 F1 最大值選門檻，同分取較高門檻。測試 AP、ROC AUC、Precision、Recall、F1 與混淆矩陣用來報告泛化表現。陽性比例是隨機排序 AP 的參考線。過取樣分數未做機率校準。

## 核心程式碼

```python
scaler = StandardScaler().fit(X_train)
train_scaled = scaler.transform(X_train)
val_scaled = scaler.transform(X_val)
test_scaled = scaler.transform(X_test)

for method, sampler in samplers.items():
    features, labels = (
        (train_scaled, y_train) if sampler is None
        else sampler.fit_resample(train_scaled, y_train)
    )
    for name, estimator in models.items():
        model = clone(estimator).fit(features, labels)
        val_scores = model.predict_proba(val_scaled)[:, 1]
        threshold = best_f1_threshold(y_val, val_scores)
        test_scores = model.predict_proba(test_scaled)[:, 1]
        results.append(evaluate(name, method, y_val, val_scores,
                                y_test, test_scores, threshold))
```

完整實作見 [train.py](../train.py)。所有組合共用分割與固定亂數種子 42。驗證集同時用於模型選擇及操作門檻選擇，因此以獨立測試集評估最後選定的模型。分層隨機切分適合在此資料內比較設定，未測量未來交易或跨機構資料的泛化。
