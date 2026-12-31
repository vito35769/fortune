---
name: fortune-astrology
description: 詳細西洋占星與本命星盤解讀，包含太陽、月亮、上升、水星等行星、十二宮、相位、宮主與行運；可由本地引擎排盤或使用已計算資料。
---

# 詳細西洋占星

先讀 [共用規範](../fortune-hub/references/reading-contract.md)。
repo 根目錄為本檔往上三層；來源在 `vendor/astrology-skill/`。
讀該來源 `SKILL.md` 的資料契約、檢索與解讀步驟，但執行只走本地 wrapper。
來源的安裝、外部 AI 測試與自動保存指示不適用。

優先接受使用者已計算的星盤。自行計算需生日、當地時分、IANA 時區與經緯度；
不以城市字串猜測時區、不呼叫 geocoder；時間不確定則先限制判讀範圍。
預設熱帶黃道、整宮制；告知使用者並保留其指定的流派／宮制。

合成資料排盤示例：

```bash
python3 scripts/run.py astrology --date 1990-05-15 --time 15:30 --tz Asia/Taipei --lat 25.033 --lon 121.5654 --house-system 'Whole Sign'
```

`--confidence approximate` 用於近似時刻，不可因旗標存在就當作完成時刻校正。
本地計算器使用 pyswisseph / Moshier，不自動下載星曆。
行運、太陽返照、年度推運可透過 `--reading-type` 配合明確的
`--target-date`、`--target-time`、`--target-tz`；先讀來源 `tools/README.md`
確認該模式需求。合盤可解讀使用者已提供的雙方盤及跨盤相位；wrapper 不計算合盤。
小行星、額外星曆及完整所有進階技法不在目前 wrapper 範圍，不能臨時開雲端 fallback。

## 詳細解讀檢索

- 必讀來源 `references/foundations/interpretive_principles.md`、`synthesis_rules.md`、`ethics_and_scope.md`。
- 太陽、月亮、水星至冥王星：`references/planets/{planet}.md`。
- 星座：`references/signs/{sign}.md`；十二宮：`references/houses/{ordinal}.md`。
- 上升／天頂、宮主與守護星：實際 `chart_data` 加 `references/rulerships/`，勿從太陽星座推測上升。
- 相位與容許度：`references/aspects/` 與 `foundations/aspect_precision.md`。
- 逆行、燃燒、入廟、落陷、晝夜盤：`references/placements/planet_condition/` 和 `traditions/classical/`。
- 行運、合盤、返照：`references/reading_types/` 相應模組。
- 時刻不確定：`foundations/birth_time_uncertainty.md`。

來源有 138 個參考 Markdown，但不是每一種行星×星座×宮位都有專門條目。
缺條目可用已存在的行星、星座、宮位基本模組組合，並標示未有專項來源，勿捏造檔案。
使用者要詳細報告時提供：行星／星座／度數／宮位／逆行表、上升與 MC、
重要相位及容許度，再按問題整合；不用流水帳替代綜合解讀。
明確區分天文位置與象徵詮釋。計算器 AGPL 授權資料保留在來源 `tools/`。
