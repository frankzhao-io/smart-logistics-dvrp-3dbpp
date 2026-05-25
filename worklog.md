# 智慧綠色物流：多車次即時動態路徑規劃與三維裝載優化系統 (SmartLogistics-DVRP-3DBPP)
## 專案開發日誌與進度紀錄 (worklog.md)

本檔案用於詳實記錄本專案自啟動以來的每一步開發軌跡、實作細節以及驗證成果，確保專案進度可被精確追蹤與稽核。

---

### 📅 歷史步驟與進度紀錄

#### 1. 需求分析與規格定案 (2026-05-25 12:35)
*   **任務內容**：閱讀並透徹分析動態 VRP 與 3D Bin Packing 耦合的專案痛點（NP-hard、物聯約束、即時重算）。
*   **產出檔案**：建立專案開發提案與規格說明書 [docs/proposal.md](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/docs/proposal.md)，規劃四大實作階段。
*   **關鍵決策**：確定採用「**方案 A：C++ 獨立計算 CLI + Python 模擬與視覺化**」架構，以 **JSON 檔案進行低耦合 stdin/stdout 交換**，最大化開發彈性與執行效能。

#### 2. 第一階段：核心資料結構與 3D 裝載靜態模組 (2026-05-25 12:43)
*   **任務內容**：
    *   定義 C++ 核心資料結構 [core/include/Common.hpp](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/core/include/Common.hpp)。
    *   引入 `nlohmann/json` 輕量標頭檔 [core/include/json.hpp](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/core/include/json.hpp) 進行 CLI 輸入解析。
    *   實作 3D 裝載角落啟發式演算法（Corner Point Heuristics）[core/src/Packager.cpp](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/core/src/Packager.cpp)，支援多朝向自動旋轉、邊界與載重防線。
    *   實作 pytest 裝載測試 [tests/test_phase1.py](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/tests/test_phase1.py)。
*   **驗證結果**：通過超重攔截、超大排除與完美填充單元測試。
*   **Git 提交**：執行 Commit `feat: 完成第一階段 - 核心資料結構與 3D 裝載靜態模組...`。

#### 3. 第二階段：靜態路徑規劃模組 (VRPTW 引擎) (2026-05-25 12:45)
*   **任務內容**：
    *   擴充 VRPTW 地點與路線結構。實作距離矩陣的**一維連續平坦化快取查詢（Cache Locality 優化）**。
    *   在 [core/src/Router.cpp](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/core/src/Router.cpp) 實作 Clarke-Wright Savings 儲蓄演算法建構初始路線。
    *   實作局部搜尋最佳化（Relocate 與 Swap 算子），以 Tabu Search 邏輯調整車次並校驗硬性時間窗。
    *   實作 pytest 路徑測試 [tests/test_phase2.py](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/tests/test_phase2.py)。
*   **驗證結果**：通過早到等待時間、超時判定、載重過載自動拆分車次測試。
*   **Git 提交**：執行 Commit `feat: 完成第二階段 - 靜態路徑規劃模組 (VRPTW 引擎)...`。

#### 4. 第三階段：雙模組耦合與動態事件響應 (2026-05-25 12:47)
*   **任務內容**：
    *   在 C++ 評估路徑時直接嵌入 3D 裝載查驗。
    *   實作 **LIFO (後到先裝) 約束**（確保後續卸貨無阻礙）與 **重力支撐約束**（Z > 0 需滿足 60% 底部支撐面）[core/src/Packager.cpp](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/core/src/Packager.cpp)。
    *   使用 Python 實作時間步推進模擬器與動態事件佇列 [simulator/main_sim.py](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/simulator/main_sim.py)。
    *   實作 Subprocess 通訊橋接與剩餘 unvisited 節點局部 re-optimization 重算避堵邏輯。
    *   實作 pytest 整合測試 [tests/test_phase3.py](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/tests/test_phase3.py)。
*   **驗證結果**：通過 LIFO 違規拒絕合併、懸空物件排除與車禍後自動動態 re-route 等高難度整合測試。
*   **Git 提交**：執行 Commit `feat: 完成第三階段 - 雙模組耦合與動態事件響應...`。

