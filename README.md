# RideCast Agent

**臺灣機車沿途天氣與出發時間規劃**　人工智慧代理人原理及實務，期末專案

鄭宇揚　411285013　　[GitHub 公開專案](https://github.com/james4112850/RideCast-HW4)

RideCast 幫騎士比較同一路線的不同出發時間。指定最晚抵達時間後，系統先排除會遲到的方案，再依預估通過各路段的時間查逐時預報，找出降雨暴露分數最低的時刻。

啟動後選「固定展示資料」，按「最晚 18:00 抵達」，或直接貼上這句話。

> 明天從臺北車站到武嶺，07:00 到 11:00，最晚 18:00 抵達

預期結果為 **09:00 出發，17:30 抵達**。10:00、11:00 出發都會超過期限。其餘三個方案中，09:00 的降雨暴露分數最低，為 **195.98 分鐘**。這是按降水機率加權的比較值，無法預測實際淋雨多久。

固定展示使用合成資料，建置完成後可離線操作，無須 API 金鑰或語言模型。查詢實際行程時，請切換到「即時查詢」並保持網路連線。

![固定展示的五案比較，三案可評分，兩案逾時](evidence/decision.png)

| 文件 | 閱讀版 | 編輯版 |
| --- | --- | --- |
| A　專案規劃書，需求、設計取捨與驗收規劃 | [PDF，8 頁](documents/A_專案規劃書_鄭宇揚_411285013.pdf) | [Word](documents/A_專案規劃書_鄭宇揚_411285013.docx) |
| B　技術文件，架構、實作、評估與操作 | [PDF，13 頁](documents/B_技術文件_鄭宇揚_411285013.pdf) | [Word](documents/B_技術文件_鄭宇揚_411285013.docx) |
| 專案自我評估 | [成果、失敗與改善](documents/自我評估報告.md) | Markdown |

## 1. 用 Podman 啟動

請先安裝 [Podman](https://podman.io/docs/installation) 並準備瀏覽器。第一次建置需連線至 Docker Hub 與 PyPI。測試環境為 Debian 13、Podman 5.4.2、兩個虛擬核心及 2 GiB 記憶體，選配模型需另備運算資源。

### 取得專案

這是公開專案，無須登入 GitHub。若已下載 ZIP，解壓縮後進入含有 `Containerfile` 的資料夾，即可跳到下一步。使用 Git 時請執行下列指令。

```bash
git clone https://github.com/james4112850/RideCast-HW4.git
cd RideCast-HW4
```

### 建置與執行

Windows 和 macOS 請先執行 `podman machine list`。尚未建立虛擬機時執行 `podman machine init`，虛擬機未啟動時執行 `podman machine start`。Linux 可直接執行以下指令。

```bash
podman info
podman build -t ridecast-hw4 .
podman run --rm -p 127.0.0.1:8501:8501 ridecast-hw4
```

在瀏覽器開啟 [http://127.0.0.1:8501](http://127.0.0.1:8501)。要同時跑測試，請另開終端機並進入專案目錄。展示結束後，回到啟動服務的終端機按 Ctrl+C。

容器使用 Python 3.12.12，以 UID 10001 執行。[requirements.txt](requirements.txt) 固定直接相依套件的版本。[pip-freeze.txt](evidence/pip-freeze.txt) 記錄原始驗收環境的完整版本，重新建置時部分間接相依套件可能更新。

## 2. 驗收操作

1. 在「固定展示資料」按「最晚 18:00 抵達」。五案中 10:00 和 11:00 會逾時。選中的 09:00 方案暴露分數為 **195.98 分鐘**。展開「檢查分數怎麼算」，可以改看各可行方案的時間片。
2. 展開「查看 Agent 執行追蹤」，按「下載這一輪紀錄」。開啟 `ridecast-trace.json`，核對 `comparison.best_departures` 的時刻與各方案的 `slices`。09:00 方案應有 16 個時間片。
3. 按「查詢最低分時刻的天氣」看 09:00 行程。再按「晚兩小時出發」會查 11:00 的單點行程。單次查天氣不套用前一題的期限，期限只影響該輪比較。
4. 按「沿途陣風」，預報仍有效時會沿用剛才的資料。按「清除對話」後再按「比較範例時段」。取消期限後，系統會選出 11:00 出發、19:30 抵達的方案，分數為 142.24 分鐘。
5. 也可輸入「明天從臺北車站到武嶺，07:00 到 11:00，最晚 15:00 抵達」。最早也要 15:30 才到，Agent 列出逾時方案、略過天氣批次並請使用者調整時間。

固定時鐘為 2026/11/22 12:00，時區 Asia/Taipei，使用 [合成路線和天氣](ridecast/data/demo.json)，僅支援臺北車站至武嶺。切換「即時查詢」會清空舊行程，改用臺灣當下時間和公開服務。即時模式支援地名或 `緯度, 經度`。請使用公共地標，避免私人住址。輸入的地名會傳給 Photon，起終點座標交由 Valhalla 查路，沿途座標交由 Open-Meteo 查天氣。下載的紀錄包含原始問題，分享前請先查看內容。

| 功能 | 可直接輸入的例子 |
| --- | --- |
| 指定時間 | 明天 08:00 從臺北車站到武嶺 |
| 先缺時刻，第二輪補答 | 明天從臺北車站到武嶺　→　早上八點 |
| 指定間隔 | 明天從臺北車站到武嶺，07:30 到 09:10，每 45 分鐘，最晚 17:40 抵達 |
| 跨日 | 從臺北車站到武嶺，明天 23:30 到後天 01:00，最晚後天 08:30 抵達 |
| 重新指定行程 | 起點：臺北車站；終點：武嶺；出發時間：明天 08:00 |

每輪最多 500 字。預設每 60 分鐘比較一次，可指定 15–180 分鐘的整數間隔。含起點和終點最多比較九個時刻，跨日要註明兩個日期。**要更改抵達期限，請在同一則訊息寫出完整出發時間窗和新期限。** 只補一句「最晚 18:00 抵達」時，系統會請你補上時間窗。系統不支援即時導航、比較不同道路或推算停留時間。

## 3. 命令列與測試

以下指令均在專案根目錄執行。CLI 與介面使用同一個 Agent。重複的 `--query` 會沿用對話，`--json` 輸出機器可讀紀錄，`--no-model` 忽略 Ollama 設定。

```bash
podman run --rm --network=none ridecast-hw4 python -m ridecast.cli --no-model --query "明天從臺北車站到武嶺，07:00 到 11:00，最晚 18:00 抵達"
podman run --rm --network=none ridecast-hw4 python -m ridecast.cli --no-model --json --query "明天 08:00 從臺北車站到武嶺" --query "晚兩小時" --query "沿途陣風"
podman run --rm ridecast-hw4 python -m ridecast.cli --mode live --no-model --json --query "明天 08:00 從臺北車站到武嶺"
```

### 離線重跑

```bash
podman run --rm --network=none ridecast-hw4 python -m unittest discover -s tests -v
podman run --rm --network=none ridecast-hw4 python -m evaluation.run
podman run --rm --network=none ridecast-hw4 python -m experiment.run
```

| 項目 | 預期輸出 | 對照紀錄 |
| --- | --- | --- |
| 單元測試 | 36 tests，OK | [原始輸出](evidence/unit-tests.txt) |
| F01–F20　期末驗收 | 20/20 PASS | [測試集](evaluation/cases.json)、[逐輪結果與檢查](evidence/results.json) |
| P01–P15　配對實驗 | JSON 的 summary.pass 為 15 | [測試集](experiment/dataset.json)、[兩版實際輸出](evidence/paired.json) |

各測試命令如有失敗應回傳非零退出碼。要將完整期末結果輸出至檔案，可在支援 UTF-8 重導向的終端機執行下列指令，Windows 建議 PowerShell 7。

```bash
podman run --rm --network=none ridecast-hw4 sh -c "python -m evaluation.run --output /tmp/report.json >&2 && cat /tmp/report.json" > results.local.json
```

亦可用 Python 3.12 在獨立虛擬環境進行開發，執行 `python -m pip install -r requirements.txt` 後可跑 `python -m streamlit run app.py`、`python -m evaluation.run --output results.local.json`。Windows 中文輸出建議使用 `python -X utf8`。正式驗收採前述 Podman 流程。

## 4. 設定與選配模型

環境變數都可省略。程式只讀取執行環境，沒有自動載入 .env。在 Podman 指令加 `-e NAME=value` 或 `--env-file .env`。可參照 [.env.example](.env.example)。

| 變數 | 預設 | 說明 |
| --- | --- | --- |
| OLLAMA_URL | 空白 | Ollama 根網址。只在起終點仍不完整時嘗試解析。 |
| OLLAMA_MODEL | qwen2.5:7b | 主機模型名稱，需預先下載。 |
| RIDECAST_PHOTON_URL | https://photon.komoot.io | 地名搜尋服務根網址。 |
| RIDECAST_VALHALLA_URL | https://valhalla1.openstreetmap.de | 機車路線服務根網址。 |
| RIDECAST_WEATHER_URL | https://api.open-meteo.com/v1/forecast | 逐時天氣完整端點。 |

在主機安裝並啟動 Ollama，再執行 `ollama pull qwen2.5:7b`。用容器能連線的位址設定 OLLAMA_URL。範例假設主機上的服務可從 host.containers.internal 到達，若只監聽主機回環位址，需依機器的容器網路設定可達的私人介面，避免把模型服務公開至網際網路。

```bash
podman run --rm -p 127.0.0.1:8501:8501 -e OLLAMA_URL=http://host.containers.internal:11434 -e OLLAMA_MODEL=qwen2.5:7b ridecast-hw4
```

用「臺北車站出發，目的地是武嶺。明天 08:00」測試。模型只擷取原文中的起點、終點、時間，程式再驗證。連線逾時 3 秒、讀取逾時 90 秒。格式異常、地名被截短或服務不可用時，保留可確認的欄位並補問。標準規則句型可不經模型直接查詢。

## 5. 內部流程

```mermaid
flowchart TD
    I[解讀輸入與當輪記憶] -->|缺欄或無效| E[補問或回報錯誤]
    I -->|新的路線| R[get_route]
    I -->|原路線改時間| W[get_weather]
    I -->|原路線比較| P[compare_departures]
    I -->|只改重點且預報有效| F[整理回覆及追蹤]
    R -->|單一時間| W
    R -->|時間窗| P
    R -->|無法取得路線| E
    P --> D{有可行且在預報範圍內的選項}
    D -->|有| S[共用逐時預報並計分]
    D -->|無| E
    S --> F
    W --> F
    E --> F
```

- [agent.py](ridecast/agent.py) 使用 LangGraph 的條件分支管理流程。每輪執行上限為 8 步。相同起終點可沿用路線，單純切換關注項目且出發時刻相同時，可沿用 15 分鐘內的預報。比較不會自動把推薦時刻設成原行程時間。
- [intent.py](ridecast/intent.py) 處理日期、中文時刻、相對調整與選配的結構化欄位。語言模型不負責輸出預報數字或排定工具順序。
- [tools.py](ridecast/tools.py) 和 [geo.py](ridecast/geo.py) 查詢地名與一般機車路線，沿道路取 2 至 9 點，依累積里程比例估計 ETA。10:07 經過時，氣溫取 10:00 瞬時值，降水及陣風讀 11:00 所代表的前一小時。地圖、天氣服務每個可重試請求至多兩次，連線和讀取逾時各為 4 與 12 秒。
- [planning.py](ridecast/planning.py) 先排除超過抵達期限的候選。行車時間片遇整點就切開，用路段起始點近似沿段天氣。先加總各時間片的「秒數 × 降水機率百分值」，再除以 6,000，以十進位四捨五入至兩位小數。例子中的 195.975 得到 195.98。最低分相同時全列，有可行方案缺降水機率或超出預報則停止整體推薦。
- [experiment/](experiment/) 以 15 個合成題和作業二原始封存檔重跑配對實驗。[evaluation/](evaluation/) 提供 20 個期末整合題，包含受控缺值、逾時及語言模型截短。兩組測試使用不同長度的合成路線，請勿混用分數。
- [evidence/](evidence/README.md) 包含 Podman 建置、測試結果、實際 API、模型及瀏覽器紀錄。

## 6. 常見問題

| 症狀 | 排查方式 |
| --- | --- |
| 無法連到 Podman | 執行 `podman info`。Windows／macOS 檢查 `podman machine list`，必要時啟動機器。 |
| 建置時顯示找不到 nft | 精簡版 Linux 若使用 Netavark 且缺少 nft，請在該 Linux 環境補裝 nftables。另檢查 DNS、映像站與 PyPI 連線。 |
| 8501 已占用 | 改成 `-p 127.0.0.1:8502:8501`，瀏覽主機的 8502。 |
| 查不到自己的地點 | 固定資料只支援範例路線。切換「即時查詢」，同名地點加縣市，或填入緯度、經度。 |
| 時間被拒絕 | 固定模式請用「明天」。即時模式使用臺灣日期及當下時間。全程須落在七天逐時預報範圍內，跨日請明寫兩個日期。 |
| 表格出現「—」 | 該欄缺值、超出預報或已超過期限。看狀態欄與追蹤，勿視為零。 |
| 連線逾時或 429 | 等待服務恢復，避免連續發送請求。離線模式可先驗證功能。 |
| 有設定模型卻沒呼叫 | 標準句型欄位已完整時會跳過模型。若模型不可達，從工具追蹤核對 Ollama 端點及模型標籤。 |

## 7. 資料來源及限制

地名及道路資料 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)。[Photon](https://github.com/komoot/photon#demo-server) 與 [Valhalla](https://valhalla.github.io/valhalla/api/turn-by-turn/api-reference/) 使用公開服務，適合課堂低頻測試。逐時預報由 [Open-Meteo](https://open-meteo.com/en/docs) 提供。模型介面使用 [Ollama 結構化輸出](https://docs.ollama.com/capabilities/structured-outputs)。

行政區取自國土測繪中心「[鄉鎮市區界線（TWD97 經緯度）](https://data.gov.tw/dataset/7441)」1140318 版，依[政府資料開放授權條款第 1 版](https://data.gov.tw/license)使用。沿用前期處理成果，將 368 個多邊形以 0.00012 度容差簡化，保留至小數第五位。邊界附近可能有誤差。

暴露分數適合比較同一路線上的行程，不能預測實際淋雨時間。估計未納入即時路況、休息、繞道或臨時管制。陣風、氣溫與雨量另看天氣表，出發前仍需確認道路和氣象警特報。
