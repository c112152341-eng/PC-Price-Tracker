# 零件簿｜原價屋、欣亞比價

[開啟網站](https://c112152341-eng.github.io/PC-Price-Tracker/)

refresh.py 使用 Python 3.10+、curl 讀取原價屋公開估價頁與欣亞估價搜尋結果。依原價屋品名及欣亞商品編號配對，核對散熱片、包裝與型號。價格未含運費，不計搭購折扣。清單只顯示本次兩店皆有配對的品項，並非庫存保證。

GitHub Actions 於台灣時間 08:23、14:23、20:23 排程，也可從 Actions → Update PC prices → Run workflow 執行。排程可能延遲。公開站使用最近成功部署的成品，資料來源錯誤或不足六款時中止發布。docs/index.html 是手動產生的快照，排程直接部署成品。更換品項請調整 catalog 並驗證兩店規格。

在本機執行 python refresh.py 後開啟 docs/index.html 即可查看更新。Windows 的 build.cmd 會以 Visual Studio 編譯 server.c 並更新展示頁。Parts.exe 保留原始 C 後端模擬資料，供離線教學使用。