#### 5. 第四階段：效能優化與視覺化呈現 (2026-05-25 12:51)
*   **任務內容**：
    *   實作 Solomon VRPTW 標準測資解析器 [simulator/benchmark_parser.py](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/simulator/benchmark_parser.py)。
    *   實作 `matplotlib` (mplot3d) 車廂裝載有色三維立體圖繪製 [visualization/draw_3d_box.py](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/visualization/draw_3d_box.py)。
    *   實作 `folium` (OpenStreetMap) 台北市經緯度互動式配送路徑地圖渲染 [visualization/draw_gantt.py](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/visualization/draw_gantt.py)。
    *   實作時間 profile 與 Solomon 測資性能測試 [tests/test_phase4.py](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/tests/test_phase4.py)。
*   **驗證結果**：C++ 求解時間控制在 **~2.8 毫秒** (極速性能)，視覺化 PNG 及 HTML 檔案產出且大於 0 位元組。
*   **Git 提交**：執行 Commit `feat: 完成第四階段 - 效能優化與視覺化呈現...`。

#### 6. 專案導覽檔與端到端示範 (2026-05-25 12:53 - 12:56)
*   **任務內容**：
    *   建立 CodeGraph 專案導覽與知識圖譜 [CONTEXT.md](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/CONTEXT.md)，明確記錄 API 欄位型態、拓撲及職責。
    *   撰寫整合測試 Demo [run_demo.py](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/run_demo.py) 並實際跑出 3D 裝載圖 [docs/loading_truck_1.png](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/docs/loading_truck_1.png) 與路徑地圖 [docs/delivery_map.html](file:///d:/0_code/_SmartLogistics-DVRP-3DBPP/docs/delivery_map.html)。
*   **驗證結果**：11 項 pytest 測試 100% 成功通過。
*   **Git 提交**：執行 Commit `docs: 建立 CONTEXT.md...` 與 `feat: 建立 run_demo.py...`。

---

### 📈 當前專案狀態與進度表

| 開發階段 | 任務名稱 | 狀態 | 核心模組 | 驗證測試 |
| :--- | :--- | :---: | :--- | :--- |
| **第一階段** | 核心資料結構與 3D 裝載靜態模組 | **100% 已完成** | `Common.hpp`, `Packager.cpp` | `tests/test_phase1.py` |
| **第二階段** | 靜態路徑規劃模組 (VRPTW 引擎) | **100% 已完成** | `Router.cpp` | `tests/test_phase2.py` |
| **第三階段** | 雙模組耦合與動態事件響應 | **100% 已完成** | `main_sim.py`, C++ 耦合器 | `tests/test_phase3.py` |
| **第四階段** | 效能優化與視覺化呈現 | **100% 已完成** | `draw_3d_box.py`, `draw_gantt.py`, `benchmark_parser.py` | `tests/test_phase4.py` |

---

### 🛠️ 下一步開發方向 (魔鬼細節精雕細琢)

由於我們已經以極高的效率在前期開發中將 **選項 A (Common.hpp 快取扁平化陣列與完整 JSON 解析)** 與 **選項 B (pytest 邊界測試驅動)** 徹底實作完畢並完美通過，接下來我們可以針對專案進行更深度的**地毯式精雕細琢**。

請您選擇以下我們最合適的下一步深入方向：

*   **選項 C (學術/演算法硬核精雕)**：
    *   在 C++ 路由引擎中引入更進階的 **ALNS（自適應大鄰域搜尋，Adaptive Large Neighborhood Search）**，加入多種 Destroy（如隨機拔點、Shaw 相似度拔點）與 Repair（如最鄰近插值、Regret 差值插值）算子，使路徑優化在大規模測資下具備頂尖的學術收斂度。
*   **選項 D (工程實務硬核精雕)**：
    *   擴充 Python 模擬器，支援**隨機多樣的即時動態事件注入器**（如在模擬途中「隨機發生多次車禍」、「客戶突然取消訂單」、「臨時插入急件訂單」），並展示多輛物流車在 Folium 地圖上動態重新繞路、協同避堵的完整閉環影片/HTML。
