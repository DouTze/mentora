# Mentora

Mentora 是在地端伺服器上執行的小模型檢索與導讀系統。它從你允許的資料夾找出需要的文件，逐段導讀並對照原文檢查，再用練習題要求讀者說明自己答案的理由。文件和模型都留在自己的伺服器上；一張 GPU 加一個 4B 模型就能運作。

- **找文件**：說出想學的內容，書櫃只在你指定的資料夾裡搜尋，挑出相關的文件。
- **導讀**：打開 PDF、Markdown 或純文字檔，在任一頁按「導讀」。Mentora 把附近的頁面切成主題，為每個主題寫一份導讀，和原文並排顯示。
- **對照原文檢查**：每份導讀都要和它講解的原文核對：重點有沒有教到、有沒有和原文矛盾。仍和原文矛盾的導讀不會顯示，畫面改為顯示原文和原因。
- **從頁面判讀公式**：公式的擷取文字不確定時，Mentora 截下 PDF 頁面上的那一塊，請視覺模型判讀，再和字型資訊比對。無法確認的符號會標示為未核對。
- **檢查理由的練習**：「出題」只從讀過的內容出題。模型判讀答案和理由，再由固定規則決定前進、給提示或追問理由。
- **資料留在地端**：模型透過 Ollama 在同一台伺服器上執行。每次模型呼叫、每份導讀與每次作答都有紀錄，可以匯出。

展示用的教材是教科書（Sutton & Barto《Reinforcement Learning》第 3 章）。同一套流程也適用於企業內部文件，例如新人手冊、作業程序、產品規格與內部規章；這類文件目前還沒有實測。

驗證過的配置：一台有 Intel Arc Pro B70 的伺服器（主辦方提供），以 Ollama 的 Vulkan 後端執行 `qwen3-vl:4b`。

## 從這裡開始

