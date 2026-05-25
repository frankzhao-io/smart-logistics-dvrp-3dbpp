# 智慧綠色物流：多車次即時動態路徑規劃與三維裝載優化系統 (SmartLogistics-DVRP-3DBPP)
## 專案開發提案與規格說明書

### 1. 專案背景與目標
本專案旨在解決現代電商物流與供應鏈管理中最核心且最具挑戰性的兩個 NP-hard 問題：**車輛路徑問題 (VRP)** 與 **三維裝載問題 (3D Bin Packing Problem, 3DBPP)**。
透過將此兩大問題深度耦合（Coupling），本系統將實現：
- **最大化裝載率**：在符合重力支撐、擺放限制等物理約束下，將包裹最優化裝入貨車。
- **最小化碳排放與成本**：規劃行駛距離最短、符合客戶配送時間窗的最優路線。
- **即時動態應變**：在車輛行駛過程中，面對突發路況（如車禍塞車、臨時增刪訂單）時，能於數秒內快速重新計算並輸出局部優化避堵路線。

---

### 2. 系統架構設計 (解耦與耦合)
本專案採用 **方案 A：C++ 運算核心 + Python 模擬與視覺化** 之混合架構，並透過 **JSON 檔案進行低耦合資料交換**。

#### 2.1 系統架構圖
```mermaid
graph TD
    subgraph 輸入數據
        A[訂單與包裹數據 JSON] --> C
        B[車輛規格與限制 JSON] --> C
    end

    subgraph C++ 3D 裝載引擎 [3DBPP Core]
        C[3D 裝載篩選與驗證器] -->|角落計算與重量約束| D{是否符合空間與載重約束?}
        D -->|是| E[合法裝載組合方案]
        D -->|否| F[排除此分配方案]
    end

    subgraph C++ 即時路徑優化引擎 [Dynamic VRPTW Core]
        E --> G[VRPTW 路徑規劃器]
        H[即時路況/動態事件 JSON] -->|動態權重改變| I[動態事件處理引擎]
        I -->|觸發局部重新優化| G
        G --> J[產出最佳化動態外送路線 JSON]
    end

    subgraph Python 輸出與視覺化 [Matplotlib & Folium]
        J --> K[Matplotlib 3D 裝載視覺化]
        J --> L[配送時間軸甘特圖]
        J --> M[Folium 地圖路徑軌跡 HTML]
    end
```

#### 2.2 設計決策說明
1.  **程式語言與架構 (方案 A + JSON 檔案交換)**：
    *   **效能優勢**：C++ 核心能精確控制記憶體、最大化 CPU Cache Line 命中率（Cache Locality），且無垃圾回收（GC）延遲，能實作百萬次搜尋的 ALNS 引擎。
    *   **低耦合、易維護**：C++ Core 與 Python 之間無須進行複雜的 bindings（如 pybind11）編譯，兩者僅透過 stdin/stdout 或 JSON 檔案進行資料交換。C++ 作為獨立 CLI 工具，具備極高的測試與移植便利性。
    *   **快速呈現**：Python 負責資料處理、時間軸模擬、Folium 地圖渲染及 Matplotlib 繪圖，大幅降低 GUI 開發成本，展現極高 CP 值。
2.  **3D 裝載物理約束 (循序漸進實作)**：
    *   **第一階段**：專注於長寬高尺寸、重量上限及基礎 X-Y-Z 空間非重疊檢驗，快速建立裝載排程的可行性骨架。
    *   **第三階段 (雙模組耦合)**：當 VRP 確定配送順序後，再加入 **LIFO (後到先裝)** 限制與重力支撐驗證，避免在第一階段因缺乏配送順序而卡死。
3.  **測試策略 (pytest 驅動)**：
    *   使用 Python 的 `pytest` 框架作為統一的測試大腦。
    *   `pytest` 除了測試 Python 模擬器本身的邏輯外，亦會調用 Subprocess 執行 C++ 編譯好的執行檔，餵入 JSON 測資，並比對輸出的 JSON 結果是否符合預期。
4.  **視覺化呈現**：
    *   **3D 裝載**：利用 Python `matplotlib` (mplot3d) 將車廂內包裹擺放的 3D 立體方塊畫出，支援滑鼠拖曳旋轉。
    *   **路徑地圖**：利用 Python `folium` (OpenStreetMap) 將座標對應到台北市地圖上，渲染出精美的動態配送路線 HTML 網頁。

