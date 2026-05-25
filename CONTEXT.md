# 智慧綠色物流：多車次即時動態路徑規劃與三維裝載優化系統 (SmartLogistics-DVRP-3DBPP)
## 專案導覽與知識圖譜 (CONTEXT.md)

本檔案為本專案的 **Knowledge Graph（知識圖譜）與 CodeGraph 導覽檔**。在每次進行對話或功能更新前，請先閱讀此檔案，以快速掌握整個專案的架構拓撲、API 資料交換契約、以及類別與函數索引，從而最小化 Token 消耗並確保代碼庫的完整度。

---

### 1. 專案架構與依賴關係 (Mermaid Topology)

```mermaid
graph TD
    subgraph Python_Layer [Python 模擬、測試與視覺化層]
        A[simulator/main_sim.py] -->|1. 時間步推進與事件監聽| B(simulator/event_injector)
        A -->|2. 打包子問題 JSON| C[input.json]
        D[output.json] -->|3. 反序列化並更新狀態| A
        E[tests/test_*.py] -->| pytest 驅動測試| A
        A -->|4. 輸出最終方案 JSON| F[visualization/draw_3d_box.py]
        A -->|4. 輸出最終方案 JSON| G[visualization/draw_gantt.py]
        H[simulator/benchmark_parser.py] -->|解析 Solomon 測資| A
    end

    subgraph I_O_Bridge [資料交換橋樑 - Subprocess CLI]
        C -->|stdin 管道傳輸| I[./bin/SmartLogisticsCore.exe]
        I -->|stdout 管道傳輸| D
    end

    subgraph CPP_Core [C++ 高效能運算核心引擎]
        I -->|解析與反序列化| J[core/include/Common.hpp: Data Structs]
        J -->|調用求解| K[core/src/Packager.cpp: 3DBPP]
        J -->|調用求解| L[core/src/Router.cpp: VRPTW]
        L -->|路徑評估時呼叫| K
        K -->|回傳 LIFO/重力 3D 可行性| L
    end
```

---

### 2. 資料交換契約 (JSON Schema Contract)

C++ 核心作為獨立 CLI 執行檔，接收 stdin 傳入的 `input.json`，並從 stdout 輸出 `output.json`。

#### 2.1 輸入規格 (input.json)

##### A. 靜態 3D 裝載模式 (`"mode": "pack"`)
```json
{
  "mode": "pack",
  "vehicles": [
    {
      "id": "string (車輛識別碼)",
      "Dx": "double (車廂長度 X)",
      "Dy": "double (車廂寬度 Y)",
      "Dz": "double (車廂高度 Z)",
      "max_weight": "double (車載重量上限)"
    }
  ],
  "packages": [
    {
      "id": "int (包裹識別碼)",
      "dx": "double (包裹長度 x)",
      "dy": "double (包裹寬度 y)",
      "dz": "double (包裹高度 z)",
      "weight": "double (包裹重量)"
    }
  ]
}
```

##### B. 動態路徑規劃與裝載耦合模式 (`"mode": "route"`)
```json
{
  "mode": "route",
  "locations": [
    {
      "id": "int (節點 ID，0 必為 Depot 配送中心)",
      "x": "double (X 座標)",
      "y": "double (Y 座標)",
      "ready_time": "double (最早可配送時間)",
      "due_time": "double (最晚配送時間)",
      "service_time": "double (服務所需裝卸時間)",
      "package_ids": "array of int (此客戶點分配到的包裹 ID 列表)"
    }
  ],
  "vehicles": [
    {
      "id": "string (車輛 ID)",
      "Dx": "double (車廂長)",
      "Dy": "double (車廂寬)",
      "Dz": "double (車廂高)",
      "max_weight": "double (最大載重)"
    }
  ],
  "packages": [
    {
      "id": "int (包裹 ID)",
      "dx": "double (長)",
      "dy": "double (寬)",
      "dz": "double (高)",
      "weight": "double (重量)"
    }
  ]
}
```

---

#### 2.2 輸出規格 (output.json)

##### A. 靜態裝載模式回傳
```json
{
  "vehicle_id": "string",
  "placed_success": "bool (是否所有包裹皆成功裝載)",
  "vol_utilization": "double (容積利用率 0~100%)",
  "weight_utilization": "double (載重利用率 0~100%)",
  "placements": [
    {
      "package_id": "int",
      "pos": { "x": "double", "y": "double", "z": "double (擺放角落座標)" },
      "dx": "double (擺放長度，隨旋轉而變)",
      "dy": "double (擺放寬度)",
      "dz": "double (擺放高度)",
      "orient": "int (旋轉方向索引 0~5)"
    }
  ]
}
```

##### B. 路徑規劃模式回傳
```json
{
  "routes": [
    {
      "vehicle_id": "string",
      "node_sequence": "array of int (路線順序，如 [0, 2, 1, 0])",
      "arrival_times": "array of double (抵達各節點的時間)",
      "departure_times": "array of double (離開各節點的時間，包含等待與服務時間)",
      "total_distance": "double (此路線總行駛距離)",
      "total_weight": "double (此路線總裝載包裹重量)",
      "valid": "bool (該路線是否符合所有時間窗、載重與 3D 裝載 LIFO/重力約束)"
    }
  ]
}
```

---

### 3. 類別與函數索引 (Codebase Index)

#### 3.1 C++ 核心類別與方法
##### `CornerPointPacker` (`core/include/Packager.hpp`)
*   `pack(vehicle, packages)`:
    *   *職責*：執行 Corner Point Heuristic 裝載演算法，進行體積/重量降序擺放並回傳靜態裝載方案。