| 想確認的事 | 位置 |
|---|---|
| 示範影片（英文，5 分 26 秒，在 B70 上實機錄製） | [YouTube](https://youtu.be/F0iSIO8pUdk) |
| 簡報（英文） | [docs/slides.pdf](docs/slides.pdf) |
| 小模型怎麼讀完長文件 | [讓小模型讀完長文件的設計](#讓小模型讀完長文件的設計) |
| 系統怎麼運作 | [架構](#架構) |
| 用了哪些模型 | [模型](#模型) |
| 在 B70 上怎麼驗證 | [docs/eval-protocol.md](docs/eval-protocol.md)（正式測試前寫好，tag `final-b70-protocol`） |
| 實測結果 | [results/b70/](results/b70/)：每個實驗的結果摘要 |
| 自己執行 | [快速開始](#快速開始) |
| 目前做不到的事 | [限制](#限制) |

## 功能

**教材庫與書櫃**

- 匯入 PDF、Markdown 與純文字檔，用分類整理。PDF 以「頁」為單位，文字檔以「行」為單位。
- 首頁書櫃從你指定的資料夾推薦書（設定 → 書櫃範圍）。本機關鍵字索引先排序檔案，模型只在前幾名候選中挑選，看不到檔案路徑。輸入想讀的內容並按「替我找書」，書櫃會重新搜尋。
- 書籤可以自訂名稱。首頁的「接續閱讀」列出進行中的學習。

**閱讀**

- 「導讀」會準備目前頁面前後的頁面（設定 → 導讀 → 導讀範圍）。畫面上的主題最先產生；捲動超出已導讀的頁面時，範圍會自動延伸。
- 導讀可用中文或英文撰寫（設定 → 導讀 → 導讀語言）。選英文時，非英文的書以書本身的語言撰寫。練習題和作答後的回饋、提示與追問，都使用同一個語言。
- 書打開時，導師在背景把整本書整理成段落。之後從任何一頁導讀都不必重新處理文字。這項工作可以暫停、繼續或取消。
- 「向導師提問」回答目前頁面的問題，依據是該頁原文和它的導讀。
- 「出題」從目前頁面所在部分的第一份導讀開始，接著出練習題。每一題都標出依據的原文段落。

**學習紀錄**

- 「學習紀錄」列出每次導讀與練習的進度，以及你問過的問題。
- 每筆學習保存當時的模型設定與所有提示詞全文，可以重現。
- 可以匯出 JSON 或 Markdown、用目前設定重跑同一批回答，或刪除紀錄（連同只屬於它的資料）。

**伴讀角色與設定**

- 伴讀角色有三位，預設模型分別是：貓頭鷹 Moyu（`qwen3-vl:8b`）、海獺 Shio（`qwen3-vl:4b`）、赤狐 Kuri（`qwen3-vl:2b`）。每位角色各自保存模型設定。展示與驗證時，Moyu 改用 `qwen3-vl:4b`。
- 介面語系有繁體中文與英文；介面色彩可選跟隨系統、亮色或暗色。

## 讓小模型讀完長文件的設計

Mentora 不靠更大的模型或更長的上下文。程式把工作切小，讓 4B 模型每次只做一件它判斷得了的事，再由程式檢查結果。

1. **整份文件不會一次交給模型。** 程式先把文字抽成可追溯的區塊，再請模型在有上限的視窗（約 5,000 字元）裡規劃教學單元。每個單元最多約 1,600 tokens。程式檢查模型規劃的順序與完整性；不合格時改用規則切分，所以模型失敗時仍有可用的切法。
2. **每次呼叫只做一件事。** 一份導讀依序是：判斷這段要教什麼、寫導讀、對照原文審查、只修正被指出的段落（最多 3 次）。筆記、出題與判讀答案也各自是獨立的呼叫。每次呼叫都用 JSON schema 約束輸出。
3. **程式檢查模型的輸出。** 輸出不符合格式就重試。審查意見引用的原文必須真的在原文裡才算數，否則只當備註。筆記必須保留原文的條件、否定、例外與公式。答題後的下一步由固定規則決定，不由模型決定。
4. **上下文不靠截斷。** 每次呼叫前先估算長度。必要的原文永遠不截斷；可省略的內容（例如較早的重點、較舊的問答）依優先順序拿掉，並在提示中標明沒有提供。必要內容本身放不下時，程式直接回報，不會默默截斷。
5. **只在需要時看圖。** 只有文字層缺符號的段落，才把頁面上那一塊轉成圖片交給視覺模型，再和字型資訊核對。
6. **每次呼叫都存檔。** 每次模型呼叫是流程中的一個節點，結果存進資料庫。當機或重啟後從斷點接續：已完成的呼叫不會重跑，呼叫預算也不會重新計算。

實測：展示影片中的操作（`qwen3-vl:4b`，B70）共 62 次模型呼叫，每次輸入的中位數是 1,288 tokens，最多 6,392 tokens。學習流程使用的 Ollama `num_ctx` 是 16,384。

## 架構

```mermaid
flowchart LR
  UI["閱讀介面<br/>React · 由 Bun 提供"] -->|/api| API["後端<br/>FastAPI"]
  API --> WF["學習流程<br/>LangGraph"]
  API --> SH["書櫃推薦<br/>LangGraph"]
  WF --> AD["模型轉接層<br/>schema 約束輸出、呼叫預算、呼叫紀錄"]
  SH --> AD
  AD --> OL["Ollama · qwen3-vl:4b<br/>Vulkan · Intel Arc Pro B70"]
  WF --> DB[("SQLite<br/>學習、命令、模型呼叫<br/>+ LangGraph checkpoint")]
```

**從頁面到公開的導讀**

1. **來源區塊**：程式把文字抽成可追溯的區塊（段落、標題、清單項目、程式碼、獨立公式），PDF 另外保存頁碼、位置與字型線索。程式也標出不能切開的內容，例如公式與它的 where 說明、同一個清單、跨頁的句子。讀者看到的原文一律由這些區塊拼回。
2. **主題**：模型為每個區塊寫摘要，再判斷新主題從哪裡開始。一個主題就是一份導讀。目錄由程式判定後略過；序言、使用說明與重複前文的摘要也會略過，但被略過的摘要必須真的重複前文，不確定時一律保留。
3. **公式判讀**：公式文字不確定的區塊，會把頁面上那一塊送給視覺模型判讀，再和字型證據比對。
4. **教學意圖**：模型先從這段原文判斷它要教什麼。
5. **撰寫**：模型依原文與教學意圖寫導讀。導讀可以重排、解釋、舉例，但不能和原文矛盾，也不能提前講後面的內容。
6. **審查與修正**：程式先檢查，再由模型核對兩件事：每個重點是否都教到、是否和原文矛盾。修正只改被指出的段落，最多 3 次；修改沒有改變內容時就停止。
7. **公開、附註公開或擋下**：仍和原文矛盾的導讀不公開，讀者看到原文和白話原因；只剩重點沒教到時，附上備註後公開。模型輸出無法讀取時，該區塊最多重跑 3 次。

**練習**

| 模型判讀 | 導師的動作 |
|---|---|
| 答對，理由合理 | 前進（`advance`；最後一題為 `pass`） |
| 答對，理由有誤 | 追問理由（`probe`） |
| 部分正確或答錯 | 給提示（`hint`）；兩次提示後仍答錯，顯示解釋（`explain`） |
| 無法判斷 | 追問（`probe`）；追問一次後仍無法判斷，改給提示 |

模型只回傳結構化的判讀結果，不決定下一步。實測（E4）中，模型多半把「結論對、理由錯」的答案判為部分正確或答錯，所以讀者拿到的是提示，不是追問。

**可靠性**

- 讀者的每個操作都是一個帶 id 的命令，先存進資料庫才回應。後端重啟後會接續已受理的命令；同一個命令重送只會套用一次。
- 每次模型呼叫在送出前都會依模型實際可用長度檢查輸入；必要的原文絕不截斷。每次呼叫都記錄輸入、輸出、token 數與耗時（`GET /api/sessions/{id}/trace`）。

## 模型

| 用途 | 模型 | 執行環境 | 大小 | 授權 |
|---|---|---|---|---|
| 導讀、出題、判讀、公式判讀（展示與驗證使用） | `qwen3-vl:4b`（4.0B 參數 + 0.42B 視覺編碼器，Q4_K_M） | Ollama（Vulkan） | 3.3 GB | Apache 2.0 |
| 較大的選項（E1、E4 也有測） | `qwen3-vl:8b`（8.2B + 0.58B，Q4_K_M） | Ollama（Vulkan） | 6.2 GB | Apache 2.0 |

呼叫使用 Ollama 的 `/api/chat`，以 JSON schema 作為 `format`，並關閉 thinking。預設 temperature 為 0.2。

其他後端：

- **示範模式**：用關鍵字規則模擬模型，畫面會標示「模擬」。
- **遠端 Qwen**：經 token proxy 連到遠端的 Ollama，例如 Colab。選擇這個後端代表教材會送到那台伺服器。
- **OpenVINO GenAI**：只支援文字，所以無法做公式判讀；不屬於驗證過的配置。

## 快速開始

需要 [uv](https://docs.astral.sh/uv/)、[Bun](https://bun.sh/)；使用真實模型還需要 [Ollama](https://ollama.com/)。

```bash
ollama pull qwen3-vl:4b
bun run dev          # 後端 http://localhost:8000 ，介面 http://localhost:5173
bun run stop         # 關掉殘留的後端與前端程序
```

`bun run dev` 第一次執行時會安裝套件。Ollama 沒有在執行時會自動啟動它，結束時再一起關閉。

打開介面後，到「設定 → 伴讀」選「Ollama（本機）」與模型 `qwen3-vl:4b`，再按「檢查連線」。沒有模型時，app 以示範模式啟動。

介面預設開放給區網連線，方便夥伴試用。只想在本機使用時：

```bash
HOST=127.0.0.1 bun run dev
```

分開啟動：

```bash
cd backend && uv venv && uv pip install -e ".[dev]" -c requirements.lock && .venv/bin/uvicorn app.main:app
cd frontend && bun install && bun run dev
```

### 桌面版（macOS、Windows）

以 [Tauri](https://v2.tauri.app/) 包成原生視窗，後端用 PyInstaller 打包成 sidecar。需要 Rust。

```bash
bun install
bun run desktop:dev      # 開發用視窗
bun run desktop:build    # macOS 產生 .app/.dmg，Windows 產生 .msi/.exe（需在各自的平台打包）
```

Ollama 要另外安裝；桌面版不含 OpenVINO 後端，也還沒簽章。資料放在 `~/Library/Application Support/app.mentora.desktop/`（macOS）或 `%APPDATA%\app.mentora.desktop\`（Windows）。

## 設定

| 環境變數 | 預設值 | 用途 |
|---|---|---|
| `MENTOR_BACKEND` | `mock` | 新安裝時使用的後端：`mock`、`ollama`、`openvino` |
| `OLLAMA_HOST` / `OLLAMA_MODEL` | `http://127.0.0.1:11434` / `qwen3-vl:4b` | 預設的 Ollama 位址與模型 |
| `MENTOR_DATA_DIR` | `backend/data` | 資料庫、checkpoint、導讀檔 |
| `MENTOR_LIBRARY_DIR` | `~/.mentora` | 匯入的教材 |
| `MENTOR_BLOCK_ATTEMPTS` | `3` | 每個導讀區塊最多產生幾次 |
| `MENTOR_READING_PREFETCH` | `1` | 讀者閱讀時先準備下一段 |
| `MENTOR_MAX_CONTEXT_TOKENS` | `32768` | 每次呼叫使用的上下文長度上限 |
| `MENTOR_GRAPH_NUM_CTX` | `16384` | 學習流程使用的 Ollama `num_ctx` 級距 |
| `HOST` / `PORT` | 所有網卡 / `5173` | 介面（前端伺服器）監聽的位置 |

在 app 裡改的設定（模型、伴讀角色、導讀範圍、語言）存在資料庫。

## 隱私

- 後端與 Ollama 只監聽 `127.0.0.1`，介面經由前端伺服器連到它們。
- Mentora 不送出使用數據：
  - LangSmith tracing 預設關閉，除非設定 `MENTOR_ALLOW_LANGSMITH=1`。
  - 載入 OpenVINO 前會先拒絕它的遙測。
  - `bun run dev` 以 `OLLAMA_NO_CLOUD=1` 啟動 Ollama。
- 只有選擇遠端後端時，教材才會離開這台伺服器。評估腳本遇到網際網路上的模型伺服器時，必須設定 `MENTOR_ALLOW_REMOTE_MODEL=1` 才會送出。
- B70 驗證包含在隔離網路命名空間中對整個 app 抓封包的檢查（[docs/eval-protocol.md](docs/eval-protocol.md) 的 E6）。

## 開發

```bash
cd backend && .venv/bin/python -m pytest        # 後端：流程、檢查關卡、預算、恢復、匯出
cd frontend && bun test && bun run typecheck    # 前端：以假 fetch 取代後端
```

真實模型上的評估與檢查（不會下載任何東西，預設只用本機模型）：

| 腳本（`backend/scripts/`） | 用途 |
|---|---|
| `eval_reading.py` | 在 `backend/evals/reading/` 的固定教材上評估導讀品質與延遲；產生盲評包 |
| `assess_probe.py` | 答題判讀行為：固定題目 × 不同類型的答案（`backend/evals/assessment/`） |
| `runtime_smoke.py` | 用真實模型跑一次 schema 約束任務與一輪工具選擇 |
| `session_probe.py` | 用真實 app 讀完一份教材，輸出筆記與題目及其依據 |
| `prefetch_probe.py` | 預取開或關時，讀者實際要等多久 |
| `vision_probe.py` | 模型能否從頁面截圖讀出符號 |
| `b70_report.py` | 從 `eval_reading.py` 的結果計算 E1 指標（發布率、第一份導讀時間、保留率） |
| `ollama_bench.py` | 同一個 Ollama 模型在 B70 與只用 CPU 時的解碼與長提示處理速度（E2） |
| `offline_workload.py`、`offline_check.sh` | 網路隔離檢查（E6） |
| `ov_smoke.py` | 在目標裝置上檢查 OpenVINO 後端 |

專案結構：

```
backend/app/
  main.py            API（FastAPI）；互動文件在 /docs
  materials.py       匯入、文字擷取、範圍取文
  reading/           來源區塊、切段、導讀模式、全書整理、提示詞組
  workflows/         LangGraph 學習流程與導讀子流程、命令執行
  tutor/             判讀規則（engine.py）、學習紀錄、匯出
  shelf/             書櫃索引與推薦
  llm/               模型轉接層（mock、ollama、remote、openvino）、預算、呼叫紀錄
  prompts/           模型提示詞       strategies/  教學規則
backend/evals/       固定教材、評分規則、判讀測試題目
frontend/src/        React 介面；介面文字在 i18n/
src-tauri/           桌面版外殼
```

介面文字在 `frontend/src/i18n/`。中文檔是來源，執行 `bun run i18n:translate` 會更新 `en.ts`。分支、commit 與版本規範見 [CONTRIBUTING.MD](CONTRIBUTING.MD)，變更紀錄見 [CHANGELOG.MD](CHANGELOG.MD)。

## 限制

- 一次服務一位讀者：導讀工作只處理讀者正在看的那本書；沒有設定並行數量時，模型一次只處理一個請求。多位讀者同時使用還沒有測試。
- 不支援掃描型 PDF（沒有文字層）與 Word 檔。
- 在 B70 上用 `qwen3-vl:4b` 時，第一份導讀約在 30 秒到 1 分多鐘後出現（E1 的 14 份教材，中位數 44 秒）；展示影片中，3 頁的 3 份導讀共花了約 5 分鐘。實測數字在 [results/b70/](results/b70/)。
- 只在主辦方的伺服器（Linux、一張 Intel Arc Pro B70）上驗證過。桌面版沒有簽章。
- 企業內部文件的應用還沒有實測；固定教材是教科書與團隊自寫的教材。
- 驗證的是行為與速度，不是學習成效。
