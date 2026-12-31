---
name: fortune-ops
description: >
  Fortune 專案維護與開發 SOP；修改程式、驗證測試、版本更新、Docker 啟動、
  展示頁故障、報告沒更新、影片載入失敗時使用。maintenance, verify, deploy, incident。
metadata:
  skill_version: "1.0.00"
  last_updated: "2026/09/22"
  audience: maintainers
  workflow: fortune-maintenance
---

# Fortune 維護

## §0 路由

每個維護任務重新讀本入口，依意圖選下列項目；占卜請求仍走根目錄
[SKILL.md](../../../SKILL.md)。

| 任務 | 必讀／執行 |
|---|---|
| 修改 Python、文件、設定／驗證 | §1、§2；`./start.sh check` |
| 建置前端、Docker 啟動／部署 | §2、§3；[README](../../../README.md) |
| 報告沒更新、資料不同步 | §3；[排程格式](../../../docs/scheduled-readings.md) |
| 影片失敗／載入卡住 | §2；`npm run build --prefix web` 的媒體檢查，再觀察瀏覽器 Network |
| 更新 upstream／來源完整性失敗 | [安全審查](../../../docs/security-review.md)；重新審查 lock 變更，勿直接改 hash 通過檢查 |

## §1 來源與版本

- 精確 root 為本檔上三層；只改此獨立 repo，先看 Git status 保留既有修改。
- 沿用現有分支與 upstream，初始化不建立分支、不自動 commit 或 push。
- [VERSION](../../../VERSION) 是專案版號，進版時同步更新
  [CHANGELOG](../../../CHANGELOG.md)、web/package.json 與 package-lock.json；npm 使用合法 SemVer。
- 根目錄 [AGENTS.md](../../../AGENTS.md) 是隱私與 upstream 邊界；不可把個資放測試或 Git。
- `.venv/bin/python` 跑專案 helpers；`.venv-astro` 是既有占星依賴環境，勿合併或重建。
- `.codegraph/` 是可重建本機索引，排除 Git／Docker，不備份或自動清除；CLI init、安裝、升級分開處理。

## §2 驗證

`./start.sh check` 跑 Python syntax、snapshot audit、全套 unittest、未知命令拒絕測試與 diff check。
純 helper 無建置步驟；測試只能用合成資料，不跑 upstream harness。

| 變更 | 加驗 |
|---|---|
| web/** | `npm run build --prefix web`；瀏覽器日／週／月、日期切換、空資料與影片載入 |
| compose.yaml、Dockerfile、start.sh | `bash -n start.sh`、`docker compose config --quiet`；授權啟動後驗證 health 與頁面 |
| scripts/report_store.py、report_cache.py、serve.py | 全套 unittest，特別檢查隔離版本與日期、Range/ETag |
| skill／文件 | 檢查相對連結、真實命令與路由；不把測試通過當部署成功 |

前端/API shape 變更需要驗證開著的舊頁面；目前沒有版本輪詢／強制更新機制，
發佈後使用者需重新整理。既有影片分頁有自己的明暗設計，尚未有全域主題切換；
更新 UI 時應檢查淺色與深色背景的對比。

## §3 Runtime 與故障定位

- data/reports 的 JSON 是保存原件；data/cache/fortune.sqlite3 是可重建展示資料庫。
  排程生成與 HTTP 展示是兩條路徑；health 成功不代表報告已生成或 profile 已更新。
- 同版本／類型／起日只匯入一次；舊報告不要原地修改，依排程規格另存新版本。
- 網頁容器只掛載 data/reports（唯讀）及 data/cache（可寫），不掛載個人設定或執行紀錄；不自動清除持久報告與 profile。
- `./start.sh` 預設只驗證；`./start.sh up` 明確啟動目前 Compose 服務，限時檢查容器 health。
  這會影響既有 8787 服務，agent 只在使用者授權啟動／部署時執行。
- 容器標準輸出用 `docker compose logs --tail 30` 查看；Compose local driver 控制輪替，無額外 host log 目錄。
- 媒體產物與 .cache/media 由既有 prepare_media.py 管理；不要在驗證時自動下載或清除。
- 部署後還需檢查實際頁面／API 與需要的日期、版本；不得以本機 build 代替使用者端驗證。

## §4 教訓回寫

修復事故或新增資料／部署路徑後，檢查是否有新失敗模式、可信狀態指示或漏驗命令。
有實際證據才更新對應路由與檢查；將教訓放在下次同類請求會讀到的位置。