---

### 3. 四階段詳細任務清單 (Todo List)

#### 第一階段：核心資料結構與 3D 裝載靜態模組
##### 任務 1.1：定義 JSON 資料契約與 C++ 基礎資料結構
*   **任務目標與實作細節**：
    *   設計 3D 裝載的輸入與輸出 JSON 格式。
    *   在 C++ 建立對應的基礎資料結構（Package, Vehicle, Placement, LoadingPlan）。
    *   使用輕量化 JSON 解析庫（如 `nlohmann/json`）編寫 C++ 的 CLI 輸入讀取與輸出寫入模組。
*   **預期產出的主要 Function 或 Class**：
    *   `struct Package` { `id`, `dx`, `dy`, `dz`, `weight` }
    *   `struct Vehicle` { `id`, `Dx`, `dy`, `Dz`, `max_weight` }
    *   `struct Position` { `x`, `y`, `z` }
    *   `struct Placement` { `package_id`, `pos`, `orient` }
    *   `struct LoadingPlan` { `vehicle_id`, `placements`, `vol_util`, `wt_util`, `placed_success` }
    *   `class JSONHandler` (包含 `parse_input(string)` 與 `serialize_output(LoadingPlan)`)
*   **對應的單元測試 (pytest) 設計**：
    *   *測試目標*：驗證 C++ 可正確解析 JSON 輸入，並在成功後輸出合法的 JSON。
    *   *測試 JSON 餵入*：
        ```json
        {
          "packages": [{"id": 1, "dx": 2, "dy": 2, "dz": 2, "weight": 5}],
          "vehicles": [{"id": "truck_1", "Dx": 3, "Dy": 3, "Dz": 3, "max_weight": 10}]
        }
        ```
    *   *預期結果*：執行檔運行成功，輸出 JSON 包含 `placed_success: true`，且包裹 1 擺放在 `(0, 0, 0)`。

##### 任務 1.2：實作角落啟發式裝載演算法 (Corner Point Heuristics)
*   **任務目標與實作細節**：
    *   實作經典的 3D Bin Packing 角落啟發式演算法。
    *   包裹依體積或重量降序排序，依次擺放。
    *   維護車廂內可用角落座標列表（初始為 `(0,0,0)`）。每擺放一個包裹，依據其長寬高生成三個新角落，並排除被覆蓋或無效的角落。
    *   嚴格驗證尺寸邊界約束、重量上限約束與空間重疊。
*   **預期產出的主要 Function 或 Class**：
    *   `class CornerPointPacker`
    *   `LoadingPlan pack(const Vehicle& vehicle, const std::vector<Package>& packages)`
*   **對應的單元測試 (pytest) 設計**：
    *   *超重測試*：餵入重 15 的包裹至限重 10 的車輛。預期輸出：包裹 `placed: false`。
    *   *超尺寸測試*：餵入 `4x4x4` 的包裹至 `3x3x3` 的車輛。預期輸出：包裹 `placed: false`。
    *   *完美塞滿測試*：餵入三個 `1x1x1` 的包裹至長寬高為 `3x1x1` 的車輛。預期輸出：三個包裹分別擺放在 `(0,0,0)`、`(1,0,0)`、`(2,0,0)`，且容積率達 100%。

---

#### 第二階段：靜態路徑規劃模組 (VRPTW 引擎)
##### 任務 2.1：定義 VRP 資料契約與路徑基礎資料結構
*   **任務目標與實作細節**：
    *   設計 VRP 的輸入/輸出 JSON 格式，包括各節點（Depot 與客戶點）的坐標、時間窗限制（e_i: 最早可配送時間, l_i: 最晚配送時間）、服務時間與包裹需求。
    *   C++ 建立路徑規劃的基礎結構，並能根據客戶點座標自動生成距離與行車時間矩陣。
*   **預期產出的主要 Function 或 Class**：
    *   `struct Location` { `id`, `x`, `y`, `ready_time`, `due_time`, `service_time`, `package_id` }
    *   `struct Route` { `vehicle_id`, `node_sequence`, `arrival_times`, `total_distance` }
    *   `class DistanceMatrix` (計算二維歐幾里得距離，並提供一維平坦化記憶體查詢以優化 Cache Line)