*   `pack_coupled(vehicle, packages, delivery_sequence, locations)`:
    *   *職責*：在與 VRP 耦合時調用。除了基礎空間重疊，更導入 **LIFO (後到先裝) 約束**與 **重力支撐 (>= 60% 底部投影面積支持)** 校驗。
*   `check_lifo_constraint(new_box, placed_boxes, delivery_order)`:
    *   *職責*：驗證先配送的包裹在 X 軸出貨路徑上（朝向 $X=D_x$ 出口）不被後配送的包裹阻擋。
*   `check_gravity_support(new_box, placed_boxes)`:
    *   *職責*：驗證擺放在 Z > 0 空間的包裹是否由下方已有箱子提供足夠的接觸支撐面。

##### `DistanceMatrix` (`core/include/Router.hpp`)
*   `initialize(locations)`:
    *   *職責*：依據節點座標計算歐氏距離，並將結果儲存於一維平坦化陣列中（扁平化快取優化）。
*   `get_distance(from, to)`:
    *   *職責*：以 $O(1)$ 時間複雜度與極高 CPU Cache Line 命中率讀取兩點間行車距離。

##### `VRPTWSolver` (`core/include/Router.hpp`)
*   `solve(locations, vehicles, packages)`:
    *   *職責*：預設調用自適應大鄰域搜尋 (ALNS) 求解引擎，進行 150 次迭代優化。
*   `solve_alns(locations, vehicles, packages, max_iterations)`:
    *   *職責*：執行 ALNS 元啟發式演算法，利用輪盤法自適應選取 Destroy 與 Repair 算子進行迭代優化，並動態調校算子權重與退火接受機制。
*   `random_destroy(sequences, num_to_remove)` / `worst_cost_destroy(...)`:
    *   *職責*：ALNS 破壞算子，隨機或以最高成本開銷移除部分客戶節點以擴充搜尋空間。
*   `greedy_repair(...)` / `regret_repair(...)`:
    *   *職責*：ALNS 修復算子，以最省距離開銷（Greedy）或最大機會成本差值（Regret）將移除節點重新插值回有效路線中。
*   `evaluate_route(seq, vehicle_id, vehicle, locations, packages, dist_matrix)`:
    *   *職責*：評估單一配送順序的合法性，精確計算等待時間、超時懲罰、載重累積以及 3D 裝載 LIFO/重力約束。

---

#### 3.2 Python 模擬器與工具類別
##### `TimeSimulator` (`simulator/main_sim.py`)
*   `initialize_simulation()`: 呼叫 C++ Core 取得初始靜態路徑並初始化車輛位置與狀態，並備份原始計畫路線。
*   `step(dt)`: 推進模擬時間，在時間點觸發動態路況事件，調用車輛前進與客戶裝卸服務。
*   `add_event(event)`: 將動態事件（TRAFFIC_JAM、ORDER_CANCEL、RUSH_ORDER）加入時間軸佇列中。
*   `trigger_reoptimization(vehicle_id)`: 當發生塞車事件時，將剩餘未造訪點的全球 ID 對應成局部順序 ID 送至 C++ 核心重算避堵路徑，並回傳重對照之最優路線。
*   `insert_rush_order(new_node_id)`: 當突發急件插入時，對所有行進中車輛進行 sub-problem 協同插單估算，將其排定至距離增長最低且 3D 裝載可行的最優車輛與路徑中。
*   `recalculate_route_times(vehicle_id, sequence)`: 在發生事件或路線變更後，基於最新的路況權重重新校驗並計算整條路線的時間軸。

##### `Event` (`simulator/event_injector.py`)
*   *職責*：設計 Event 結構，支援 `TRAFFIC_JAM`（路段權重加倍）、`ORDER_CANCEL`（取消節點）與 `RUSH_ORDER`（新插入急件與包裹）。

##### `BenchmarkParser` (`simulator/benchmark_parser.py`)
*   `parse_solomon(file_path, max_customers)`: 解析標準 Solomon VRPTW 文字格式標竿資料，自動生成座標與時間窗，並將 node demand 自動轉化為對應重量與體積的 Package 物件。

##### `draw_3d_loading(plan, vehicle, save_path)` (`visualization/draw_3d_box.py`)
*   *職責*：使用 `matplotlib` (mplot3d) 繪製車廂內包裹擺放的 3D 有色方塊圖並標註 ID，保存為 PNG 檔案。

##### `generate_route_map(routes, locations, save_path, original_routes=None)` (`visualization/draw_gantt.py`)
*   *職責*：使用 `folium` 渲染台北市 OpenStreetMap。若提供 `original_routes`，則會在同張地圖上同時以「灰色虛線」與「彩色實線」對比呈現出**事件前原訂路線**與**動態避堵後新路線**的軌跡。

##### `run_all.bat` / `run_all.sh` (專案根目錄)
*   *職責*：生產級一鍵啟動腳本。自動偵測 CMake/GCC/Clang 編譯並優化建構 C++ Core，啟動虛擬環境執行 13 項 pytest 自動化測試，最後運行離散時間動態模擬示範，生成裝載圖與台北市互動軌跡網頁。

---

### 4. 未來的合作規範

> [!IMPORTANT]
> - **介面一致性**：若未來因為新功能需求，修改了 `Common.hpp` 的 Class/Struct 欄位，或者調整了 JSON 資料契約（例如在 input.json 加入了 `mode: "new_feature"`），**必須同步更新此檔案的 JSON Schema**。
> - **函數簽名變更**：如果修改了 C++ 核心方法的參數（例如調整 `pack_coupled` 的引數），也必須在此導覽檔中同步更新函數索引。
> - **階段成果登記**：本檔案應始終反映當前最新的穩定版本。任何開發階段的新成果應在驗證無誤並提交 git 後更新於本檔案中。

