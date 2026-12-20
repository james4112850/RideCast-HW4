# 期末驗收紀錄

驗收日期為 2026/12/21，臺灣時間。固定時鐘 2026/11/22 12:00 僅用於模擬問題。瀏覽器測試檔的時間以 UTC 表示。

## 容器及離線重播

Debian 13 虛擬機，2 個虛擬核心、2 GiB 記憶體。以 Podman 5.4.2 建置 `ridecast-hw4`。以下測試使用 `podman run --rm --network=none`，指令見 [README](../README.md)。

| 證據 | 可核對的項目 |
| --- | --- |
| [podman-build.txt](podman-build.txt) | Podman 版本、建置步驟與映像 ID。 |
| [pip-check.txt](pip-check.txt)、[pip-freeze.txt](pip-freeze.txt) | 相依套件一致性及本次容器套件版本。 |
| [unit-tests.txt](unit-tests.txt) | 36 項測試逐項輸出。 |
| [acceptance.txt](acceptance.txt)、[results.json](results.json) | F01–F20 的原句、預期、逐輪工具和回覆、欄位檢查、計時樣本及測試集 SHA-256。 |
| [paired.json](paired.json) | 作業二與期末版重跑同一批 P01–P15，包含逐分鐘參考值驗證、各案結果和 P01 成本。 |
| [demo.json](demo.json) | 有期限的五時刻比較、查詢 09:00、延後兩小時及只問陣風四輪。 |
| [hw3-deadline.json](hw3-deadline.json) | 在 Windows 用作業三提交版 05e1c8d 執行相同期限問題，作為修正前紀錄。 |

## 連網、語言模型與瀏覽器

| 證據 | 測試方式 |
| --- | --- |
| [live.json](live.json) | Windows 主機，CLI 即時查詢公共地標後追問 08:00。服務資料會更新，請核對流程與欄位，不要求天氣數值相同。 |
| [ollama-7b.json](ollama-7b.json) | Windows 主機端 Ollama 0.5.13，預載 qwen2.5:7b 後以展示模式查詢。執行耗時不含下載與預載。 |
| [model-short-before.json](model-short-before.json)、[model-short-after.json](model-short-after.json) | 主機端 qwen2.5:0.5b 曾截短地名。修正前查路失敗，修正後補答起點即可查詢。這兩筆是實際模型回覆引發的行程結果，F20 則用受控模型回傳重播。 |
| [browser-windows.json](browser-windows.json)、[browser-podman.json](browser-podman.json) | Chrome 逐步操作網頁，核對分數明細、JSON 下載、追問、無可行方案、清除對話與切換資料來源。 |
| [decision.png](decision.png) | Chrome 的期限比較實際畫面。 |

[程式與操作](../README.md)　[自我評估](../documents/自我評估報告.md)
