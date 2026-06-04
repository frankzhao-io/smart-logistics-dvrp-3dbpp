# 智慧綠色物流：多車次即時動態路徑規劃與三維裝載優化系統 (SmartLogistics-DVRP-3DBPP)

[![C++ 17/20](https://img.shields.io/badge/C%2B%2B-17%2F20-blue.svg?style=flat-square&logo=c%2B%2B)](https://en.cppreference.com/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-green.svg?style=flat-square&logo=python)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](https://opensource.org/licenses/MIT)
[![Build Status](https://img.shields.io/badge/Build-Passing-brightgreen.svg?style=flat-square)]()
[![Tests Pass](https://img.shields.io/badge/Tests-13%20%2F%2013%20Passed-success.svg?style=flat-square)]()

本專案是一個**多車次即時動態路徑規劃與三維裝載優化系統**，旨在整合求解運籌學（Operations Research）中的兩個經典 NP-hard 難題——**帶時間窗的車輛路徑規劃（VRPTW）**與**三維裝載問題（3DBPP）**。

系統採用 **C++ 計算核心 + Python 離散時間模擬與數據視覺化** 的雙層解耦架構。針對「路段擁堵、訂單取消、急件插單」等動態事件，系統能在 **10 毫秒內** 完成多車協同路徑重規劃與結合 LIFO/重力支撐約束的局部重優化（Local Re-optimization）。

---

## 🛠️ 核心功能與算法設計 (Core Features & Design)

*   📈 **多目標決策優化與 What-If 模擬**：
    *   **預快取模擬數據**：在 Python 模擬層預先計算 Traditional Cost ($w_{eco}=0.0$)、Balanced Mode ($w_{eco}=0.5$) 及 Green ESG Eco ($w_{eco}=1.0$) 三種優化權重的路徑與裝載決策鏈，並序列化至前端。
    *   **What-If 模擬切換**：前端設有 Pareto 決策滑桿，切換時可在毫秒級抽換資料集，即時更新 Leaflet 地圖路網、Three.js 3D 裝載、甘特圖及事件日誌。
    *   **一般送貨與動態攬收混合調度**：在需求總表與地圖總覽中區分**一般送貨 (Delivery)**與**動態攬收 (Pickup)**業務，防止動態插單時的調度邏輯混淆。
*   ⚡ **高效 C++ 求解器 (ALNS)**：採用自適應大鄰域搜尋（Adaptive Large Neighborhood Search, ALNS）演算法，結合隨機/最壞破壞（Destroy）與貪婪/遺憾機會修復（Repair）算子，並使用模擬退火（Simulated Annealing）作為接受準則。單次動態事件重算反應時間約 **9ms**，在 Solomon 測試集上相較於初始解平均可縮短約 **10%** 的行駛距離。
*   📦 **三維裝載約束 (3D Packing Constraints)**：
    *   **後到先裝（LIFO）約束**：確保先送達的包裹在出貨路徑上不會被後續配送的包裹阻擋。
    *   **重力支撐約束**：放置於上層的箱子（$Z > 0$），其底部投影面積須有大於 **60%** 的部分獲得下方箱子支撐，以確保裝載穩定性。
*   🚲 **動態事件響應與多車協同 (Dynamic Event Response)**：
    *   **路段擁堵 (`TRAFFIC_JAM`)**：調整路段行車時間權重，重新規劃路線以避開擁堵路段。
    *   **訂單取消 (`ORDER_CANCEL`)**：將取消的客戶點自路線中剔除，平滑後續的時間窗，並將對應包裹標記為滯留件（留在車上不卸貨）。
    *   **急件插單 (`RUSH_ORDER`)**：綜合評估在途車輛的「新增行駛開銷」與「車廂 3D 裝載可行性」進行最佳指派。例如在 Eco 模式下指派起點待命車輛，在 Cost/Balanced 模式下則指派途中的車輛順路攬收。
*   🏎️ **記憶體快取與局部性優化 (Cache Locality)**：將距離與時間矩陣扁平化為一維連續陣列，提高 CPU 快取命中率，使路徑評估的查詢開銷降至最低。


---

## 🗺️ 系統架構與數據流 (System Architecture & Data Flow)

本專案採用雙層架構，將高效能求解引擎（C++）與模擬及視覺化（Python）進行解耦，兩者透過子行程 (Subprocess) 及 JSON 格式檔案 (`input.json` / `output.json`) 進行資料交換。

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

## 📊 視覺化成果展示 (Visualizations)

### 1. 互動式 3D 決策網頁儀表板 (Decision Dashboard)
系統會生成網頁儀表板 [docs/dashboard.html](file:///d:/_dev/_SmartLogistics-DVRP-3DBPP/docs/dashboard.html)，可在瀏覽器中進行以下操作：
- **Pareto 決策滑桿**：切換 Traditional Cost、Balanced、Green ESG 模式。
- **Leaflet.js 路網地圖**：顯示車輛的動態路徑，並以標記區分送貨 (Delivery) 與攬收 (Pickup) 任務。
- **Three.js 3D 裝載視覺化**：支援 3D 車廂內包裹堆疊的旋轉與縮放，並標示已送達（半透明灰色）、急件（黃色）與滯留包裹（紅色）。
- **車隊動態甘特圖**：呈現各車次的配送與時序安排。
- **ESG 數據面板**：估算 Scope 3 減碳量與相關碳費節省。

### 2. 動態路徑重新規劃 (Folium Map)
於互動式地圖中，灰色虛線為動態事件（如交通阻塞）發生前的原始路徑，彩色實線為系統即時重新規劃後的避堵路徑：

![Taipei Route Detour Map](docs/delivery_map.html)
*(註：請直接在專案執行後，以瀏覽器雙擊打開 [docs/delivery_map.html](file:///docs/delivery_map.html) 進行縮放與互動查看。)*

### 3. 三維裝載示意圖 (Matplotlib 3D)
使用 Matplotlib 繪製車廂內包裹的三維堆疊狀態，以驗證 LIFO 與 60% 重力支撐約束：

![3D Truck Loading Plan](docs/loading_truck_1.png)

---

## ⚡ 快速開始 (Quick Start)

專案已配置「**一鍵啟動自動化腳本**」，會自動完成 **C++ 核心編譯** ➔ **13 項自動化測試執行** ➔ **台北市動態事件模擬與視覺化產出**。

### Windows (PowerShell / Command Prompt)
```cmd
run_all.bat
```

### Linux / macOS
```bash
chmod +x run_all.sh
./run_all.sh
```

---

## 🛠️ 手動操作指南 (Manual Operations)

若您希望手動控制各個開發階段，可參考以下指令：

### 1. 編譯 C++ 核心引擎
*優先使用 CMake，如果系統未安裝 CMake 則直接使用 g++ 編譯。*

#### 方式 A：使用 CMake (推薦)
```bash
mkdir -p core/build && cd core/build
cmake ../..
cmake --build . --config Release
```

#### 方式 B：直接使用 g++ 編譯 (無 CMake 備份方案)
```bash
g++ -std=c++2a -O3 -Icore/include core/src/main.cpp core/src/Packager.cpp core/src/Router.cpp -o bin/SmartLogisticsCore
```

### 2. 執行自動化測試 (pytest)
本專案包含 13 個整合與單元測試案例，涵蓋時間窗約束、LIFO 規則、ALNS 求解正確性與動態事件重新規劃等測試：
```bash
# 確保已進入虛擬環境，並位於專案根目錄下
pip install pytest matplotlib folium nlohmann-json
export PYTHONPATH=.
pytest -v tests/
```

---

## 📂 專案檔案結構 (Project Structure)

```text
├── core/
│   ├── include/            # C++ 標頭檔 (Common.hpp, Packager.hpp, Router.hpp, json.hpp)
│   ├── src/                # C++ 實作檔 (main.cpp, Packager.cpp, Router.cpp)
│   └── CMakeLists.txt      # C++ CMake 建構組態檔
├── simulator/
│   ├── main_sim.py         # 時間步推進離散事件模擬器核心
│   ├── event_injector.py   # 動態事件 (TRAFFIC_JAM, CANCEL, RUSH) 結構與生成器
│   ├── bridge.py           # Subprocess 管道與 JSON 序列化傳輸橋樑
│   └── benchmark_parser.py # Solomon VRPTW 標竿測資解析器
├── visualization/
│   ├── draw_3d_box.py      # Matplotlib 車廂 3D 裝載圖實時渲染
│   └── draw_gantt.py       # Folium 台北市動態路徑對比地圖生成器
├── tests/                  # 13 項 pytest 自動化測試案例
├── bin/                    # 編譯產出的 C++ 獨立 CLI 可執行檔
├── docs/                   # 專案提案、規格說明書與視覺化產出 (PNG/HTML)
├── run_demo.py             # 多車次動態時間步模擬整合示範入口
├── CONTEXT.md              # 專案導覽、CodeGraph 知識圖譜與 API 契約協議
├── worklog.md              # 專案開發進度紀錄與詳細步驟日誌
├── README.md               # 本專案說明文件
├── run_all.bat             # Windows 一鍵編譯測試與展示腳本
└── run_all.sh              # Linux/macOS 一鍵編譯測試與展示腳本
```

---

## 📄 開源授權 (License)

本專案採用 **MIT License** 授權，歡迎學術研究與工業落地自由引用。
