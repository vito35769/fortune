# 安裝與故障排除

## Docker 模式

依 [Docker 快速啟動](../README.md#docker-快速啟動) 設定。映像只含專案入口與執行環境，三套來源按 [鎖定檔](../sources.lock.json) 的 commit 下載 ZIP，逐檔比對 SHA-256。首次啟動需要能連線 GitHub、npm registry 與 PyPI。原站失效時的鏡像規則見下方說明。

- `engine-init` 以非 root 帳號執行，退出碼 0 表示完成。失敗時查看 `docker compose logs engine-init`，修復連線後再啟動。遇到校驗錯誤先查明來源，請勿跳過驗證。
- `engine` 沒有對外連接埠與網路，僅以唯讀模式掛載版本專屬的 sources 和 astro volumes。重啟時沿用已驗證的來源及依賴。升級會建立新快取，切回舊版可重用。避免使用 down -v 刪除快取。
- `fortune` 只讀取及索引 data/reports。計算引擎不掛載出生設定和報告，助理解讀與選用的報告排程需另行配置。使用外部助理時請留意對話隱私。

## 在本機使用 Fortune

在 Linux 或 WSL 開啟已解壓的專案根目錄。建議使用 CPython 3.11。請先閱讀[來源及授權說明](security-review.md)，再選擇一個安裝指令。

| 用途 | 指令 | 其他需求 |
| --- | --- | --- |
| 本地抽牌與參考文件 | `./install.sh` | 無 |
| 加上八字與紫微斗數 | `./install.sh --chinese` | Node.js 18+ 與 npm |
| 加上西洋占星 | `./install.sh --astrology` | CPython 3.11、venv 與 pip |
| 全部功能 | `./install.sh --all` | 上述全部依賴 |

若解壓工具沒有保留執行權限，可用 `bash install.sh --all`。不需 sudo、Docker 或 Codex 內建安裝器。腳本只準備這份專案的運算環境，不會修改全域技能目錄、建立個人設定或啟動服務。

首次安裝會從 GitHub 下載[鎖定清單](../sources.lock.json)中的三套來源，核對完整檔案清單與 SHA-256 後才放入 `vendor/`。西洋占星的原始倉庫若回傳 404，腳本會改讀 [同一提交的鏡像](https://github.com/liulitantai-wq/astrology-skill/tree/a9339b3c7151313530aa5002572c6612a2cfd59f)，沿用相同驗證。已存在的來源會重新驗證，遇到變更時停止。請先保留修改，再移開有問題的來源子目錄並重跑安裝。

八字與紫微的依賴透過 npm 安裝至 `vendor/fortune-skill/node_modules/`，停用生命週期腳本。西洋占星在 `.venv-astro/` 使用 pip 安裝通過雜湊檢查的 wheel。安裝不讀取生日與報告。鎖定的 pyswisseph 沒有 Python 3.12 的 wheel。腳本優先使用已存在的 .venv-astro，否則會尋找 python3.11。若平台缺少對應 wheel，請改用有支援的 Python 環境，保留雜湊檢查。

## 驗證與使用

```bash
./install.sh --offline
python3 scripts/run.py tarot --spread single --seed 42
```

第一行只離線核對原始來源，第二行會本機抽牌。請在這個資料夾開啟 AI 助理，輸入「讀取根目錄 SKILL.md，幫我抽一張牌，反思本週的學習安排」。不需要登記生日。對話內容仍依助理服務的資料政策處理。

## 選用個人設定

需要記住偏好時，首次執行下列指令。若檔案已存在，保留原有內容。

```bash
mkdir -p -m 700 data data/profiles
(umask 077 && set -C && cat profile.example.json > data/profiles/me.json)
```

只編輯 `data/profiles/me.json`，不要把個人資料填進[公開範本](../profile.example.json)。未知欄位保留 `null`，時間不確定時保留 `unknown`。預設不自動使用個人資料。設定與報告雖已排除在 Git 外，仍以明文留在本機。
