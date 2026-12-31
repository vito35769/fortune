<div align="center">

# Fortune

**Read the stars. Find your rhythm.**

把日運、週運與月運，收進一本會動的風景手札。

[交給 GPT 安裝](docs/quickstart.md) · [手動啟動](#docker-快速啟動) · [車窗動畫](#車窗動畫) · [來源與授權](THIRD_PARTY_NOTICES.md)

![Fortune 首頁，燕子飛過暮色中的雪山與花田](docs/images/fortune-home.svg)

</div>

*首頁實拍使用自備的暮色花田影片。*

## 可以做什麼

| 想做什麼 | 從哪裡開始 |
| --- | --- |
| 抽一張牌、排盤或問本週運勢 | 讓支援 Skill 的助理讀取 [SKILL.md](SKILL.md)，計算在本機執行 |
| 閱讀已保存的報告 | 打開展示頁，用左右鍵在首頁、日、週、月之間切換 |
| 保存自己的閱讀紀錄 | 將報告放在 `data/reports/`，個人設定另存於 `data/profiles/`。兩者都不進 Git，也沒有加密 |

## Docker 快速啟動

準備 Docker Engine 與 Compose v2，取得同版本的專案。抽牌、排盤與網頁都在 Docker 內執行，主機不必安裝 Python 或 Node.js。占卜供娛樂與個人反思。

先複製 `env.example` 為 `.env`，填入以下環境變數。

```bash
cp -n env.example .env
id -u
id -g
```

| 變數 | 如何填寫 |
| --- | --- |
| FORTUNE_IMAGE | 把 `ghcr.io/your-org/fortune` 的 `your-org` 改成發布者的小寫 GitHub 帳號或組織名稱，不含標籤 |
| FORTUNE_VERSION | 已發布的版本標籤，例如 `v1.2.4` |
| FORTUNE_UID、FORTUNE_GID | Linux 上依序填入剛才兩個指令的結果，需能寫入 data/cache |
| FORTUNE_BIND、FORTUNE_PORT | 預設 `127.0.0.1` 和 `8787`。網頁與 API 免登入，請保留本機綁定 |

儲存後，在同一目錄啟動。映像必須先由維護者發布到 GHCR。私人套件另需有讀取權限並完成 `docker login ghcr.io`。

```bash
mkdir -p -m 700 data data/reports data/cache
docker compose pull
docker compose up -d --no-build --wait --wait-timeout 600
docker compose exec -T engine python scripts/run.py tarot --spread single
```

上述指令會拉取同版的 `fortune` 和 `fortune-engine` 映像。`engine-init` 下載並驗證三套上游，安裝依賴後正常退出。快取依版本存放在 Docker volumes，計算時 `engine` 只讀取快取、沒有網路。詳見[安裝與故障排除](docs/install.md)。

讓助理讀取 [SKILL.md](SKILL.md) 即可開始提問。下方 CLI 範例在 Docker 模式下，將 `python3 scripts/run.py` 換成 `docker compose exec -T engine python scripts/run.py`，其餘參數相同。

開啟 [Fortune](http://127.0.0.1:8787)。更新時改寫 `.env` 的版本，再執行同一組指令。用 `docker compose down` 停止服務，主機上的報告會保留。

**初次開啟沒有運勢是正常的。** 網頁只展示已保存的資料，抽牌不會自動寫入報告。請在同一目錄用 Skill 依[報告格式](docs/scheduled-readings.md)產生並保存報告，或將已有的報告 JSON 按下表的期間與版本目錄放到 `data/reports/`。首次查詢會建立 `data/cache/fortune.sqlite3`。網頁容器唯讀掛載 `data/reports/`，只能寫入 `data/cache/`。

### 本機資料目錄

備份時保留整個 `data/`。個人資料與報告以明文保存，Git 忽略此目錄。

| 位置 | 用途 |
| --- | --- |
| `data/profiles/me.json`、`data/profiles/people/` | 個人設定與其他人物資料 |
| `data/profiles/generation.json` | 排程設定 |
| `data/reports/{daily,weekly,monthly}/<revision>/` | 正式報告 JSON，依期間與版本分類 |
| `data/cache/fortune.sqlite3` | 可從正式報告重建的索引 |
| `data/runtime/` | 草稿、日誌與生成紀錄，僅留在主機 |

## 選用本機安裝

在 Linux 或 WSL 解壓縮專案，進入含有 `SKILL.md` 的目錄。準備 Python 3.11、venv、Node.js 24 與 npm。只需要塔羅時，執行 `./install.sh` 即可。完整安裝請執行

```bash
./install.sh --all
python3 scripts/run.py tarot --spread three
```

請 AI Agent 讀取 [SKILL.md](SKILL.md)，再提出問題。安裝會下載鎖定的上游來源並驗證雜湊。詳見[安裝與疑難排解](docs/install.md)。

個人設定是選填的。需要沿用設定時才建立本機檔案，填寫範本中已知的欄位。

```bash
mkdir -p -m 700 data data/profiles
(umask 077 && set -C && cat profile.example.json > data/profiles/me.json)
```

## 車窗動畫

開啟頁面後，當前場景預設靜音循環播放。截圖中的花田影片未隨原始碼附送，CI 建置的映像內建以下四段風景。夕照麥田、雨後湖面、林間光束和晨曦雲海各長 12 秒，每秒 24 格，無音訊。桌面使用 1600×900，手機使用 960×540。背景按章節載入，可手動暫停。系統偏好減少動態時預設停在首幀。

CI 在映像建置時用 Node.js 和 FFmpeg 生成影片。若要在本機重現相同動畫，先安裝支援 libx264 的 FFmpeg，再執行

```bash
npm ci --prefix web
npm run scenes --prefix web
npm run build --prefix web
python3 scripts/serve.py --host 127.0.0.1 --port 8787
```

未生成影片時使用靜態山景。自備影片的清單優先於內建動畫。若要在本機網頁使用自己的四段影片，請準備 `home.mp4`、`daily.mp4`、`weekly.mp4`、`monthly.mp4` 與支援 libx264、libwebp 的 FFmpeg，再執行

```bash
python3 scripts/prepare_media.py --input-dir /path/to/videos
npm ci --prefix web
npm run build --prefix web
python3 scripts/serve.py --host 127.0.0.1 --port 8787
```

本機影片不包含在發布映像中。網頁可查詢 `GET /api/reports?date=YYYY-MM-DD`，缺少指定期間時顯示空白狀態。

## 本地占卜 Skill

整個 repo 也是一個 skill，正式入口是根目錄 [SKILL.md](SKILL.md)。
套件保留三套固定版本來源的恢復工具與本地 CLI；技能需與 repo 一起使用。

## 內部模組

| 內部模組／相容入口 | 用途 | 資料深度 |
| --- | --- | --- |
| [fortune-hub](.agents/skills/fortune-hub/SKILL.md) | 路由、共用資料、跨系統比較 | 保留各體系差異與輸入精度 |
| [fortune-chinese](.agents/skills/fortune-chinese/SKILL.md) | 八字＋紫微斗數 | 四柱、藏干、十神、五行、大運／流年；十二宮、命身宮、四化 |
| [fortune-tarot](.agents/skills/fortune-tarot/SKILL.md) | 本地抽牌與解讀 | 78 張牌、正逆位、6 種牌陣、牌間關係、可回放 |
| [fortune-astrology](.agents/skills/fortune-astrology/SKILL.md) | 詳細本命盤與進階解讀 | 十大星體、上升／MC、星座度數、十二宮、宮主、相位／容許度、逆行與尊貴 |

占星來源有 138 個參考 Markdown；不是每一種行星×星座×宮位的组合都有專篇。
已計算資料可用於合盤等解讀；CLI 支援本命、行運、太陽返照和年度推運，
不包括自動合盤、小行星資料下載或全部上游功能。

塔羅原版是**加權無放回抽樣**，位置／時段會影響權重，正位機率為 60% 或 70%；
不是公平洗牌。八字舊的三命通會 Python 路徑因風險與授權疑慮未啟用。

## 使用本 skill

請 agent 讀取根目錄 `SKILL.md`，即可使用完整 Fortune skill。
安裝為名為 `fortune` 的 skill 套件時可用 `$fortune` 呼叫；
在 repo 內工作也保留 `.agents/skills/` 下的相容入口。
根目錄 SKILL.md 的存在不代表目前客戶端已自動註冊 `$fortune`。
完成安裝後，下一輪對話即可嘗試：

```text
使用 $fortune-hub，先幫我選適合的體系，再用繁體中文整合解讀。
使用 $fortune-tarot，用三牌陣反思我接下來一個月的學習安排。
使用 $fortune-astrology，詳細解釋我提供的星盤：太陽、月亮、上升、水星、宮位與相位。
```

如果客戶端沒有自動列出，可直接請 agent 讀取上表的 SKILL.md。
技能必須與本 repo 一起使用，不能只搬走單一資料夾而丟失來源。

不需提供真名。完整排盤才需要生日、時刻與出生地；塔羅不需要生日。
未知出生時間不能憑空產生上升、宮位或精確紫微盤。

## Linux：CLI 範例

從 repo 根目錄執行。以下出生資料均為合成測試資料：

```bash
python3 scripts/run.py tarot --spread three
python3 scripts/run.py tarot --spread celtic --seed 42 --time-factor night
python3 scripts/run.py bazi --solar 1990-05-15 --hour 15 --minute 30 --gender male --birthplace 台北
python3 scripts/run.py ziwei --solar 1990-05-15 --hour 15 --minute 30 --gender male --birthplace 台北
python3 scripts/run.py astrology --date 1990-05-15 --time 15:30 --tz Asia/Taipei --lat 25.033 --lon 121.5654 --house-system 'Whole Sign'
```

stdout 是 JSON，包含 system、source_commit 與 data；失敗時非零退出碼與 stderr。
星盤預設熱帶黃道、整宮制；可選 Placidus 或 Equal。
出生座標／IANA 時區由使用者確認，不自動向線上服務查詢。
時間近似時加 `--confidence approximate`；目前 CLI 不接受未知出生時間。
八字城市表含台北等城市，未知城市會報錯；公曆才可傳入 `--solar`。

`scripts/run.py --help` 及各子命令 `--help` 顯示可用參數。
這個 wrapper 會檢查来源雜湊、限制命令與清除子程序中不必要的環境變數，
**不是作業系統沙箱，也沒有強制斷網功能**。

Windows：目前專案 wrapper 的 venv 路徑針對 Linux；可在 WSL 使用。
未宣稱原生 Windows 已測試。

## 安全、隱私與授權

詳見 [安全審查](docs/security-review.md)、[來源比較](docs/skill-catalog.md)。
未发现啟用計算路徑中有出生資料上傳程式碼，但原始來源確實含導流圖片、
shell 拼接舊工具與會啟動外部 AI 的測試，所以不直接啟用原版全部功能。
靜態審查與特定測試不是「完全安全」保證。

本地計算不等於 AI 對話完全離線：聊天仍依目前模型服務的資料處理方式運作。
CLI 引數可能出現在程序列表／命令紀錄；預設不保存報告。
使用者要求保存時放 `data/profiles/` 或 `data/reports/`，這些目錄被 Git 忽略但未加密。

三套原始 repo 留在被忽略的 `vendor/`，保留各自授權：
fortune-skill 是 PolyForm Noncommercial，內嵌舊程式另有未明授權；
tarot README 宣告 MIT 但缺完整 LICENSE；
astrology 解讀層是 MIT、tools 是 AGPL。不能把此集合統一稱為 MIT，
也不能直接認定可商業發布。上游原始碼與個人資料不會隨此 repo 自動推送。

## 個人 config

個人設定可放在 `data/profiles/me.json`，不進 Git；這是未加密 JSON，
不是隔離或加密資料庫。初始範本留空，不含推測的個資；目錄權限 700、檔案 600。
可在對話中說「讀取 data/profiles/me.json 幫我排盤」。若已啟用下方個人運勢偏好，
詢問自己的運勢時會直接沿用 profile，不重問生日。
目前 CLI 沒有 `--config` 選項，由 agent 讀取、確認必要資料後轉成既有參數。

欄位說明：

- `alias`：選填代稱，不需要真名。
- `birth.calendar`：`solar`（公曆）或 `lunar`（農曆）。
- `birth.date`：`YYYY-MM-DD`；農曆需另填 `lunar_leap_month` 為 true／false。
- `birth.local_time`：出生地當時的 `HH:MM`；不知道就保持 null，不預設中午。
- `birth.time_accuracy`：`exact`、`approximate` 或 `unknown`。
- `birth.country_or_region`、`birth.city`：出生國家／地區與城市，不需要住宅地址。
- `birth.timezone`：IANA 時區；`latitude`、`longitude` 是確認過的出生城市座標。
  不知道可先留 null，排西洋星盤前再確認，不自動呼叫線上 geocoder。
- `chinese_chart_gender`：傳統排盤演算法的 `male` 或 `female` 規則；
  可保持 null，僅八字／紫微需要時確認，不用來推定身份。
- `preferences`：預設繁體中文、熱帶黃道、整宮制，可依需求更改。

所有 null 都表示尚未提供，不可以用預設值補成精確出生資料。
塔羅只需要當次問題與時間範圍，不需要把問題或生日保存到 config。

## 個人運勢的預設輸出

詢問「今天運勢」「明天運勢」「下週運勢」時，本 repo skill 預設依
[個人運勢格式](.agents/skills/fortune-hub/references/horoscope-format.md)
列出總體、工作／學業、財運、愛情、人際、注意事項、幸運色與幸運香氣。
幸運色與香氣是趣味性的象徵搭配；沒有依據的領域會明示無法判斷，不捏造評分。
單獨追問某領域時只回答該項。週運可另附有計算依據的日期區段提醒。

沒有個人 config 也使用上述固定欄位；個人設定只覆寫偏好。
偏好存於被 Git 忽略的 profile 的 `preferences.horoscope`：
`auto_use_profile` 控制是否自動沿用個人資料，`default_system` 選預設體系，
`report_timezone` 用於「今天／明天」等報告日期，`sections` 指定欄位順序。
報告時區不等於已確認的出生時區。沒有指定期間時預設今天；
當次明確指定的體系、日期與格式優先。這些設定由 skill 讀取，沒有新增 CLI 參數。

## 維護與發布

完整安裝後執行 `./start.sh check`。分享前另外確認沒有個人檔案、作者或帳號資訊，`python3 scripts/privacy_check.py` 只做規則比對。個人 profile、報告及依賴都不應提交。

GitHub Actions 在推送與 PR 執行完整測試，再建置和試跑網頁及計算引擎映像。發布前同步更新 VERSION、env.example、web/package.json 和鎖檔。推送對應版本標籤（例如 `v1.2.4`）後，工作流程才會使用 GITHUB_TOKEN 將映像推到 `ghcr.io/<owner>/fortune:v1.2.4` 與 `ghcr.io/<owner>/fortune-engine:v1.2.4`。請先確認套件寫入權限、套件可見性及分享對象。映像目前採 GitHub Linux runner 的 amd64 架構。

版號見 [VERSION](VERSION) 和 [CHANGELOG](CHANGELOG.md)。

## References

- 前端視覺設計參考：[MotionSites — Stillmind 提示詞](https://motionsites.ai/?prompt=stillmind)。以其提示詞為起點，延伸為 Fortune 的四章節運勢閱讀介面。
- 上游計算來源與授權範圍見 [來源鎖定檔](sources.lock.json) 與 [安全審查](docs/security-review.md)；外部設計與素材的權利仍屬原權利人。
