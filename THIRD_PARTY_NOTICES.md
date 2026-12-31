# 第三方來源與使用範圍

Fortune 的閱讀介面、報告儲存與本機命令入口由本專案維護。抽牌與排盤使用下列獨立專案。感謝原作者公開作品，請保留各來源的著作權聲明與授權文件。

| 來源與固定版本 | 用途 | 上游標示 |
| --- | --- | --- |
| [ai-freer/fortune-skill · ea67665e](https://github.com/ai-freer/fortune-skill/tree/ea67665e8eb96be8125cd8d5c41d11774fedec91) | 八字、紫微斗數 | PolyForm Noncommercial 1.0.0，限非商業用途。內含第三方材料須分別確認 |
| [daman-ovo-0404/tarot-skill · a9f59f02](https://github.com/daman-ovo-0404/tarot-skill/tree/a9f59f02b3df8a539e9ec618fb4757d481443803) | 塔羅 | README 標示 MIT，該版本未附獨立 LICENSE。重發前請確認授權及署名 |
| [wvanderen/astrology-skill · a9339b3c](https://github.com/wvanderen/astrology-skill/tree/a9339b3c7151313530aa5002572c6612a2cfd59f) | 西洋占星 | 根目錄 MIT，tools/ 計算器另採 AGPL-3.0，請一併閱讀 tools/NOTICE.md |

## 如何核對

[sources.lock.json](sources.lock.json) 記錄各專案的完整提交識別碼與檔案雜湊。下載後的原始快照留在本機 `vendor/`，不納入本專案 Git。可執行 `python3 scripts/audit.py --check` 比對內容。詳見[安全審查](docs/security-review.md)。

上表只說明固定版本的授權範圍。本專案尚未為自行維護的部分指定公開授權。若要重發、修改或商用，請先確認所需權利，尤其留意額外下載的依賴與素材。


公開分享包不附三套上游快照。安裝時若占星原站回傳 404，下載器會嘗試[同一提交的鏡像](https://github.com/liulitantai-wq/astrology-skill/tree/a9339b3c7151313530aa5002572c6612a2cfd59f)，仍須通過相同的檔案驗證。Docker 展示映像只提供閱讀介面與報告服務。
