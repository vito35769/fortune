# 驗證紀錄（2026-09-20）

## 環境與版本

- Linux x86_64；host Python 3.12.3、Node.js v24.15.0、npm 11.12.1。
- 占星：專案 Python 3.11.13、pyswisseph 2.10.3.2、tzdata 2026.4。
- uv 0.8.22 僅用於取得相容執行環境及安裝依賴；不是日常排盤依賴。
- JS 套件以來源 package-lock.json 固定，npm ci 停用生命周期腳本。
- Python 3.12 沒有對應 pyswisseph 官方 wheel；嘗試編譯已核對 hash 的原始碼後，
  發現本機沒有 gcc，因此採 Python 3.11 官方 wheel。原始碼建置未成功，
  不代表占星引擎未安裝；最終 wheel 安裝與下列測試全部成功。
- 安裝的兩個 runtime wheel 已用 requirements-astrology.txt 的官方 SHA-256 重新核對。

## 驗證結果

| 檢查 | 結果 |
| --- | --- |
| 3 個來源、270 檔 SHA-256 | 通過 |
| 官方 skill-installer 下載結果與 review snapshot 比對 | 270 檔相符 |
| 官方 quick_validate.py：4 個專案 skills | 全部通過 |
| unittest discover：8 項測試 | 全部通過 |
| 拒絕未允許命令與任意輸出參數 | 通過 |
| 來源被修改、額外檔案、symlink | 均被完整性檢查拒絕 |
| Tarot 相同 seed + time_factor 重播 | 完全相同，十牌陣沒有重複牌 |
| 合成台北出生資料：八字／紫微 | 取得四柱／十二宮 JSON |
| 無效日期、無效時區 | 非零退出碼 |
| 西洋本命盤 | 含上升、MC、十大星體等資料；此樣本共 11 個 placements |
| 行運、太陽返照、年度推運 | 合成目標時刻均成功，reading_type 正確 |
| Whole Sign、Placidus、Equal | 合成樣本均成功 |
| git diff --check | 通過；另檢查未追蹤的新文字檔空白與連結 |

這些測試驗證可執行性與基本結構，不是預測效度測試，
也不是與另一套天文／曆法引擎逐項交叉驗證的精度測試。

## 網路 syscall 觀測

使用 strace -f -e trace=network 觀測 wrapper 及全部子程序，輸入均為合成資料。

| 路徑 | IPv4／IPv6 socket 或連線 | 其他 |
| --- | --- | --- |
| tarot（三牌陣，seed=42，night） | 未觀測到 | Python 嘗試 AF_UNIX /var/run/nscd/socket，兩次 ENOENT |
| bazi（1990-05-15 15:00 台北） | 未觀測到 | 未觀測到 network syscalls |
| ziwei（同上） | 未觀測到 | 未觀測到 network syscalls |
| astrology（1990-05-15 15:30，Asia/Taipei，25.033/121.5654） | 未觀測到 | Python 嘗試 AF_UNIX /var/run/nscd/socket，兩次 ENOENT |

AF_UNIX 指本機 socket，不是向外部占卜或模型服務傳送資料。
本機完整 traces 在被忽略的 .cache/network-traces/；
只測試以上路徑，不將結論延伸到所有進階模式、安裝器、依賴未來版本或外部 AI 對話。
strace 是觀測工具，不會禁止網路連線。

重現一例（需要 Linux strace；只用合成資料）：

```bash
mkdir -p .cache/network-traces
strace -f -e trace=network -o .cache/network-traces/astrology.trace python3 scripts/run.py astrology --date 1990-05-15 --time 15:30 --tz Asia/Taipei --lat 25.033 --lon 121.5654
```
