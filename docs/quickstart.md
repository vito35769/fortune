# 交給 GPT 或 Codex 安裝

把 repo 網址和這句話貼給能操作你電腦的助理。

> 請照 docs/quickstart.md 用 Docker 啟動 Fortune，確認可以抽牌和開啟首頁，告訴我網址與停止方式。

## 助理執行流程

1. 先確認能在使用者的電腦執行指令。若只有聊天介面，詢問作業系統並提供對應指令。沿用既有 checkout 或複製到新目錄，讀取 AGENTS.md 和 SKILL.md。
2. 檢查 Docker、Compose、現有服務和連接埠。依 [README](../README.md#docker-快速啟動) 複製 env.example 為 .env，保留既有設定。以實際發布者的小寫帳號和已發布的同版標籤填寫，不要使用範例帳號。僅綁定本機，若 8787 已使用就選空閒埠。
3. 依 README 建立 data/reports 與 data/cache 並執行 pull 與 up。Linux 或 WSL 也可用 `bash start.sh up`。請勿本機建置映像。若尚未發布或缺少權限，說明缺哪一個映像，提供[本機安裝選項](install.md)，由使用者決定是否改用。
4. 執行下列驗證，開啟設定的首頁及 /healthz。確認初始化正常結束、引擎與網頁健康。僅測試抽牌，無需出生資料或私人報告。
5. 回報網址、測試結果、未完成項目。用 `docker compose down` 停止，再次啟動用 `docker compose up -d --no-build --wait --wait-timeout 600`。保留現有資料與快取。

```bash
docker compose ps -a
docker compose exec -T engine python scripts/run.py tarot --spread single
```

只想讀現有報告時，建立 data/reports 與 data/cache 後執行 `docker compose up -d --no-build --wait fortune`，不用下載計算來源。只要計算時改指定 `engine`。
