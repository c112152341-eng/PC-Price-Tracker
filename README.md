# 零件簿｜原價屋 × 欣亞

[開啟比價網站](https://c112152341-eng.github.io/PC-Price-Tracker/) · [查看更新狀態](https://github.com/c112152341-eng/PC-Price-Tracker/actions/workflows/prices.yml)

用關鍵字搜尋兩店品名，或依類別、品牌及型號篩選。點「只看兩店都有」可查看自動配對結果，點商品名稱可核對兩店規格。單店列表示尚未配對，另一家可能使用不同名稱。價格未含運費，實際購買條件請核對店家。

## 資料來源與限制

refresh.py 以 Python 3.10+ 和 curl 讀取原價屋公開估價表和欣亞分類查詢，涵蓋 GROUPS 中的 25 個硬體與周邊分類。新商品隨分類更新。排除未標價、部分限定搭購、整機與軟體等項目。品牌、版本、容量與包裝的命名可能不同，配對可能遺漏或誤判。遇到同一識別碼有多筆候選時，分開列出。

## 更新與執行

GitHub Actions 依台灣時間 08:23、14:23、20:23 排程，也可在 Update PC prices 點 Run workflow。每次從 catalog.html 產生 docs/index.html 並直接部署到 Pages。抓取失敗、商品少於 2,000 列或配對少於 40 組時中止部署。儲存庫內的 docs/index.html 為早期快照，最新版本請看公開網站。

本機執行 python refresh.py 後開啟 docs/index.html。Windows 的 build.cmd 另可編譯 server.c，Parts.exe 搭配 index.html 提供原始 C 語言模擬資料示範。
