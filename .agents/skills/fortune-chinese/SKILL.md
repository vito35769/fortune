---
name: fortune-chinese
description: 用本地固定版本計算八字與紫微斗數，解讀四柱、五行、十神、大運、十二宮和四化；需要可確認的生日、時分與出生城市。
---

# 八字與紫微斗數

先讀 [共用規範](../fortune-hub/references/reading-contract.md)。
repo 根目錄為本檔往上三層。來源 `vendor/fortune-skill/` 是 ai-freer/fortune-skill。
用來源的本地 `references/`，不執行其原始 SKILL 指定的三命通會 Python 流程。

一次收集公曆／農曆（閏月）、日期、當地時分、出生城市及傳統排盤性別規則。
工具只接收公曆；農曆不可直接套入 `--solar`，需先取得可靠的轉換結果。
未知時辰不產生精確四柱與紫微盤，也不擅自校時。
核對城市表 `scripts/city-data.mjs`；台北可用 `台北`，其他繁體地名需確認對應。
找不到城市時明確停止，不偷偷改成北京／上海或鄰近城市。

以下是合成資料示例，執行時替換成已確認輸入：

```bash
python3 scripts/run.py bazi --solar 1990-05-15 --hour 15 --minute 30 --gender male --birthplace 台北
python3 scripts/run.py ziwei --solar 1990-05-15 --hour 15 --minute 30 --gender male --birthplace 台北
```

八字：依序讀來源 `references/bazi-guide.md`、`classical-texts.md`；
需要時補 `wuxing-tables.md`、`dayun-rules.md`、`shichen-table.md`。
依实际日主／月令／藏干／十神／生剋及大運流年解讀，勿把五行計數等同吉凶機率。
紫微：讀 `references/ziwei-guide.md`，使用十二宮、命身宮、星曜、廟旺、四化及三方四正。

時間限制：上游把經度差校正稱為「真太陽時」，目前實作只有經度差與夏令時處理，
未看到均時差（equation of time）項；不能宣稱完整視太陽時計算精度。
時辰／節氣邊界附近應揭露敏感性並暫緩精確判斷。保留工具的時間校正與警告欄位。

原始 `vendor/bazi/` 含導流／短網址、未明授權資料與 shell 拼接指令；
本地入口不呼叫它，也不呼叫 `bazi-classic.py`、合參或自動報告流程。
因此不宣稱已啟用原版全部三引擎功能。使用者要求該部分時說明限制。