*   **對應的單元測試 (pytest) 設計**：
    *   *測試目標*：驗證距離矩陣計算及 JSON 欄位讀取無誤。
    *   *測試 JSON 餵入*：包含 1 個 Depot `(0,0)` 與 2 個客戶點 `(3,0)`、`(0,4)` 的座標與時間窗。
    *   *預期結果*：距離矩陣輸出中，Depot 到兩點的距離分別精確為 3.0 與 4.0，兩點間距離為 5.0。

##### 任務 2.2：實作克拉克-萊特儲蓄演算法與禁忌搜尋 (Tabu Search)
*   **任務目標與實作細節**：
    *   實作 Savings Algorithm 快速建構出初始可行解。
    *   實作禁忌搜尋法（Tabu Search）進行路徑優化。設計 Neighborhood Moves（如 2-opt、Swap、Relocate）在不同車輛路線間交換節點。
    *   加入嚴格的時間窗約束：若抵達時間早於 `ready_time`，車輛必須在該點等待；若晚於 `due_time` 則視為非法路線（或施加極大罰值以排除）。
*   **預期產出的主要 Function 或 Class**：
    *   `class VRPTWSolver`
    *   `std::vector<Route> solve(const std::vector<Location>& locations, const std::vector<Vehicle>& vehicles)`
*   **對應的單元測試 (pytest) 設計**：
    *   *時間窗等待測試*：車從 Depot `(0,0)` 出發（時間=0），行駛至 `(1,0)` 耗時 1。客戶點 `(1,0)` 的 `ready_time` 為 5。預期輸出：抵達時間為 1，開始服務時間（Departure/Service Start）為 5。
    *   *時間窗超時排除測試*：客戶點 `(1,0)` 的 `due_time` 為 0.5（出發即超時）。預期輸出：該路線被判定為無效，或求解器自動繞過或標記該點無法配送。

---

#### 第三階段：雙模組耦合與動態事件響應
##### 任務 3.1：耦合 VRP 與 3DBPP 並加入 LIFO 與重力約束
*   **任務目標與實作細節**：
    *   **雙模組耦合**：當 VRP 求解器嘗試將一個包裹分配給某輛車的某個路線位置時，即時呼叫 3DBPP 裝載模組進行驗證。
    *   **LIFO (後到先裝) 約束**：包裹擺放需滿足「後配送的包裹不能擋在先配送的包裹前面」。在此實作中，將靠近貨車後門（如 X 軸最大處）的區域定義為出口，先送達的包裹必須在其 X 座標大於後送達包裹，或者上方無阻擋，確保能直接取出。
    *   **重力支撐約束 (Gravity Support)**：包裹的底部投影面積必須有至少 60% 落在車廂地板或其他已被固定擺放的包裹頂部。
*   **預期產出的主要 Function 或 Class**：
    *   `class CoupledSolver`
    *   `bool verify_route_loading(const Route& route, const std::vector<Package>& packages, const Vehicle& vehicle)`
*   **對應的單元測試 (pytest) 設計**：
    *   *LIFO 違規測試*：
        *   路線為 Depot -> A -> B（A 先送，B 後送）。
        *   若 A 包裹被裝在最內側 `(0,0,0)`，B 包裹裝在外側 `(1,0,0)`（擋住 A 的出口）。此為合法裝載。
        *   若 A 被裝在外側 `(1,0,0)`，B 裝在內側 `(0,0,0)`。此為非法裝載（因為送 A 時需搬動 B）。
        *   餵入上述擺放方案 JSON。
        *   預期結果：前者通過，後者被 `verify_route_loading` 回傳 `false`。
    *   *重力懸空測試*：餵入一個包裹擺放在 `(0, 0, 2)`，但在 `(0, 0, 0)` 到 `(0, 0, 1.9)` 的空間中沒有任何包裹支撐。預期結果：裝載驗證回傳 `false`。

##### 任務 3.2：實作時間軸模擬器 (Simulator) 與動態事件重算引擎
*   **任務目標與實作細節**：
    *   使用 Python 實作以時間步（Time-Stepped）推進的模擬器。
    *   設計一個事件佇列（Event Queue），能在特定時間點注入動態事件（例如：車禍導致某兩點間的行車時間乘以 5 倍，或某客戶臨時取消訂單）。
    *   當事件發生時，模擬器會凍結已經送達的客戶節點與當前車輛上已裝載的包裹，將剩餘的包裹、車廂可用空間、未配送客戶及更新後的距離/時間矩陣打包成 JSON 餵給 C++ Core 進行「局部快速重算（Local Re-optimization）」，並接收新路線 JSON 更新車輛狀態。
