---
name: fortune
description: 統合八字、紫微斗數、塔羅與西洋占星的本地運勢 skill。使用者詢問日運、週運、月運或綜合運勢時，預設提供總體、工作、財運、愛情、人際、注意事項，以及趣味幸運色與香氣；也可聚焦指定體系或主題。
---

# Fortune

整個 repository 就是此 skill 的套件；本檔是正式入口。
所有專案路徑以本檔所在目錄為根目錄，不以目前 shell 工作目錄或固定使用者路徑推測。

## Docker 計算入口

使用 Docker 部署時，所有模組的 `python3 scripts/run.py` 改用
`docker compose exec -T engine python scripts/run.py`，原參數不變。
來源存放在容器 /app/vendor，主機沒有 vendor 屬正常情況。
只在使用者要求安裝或啟動時依 [快速啟動指南](docs/quickstart.md) 操作。

## 預設流程

1. 讀取 [共用資料與解讀規範](.agents/skills/fortune-hub/references/reading-contract.md)。
2. 使用者詢問個人運勢總覽時，讀取
   [運勢輸出格式](.agents/skills/fortune-hub/references/horoscope-format.md)。
   不論有沒有個人 config，都預設列出總體、工作／學業、財運、愛情、
   人際關係、注意事項、幸運色與幸運香氣（趣味）。缺資料時標示限制，不捏造結果。
3. 依 [統合路由](.agents/skills/fortune-hub/SKILL.md) 選用內部專項模組，
   載入其規範後，用本地 scripts/run.py 執行必要計算。
   一次只讀需要的體系；不需要使用者先分別安裝或呼叫這些內部模組。
4. 結合實際工具結果與本地參考解讀，明列日期、時區、依據及資料不確定性。
   指定單項問題時只回答該項，不強制展開完整總覽。

## 個人設定與套件邊界

- data/profiles/me.json 是選用的本機個資與偏好，依明確授權使用；
  沒有 config 仍能使用本 skill，缺少排盤資料再收集必要欄位。
- 固定輸出格式是本 skill 的預設，不依賴任何特定使用者或 preferences 欄位。
  config 可覆寫偏好，當次明確要求優先。
- vendor/ 是固定版本的本地第三方來源；scripts/ 是執行與完整性檢查工具；
  .agents/skills/ 保留模組及在 repo 工作時的相容入口，不是需要獨立部署的產品。
- Git checkout 不包含個資、第三方來源或執行環境；首次使用依
  [README](README.md) 恢復來源與依賴。缺依賴要說明，不自動改用外部 API。
- 不把本地計算描述成 AI 對話完全離線，不保存報告除非使用者要求。

## 定期運勢

使用者要求排程或快取報告時，讀取 [定期運勢流程](docs/scheduled-readings.md)。
保存授權僅涵蓋使用者指定的報告；排程是否啟用以宿主工具回傳為準。
