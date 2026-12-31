---
name: fortune-tarot
description: 使用本地 78 張塔羅牌與六種牌陣做有抽牌紀錄的繁體中文解讀，涵蓋正逆位、牌間關係與具體問題的反思。
---

# 本地塔羅

先讀 [共用規範](../fortune-hub/references/reading-contract.md)。
repo 根目錄為本檔往上三層，所有命令從該目錄執行。
來源：`vendor/tarot-skill/`（daman-ovo-0404/tarot-skill，版本見 sources.lock.json）。

先確認問題與時間範圍，再依複雜度選牌陣：`single`、`three`、`diamond`、
`moon`、`horseshoe`、`celtic`。讀來源 `references/spreads.md` 確認位置。

```bash
python3 scripts/run.py tarot --spread three
```

不要把使用者的私密問題塞入命令；抽牌不需要問題文字。
回放需同時傳回結果的 `--seed` 與 `--time-factor`。
此來源採位置／時段加權無放回抽樣，正位機率依位置為 60% 或 70%，
不是模擬公平洗牌，不稱為每張等機率；解讀前簡短揭露。
使用者要求均勻洗牌時，不用此工具冒充，明確說明目前模式限制。

逐牌查 `references/cards.md`；多牌查 `references/card-relations.md`
及必要的 `references/combinations.md`。將韋特、托特與現代心理詮釋分開標明，
不要將不同系統的差異消除。牌的位置、正逆與鄰牌共同解讀。
先展示牌陣、牌名、正逆、seed、time_factor，再回答具體問題與可行的小步驟。
不得憑模型喜好改牌或為追求好結果重抽；只有使用者要求才重抽。
上游含開發者電腦絕對路徑與地區特定聯絡資訊，不沿用。
