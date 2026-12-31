# 定期運勢與快取

正式自動更新入口為 `scripts/generate_reports.py`；下面的代理提示保留供手動操作。
程式先查快取，缺少期間才呼叫 Codex；主機 UTC 每天12:00對應台灣20:00。
建議每天 Asia/Taipei 20:00 執行一次，預設明日日運。
以明天為目標日期，依序顯示該月、該週（週一至週日）、該日。
所以週日晚上會產生下週報告，月底晚上會切到下月。
首次執行或錯過週日也會補齊缺少的月／週報告。

## 可貼入排程的提示

使用此專案根目錄 SKILL.md。只用西洋占星，讀 data/profiles/me.json，
沿用其出生資料與不確定性；不要自動加入塔羅、八字或紫微。
請事先確認使用者已授權將個人報告保存在忽略 Git 的 data/reports/，不得提交或上傳。

1. 執行 `python3 scripts/report_cache.py plan`，取得台灣明天的目標日期與月、週、日三個項目。
   本輪後續指令固定使用該 target_date 作為 `--date`，避免跨午夜改變日期。
2. 對 cached=true 的項目直接重用，不重新排盤或改寫文案。
   缺少的項目才依專項 skill 用 `scripts/run.py` 計算。
   月運涵蓋整月並每天抽樣；週運每天抽樣；日運採當地中午抽樣。
   可重用同期間、同來源、同輸入的已保存計算資料。
   出生時間不確定時比較時段兩端，只採穩健的非宮位結論。
   出生時區或位置缺失時，不能當成已確認；若沿用對話中暫定值，
   必須在報告寫明假設與範圍，否則停止個人化計算並說明缺少資料。
3. 每份報告包含日期、八個標準資料欄位、實際計算依據與限制。
   月／週每欄一句為主；不要虛構精準預測。幸運色與香氣標成象徵性趣味搭配；前端分別顯示「香氛」「顏色」，注意事項置於最下方整排。
   先將內容寫入 data/runtime/ 下的暫存 JSON，包含 `markdown`（完整報告，含依據與限制）
   與 `sections`（物件，八個鍵固定為總體、工作／學業、財運、愛情、人際、注意事項、幸運色、幸運香氣；值為非空字串）。
   `sections` 使用運勢輸出格式的直接提醒語氣，與 markdown 八欄及聊天回覆一致。
   星體、相位與一般限制集中在 markdown 末尾，不在每張卡片重複方法說明；
   真正缺少依據的欄位仍明示不足，不為填欄位捏造內容。
   使用 `python3 scripts/report_cache.py save --format json --date YYYY-MM-DD --kind month < data/runtime/draft.json`
   保存；week、day 同理。保存成功刪除暫存檔。
   舊有 Markdown 輸入仍相容，但新報告應使用結構化 JSON，供前端分欄展示。
   展示服務會在查詢時將新快取匯入 SQLite，不需要排程直接操作 SQL。
4. 執行 `python3 scripts/report_cache.py render --date YYYY-MM-DD`。
   將其內容按月 → 週 → 日原文顯示在本次排程結果，不只回覆檔案路徑。
   每段標示期間，讓使用者知道週日顯示的是下週。
5. 計算或快取失敗要如實顯示原因，不把缺漏當正常結果、不得用不匹配的舊報告。

## 儲存與成本

scripts/report_cache.py 是純本地標準函式庫工具，沒有網路、模型或排程呼叫。
以個人設定、來源 lock、skill 規則與 helper 程式內容雜湊區隔快取；
出生資料或規則改變後產生新快取，保留舊報告但不誤用。
月報和週報各期間只生成一次；日報每日一次。此模式不預先生成整月每一天的文字。
快取重用仍可能產生代理讀取與輸出的 token，不能保證零成本。
data/reports/ 與 data/profiles/ 是 Git 忽略的本地明文，不是加密資料庫。
需要存取本機 profile、vendor 及依賴，請使用原專案工作目錄；
全新 worktree 或雲端 checkout 不會自動包含這些忽略檔。

## 啟用狀態

需透過宿主排程功能另行建立，repo 內的文件或偏好設定不代表已啟用。
本地排程的執行環境與限制見
[官方排程說明](https://learn.chatgpt.com/docs/automations?surface=app)。

## 本機 cron 生成

`./scripts/update_fortune.sh` 使用專案 .venv 呼叫 generate_reports.py。
預設目標是台灣明天，選 Terra Medium；data/profiles/generation.json 保存模型與明確標示的出生假設。
排盤由本地 run.py 處理；僅送精簡相位給 Codex CLI，不送原始生日或姓名。
模型只寫八欄及選 evidence ID；日期、版本、限制由程式組裝。
新提示在 docs/generation-prompt.txt，納入快取版本。
每次最多兩次模型呼叫，每次300秒；互斥鎖防止重複執行。
驗證失敗不發布，日志與原始輸出留在 data/runtime/generation-runs/；
狀態檔標示實際生成期間、版本與發布狀態，不能把cron啟用等同生成成功。
完整模型評測保存在 data/runtime/model-comparison/，不自動清除。
`--draft-only` 僅存待審稿，預設執行會保存快取並匯入展示資料庫。
主機需開機、cron運行、Codex登入有效；程式不會繞過沙箱或批准。

新生成報告必須包含「幸運香氣」；舊七欄 JSON 仍可保存和匯入，但不自動補香氣。完整規則見運勢輸出格式，限制香氣為香調搭配，不宣稱轉運或療效。
