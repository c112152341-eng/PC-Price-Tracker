# 零件簿｜電腦零件比價

依類別、品牌和型號查詢 12 款電腦零件，比較三家虛構店家的模擬報價。金額為新台幣，未含運費。

## GitHub Pages 展示

將本目錄內的檔案和 docs 資料夾放在儲存庫根目錄。在 Settings → Pages 選擇 Deploy from a branch，指定 main 和 /docs 後儲存。也可以直接開啟 docs/index.html 試用。

## Windows 本機版

在已安裝 C++ 桌面開發工具的 Visual Studio x64 開發人員命令提示字元執行 build.cmd，再執行 Parts.exe。程式會自動開啟瀏覽器。關閉伺服器視窗即可停止。

## 程式架構

- server.c 儲存零件資料，提供 GET /parts 和 GET /prices/{id}，依價格由低到高排序。
- index.html 負責選單連動、顯示報價與計算差額。
- build.cmd 編譯後執行 Parts.exe --pages，將 C 產生的查詢結果嵌入 docs/index.html。線上版在瀏覽器讀取這份快照。
- 修改 server.c 的 parts 陣列或網頁後，重新執行 build.cmd 並提交更新後的 docs/index.html。