*   **預期產出的主要 Function 或 Class**：
    *   Python `class TimeSimulator` (包含 `tick()`, `run_to_end()`)
    *   Python `class EventQueue`
    *   Python `class CppSolverBridge` (透過 Subprocess 呼叫 C++ CLI 進行即時局部重算)
*   **對應的單元測試 (pytest) 設計**：
    *   *動態避堵測試*：
        *   車輛原定路線為 Depot -> A -> B -> Depot。行駛到 A 時，突發事件注入：A 到 B 發生嚴重車禍，時間開銷大增。
        *   模擬器觸發 C++ 重算，C++ 評估新路線為 Depot -> A -> Depot，並由另一輛空車配送 B。
        *   預期結果：模擬器在事件後成功變更車輛路線，配送總成本小於強行通過堵塞路段。

---

#### 第四階段：效能優化與視覺化呈現
##### 任務 4.1：C++ 效能剖析、Cache 優化與 Solomon/BRDL 解析器
*   **任務目標與實作細節**：
    *   在 Python 實作 Solomon VRPTW 與 BRDL 3DBPP 標準標竿資料集解析器，能將學術文字檔轉換為系統輸入的標準 JSON 格式。
    *   在 C++ 進行效能優化：優化記憶體分配（減少內層迴圈 `std::vector` 的 `new`/`delete`），改用一維 flat matrix 儲存距離，以提升 CPU 快取命中率；在 ALNS 優化中使用 `std::bitset` 記錄已被造訪的節點，加速運算。
    *   確保大數據量下（100 個包裹，30 個客戶點），動態重算時間低於 500ms。
*   **預期產出的主要 Function 或 Class**：
    *   Python `class BenchmarkParser`
    *   C++ 核心代碼優化與 Profile 數據記錄。
*   **對應的單元測試 (pytest) 設計**：
    *   *基準測試 (Performance Benchmark)*：
        *   餵入標準 Solomon R101 的部分數據（例如 25 客戶點規模）JSON。
        *   預期結果：C++ 核心在 500 毫秒內給出可行路徑解，且 pytest 斷言執行時間 `duration < 0.5s`。

##### 任務 4.2：Matplotlib 3D 裝載繪圖器與 Folium 互動地圖產生器
*   **任務目標與實作細節**：
    *   **3D 裝載圖**：Python 讀取 C++ 輸出的最終 `LoadingPlan` JSON，使用 `matplotlib` (mplot3d) 繪製車廂內部。每個包裹繪製為一個帶顏色的 3D Box，並標註包裹 ID。
    *   **地圖軌跡**：Python 讀取最終 `Route` JSON。定義一個台北市中心基準經緯度（如 `25.0330, 121.5654`），將 VRP 的 X-Y 坐標依比例轉換為偏移經緯度。使用 `folium` 渲染出 OpenStreetMap 互動式地圖，畫出每輛車的彩色配送軌跡，並在客戶點上標記時間窗與狀態。
*   **預期產出的主要 Function 或 Class**：
    *   Python `def draw_3d_loading(loading_plan_json, save_path)`
    *   Python `def generate_route_map(routes_json, locations_json, save_path)`
*   **對應的單元測試 (pytest) 設計**：
    *   *視覺化輸出測試*：
        *   餵入一個標準裝載與路徑 JSON。
        *   預期結果：成功生成 `loading_truck1.png` 與 `delivery_map.html` 兩個實體檔案，且檔案大小大於 0 位元組，過程無任何例外拋出。

---

### 4. 開發實作時程與流程 (確定的敏捷步驟)
1.  **環境建立**：建立 C++ 編譯環境（CMake + 現代 C++ 20 標準）與 Python 3.10+ 的虛擬環境（安裝 `pytest`, `matplotlib`, `folium`）。
2.  **單元測試驅動**：每實作一個任務，先編寫對應的 pytest 測試 JSON，再調整 C++ / Python 代碼使其通過。
3.  **整合運行**：利用模擬器將所有模組串聯，進行最終的動態車禍與避堵功能驗證。
