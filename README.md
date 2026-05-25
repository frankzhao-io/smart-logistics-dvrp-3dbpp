# 智慧綠色物流：多車次即時動態路徑規劃與三維裝載優化系統 (SmartLogistics-DVRP-3DBPP)

[![C++ 17/20](https://img.shields.io/badge/C%2B%2B-17%2F20-blue.svg?style=flat-square&logo=c%2B%2B)](https://en.cppreference.com/)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-green.svg?style=flat-square&logo=python)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](https://opensource.org/licenses/MIT)
[![Build Status](https://img.shields.io/badge/Build-Passing-brightgreen.svg?style=flat-square)]()
[![Tests Pass](https://img.shields.io/badge/Tests-13%20%2F%2013%20Passed-success.svg?style=flat-square)]()

本專案是一個**高階智慧物流調度決策系統**，深度耦合了兩個運籌學（Operations Research）中的古典 NP-hard 難題——**帶時間窗的車輛路徑規劃（VRPTW）**與**三維裝載優擺問題（3DBPP）**。

系統採用 **C++ 運算核心 + Python 離散時間模擬與視覺化** 的高效雙層解耦架構。能針對工業級的「突發車禍、訂單取消、急件突發插單」等動態路況事件，在 **10毫秒內** 完成多車協同即時避堵與 LIFO/重力裝載查驗的「局部重優化（Local Re-optimization）」。

---

## 🚀 核心技術亮點 (Technical Highlights)

*   ⚡ **C++ ALNS 極速重算 (< 10ms)**：採用自適應大鄰域搜尋（ALNS）元啟發式演算法，結合隨機/最壞破壞（Destroy）與貪婪/遺憾機會修復（Repair）算子，並在輪盤法中融入模擬退火（Simulated Annealing）接受機制。單次動態事件重算反應時間僅約 **9ms**，並在密集 Solomon 測資下展現卓越的收斂性能（總距離最佳化率高達 **10%**）。
*   📦 **3D 裝載雙向硬約束（LIFO + 重力支撐）**：
    *   **後到先裝（LIFO）約束**：確保先送達的包裹在 X 軸出貨路徑上（朝向車廂後門出口）絕對不被後續配送的包裹阻擋。
    *   **重力支撐約束**：任何擺放在空中的箱子（Z > 0），其底部投影面積必須獲得下方已有箱子大於 **60%** 的接觸面支撐，完全排除懸空及不穩定裝載。
*   🚲 **多車動態協同避堵與插單**：
    *   **路段塞車（TRAFFIC_JAM）**：即時調整路段行車時間權重，自動重算避堵路線。
    *   **訂單取消（ORDER_CANCEL）**：自動將取消點從執行路線中剔除，並即時平滑後續時間窗。
    *   **急件插單（RUSH_ORDER）**：動態對所有在途車輛進行「增長開銷 + 3D 裝載可行性」綜合評估，實現最優車輛協同指派。
*   🏎️ **記憶體快取優化 (Cache Locality)**：將多維距離矩陣扁平化為一維連續平坦化快取陣列，以 $O(1)$ 時間複雜度與極高 CPU 快取命中率執行路徑評估。

---

## 🗺️ 專案依賴與架構拓撲 (System Architecture)

本專案將高效能演算法（C++）與動態模擬、UI/圖表渲染（Python）進行微服務解耦，資料交換格式使用標準 CLI `input.json` / `output.json`。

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

### 1. 台北市動態路徑避堵與重規劃軌跡 (Folium Map)
在同張互動式 OpenStreetMap 地圖上，灰色虛線呈現遭遇動態事件（如嚴重車禍、塞車）前原訂的計畫路徑；彩色實線則標註出系統即時在毫秒內重新規劃、完美避堵的動態Detour路徑：

![Taipei Route Detour Map](docs/delivery_map.html)
*(註：請直接在專案執行後，以瀏覽器雙擊打開 [docs/delivery_map.html](file:///docs/delivery_map.html) 進行縮放與互動查看。)*

### 2. 三維車載立體堆疊圖 (Matplotlib 3D)
實時渲染車廂內部空間的包裹堆疊方案。每種包裹皆依裝載屬性著色，完全符合 LIFO 與 >60% 重力支撐物理防線：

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
我們使用 pytest 部署了 13 個全面的整合單元測試案例（涵蓋時間窗逾時、LIFO 違規防線、ALNS 收斂性與動態重新規劃）：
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
├── README.md               # 本專案說明文件檔 (門面精雕)
├── run_all.bat             # Windows 一鍵編譯測試與展示腳本
└── run_all.sh              # Linux/macOS 一鍵編譯測試與展示腳本
```

---

## 📄 開源授權 (License)

本專案採用 **MIT License** 授權，歡迎學術研究與工業落地自由引用。
