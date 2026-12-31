# Skill 搜尋與選型（2026-09-20）

搜尋包含使用者指定 repo，以及 tarot / SKILL.md / natal chart / ascendant /
Mercury / local calculator 等關鍵字。已選來源的精確 commit 與逐檔雜湊見
[sources.lock.json](../sources.lock.json)；其餘只有入口與文件篩選，未做完整程式審查。

| 候選 | 深度／特點 | 決定 |
| --- | --- | --- |
| [ai-freer/fortune-skill](https://github.com/ai-freer/fortune-skill) | 八字、紫微、時間校正、古籍解讀 | 下載；只啟用 JS 八字／紫微；舊 Python 路徑排除 |
| [daman-ovo-0404/tarot-skill](https://github.com/daman-ovo-0404/tarot-skill) | 78 牌完整牌義、6 牌陣、正逆位、元素與牌間關係 | 下載；本地 Python 標準函式庫，明示加權抽樣 |
| [wvanderen/astrology-skill](https://github.com/wvanderen/astrology-skill) | 138 份本地參考、十星體、十二宮、相位、宮主、尊貴、行運；可本地計算 | 下載；首選深度占星來源 |
| [aryaminus/astro](https://github.com/aryaminus/astro/blob/main/skills/astrology/SKILL.md) | 西洋／印度／八字，進階點位與多種分析模式 | 未啟用：SKILL 有雲端 MCP／REST fallback，可把出生資料 POST 到第三方 |
| [dynamicsAlex/astro-natal-chart](https://github.com/dynamicsAlex/astro-natal-chart/blob/main/SKILL.md) | Swiss Ephemeris 與星盤圖像 | 未啟用：入口描述附帶 Windows 原生二進位，增加審查範圍 |
| [nutdnuy/astrology-skills](https://github.com/nutdnuy/astrology-skills) | 西洋、印度、泰國、八字、塔羅、數字命理反思套件 | 備選；本輪選更詳細的專項與確定性計算入口 |
| [dajiaohuang/divination-skills](https://github.com/dajiaohuang/divination-skills) | 塔羅、六爻、奇門、紫微、印度占星等大量體系 | 備選；範圍大，未下載執行，不能宣稱已安全審查 |
| [astro-api/astroapi-skill](https://github.com/astro-api/astroapi-skill) | 多種占卜 API | 未啟用：產品定位需要外部 API，不符合本輪本地處理偏好 |

## 詳細占星的實際能力邊界

已選來源提供太陽至冥王星的行星模組、十二星座與十二宮基礎模組，
再以相位、宮主、晝夜盤、尊貴／失勢、逆行、燃燒等條件組合。
不是單純輸入生日就吐一段太陽星座運勢。
上升、MC、宮位需可靠時刻與地點；水星等實際星位需計算結果。
特定行星×星座或行星×宮位專篇仍不齊全，skill 會揭露而不假裝全部都有。

CLI 本命／行運／太陽返照／年度推運使用本地 Moshier 星曆。
合盤等可解讀既有結構化資料，但本地 wrapper 不自動生成跨盤相位，
也不提供付費網站、會員或線上 geocoder 連結作為必要步驟。
