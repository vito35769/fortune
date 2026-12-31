# 安全審查（2026-09-20）

## 結論與範圍

**已啟用的抽牌／八字／紫微／占星計算入口未在靜態檢查中發現主動上傳出生資料、
問題內容、憑證或模型遙測的程式碼。原版整套來源不能視為無風險。**

審查固定版本共 270 個 Git 追蹤檔案（fortune 61、tarot 9、astrology 200）：
所有文字檔掃描 URLs、網路能力、程序執行、推廣與安裝指示；
所有 Python 檔用 AST 列出 imports；人工追蹤可執行入口、子程序、
安裝腳本與命中內容。完整檔名、SHA-256 和行號見
[audit-inventory.json](audit-inventory.json)，版本見 [sources.lock.json](../sources.lock.json)。

這不是所有行的形式化證明、完整依賴漏洞掃描或惡意程式認證。
未執行可疑舊工具、上游安裝程式或外部 AI harness。
第三方 C 擴充／Python 執行環境與全部傳遞依賴未做逐行人工審查；
npm 依賴有額外通訊／執行關鍵字掃描，官方 wheel 有來源及 hash 核對。

## 實際發現

| 等級 | 證據（皆相對 vendor/） | 行為與處置 |
| --- | --- | --- |
| 高 | fortune-skill/vendor/bazi/convert.py:25 | 未驗證字串拼進 shell=True；存在 shell 指令注入風險。未執行；wrapper 不提供此入口 |
| 中 | astrology-skill/tests/forward_testing/run_blind_forward_test.py:216-236 | 啟動 pi CLI、提供 prompt 並記錄 trace；視配置可送模型服務。開發測試用途，不等於惡意竊取，但不符合本地資料處理；禁止納入日常入口 |
| 中 | fortune-skill/install.sh:63-76、109 | npm／pip 下載；嘗試 user/global Python 安裝並寫多平台 skill symlink。改用 repo 內依賴、ignore-scripts 與自建 skills |
| 中 | astrology-skill/install.sh:239-241 | 安裝時替換既有目標目錄，含 rm -rf；原版還可安裝到多種 agent。未執行 |
| 隱私／導流 | fortune-skill/vendor/bazi/README.md:8-13 | 赞赏與遠端圖片，Markdown viewer 可能自動向圖片站發出讀取請求。只保留原始檔，不在產品解讀中載入 |
| 導流 | fortune-skill/vendor/bazi/books/、examples/；vendor/bazi/bazi.py:2527 | 短網址、微信／釘釘聯絡資訊、輸出導流。未沿用舊程式／文本作為啟用參考 |
| 資料輸出 | astrology-skill/tools/birth_to_chart.py:1498-1500、1611 | 原版可指定讀／寫本地 JSON；wrapper 不提供 arbitrary input/output 路徑，預設 stdout |
| 相容性 | tarot-skill/SKILL.md:25、29 | 使用開發者 家目錄 絕對路徑；自建入口改用 repo 路徑 |
| 品質 | tarot-skill/scripts/draw.py:46-79 | 抽牌有位置／時段權重，正位機率偏置；揭露為加權模式，不宣稱公平洗牌 |
| 品質 | fortune-skill/scripts/time-normalize.mjs:148-161 | 經度差校正未包含均時差；不得把近時辰交界的輸出當作完整視太陽時精度 |

級別表示本專案採用時的影響，不是對來源作者意圖的判定。
未找到「廣告 SDK」不代表沒有廣告；這裡確實有文字導流和遠端圖片。

## 網路與資料流分類

- **日常工具入口**：tarot draw.py 使用標準函式庫；八字／紫微以 JS 庫計算、
  用 execFileSync 的引數陣列啟動固定本地時間校正程式；占星以 pyswisseph 計算。
  沒有啟用 REST、線上 geocoder、模型 API 或 remote image。
- **安裝**：GitHub / codeload.github.com 取得原始碼，npm registry 取得 7 個 JS 套件，
  PyPI / files.pythonhosted.org 取得依賴，占星來源若失效則按安裝說明核對固定鏡像。
  這些請求暴露一般連線／套件資料，沒有出生資料輸入。
- **文件連結**：多數是來源、授權、課外参考；只是字串不等於已發送請求。
  但 Markdown 遠端圖片可能在顯示時載入，故啟用 skills 不引用這些圖片。
- **未採用候選**：aryaminus/astro 的 SKILL 明確含
  POST https://astro-api-a2rc.onrender.com/chart/natal 的 fallback，
  birth JSON 含日期、時間、座標等；沒有下載執行該路徑。
- **AI 本身**：使用此 skill 的聊天仍由目前 AI 服務處理。不能宣稱「所有資料絕不離機」。

## 本地控制措施

1. 原始 sources 固定 commit，270 檔 SHA-256；執行前驗證被選來源，
   缺失／修改／額外來源檔／symlink 會拒絕。
2. 只允許 tarot、bazi、ziwei、astrology 四種 CLI 命令及指定選項；
   subprocess 使用引數陣列，不開 shell。
3. 子程序不繼承 API token、PYTHONPATH、NODE_OPTIONS 等設定；
   Python 子程序使用 isolated mode。這是縮小輸入面，不是 OS 沙箱。
4. npm ci 使用 lockfile 與 --ignore-scripts --no-audit --no-fund；
   不安裝原版未鎖定的 legacy Python 依賴。
5. pyswisseph／tzdata 固定版本，requirements 包含 PyPI wheel SHA-256。
6. 整份 vendor 與 venv、cache、private、reports 被 Git 忽略。
   原始檔保持不變；啟用層不用它們的安裝／推廣／額外 agent 指令。

## 限制與剩餘風險

- 來源 hash 檢查不是供應鏈全覆蓋；node_modules、venv 與管理工具並未由 sources.lock 驗證。
- wrapper 沒有作業系統強制斷網，直接執行 vendor 檔案可以繞過入口。
- CLI 引數與結果可能保存在本機程序列表、shell history、agent transcript 中。
- 本機管理者、同使用者權限程式、修改後的 dependencies 不在防護邊界內。
- 不在同一條件下測試過的日期、進階模式或依賴版本，不承諾相同行為。
- 上游 license 不統一：fortune 為非商業授權且內含未明授權來源；
  tarot 只有 README MIT 宣告；astrology MIT／AGPL 分開。保留本地來源，
  未將第三方原始碼重新發布到使用者的 repo；未對商業可用性做法律結論。

## 驗證紀錄

功能、完整性與網路 syscall 觀測結果另見 [validation.md](validation.md)。
未使用真實個資。掃描可重跑：

```bash
python3 scripts/audit.py --check
python3 scripts/audit.py --inventory docs/audit-inventory.json
python3 -m unittest discover -s tests -v
```
