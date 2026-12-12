# Mentora

Mentora 是在自己電腦上執行的私人伴讀導師。它帶你讀自己的教科書與論文，每份講解在顯示前都先對照原書檢查，也會要求你說明自己答案的理由。

- **導讀**：打開 PDF、Markdown 或純文字檔，在任一頁按「導讀」。Mentora 把附近的頁面切成主題，為每個主題寫一份導讀，和原文並排顯示。
- **對照原文檢查**：每份導讀都要和它講解的原文核對，條件、否定與公式都必須保留。沒通過檢查的導讀不會顯示，畫面改為顯示原文和原因。
- **從頁面判讀公式**：公式的擷取文字不確定時，Mentora 截下 PDF 頁面上的那一塊，請視覺模型判讀，再和字型資訊比對。無法確認的符號會標示為未核對。
- **檢查理由的練習**：「出題」只從讀過的內容出題。模型判讀答案和理由，再由固定規則決定前進、給提示或追問理由。
- **資料留在本機**：模型透過 Ollama 在本機執行。每次模型呼叫、每份導讀與每次作答都有紀錄，可以匯出。

主要配置是一張 Intel Arc Pro B70，以 Ollama 的 Vulkan 後端執行 `qwen3-vl:8b`。

## 從這裡開始

| 想確認的事 | 位置 |
|---|---|
| 系統怎麼運作 | [架構](#架構) |
| 用了哪些模型 | [模型](#模型) |
| 在 B70 上怎麼驗證 | [docs/eval-protocol.md](docs/eval-protocol.md)（正式測試前寫好，tag `final-b70-protocol`） |
| 原始結果 | [results/b70/](results/b70/)：每個實驗、每次執行一個資料夾，附 `SHA256SUMS` |
| 自己執行 | [快速開始](#快速開始) |
| 目前做不到的事 | [限制](#限制) |

## 功能

**教材庫與書櫃**

- 匯入 PDF、Markdown 與純文字檔，用分類整理。PDF 以「頁」為單位，文字檔以「行」為單位。
- 首頁書櫃從你指定的資料夾推薦書（設定 → 書櫃範圍）。本機關鍵字索引先排序檔案，模型只在前幾名候選中挑選，看不到檔案路徑。輸入想讀的內容並按「替我找書」，書櫃會重新搜尋。
- 書籤可以自訂名稱。首頁的「接續閱讀」列出進行中的學習。

**閱讀**

- 「導讀」會準備目前頁面前後的頁面（設定 → 導讀 → 導讀範圍）。畫面上的主題最先產生；捲動超出已導讀的頁面時，範圍會自動延伸。
- 導讀可用中文或英文撰寫（設定 → 導讀 → 導讀語言）。選英文時，非英文的書以書本身的語言撰寫。
- 書打開時，導師在背景把整本書整理成段落。之後從任何一頁導讀都不必重新處理文字。這項工作可以暫停、繼續或取消。
- 「向導師提問」回答目前頁面的問題，依據是該頁原文和它的導讀。
- 「出題」從目前頁面所在部分的第一份導讀開始，接著出練習題。每一題都標出依據的原文段落。

**學習紀錄**

- 「學習紀錄」列出每次導讀與練習的進度，以及你問過的問題。
- 每筆學習保存當時的模型設定與所有提示詞全文，可以重現。
- 可以匯出 JSON 或 Markdown、用目前設定重跑同一批回答，或刪除紀錄（連同只屬於它的資料）。

**伴讀角色與設定**

- 伴讀角色有三位，預設模型分別是：貓頭鷹 Moyu（`qwen3-vl:8b`）、海獺 Shio（`qwen3-vl:4b`）、赤狐 Kuri（`qwen3-vl:2b`）。每位角色各自保存模型設定。
- 介面語系有繁體中文與英文；介面色彩可選跟隨系統、亮色或暗色。

## 架構

```mermaid
flowchart LR
  UI["閱讀介面<br/>React · 由 Bun 提供"] -->|/api| API["後端<br/>FastAPI"]
  API --> WF["學習流程<br/>LangGraph"]
  API --> SH["書櫃推薦<br/>LangGraph"]
  WF --> AD["模型轉接層<br/>schema 約束輸出、呼叫預算、呼叫紀錄"]
  SH --> AD
  AD --> OL["Ollama · qwen3-vl:8b<br/>Vulkan · Intel Arc Pro B70"]
  WF --> DB[("SQLite<br/>學習、命令、模型呼叫<br/>+ LangGraph checkpoint")]
```

**從頁面到公開的導讀**

1. **來源區塊**：程式把文字抽成可追溯的區塊（段落、標題、清單項目、程式碼、獨立公式），PDF 另外保存頁碼、位置與字型線索。程式也標出不能切開的內容，例如公式與它的 where 說明、同一個清單、跨頁的句子。讀者看到的原文一律由這些區塊拼回。
2. **主題**：模型為每個區塊寫摘要，再判斷新主題從哪裡開始。一個主題就是一份導讀。目錄由程式判定後略過；序言、使用說明與重複前文的摘要也會略過，但被略過的摘要必須真的重複前文，不確定時一律保留。
3. **來源核對（Gate 1）**：原文逐句編號，模型列出這些句子提出的命題。程式核對每一句都被涵蓋，條件、例外、否定與公式都沒有掉。
4. **公式判讀**：公式文字不確定的區塊，會把頁面上那一塊送給視覺模型判讀，再和字型證據比對。
5. **撰寫與檢查（Gate 2）**：模型撰寫導讀，程式與模型再逐項核對每個命題與每段補充說明。有問題時修訂一次。
6. **公開或擋下**：重大問題沒有解決的導讀不公開。每個區塊最多產生 3 次；都失敗時，讀者看到原文和白話原因。

**練習**

| 模型判讀 | 導師的動作 |
|---|---|
| 答對，理由合理 | 前進（`advance`；最後一題為 `pass`） |
| 答對，理由有誤 | 追問理由（`probe`） |
| 部分正確或答錯 | 給提示（`hint`）；兩次提示後仍答錯，顯示解釋（`explain`） |
| 無法判斷 | 追問（`probe`）；追問一次後仍無法判斷，改給提示 |

模型只回傳結構化的判讀結果，不決定下一步。

**可靠性**

- 讀者的每個操作都是一個帶 id 的命令，先存進資料庫才回應。後端重啟後會接續已受理的命令；同一個命令重送只會套用一次。
- 每次模型呼叫在送出前都會依模型實際可用長度檢查輸入；必要的原文絕不截斷。每次呼叫都記錄輸入、輸出、token 數與耗時（`GET /api/sessions/{id}/trace`）。

## 模型

| 用途 | 模型 | 執行環境 | 大小 | 授權 |
|---|---|---|---|---|
| 導讀、出題、判讀、公式判讀 | `qwen3-vl:8b`（8.2B 參數 + 0.58B 視覺編碼器，Q4_K_M） | Ollama（Vulkan） | 6.2 GB | Apache 2.0 |
| 較小的選項 | `qwen3-vl:4b`（4.0B + 0.42B，Q4_K_M） | Ollama（Vulkan） | 3.3 GB | Apache 2.0 |

呼叫使用 Ollama 的 `/api/chat`，以 JSON schema 作為 `format`，並關閉 thinking。預設 temperature 為 0.2。

其他後端：

- **示範模式**：用關鍵字規則模擬模型，畫面會標示「模擬」。
- **遠端 Qwen**：經 token proxy 連到遠端的 Ollama，例如 Colab。選擇這個後端代表教材會送到那台伺服器。
- **OpenVINO GenAI**：只支援文字，所以無法做公式判讀；不屬於驗證過的配置。

## 快速開始

需要 [uv](https://docs.astral.sh/uv/)、[Bun](https://bun.sh/)；使用真實模型還需要 [Ollama](https://ollama.com/)。

```bash
ollama pull qwen3-vl:8b
bun run dev          # 後端 http://localhost:8000 ，介面 http://localhost:5173
bun run stop         # 關掉殘留的後端與前端程序
```

`bun run dev` 第一次執行時會安裝套件。Ollama 沒有在執行時會自動啟動它，結束時再一起關閉。

打開介面後，到「設定 → 伴讀」選「Ollama（本機）」與模型 `qwen3-vl:8b`，再按「檢查連線」。沒有模型時，app 以示範模式啟動。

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
- 只有選擇遠端後端時，教材才會離開這台電腦。評估腳本遇到網際網路上的模型伺服器時，必須設定 `MENTOR_ALLOW_REMOTE_MODEL=1` 才會送出。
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
| `slim_results.py` | 把 B70 的執行結果縮成只含數字的版本，再放進 `results/b70/` |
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

- 一次服務一位讀者：導讀工作只處理讀者正在看的那本書；沒有設定並行數量時，模型一次只處理一個請求。
- 練習題的回饋一律以繁體中文撰寫，不受導讀語言設定影響。
- 不支援掃描型 PDF（沒有文字層）與 Word 檔。
- 在 B70 上用 `qwen3-vl:8b` 時，每個主題的導讀需要數十秒到數分鐘；實測數字在 [results/b70/](results/b70/)。
- 已在主辦方的伺服器（Linux、Intel Arc Pro B70）上驗證；尚未在用戶端的 Intel Arc GPU 上驗證。桌面版沒有簽章。
- 驗證的是行為與速度，不是學習成效。
