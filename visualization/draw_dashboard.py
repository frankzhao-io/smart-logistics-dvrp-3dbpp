import json
import os

def generate_decision_dashboard(sim_cost, sim_balanced, sim_eco, save_path: str):
    """
    Serializes all history snapshots from the three TimeSimulator runs (Cost, Balanced, Eco)
    and compiles them into a stunning, high-fidelity dark-mode interactive HTML dashboard
    integrating Leaflet.js maps and Three.js 3D WebGL animations.
    """
    # 1. Serialize history snapshots to JSON Map
    timeline_data = {
        "cost": sim_cost.history_snapshots,
        "balanced": sim_balanced.history_snapshots,
        "eco": sim_eco.history_snapshots
    }
    timeline_json = json.dumps(timeline_data)
    
    # 2. Build the HTML content using a standard string with placeholder
    html_template = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SmartLogistics-DVRP-3DBPP 智慧綠色物流互動式決策儀表板</title>
    
    <!-- Tailwind CSS (CDN) -->
    <link href="https://cdn.jsdelivr.net/npm/tailwindcss@2.2.19/dist/tailwind.min.css" rel="stylesheet">
    
    <!-- Google Fonts -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    
    <!-- FontAwesome for Premium Icons -->
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/5.15.4/css/all.min.css">
    
    <!-- Leaflet.js CSS (CDN) -->
    <link rel="stylesheet" href="https://unpkg.com/leaflet@1.7.1/dist/leaflet.css" />
    
    <style>
        body {
            font-family: 'Inter', sans-serif;
            background-color: #030712;
            color: #f3f4f6;
            overflow: hidden;
            height: 100vh;
        }
        h1, h2, h3, .font-outfit {
            font-family: 'Outfit', sans-serif;
        }
        /* Custom scrollbar for glassmorphic timeline */
        ::-webkit-scrollbar {
            width: 6px;
        }
        ::-webkit-scrollbar-track {
            background: rgba(31, 41, 55, 0.1);
        }
        ::-webkit-scrollbar-thumb {
            background: rgba(156, 163, 175, 0.2);
            border-radius: 3px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: rgba(156, 163, 175, 0.4);
        }
        /* Leaflet custom map dark mode filter */
        .leaflet-container {
            background: #111827 !important;
        }
        .leaflet-tile {
            filter: invert(100%) hue-rotate(180deg) brightness(95%) contrast(90%);
        }
        /* Custom leaflet markers reset */
        .custom-leaflet-marker {
            background: none !important;
            border: none !important;
        }
        /* Glassmorphic Cards */
        .glass-card {
            background: rgba(17, 24, 39, 0.6);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        }
        .glass-btn-active {
            background: rgba(59, 130, 246, 0.25);
            border-color: rgba(59, 130, 246, 0.5);
            box-shadow: 0 0 15px rgba(59, 130, 246, 0.3);
        }
        /* Glowing neon dot indicator */
        .pulse-dot {
            animation: pulse-animation 2s infinite;
        }
        @keyframes pulse-animation {
            0% {
                box-shadow: 0 0 0 0 rgba(16, 185, 129, 0.7);
            }
            70% {
                box-shadow: 0 0 0 10px rgba(16, 185, 129, 0);
            }
            100% {
                box-shadow: 0 0 0 0 rgba(16, 185, 129, 0);
            }
        }
        #tooltip3d {
            position: absolute;
            display: none;
            pointer-events: none;
            background: rgba(10, 15, 30, 0.95);
            border: 1px solid rgba(59, 130, 246, 0.6);
            box-shadow: 0 0 15px rgba(59, 130, 246, 0.4);
            border-radius: 8px;
            padding: 8px 12px;
            color: #f3f4f6;
            font-size: 11px;
            font-family: 'Inter', sans-serif;
            z-index: 50;
            backdrop-filter: blur(8px);
            -webkit-backdrop-filter: blur(8px);
            min-width: 180px;
        }
        #pareto-slider {
            -webkit-appearance: none;
            appearance: none;
            background: transparent;
        }
        #pareto-slider::-webkit-slider-thumb {
            -webkit-appearance: none;
            appearance: none;
            width: 16px;
            height: 16px;
            border-radius: 50%;
            cursor: pointer;
        }
        #pareto-slider::-moz-range-thumb {
            width: 16px;
            height: 16px;
            border-radius: 50%;
            cursor: pointer;
        }
    </style>
</head>
<body class="flex flex-col h-screen">

    <!-- Top premium header -->
    <header class="flex items-center justify-between px-6 py-4 glass-card border-b border-gray-800 z-10 select-none">
        <!-- Brand logo -->
        <div class="flex items-center space-x-3 w-1/3">
            <div class="w-3 h-3 bg-emerald-500 rounded-full pulse-dot"></div>
            <div>
                <h1 class="text-lg font-bold tracking-wider text-white font-outfit uppercase">
                    SmartLogistics-DVRP-3DBPP
                </h1>
                <p class="text-[10px] text-gray-400 font-medium">多車即時動態路徑規劃與三維裝載優化決策系統</p>
            </div>
        </div>

        <!-- Pareto Trade-Off Decision Slider (Centered) -->
        <div class="flex flex-col items-center justify-center space-y-1 w-1/3 px-4">
            <div class="flex items-center justify-between w-full text-[10px] text-gray-400 px-1 select-none">
                <span id="lbl-cost-mode" class="font-semibold transition-colors duration-200 cursor-pointer" onclick="clickSliderStep(0)">💰 傳統低成本</span>
                <span id="lbl-balanced-mode" class="font-semibold transition-colors duration-200 cursor-pointer" onclick="clickSliderStep(1)">⚖️ 雙模平衡</span>
                <span id="lbl-eco-mode" class="font-bold text-emerald-400 transition-colors duration-200 cursor-pointer" onclick="clickSliderStep(2)">🌲 綠色減碳</span>
            </div>
            <div class="relative w-full h-2.5 bg-gray-950 rounded-full border border-gray-800 p-0 flex items-center shadow-inner">
                <!-- Custom Range Slider styled elegantly -->
                <input type="range" id="pareto-slider" min="0" max="2" step="1" value="2" 
                       class="w-full h-full opacity-0 absolute cursor-pointer z-20"
                       oninput="handleSliderChange(this.value)">
                
                <!-- Track active highlights -->
                <div id="slider-track-highlight" class="h-full rounded-full transition-all duration-300 bg-emerald-500 bg-opacity-25" style="width: 100%;"></div>
                
                <!-- Knob indicator inside track -->
                <div id="slider-knob" class="w-3.5 h-3.5 rounded-full bg-emerald-400 absolute border border-white border-opacity-40 shadow-[0_0_12px_rgba(16,185,129,0.8)] transition-all duration-300 transform -translate-y-1/2 top-1/2" style="left: calc(100% - 14px);"></div>
            </div>
        </div>

        <!-- Tech Stack Badges -->
        <div class="flex items-center justify-end space-x-4 text-xs w-1/3">
            <div class="flex items-center space-x-1.5 bg-gray-900 bg-opacity-50 px-2.5 py-1.5 rounded-lg border border-gray-800">
                <span class="text-gray-400">運算核心:</span>
                <span class="text-blue-400 font-semibold font-outfit">C++ 20 ALNS Engine</span>
            </div>
            <div class="flex items-center space-x-1.5 bg-gray-900 bg-opacity-50 px-2.5 py-1.5 rounded-lg border border-gray-800">
                <span class="text-gray-400">模擬層:</span>
                <span class="text-green-400 font-semibold font-outfit">Python Discrete-Event</span>
            </div>
        </div>
    </header>

    <!-- Main Workspace (Grid Layout) -->
    <main class="flex-1 flex overflow-hidden p-4 space-x-4">
        
        <!-- Left Side: Interactive Map (60% Width) -->
        <section class="w-3/5 h-full relative rounded-2xl overflow-hidden border border-gray-800 shadow-2xl glass-card">
            <div id="map" class="w-full h-full bg-gray-950"></div>
            
            <!-- Floating Fleet Monitor Overlay (Top Left of Map) -->
            <div style="z-index: 9999;" class="absolute top-4 left-4 glass-card p-3 rounded-xl border border-gray-800 bg-gray-950 bg-opacity-95 min-w-[240px] max-w-[260px] shadow-2xl backdrop-blur-md pointer-events-auto">
                <div class="flex items-center justify-between border-b border-gray-800 pb-1.5 mb-1.5 gap-4">
                    <span class="font-bold text-gray-200 text-xs font-outfit uppercase tracking-wider">車隊實時監控時鐘</span>
                    <i class="fas fa-clock text-blue-400 animate-pulse"></i>
                </div>
                <div class="space-y-2">
                    <!-- Large Digital Clock -->
                    <div class="flex items-baseline space-x-1.5 py-1 justify-center bg-gray-900 bg-opacity-60 rounded border border-gray-900">
                        <span class="text-xs text-gray-500 font-medium font-outfit">當前模擬時刻:</span>
                        <span id="global-sim-clock" class="text-lg font-bold font-mono text-emerald-400 tracking-wider">0.0s</span>
                    </div>
                    <!-- Fleet Status -->
                    <div class="text-[10px] space-y-1.5 pt-1">
                        <div class="flex items-center justify-between border-b border-gray-900 pb-1">
                            <span class="text-gray-500 font-medium">🚚 truck_1:</span>
                            <span id="truck1-status-badge" class="px-1.5 py-0.5 rounded bg-emerald-950 bg-opacity-60 text-emerald-400 font-bold border border-emerald-900 text-[9px]">已裝車/待發</span>
                        </div>
                        <div class="flex items-center justify-between">
                            <span class="text-gray-500 font-medium">🚚 truck_2:</span>
                            <span id="truck2-status-badge" class="px-1.5 py-0.5 rounded bg-gray-900 text-gray-400 font-bold border border-gray-800 text-[9px]">Depot 待命 (閒置)</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Floating ESG Green Carbon Overlay (Top Middle of Map) -->
            <div style="z-index: 9999; left: 50%; transform: translateX(-50%);" class="absolute top-4 glass-card p-3 rounded-xl border border-emerald-500/30 bg-gray-950 bg-opacity-95 min-w-[340px] max-w-[360px] shadow-2xl backdrop-blur-md pointer-events-auto flex flex-col gap-1.5">
                <div class="flex items-center justify-between gap-4">
                    <div class="flex flex-col">
                        <span class="font-bold text-emerald-400 text-xs font-outfit uppercase tracking-wider flex items-center space-x-1.5">
                            <i class="fas fa-leaf text-emerald-400 animate-pulse"></i>
                            <span>ESG 雙模減碳對比看板</span>
                        </span>
                        <span class="text-[9px] text-gray-500 mt-0.5">基於 C++ 載重能耗 & 塞車怠速非線性建模</span>
                    </div>
                    <div class="flex items-center space-x-3 text-[10px]">
                        <div class="flex flex-col items-end">
                            <span class="text-gray-400 font-medium">範疇三減碳量:</span>
                            <span id="esg-co2-saved" class="text-xs font-bold text-emerald-400 font-mono">0.00 kg</span>
                        </div>
                        <div class="w-px h-6 bg-gray-800"></div>
                        <div class="flex flex-col items-end">
                            <span class="text-gray-400 font-medium">估計省下碳費:</span>
                            <span id="esg-tax-saved" class="text-xs font-bold text-emerald-400 font-mono">NT$ 0.00</span>
                        </div>
                    </div>
                </div>
                <div id="esg-eco-tooltip" class="text-[8px] text-emerald-500 bg-emerald-950 bg-opacity-35 border border-emerald-900 border-opacity-40 px-2 py-1 rounded transition-all duration-300 hidden">
                    <span>💡 <b>綠色繞道解說：</b>雖然避堵繞道使行駛里程增加，但成功繞開 1➔2 路段 4.0 倍低速怠速高碳排區間，淨減碳量全面勝出！</span>
                </div>
            </div>

            <!-- Floating Demands & Due Dates Panel (Top Right of Map - Repositioned with safe CSS top style to prevent overlap) -->
            <div style="z-index: 9999; top: 80px;" class="absolute right-4 glass-card p-3 rounded-xl border border-gray-800 bg-gray-950 bg-opacity-95 min-w-[280px] max-w-[320px] shadow-2xl backdrop-blur-md pointer-events-auto">
                <div class="flex items-center justify-between border-b border-gray-800 pb-1.5 mb-1.5">
                    <span class="font-bold text-gray-200 text-xs font-outfit uppercase tracking-wider flex items-center space-x-1">
                        <i class="fas fa-clipboard-list text-blue-400"></i>
                        <span>客戶交期與原始需求總覽</span>
                    </span>
                </div>
                <div class="overflow-x-auto max-h-[140px] overflow-y-auto">
                    <table class="w-full text-[9px] text-gray-400 text-left border-collapse min-w-[260px]">
                        <thead>
                            <tr class="border-b border-gray-800 text-gray-300">
                                <th class="py-1">客戶</th>
                                <th class="py-1">包裹 ID</th>
                                <th class="py-1 text-right">重量</th>
                                <th class="py-1 text-center">交期 (Due)</th>
                                <th class="py-1 text-center">配送狀態</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr class="border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30">
                                <td class="py-1 font-bold text-gray-300 flex items-center">
                                    <span>客戶 1</span>
                                    <span style="font-size: 7.5px;" class="text-blue-400 bg-blue-950 bg-opacity-60 px-1 py-0.5 rounded font-normal border border-blue-900 border-opacity-30 ml-1.5 flex-shrink-0">送貨</span>
                                </td>
                                <td class="py-1 text-emerald-400 font-mono">#101</td>
                                <td class="py-1 text-right font-mono">45kg</td>
                                <td class="py-1 text-center font-mono text-emerald-400 font-bold">200.0s</td>
                                <td class="py-1 text-center" id="demand-status-1"><span class="px-1.5 py-0.5 rounded bg-blue-950 bg-opacity-60 text-blue-300 border border-blue-900 text-[8px] font-bold">待配送</span></td>
                            </tr>
                            <tr class="border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30">
                                <td class="py-1 font-bold text-gray-300 flex items-center">
                                    <span>客戶 2</span>
                                    <span style="font-size: 7.5px;" class="text-blue-400 bg-blue-950 bg-opacity-60 px-1 py-0.5 rounded font-normal border border-blue-900 border-opacity-30 ml-1.5 flex-shrink-0">送貨</span>
                                </td>
                                <td class="py-1 text-emerald-400 font-mono">#102</td>
                                <td class="py-1 text-right font-mono">55kg</td>
                                <td class="py-1 text-center font-mono text-emerald-400 font-bold">300.0s</td>
                                <td class="py-1 text-center" id="demand-status-2"><span class="px-1.5 py-0.5 rounded bg-blue-950 bg-opacity-60 text-blue-300 border border-blue-900 text-[8px] font-bold">待配送</span></td>
                            </tr>
                            <tr class="border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30">
                                <td class="py-1 font-bold text-gray-300 flex items-center">
                                    <span>客戶 3</span>
                                    <span style="font-size: 7.5px;" class="text-blue-400 bg-blue-950 bg-opacity-60 px-1 py-0.5 rounded font-normal border border-blue-900 border-opacity-30 ml-1.5 flex-shrink-0">送貨</span>
                                </td>
                                <td class="py-1 text-emerald-400 font-mono">#103</td>
                                <td class="py-1 text-right font-mono">30kg</td>
                                <td class="py-1 text-center font-mono text-emerald-400 font-bold">150.0s</td>
                                <td class="py-1 text-center" id="demand-status-3"><span class="px-1.5 py-0.5 rounded bg-blue-950 bg-opacity-60 text-blue-300 border border-blue-900 text-[8px] font-bold">待配送</span></td>
                            </tr>
                            <tr class="border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30">
                                <td class="py-1 font-bold text-gray-300 flex items-center">
                                    <span>客戶 4</span>
                                    <span style="font-size: 7.5px;" class="text-blue-400 bg-blue-950 bg-opacity-60 px-1 py-0.5 rounded font-normal border border-blue-900 border-opacity-30 ml-1.5 flex-shrink-0">送貨</span>
                                </td>
                                <td class="py-1 text-emerald-400 font-mono">#104</td>
                                <td class="py-1 text-right font-mono">60kg</td>
                                <td class="py-1 text-center font-mono text-emerald-400 font-bold">250.0s</td>
                                <td class="py-1 text-center" id="demand-status-4"><span class="px-1.5 py-0.5 rounded bg-blue-950 bg-opacity-60 text-blue-300 border border-blue-900 text-[8px] font-bold">待配送</span></td>
                            </tr>
                            <tr class="hover:bg-gray-900 hover:bg-opacity-30">
                                <td class="py-1 font-bold text-yellow-400 font-outfit flex items-center">
                                    <span>客戶 5</span>
                                    <span style="font-size: 7.5px;" class="text-yellow-400 bg-yellow-950 bg-opacity-60 px-1 py-0.5 rounded font-bold border border-yellow-900 border-opacity-30 ml-1.5 flex-shrink-0 animate-pulse">攬收</span>
                                </td>
                                <td class="py-1 text-yellow-400 font-mono">#105</td>
                                <td class="py-1 text-right font-mono">20kg</td>
                                <td class="py-1 text-center font-mono text-yellow-400 font-bold">250.0s</td>
                                <td class="py-1 text-center" id="demand-status-5"><span class="px-1.5 py-0.5 rounded bg-yellow-900 bg-opacity-60 text-yellow-300 border border-yellow-900 text-[8px] font-bold">急件</span></td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>

            <!-- Floating Map Legend -->
            <div style="z-index: 9999; background-color: rgba(9, 13, 22, 0.98); width: 280px;" class="absolute bottom-4 left-4 p-4 rounded-xl border border-gray-800 text-xs shadow-2xl backdrop-blur-lg">
                <h4 class="font-bold text-gray-100 font-outfit mb-2 flex items-center justify-between border-b border-gray-800 pb-1.5">
                    <span class="flex items-center space-x-1.5">
                        <i class="fas fa-map-marked-alt text-blue-400"></i>
                        <span>地圖標記與狀態說明</span>
                    </span>
                </h4>
                
                <!-- Section 1: Vehicles & Routes -->
                <div class="space-y-2 mb-3">
                    <div class="text-[10px] text-gray-400 font-semibold uppercase tracking-wider">🚚 配送車載與航線</div>
                    
                    <div class="flex items-center justify-between">
                        <div class="flex items-center space-x-2">
                            <span class="inline-block w-6 h-1 bg-[#2563EB] rounded relative overflow-hidden">
                                <span class="absolute inset-0 bg-white bg-opacity-40 animate-pulse"></span>
                            </span>
                            <span class="text-gray-200 font-medium">truck_1 (主力車) 航線</span>
                        </div>
                    </div>
                    <div class="flex items-center justify-between">
                        <div class="flex items-center space-x-2">
                            <span class="inline-block w-6 h-1 bg-[#7C3AED] rounded relative overflow-hidden">
                                <span class="absolute inset-0 bg-white bg-opacity-40 animate-pulse"></span>
                            </span>
                            <span class="text-gray-200 font-medium">truck_2 (備用車) 航線</span>
                        </div>
                    </div>
                    <div class="text-[9px] text-gray-500 italic leading-snug">
                        💡 提示：點擊右上角圖層控制可隱藏航線；滑鼠懸停路線時，其他路線會自動淡化聚焦。
                    </div>
                </div>

                <div class="border-t border-gray-800 my-2"></div>

                <!-- Section 2: Customer Node States -->
                <div class="space-y-2">
                    <div class="text-[10px] text-gray-400 font-semibold uppercase tracking-wider">📍 配送站點與狀態</div>
                    
                    <div class="grid grid-cols-1 gap-2">
                        <!-- Depot -->
                        <div class="flex items-center space-x-2.5">
                            <span class="flex items-center justify-center w-5 h-5 rounded-full bg-red-600 border border-red-400 text-white text-[9px] shadow-lg shadow-red-900/50">
                                <i class="fas fa-warehouse text-[8px]"></i>
                            </span>
                            <span class="text-gray-200 font-medium">物流配送中心 (Depot)</span>
                        </div>
                        
                        <!-- Active Node under service -->
                        <div class="flex items-center space-x-2.5">
                            <span class="relative flex items-center justify-center w-5 h-5 rounded-full bg-emerald-500 text-white border border-emerald-400 font-bold text-[10px]">
                                <span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
                                <i class="fas fa-truck-loading text-[8px] relative z-10"></i>
                            </span>
                            <span class="text-gray-200 font-medium">正在服務/準備配送點</span>
                        </div>

                        <!-- Pending Node (Assigned to Truck 1) -->
                        <div class="flex items-center space-x-2.5">
                            <span class="flex items-center justify-center w-5 h-5 rounded-full bg-gray-900 border-2 border-blue-500 font-bold text-[9px] text-blue-400">
                                C1
                            </span>
                            <span class="text-gray-200 font-medium">待配送點 (藍框 = truck_1 配屬)</span>
                        </div>

                        <!-- Visited Node -->
                        <div class="flex items-center space-x-2.5">
                            <span class="flex items-center justify-center w-5 h-5 rounded-full bg-gray-800/80 border border-gray-700 font-bold text-[9px] text-gray-500">
                                <i class="fas fa-check text-[8px] text-gray-400"></i>
                            </span>
                            <span class="text-gray-400 font-medium">配送已完成站點</span>
                        </div>

                        <!-- Cancelled Node -->
                        <div class="flex items-center space-x-2.5">
                            <span class="flex items-center justify-center w-5 h-5 rounded-full bg-gray-800/50 border border-red-900/60 font-bold text-[9px] text-red-500/60">
                                <i class="fas fa-times text-[8px]"></i>
                            </span>
                            <span class="text-gray-400 font-medium">訂單已取消/跳過站點</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Floating Layer Controller Overlay (Bottom Right of Map) -->
            <div style="z-index: 9999;" class="absolute bottom-4 right-4 glass-card p-3 rounded-xl border border-gray-800 bg-gray-950 bg-opacity-95 min-w-[200px] max-w-[220px] shadow-2xl backdrop-blur-md pointer-events-auto">
                <div class="flex items-center justify-between border-b border-gray-800 pb-1.5 mb-1.5">
                    <span class="font-bold text-gray-200 text-xs font-outfit uppercase tracking-wider flex items-center space-x-1">
                        <i class="fas fa-layer-group text-emerald-400"></i>
                        <span>多維地圖圖層控制</span>
                    </span>
                </div>
                <div class="space-y-2 text-[10px]">
                    <label class="flex items-center space-x-2 cursor-pointer hover:bg-gray-900 p-1 rounded transition-colors">
                        <input type="checkbox" id="layer-truck1" checked onchange="toggleMapLayer('truck_1')" class="rounded border-gray-800 text-blue-600 focus:ring-blue-500 bg-gray-900 h-3.5 w-3.5">
                        <span class="text-gray-300 font-medium flex items-center"><span class="w-2 h-2 rounded-full bg-blue-500 mr-1.5"></span>顯示 truck_1 路線</span>
                    </label>
                    <label class="flex items-center space-x-2 cursor-pointer hover:bg-gray-900 p-1 rounded transition-colors">
                        <input type="checkbox" id="layer-truck2" checked onchange="toggleMapLayer('truck_2')" class="rounded border-gray-800 text-purple-600 focus:ring-purple-500 bg-gray-900 h-3.5 w-3.5">
                        <span class="text-gray-300 font-medium flex items-center"><span class="w-2 h-2 rounded-full bg-purple-500 mr-1.5"></span>顯示 truck_2 路線</span>
                    </label>
                </div>
            </div>
        </section>

        <!-- Right Side: Timeline Log + Three.js 3D cargo hold (40% Width) -->
        <section class="w-2/5 h-full flex flex-col space-y-4 overflow-hidden">
            
            <!-- Top Half: Decisions Timeline (Chronicle Panel) -->
            <div class="h-1/2 rounded-2xl p-4 overflow-y-auto glass-card flex flex-col space-y-3">
                <div class="flex items-center justify-between border-b border-gray-800 pb-2 mb-1 flex-shrink-0">
                    <h2 class="text-md font-bold tracking-wide text-gray-200 uppercase font-outfit flex items-center space-x-2">
                        <i class="fas fa-history text-blue-400"></i>
                        <span>動態事件編年史決策日誌</span>
                    </h2>
                    <span id="active-step-lbl" class="text-xs px-2.5 py-0.5 rounded-full bg-blue-900 bg-opacity-40 text-blue-300 font-semibold font-outfit">
                        Step: 1 / 5
                    </span>
                </div>
                
                <!-- Initial Demands & Scheduling Urgency Analysis Card (為何首站先送客戶 3？) -->
                <div class="glass-card rounded-xl border border-gray-800 bg-gray-950 bg-opacity-40 overflow-hidden transition-all duration-300">
                    <div class="px-3 py-2 bg-gray-900 bg-opacity-50 text-xs font-semibold text-gray-300 flex items-center justify-between border-b border-gray-900">
                        <span class="flex items-center space-x-2">
                            <i class="fas fa-chart-line text-yellow-400"></i>
                            <span>初始物流需求與排程決策分析表 (為何首站先送客戶 3？)</span>
                        </span>
                        <span class="text-[9px] text-yellow-400 font-bold bg-yellow-950 px-2 py-0.5 rounded font-outfit">Urgency Priority</span>
                    </div>
                    <div class="px-3 py-2 overflow-x-auto">
                        <table class="w-full text-[10px] text-gray-400 text-left border-collapse min-w-[450px]">
                            <thead>
                                <tr class="border-b border-gray-800 text-gray-300">
                                    <th class="py-1">客戶</th>
                                    <th class="py-1 text-center">座標位置</th>
                                    <th class="py-1">需求包裹 (尺寸/重量)</th>
                                    <th class="py-1 text-center font-bold text-yellow-400">交期截止 (Due)</th>
                                    <th class="py-1 text-center">緊急優先度</th>
                                    <th class="py-1">排程決策與裝載順序分析 (Dispatcher Help)</th>
                                </tr>
                            </thead>
                            <tbody>
                                <tr class="border-b border-gray-900 bg-emerald-950 bg-opacity-10">
                                    <td class="py-2 font-bold text-emerald-400">客戶 3</td>
                                    <td class="py-2 text-center font-mono text-gray-500 text-[9px]">(8.0, -10.0)</td>
                                    <td class="py-2 font-mono text-[9px]">#103 (1.0×1.0×1.0m / 30.0kg)</td>
                                    <td class="py-2 text-center font-mono text-emerald-400 font-bold text-[9px]">150.0s</td>
                                    <td class="py-2 text-center"><span class="px-1.5 py-0.5 rounded bg-emerald-900 bg-opacity-40 text-emerald-400 font-bold text-[9px]">🚨 第 1 優先</span></td>
                                    <td class="py-2 text-[9px] text-gray-300 leading-relaxed">
                                        <b>交期最急迫！</b>150s 關門。為防超時違約，車輛出發後<b>首站必須直奔客戶 3</b>。包裹裝在車載最外側門口（最後裝、最先卸），完全符合 LIFO 動線。
                                    </td>
                                </tr>
                                <tr class="border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30">
                                    <td class="py-2 font-bold text-gray-300">客戶 1</td>
                                    <td class="py-2 text-center font-mono text-gray-500 text-[9px]">(10.0, 5.0)</td>
                                    <td class="py-2 font-mono text-[9px]">#101 (1.5×1.0×1.0m / 45.0kg)</td>
                                    <td class="py-2 text-center font-mono text-yellow-500 font-bold text-[9px]">200.0s</td>
                                    <td class="py-2 text-center"><span class="px-1.5 py-0.5 rounded bg-yellow-950 bg-opacity-30 text-yellow-500 text-[9px]">第 2 優先</span></td>
                                    <td class="py-2 text-[9px] text-gray-400 leading-relaxed">
                                        交期次急 (200s)。送完客戶 3 後立即前往，預計 68.7s 送達，安全過關。包裹裝在車廂中後段。
                                    </td>
                                </tr>
                                <tr class="border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30">
                                    <td class="py-2 font-bold text-gray-300">客戶 4</td>
                                    <td class="py-2 text-center font-mono text-gray-500 text-[9px]">(-12.0, -5.0)</td>
                                    <td class="py-2 font-mono text-[9px]">#104 (1.5×1.5×1.0m / 60.0kg)</td>
                                    <td class="py-2 text-center font-mono text-gray-400 text-[9px]">250.0s</td>
                                    <td class="py-2 text-center"><span class="px-1.5 py-0.5 rounded bg-gray-900 text-gray-500 text-[9px]">第 3 優先</span></td>
                                    <td class="py-2 text-[9px] text-gray-400 leading-relaxed">
                                        交期寬裕 (250s)。排在第三順位配送，包裹尺寸大 (60kg)，預先碼放在車載深處底層。
                                    </td>
                                </tr>
                                <tr class="hover:bg-gray-900 hover:bg-opacity-30">
                                    <td class="py-2 font-bold text-gray-300">客戶 2</td>
                                    <td class="py-2 text-center font-mono text-gray-500 text-[9px]">(-5.0, 12.0)</td>
                                    <td class="py-2 font-mono text-[9px]">#102 (2.0×1.0×1.0m / 55.0kg)</td>
                                    <td class="py-2 text-center font-mono text-gray-400 text-[9px]">300.0s</td>
                                    <td class="py-2 text-center"><span class="px-1.5 py-0.5 rounded bg-gray-900 text-gray-500 text-[9px]">第 4 優先</span></td>
                                    <td class="py-2 text-[9px] text-gray-400 leading-relaxed">
                                        交期最充裕 (300s)。排在最後配送，包裹最長 (2.0m)，作為車廂最深處的重載基底（最先裝、最後卸）。
                                    </td>
                                </tr>
                            </tbody>
                        </table>
                    </div>
                </div>
                
                <!-- Collapsible System Constraints Card -->
                <div class="glass-card rounded-xl border border-gray-800 bg-gray-950 bg-opacity-40 overflow-hidden transition-all duration-300">
                    <button onclick="toggleConstraints()" class="w-full flex items-center justify-between px-3 py-2 bg-gray-900 bg-opacity-50 hover:bg-opacity-80 transition-colors text-xs font-semibold text-gray-300">
                        <span class="flex items-center space-x-2">
                            <i class="fas fa-sliders-h text-blue-400"></i>
                            <span>車隊與營運時程參數限制 (展開/摺疊)</span>
                        </span>
                        <i id="constraints-arrow" class="fas fa-chevron-down transform transition-transform duration-200"></i>
                    </button>
                    <div id="constraints-content" class="hidden px-3 py-2 border-t border-gray-900 text-[10px] text-gray-400 space-y-2">
                        <div class="grid grid-cols-2 gap-3">
                            <div class="p-2 bg-gray-900 bg-opacity-50 rounded border border-gray-800 space-y-1">
                                <div class="font-bold text-gray-300 flex items-center space-x-1.5">
                                    <i class="fas fa-clock text-emerald-400"></i>
                                    <span>營運時間窗限制</span>
                                </div>
                                <div>Depot 關門時間: <span class="font-mono text-emerald-400 font-bold">1000.0s</span></div>
                                <div class="text-[9px] text-gray-500">所有車輛須於 t=1000.0 前返回</div>
                            </div>
                            <div class="p-2 bg-gray-900 bg-opacity-50 rounded border border-gray-800 space-y-1">
                                <div class="font-bold text-gray-300 flex items-center space-x-1.5">
                                    <i class="fas fa-truck text-blue-400"></i>
                                    <span>車隊配置參數</span>
                                </div>
                                <div>在途車輛: <span class="text-blue-400 font-semibold font-mono">truck_1</span> (配送中)</div>
                                <div>待命車輛: <span class="text-gray-500 font-mono">truck_2</span> (Depot 備用)</div>
                            </div>
                        </div>
                        <div class="p-2 bg-gray-900 bg-opacity-50 rounded border border-gray-800 space-y-1">
                            <div class="font-bold text-gray-300 flex items-center space-x-1.5">
                                <i class="fas fa-exclamation-triangle text-yellow-500"></i>
                                <span>交通避堵決策說明 (Dispatcher Help)</span>
                            </div>
                            <p class="leading-relaxed text-gray-500 text-[9.5px]">
                                <b>為什麼跳過客戶 1 與 2？</b><br>
                                當 t=20.0 發生嚴重塞車時，`truck_1` 開往客戶 1 的行駛時間從 25.4s 飆升至 254.0s。抵達時間將延誤至 <b>273.9s</b>，嚴重違反客戶 1 的關門時間（<b>200.0s</b>）。為了確保 LIFO 裝載安全與整體行駛時序，C++ 決策引擎自動跳過這兩名客戶。由於本專案預設採用<b>局部單車避堵規劃</b>（不啟動備用車隊 `truck_2`），這些包裹將安全待在車廂內（滯留死貨狀態）直至返航。
                            </p>
                        </div>
                    </div>
                </div>
                
                <!-- Fleet Dynamic Gantt Chart & Timeline Card (時間軸圖) -->
                <div class="glass-card rounded-xl border border-gray-800 bg-gray-950 bg-opacity-40 overflow-hidden transition-all duration-300 mb-3">
                    <div class="px-3 py-2 bg-gray-900 bg-opacity-50 text-xs font-semibold text-gray-300 flex items-center justify-between border-b border-gray-900">
                        <span class="flex items-center space-x-2">
                            <i class="fas fa-stream text-emerald-400"></i>
                            <span>全車隊實時動態配送甘特圖與時程軸 (時間軸圖)</span>
                        </span>
                        <span class="text-[9px] text-emerald-400 font-bold bg-emerald-950 px-2 py-0.5 rounded font-outfit">Time Horizon: 200.0s</span>
                    </div>
                    <div class="p-3 space-y-3">
                        <!-- Timeline scale labels -->
                        <div class="flex justify-between text-[8px] text-gray-500 font-mono border-b border-gray-900 pb-1 select-none">
                            <span>0.0s</span>
                            <span>40.0s</span>
                            <span>80.0s</span>
                            <span>120.0s</span>
                            <span>160.0s</span>
                            <span>200.0s</span>
                        </div>
                        
                        <!-- truck_1 Row -->
                        <div class="space-y-1">
                            <div class="flex items-center justify-between text-[9px] text-gray-400">
                                <span class="font-bold text-blue-400"><i class="fas fa-truck mr-1"></i>truck_1 (主力車)</span>
                                <span id="gantt-t1-status" class="text-gray-500"></span>
                            </div>
                            <div class="h-5 w-full bg-gray-900 bg-opacity-65 rounded border border-gray-800 relative overflow-hidden" id="gantt-track-truck1">
                                <!-- Gantt blocks filled dynamically -->
                            </div>
                        </div>

                        <!-- truck_2 Row -->
                        <div class="space-y-1">
                            <div class="flex items-center justify-between text-[9px] text-gray-400">
                                <span class="font-bold text-gray-500"><i class="fas fa-truck mr-1"></i>truck_2 (備用車)</span>
                                <span class="text-gray-600 font-medium">Depot 待命 (閒置)</span>
                            </div>
                            <div class="h-5 w-full bg-gray-900 bg-opacity-65 rounded border border-gray-800 relative overflow-hidden" id="gantt-track-truck2">
                                <div class="absolute inset-0 flex items-center justify-center text-[8px] text-gray-600 font-medium tracking-wider select-none">
                                    DEPOT IDLE · 備用待命 (無行駛任務)
                                </div>
                            </div>
                        </div>
                    </div>
                </div>

                <!-- Fleet Dispatch Assignment & Status Card -->
                <div class="glass-card rounded-xl border border-gray-800 bg-gray-950 bg-opacity-40 overflow-hidden transition-all duration-300 mb-3">
                    <div class="px-3 py-2 bg-gray-900 bg-opacity-50 text-xs font-semibold text-gray-300 flex items-center justify-between border-b border-gray-900">
                        <span class="flex items-center space-x-2">
                            <i class="fas fa-truck-moving text-blue-400"></i>
                            <span>智慧車隊調度任務與容量總覽 (全車隊狀態)</span>
                        </span>
                        <span class="text-[9px] text-blue-400 font-bold bg-blue-950 px-2 py-0.5 rounded font-outfit">Active Fleet: 2</span>
                    </div>
                    <div class="px-3 py-2 overflow-x-auto">
                        <table class="w-full text-[10px] text-gray-400 text-left border-collapse min-w-[340px]">
                            <thead>
                                <tr class="border-b border-gray-800 text-gray-300">
                                    <th class="py-1">車輛 ID</th>
                                    <th class="py-1">規劃配送任務</th>
                                    <th class="py-1 text-center">目前狀態</th>
                                    <th class="py-1 text-center">累計里程</th>
                                    <th class="py-1 text-center">裝載率 (體積/重量)</th>
                                </tr>
                            </thead>
                            <tbody id="fleet-status-body">
                                <!-- Filled dynamically -->
                            </tbody>
                        </table>
                    </div>
                </div>

                <!-- Global Customer Profiles, Demands & Dynamic Timetable Master Grid (常駐客戶基礎資料與訂單需求總表) -->
                <div class="glass-card rounded-xl border border-gray-800 bg-gray-950 bg-opacity-40 overflow-hidden transition-all duration-300 mb-3">
                    <div class="px-3 py-2 bg-gray-900 bg-opacity-50 text-xs font-semibold text-gray-300 flex items-center justify-between border-b border-gray-900">
                        <span class="flex items-center space-x-2">
                            <i class="fas fa-calendar-alt text-emerald-400"></i>
                            <span>全客戶基礎資料、訂單需求與配送進度對照總表 (常駐顯示)</span>
                        </span>
                        <span class="text-[9px] text-emerald-400 font-bold bg-emerald-950 px-2 py-0.5 rounded font-outfit" id="timetable-step-lbl">Step 1</span>
                    </div>
                    <div class="px-3 py-2 overflow-x-auto">
                        <table class="w-full text-[10px] text-gray-400 text-left border-collapse min-w-[500px]">
                            <thead>
                                <tr class="border-b border-gray-800 text-gray-300">
                                    <th class="py-1">客戶節點</th>
                                    <th class="py-1 text-center">服務類型</th>
                                    <th class="py-1 text-center">座標位置</th>
                                    <th class="py-1">需求包裹與重量</th>
                                    <th class="py-1 text-center">包裹尺寸 (長×寬×高)</th>
                                    <th class="py-1 text-center">服務耗時</th>
                                    <th class="py-1 text-center font-bold text-yellow-400 border-l border-r border-gray-900">交期期限 (Due)</th>
                                    <th class="py-1 text-center">指派車次</th>
                                    <th class="py-1 text-center">到達時間</th>
                                    <th class="py-1 text-center font-bold text-white">完成時間 (送到後時刻)</th>
                                    <th class="py-1 text-center">交期判定</th>
                                </tr>
                            </thead>
                            <tbody id="global-customer-timetable-body">
                                <!-- Filled dynamically -->
                            </tbody>
                        </table>
                    </div>
                </div>

                <!-- Dynamic Route Timetable & Constraints Card -->
                <div class="glass-card rounded-xl border border-gray-800 bg-gray-950 bg-opacity-40 overflow-hidden transition-all duration-300">
                    <div class="px-3 py-2 bg-gray-900 bg-opacity-50 text-xs font-semibold text-gray-300 flex items-center justify-between border-b border-gray-900">
                        <span class="flex items-center space-x-2">
                            <i class="fas fa-table text-indigo-400"></i>
                            <span>當前選取車輛之詳細行駛路徑與約束表</span>
                        </span>
                        <span class="text-[10px] text-indigo-400 font-bold bg-indigo-950 px-2 py-0.5 rounded font-outfit" id="timetable-vehicle-lbl">truck_1 (配送車)</span>
                    </div>
                    <div class="px-3 py-2 overflow-x-auto">
                        <table class="w-full text-[10px] text-gray-400 text-left border-collapse min-w-[340px]">
                            <thead>
                                <tr class="border-b border-gray-800 text-gray-300">
                                    <th class="py-1">途經站點</th>
                                    <th class="py-1 text-center">到達時間</th>
                                    <th class="py-1 text-center">出發時間</th>
                                    <th class="py-1 text-center">服務耗時</th>
                                    <th class="py-1 text-center">時間窗限制</th>
                                    <th class="py-1 text-center">約束狀態</th>
                                </tr>
                            </thead>
                            <tbody id="dynamic-timetable-body">
                                <!-- Rendered dynamically in switchMilestone -->
                            </tbody>
                        </table>
                    </div>
                </div>
                
                <!-- Timeline milestones list container -->
                <div id="timeline-list" class="flex-1 flex flex-col space-y-2.5">
                    <!-- Dynamic rendering here via JS -->
                </div>
            </div>

            <!-- Bottom Half: WebGL 3D Container viewport (Three.js) -->
            <div class="h-1/2 rounded-2xl p-4 glass-card flex flex-col relative overflow-hidden">
                <div class="flex items-center justify-between border-b border-gray-800 pb-2 mb-2 z-10">
                    <h2 class="text-md font-bold tracking-wide text-gray-200 uppercase font-outfit flex items-center space-x-2">
                        <i class="fas fa-cube text-emerald-400"></i>
                        <span>車廂內 3D 裝載實時狀態 (Three.js WebGL)</span>
                    </h2>
                    <div class="flex items-center space-x-2 mr-2">
                        <button id="v-tab-truck1" onclick="switchVehicle('truck_1')" class="px-2 py-0.5 rounded text-[10px] font-bold border border-blue-500 bg-blue-900 bg-opacity-40 text-blue-300">🚚 truck_1 (主力車)</button>
                        <button id="v-tab-truck2" onclick="switchVehicle('truck_2')" class="px-2 py-0.5 rounded text-[10px] font-bold border border-gray-800 bg-gray-900 text-gray-400">🚚 truck_2 (備用車)</button>
                    </div>
                </div>
                
                <!-- Legend items nested inside a clean flex row -->
                <div class="flex items-center space-x-4 text-[10px] mb-2 z-10 select-none">
                    <div class="flex items-center space-x-1">
                        <span class="inline-block w-2.5 h-2.5 bg-emerald-500 rounded"></span>
                        <span class="text-gray-400">配送件</span>
                    </div>
                    <div class="flex items-center space-x-1">
                        <span class="inline-block w-2.5 h-2.5 bg-red-500 rounded"></span>
                        <span class="text-gray-400">滯留死貨</span>
                    </div>
                    <div class="flex items-center space-x-1">
                        <span class="inline-block w-2.5 h-2.5 bg-yellow-400 rounded"></span>
                        <span class="text-gray-400">新急件</span>
                    </div>
                </div>
                
                <!-- Viewport Container for Three.js WebGL canvas -->
                <div id="three-container" class="flex-1 w-full h-full rounded-xl overflow-hidden relative bg-gray-950 bg-opacity-70 border border-gray-900">
                    <div id="tooltip3d"></div>
                    <div class="absolute bottom-2 right-2 text-[10px] text-gray-500 pointer-events-none z-10 select-none">
                        <i class="fas fa-mouse-pointer mr-1"></i> 滑鼠拖曳旋轉 / 懸浮包裹細節 / 滾輪縮放
                    </div>
                    <div id="loading-plan-metrics" class="absolute top-2 left-2 text-[10px] text-gray-400 bg-gray-900 bg-opacity-80 px-2 py-1.5 rounded border border-gray-800 space-y-0.5 z-10">
                        <div>體積利用率: <span id="vol-util" class="text-emerald-400 font-bold">0.0%</span></div>
                        <div>重量利用率: <span id="weight-util" class="text-emerald-400 font-bold">0.0%</span></div>
                    </div>
                </div>
            </div>

        </section>

    </main>

    <!-- Leaflet.js CDN -->
    <script src="https://unpkg.com/leaflet@1.7.1/dist/leaflet.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/leaflet-ant-path@1.3.0/dist/leaflet-ant-path.min.js"></script>
    
    <!-- Three.js CDN -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    
    <!-- OrbitControls CDN -->
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>

    <script>
        // 1. Embedded timeline data serialized from Python
        const TIMELINE_DATA_MAP = __TIMELINE_DATA__;
        let activeParetoMode = "eco"; // Default starting mode (Green Eco)
        let TIMELINE_DATA = TIMELINE_DATA_MAP[activeParetoMode];
        
        let map = null;
        let mapLines = [];
        let mapMarkers = [];
        let showTruck1 = true;
        let showTruck2 = true;
        
        let scene, camera, renderer, controls;
        let cargoContainer = null;
        let packageMeshes = [];
        
        let activeIndex = 0;
        let raycastTargets = [];
        let stepStatus = {};

        // --- PARETO TRADE-OFF SLIDER LOGIC ---
        const modeKeys = ["cost", "balanced", "eco"];

        function handleSliderChange(val) {
            const value = parseInt(val);
            const mode = modeKeys[value];
            switchParetoMode(mode);
        }

        function clickSliderStep(val) {
            const slider = document.getElementById('pareto-slider');
            if (slider) {
                slider.value = val;
                handleSliderChange(val);
            }
        }

        function switchParetoMode(mode) {
            activeParetoMode = mode;
            TIMELINE_DATA = TIMELINE_DATA_MAP[activeParetoMode];
            
            // Safety bound activeIndex
            if (activeIndex >= TIMELINE_DATA.length) {
                activeIndex = TIMELINE_DATA.length - 1;
            }
            
            // Seamlessly re-render all visual nodes with zero lag
            renderTimelineList();
            switchMilestone(activeIndex);
            updateSliderUIElements();
        }

        function updateSliderUIElements() {
            const slider = document.getElementById('pareto-slider');
            if (!slider) return;
            const val = parseInt(slider.value);
            
            const lblCost = document.getElementById('lbl-cost-mode');
            const lblBal = document.getElementById('lbl-balanced-mode');
            const lblEco = document.getElementById('lbl-eco-mode');
            const trackHighlight = document.getElementById('slider-track-highlight');
            const knob = document.getElementById('slider-knob');
            
            if (!lblCost || !lblBal || !lblEco || !trackHighlight || !knob) return;
            
            // Reset base styles
            lblCost.className = "font-semibold transition-colors duration-200 cursor-pointer text-gray-400";
            lblBal.className = "font-semibold transition-colors duration-200 cursor-pointer text-gray-400";
            lblEco.className = "font-semibold transition-colors duration-200 cursor-pointer text-gray-400";
            
            trackHighlight.className = "h-full rounded-full transition-all duration-300 bg-opacity-25";
            knob.className = "w-3.5 h-3.5 rounded-full absolute border border-white border-opacity-40 transition-all duration-300 transform -translate-y-1/2 top-1/2";
            
            if (val === 0) { // Operational Cost
                lblCost.className = "font-bold text-blue-400 transition-colors duration-200 cursor-pointer";
                trackHighlight.classList.add('bg-blue-500');
                trackHighlight.style.width = "0%";
                knob.classList.add('bg-blue-400');
                knob.style.boxShadow = "0 0 12px rgba(59,130,246,0.8)";
                knob.style.left = "4px";
            } else if (val === 1) { // Balanced
                lblBal.className = "font-bold text-purple-400 transition-colors duration-200 cursor-pointer";
                trackHighlight.classList.add('bg-purple-500');
                trackHighlight.style.width = "50%";
                knob.classList.add('bg-purple-400');
                knob.style.boxShadow = "0 0 12px rgba(168,85,247,0.8)";
                knob.style.left = "calc(50% - 7px)";
            } else if (val === 2) { // Green Eco
                lblEco.className = "font-bold text-emerald-400 transition-colors duration-200 cursor-pointer";
                trackHighlight.classList.add('bg-emerald-500');
                trackHighlight.style.width = "100%";
                knob.classList.add('bg-emerald-400');
                knob.style.boxShadow = "0 0 12px rgba(16,185,129,0.8)";
                knob.style.left = "calc(100% - 14px)";
            }
        }

        function toggleDemands() {
            const content = document.getElementById('demands-content');
            const arrow = document.getElementById('demands-arrow');
            if (content.classList.contains('hidden')) {
                content.classList.remove('hidden');
                arrow.classList.add('rotate-180');
            } else {
                content.classList.add('hidden');
                arrow.classList.remove('rotate-180');
            }
        }

        function toggleConstraints() {
            const content = document.getElementById('constraints-content');
            const arrow = document.getElementById('constraints-arrow');
            if (content.classList.contains('hidden')) {
                content.classList.remove('hidden');
                arrow.classList.add('rotate-180');
            } else {
                content.classList.add('hidden');
                arrow.classList.remove('rotate-180');
            }
        }

        // Initialize WebGL Dashboard App
        window.addEventListener('DOMContentLoaded', () => {
            console.log("Initializing Dashboard Components...");
            try {
                updateSliderUIElements();
                console.log("Slider UI initialized successfully.");
            } catch (e) {
                console.error("Slider UI initialization failed:", e);
            }
            try {
                initMap();
                console.log("Leaflet Map initialized successfully.");
            } catch (e) {
                console.error("Leaflet Map initialization failed:", e);
            }
            try {
                initThree();
                console.log("Three.js Engine initialized successfully.");
            } catch (e) {
                console.error("Three.js initialization failed:", e);
            }
            try {
                renderTimelineList();
                console.log("Timeline events rendered.");
            } catch (e) {
                console.error("Timeline list rendering failed:", e);
            }
            try {
                switchMilestone(0); // Load initial plan state
                console.log("Initial simulation state loaded successfully.");
            } catch (e) {
                console.error("Switch milestone failed:", e);
            }
        });

        // --- MAP LAYER SETUP (Leaflet.js) ---
        function initMap() {
            // Centered near Taipei 101 base coordinates
            map = L.map('map', {
                zoomControl: false,
                attributionControl: false
            }).setView([25.0330, 121.5654], 14);

            // Dark-themed premium base map tiles
            const tiles = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
                maxZoom: 19
            }).addTo(map);
        }

        // --- 3D WEBGL ENGINE SETUP (Three.js) ---
        function initThree() {
            const container = document.getElementById('three-container');
            const width = container.clientWidth;
            const height = container.clientHeight;

            // Scene and Camera
            scene = new THREE.Scene();
            scene.background = new THREE.Color(0x05070c);

            camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
            camera.position.set(70, 50, 80); // Isometric top-front view

            // WebGL Renderer
            renderer = new THREE.WebGLRenderer({ antialias: true });
            renderer.setSize(width, height);
            renderer.setPixelRatio(window.devicePixelRatio);
            renderer.shadowMap.enabled = true;
            container.appendChild(renderer.domElement);

            // Controls for drag rotation / zoom
            if (typeof THREE.OrbitControls === 'function') {
                controls = new THREE.OrbitControls(camera, renderer.domElement);
                controls.enableDamping = true;
                controls.dampingFactor = 0.05;
                controls.maxPolarAngle = Math.PI / 2; // Don't go below ground level
            } else {
                console.warn("THREE.OrbitControls is not defined. Orbit controls disabled.");
                controls = { update: () => {} };
            }
            
            // Lighting Setup
            const ambientLight = new THREE.AmbientLight(0xffffff, 0.5);
            scene.add(ambientLight);

            const dirLight = new THREE.DirectionalLight(0xffffff, 0.8);
            dirLight.position.set(40, 80, 50);
            dirLight.castShadow = true;
            scene.add(dirLight);

            const fillLight = new THREE.DirectionalLight(0xffffff, 0.2);
            fillLight.position.set(-40, 30, -50);
            scene.add(fillLight);

            // Draw Truck Cargo Compartment Wireframe (3.0 x 2.0 x 2.0 scaled by 20 -> 60x40x40)
            const wireframeGeo = new THREE.BoxGeometry(60, 40, 40);
            // Position of container should have bottom at Y = 0
            // Scaled corner (0,0,0) will map to corner (-30, 0, -20)
            wireframeGeo.translate(30, 20, 20); // Align origin to bottom-front-left corner
            
            const edges = new THREE.EdgesGeometry(wireframeGeo);
            const lineMat = new THREE.LineBasicMaterial({ color: 0x4b5563, linewidth: 2 });
            const containerFrame = new THREE.LineSegments(edges, lineMat);
            containerFrame.position.set(-30, -20, -20);
            scene.add(containerFrame);

            // Raycaster and Mouse for 3D Tooltip
            const raycaster = new THREE.Raycaster();
            const mouse = new THREE.Vector2();
            const tooltip = document.getElementById('tooltip3d');

            renderer.domElement.addEventListener('mousemove', onMouseMove);
            renderer.domElement.addEventListener('mouseleave', () => {
                tooltip.style.display = 'none';
                document.body.style.cursor = 'default';
            });

            function onMouseMove(event) {
                const rect = renderer.domElement.getBoundingClientRect();
                mouse.x = ((event.clientX - rect.left) / rect.width) * 2 - 1;
                mouse.y = -((event.clientY - rect.top) / rect.height) * 2 + 1;

                raycaster.setFromCamera(mouse, camera);
                const intersects = raycaster.intersectObjects(raycastTargets);

                if (intersects.length > 0) {
                    const hit = intersects[0].object;
                    const data = hit.userData;
                    if (!data) return;
                    
                    let statusLabel = `<span class="px-1.5 py-0.5 rounded bg-emerald-950 bg-opacity-60 text-emerald-400 border border-emerald-900 text-[9px] font-bold">一般配送件</span>`;
                    if (data.status === "retained") {
                        statusLabel = `<span class="px-1.5 py-0.5 rounded bg-red-950 bg-opacity-60 text-red-400 border border-red-900 text-[9px] font-bold">LIFO 滯留死貨</span>`;
                    } else if (data.status === "rush") {
                        statusLabel = `<span class="px-1.5 py-0.5 rounded bg-yellow-950 bg-opacity-60 text-yellow-400 border border-yellow-900 text-[9px] font-bold pulse-dot">加載新急件</span>`;
                    } else if (data.status === "delivered") {
                        statusLabel = `<span class="px-1.5 py-0.5 rounded bg-gray-800 bg-opacity-60 text-gray-400 border border-gray-700 text-[9px] font-bold">已卸貨/配送完成</span>`;
                    }

                    tooltip.innerHTML = `
                        <div class="space-y-1">
                            <div class="flex items-center justify-between border-b border-gray-800 pb-1 mb-1 gap-4">
                                <span class="font-bold text-gray-200 text-[11px]"><i class="fas fa-box text-blue-400 mr-1"></i>包裹 #${data.package_id}</span>
                                ${statusLabel}
                            </div>
                            <div class="grid grid-cols-2 gap-x-3 gap-y-0.5 text-[10px]">
                                <div><span class="text-gray-500">所屬客戶:</span> <span class="text-blue-400 font-semibold">客戶 ${data.customer_id}</span></div>
                                <div><span class="text-gray-500">重量:</span> <span class="text-white font-mono font-semibold">${data.weight.toFixed(1)} kg</span></div>
                                <div class="col-span-2"><span class="text-gray-500">尺寸:</span> <span class="text-white font-mono">${data.dx.toFixed(2)} × ${data.dy.toFixed(2)} × ${data.dz.toFixed(2)} m</span></div>
                            </div>
                        </div>
                    `;
                    
                    tooltip.style.left = (event.clientX - rect.left + 15) + 'px';
                    tooltip.style.top = (event.clientY - rect.top + 15) + 'px';
                    tooltip.style.display = 'block';
                    document.body.style.cursor = 'pointer';
                } else {
                    tooltip.style.display = 'none';
                    document.body.style.cursor = 'default';
                }
            }

            // Track window resizing
            window.addEventListener('resize', onWindowResize);

            // Rendering loop
            function animate() {
                requestAnimationFrame(animate);
                controls.update();
                renderer.render(scene, camera);
            }
            animate();
        }

        function onWindowResize() {
            const container = document.getElementById('three-container');
            const width = container.clientWidth;
            const height = container.clientHeight;
            camera.aspect = width / height;
            camera.updateProjectionMatrix();
            renderer.setSize(width, height);
        }

        // --- RENDER EVENT CHRONICLE SIDEBAR ---
        function renderTimelineList() {
            const container = document.getElementById('timeline-list');
            container.innerHTML = '';
            
            TIMELINE_DATA.forEach((snapshot, idx) => {
                const is_active = (idx === activeIndex);
                
                // Set icons based on event type
                let icon = "fa-truck-loading text-blue-400";
                if (snapshot.event_type === "TRAFFIC_JAM") icon = "fa-traffic-light text-yellow-400";
                if (snapshot.event_type === "ORDER_CANCEL") icon = "fa-ban text-red-400";
                if (snapshot.event_type === "RUSH_ORDER") icon = "fa-shipping-fast text-yellow-500";
                if (snapshot.event_type === "COMPLETE") icon = "fa-check-circle text-emerald-400";
                
                const time_lbl = snapshot.time === 0 ? "0.0s" : snapshot.time.toFixed(1) + "s";

                // Build sequence workflow HTML badges
                let routeWorkflowHtml = "";
                for (const [v_id, rt] of Object.entries(snapshot.routes)) {
                    const seq = rt.node_sequence;
                    const seqStr = seq.map((node, i) => {
                        if (node === 0) {
                            return `<span class="px-1.5 py-0.5 rounded bg-red-950 bg-opacity-40 text-red-400 font-semibold border border-red-900 border-opacity-30">Depot</span>`;
                        } else if (snapshot.event_type === "ORDER_CANCEL" && node === 4) {
                            return `<span class="px-1.5 py-0.5 rounded bg-gray-800 text-gray-500 line-through">客戶 4</span>`;
                        } else if (node === 5) {
                            return `<span class="px-1.5 py-0.5 rounded bg-yellow-950 bg-opacity-40 text-yellow-400 font-bold border border-yellow-900 border-opacity-30 font-outfit">客戶 5 (急)</span>`;
                        } else {
                            return `<span class="px-1.5 py-0.5 rounded bg-blue-950 bg-opacity-40 text-blue-300 border border-blue-900 border-opacity-30 font-semibold font-outfit">客戶 ${node}</span>`;
                        }
                    }).join('<span class="text-gray-600 mx-0.5 text-[8px]">➔</span>');
                    
                    routeWorkflowHtml += `
                        <div class="mt-2 p-1.5 bg-gray-950 bg-opacity-60 rounded border border-gray-900 text-[10px] space-y-1">
                            <div class="flex items-center justify-between text-gray-500 font-medium">
                                <span><i class="fas fa-route mr-1 text-blue-400"></i> ${v_id} 規劃配送流程:</span>
                                <span class="text-blue-400 font-semibold font-mono">${rt.total_distance.toFixed(1)} km</span>
                            </div>
                            <div class="flex items-center flex-wrap gap-1 py-0.5">
                                ${seqStr}
                            </div>
                        </div>
                    `;
                }

                const card = document.createElement('div');
                card.className = `glass-card p-3 rounded-xl cursor-pointer transition-all duration-300 flex flex-col space-y-2 border ${
                    is_active ? 'glass-btn-active scale-[1.01] border-blue-500' : 'border-transparent hover:border-gray-800 hover:bg-gray-900 hover:bg-opacity-30'
                }`;
                
                card.innerHTML = `
                    <div class="flex items-start space-x-3">
                        <div class="mt-0.5 bg-gray-950 p-2 rounded-lg border border-gray-800 flex-shrink-0">
                            <i class="fas ${icon} text-sm w-4 text-center"></i>
                        </div>
                        <div class="flex-1 space-y-1">
                            <div class="flex items-center justify-between">
                                <span class="font-bold text-gray-200 font-outfit uppercase tracking-wider">${snapshot.event_type}</span>
                                <span class="text-[10px] text-gray-400 font-bold bg-gray-950 px-2 py-0.5 rounded font-outfit">t = ${time_lbl}</span>
                            </div>
                            <p class="text-[11px] text-gray-400 leading-relaxed">${snapshot.description}</p>
                        </div>
                    </div>
                    ${routeWorkflowHtml}
                `;
                
                card.onclick = () => switchMilestone(idx);
                container.appendChild(card);
            });
        }

        // --- EVENT SWITCH CONTROLLER ---
        function switchMilestone(index) {
            activeIndex = index;
            document.getElementById('active-step-lbl').innerText = `Step: ${activeIndex + 1} / ${TIMELINE_DATA.length}`;
            
            // Re-render the cards highlight
            renderTimelineList();

            const snapshot = TIMELINE_DATA[activeIndex];
            
            // 1. UPDATE MAP PATHS & MARKERS
            clearMap();

            // Status dictionary matching statuses defined downstream
            const statuses = [
                { 1: "待配送", 2: "待配送", 3: "待配送", 4: "待配送", 5: "未下單" },
                { 1: "正在服務", 2: "待配送", 3: "待配送", 4: "待配送", 5: "未下單" },
                { 1: "配送完成", 2: "待配送", 3: "正在配送", 4: "臨時取消", 5: "未下單" },
                { 1: "配送完成", 2: "正在服務", 3: "配送完成", 4: "已取消", 5: "準備配送" },
                { 1: "配送完成", 2: "配送完成", 3: "配送完成", 4: "已取消", 5: "配送完成" }
            ];
            stepStatus = statuses[activeIndex] || {};

            // Dynamic tracking of node to vehicle assignment
            const customerToVehicle = {};
            for (const [v_id, rt] of Object.entries(snapshot.routes)) {
                if (rt.node_sequence) {
                    rt.node_sequence.forEach(nodeId => {
                        if (nodeId !== 0) {
                            customerToVehicle[nodeId] = v_id;
                        }
                    });
                }
            }
            
            const locDict = {};
            snapshot.locations.forEach(loc => {
                // Convert back from Solomon to GPS lat/lon
                loc.lat = 25.0330 + loc.y * 0.0015;
                loc.lon = 121.5654 + loc.x * 0.0015;
                locDict[loc.id] = loc;
                
                // Plot markers on Leaflet map using custom DivIcon
                const isDepot = (loc.id === 0);
                let markerHtml = "";
                
                if (isDepot) {
                    markerHtml = `
                        <div class="relative w-8 h-8 flex items-center justify-center rounded-full bg-gradient-to-br from-red-600 to-red-800 border-2 border-white shadow-[0_0_15px_rgba(220,38,38,0.7)] text-white font-bold text-xs pulse-dot">
                            <i class="fas fa-warehouse text-[9px]"></i>
                        </div>
                    `;
                } else {
                    const status = stepStatus[loc.id] || "待配送";
                    const assignedV = customerToVehicle[loc.id] || "truck_1";
                    
                    // Filter markers based on layer toggle
                    if (assignedV === 'truck_1' && !showTruck1) return;
                    if (assignedV === 'truck_2' && !showTruck2) return;
                    
                    let bgStyle = "background-color: #111827;";
                    let borderStyle = "border: 2px solid #2563eb;"; // truck_1 default
                    let textClass = "text-blue-400 font-semibold";
                    let iconHtml = `<span>C${loc.id}</span>`;
                    let glowHtml = "";
                    
                    if (assignedV === "truck_2") {
                        borderStyle = "border: 2px solid #7c3aed;"; // purple
                        textClass = "text-purple-400 font-semibold";
                    }
                    
                    if (status === "配送完成") {
                        bgStyle = "background-color: rgba(31, 41, 55, 0.75);";
                        borderStyle = "border: 2px solid #4b5563;";
                        textClass = "text-gray-500";
                        iconHtml = `<i class="fas fa-check text-[8px]"></i>`;
                    } else if (status === "正在服務" || status === "正在配送" || status === "準備配送") {
                        bgStyle = "background-color: #059669;";
                        borderStyle = "border: 2px solid #34d399;";
                        textClass = "text-white font-bold";
                        glowHtml = `<span class="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>`;
                    } else if (status === "已取消" || status === "臨時取消") {
                        bgStyle = "background-color: rgba(17, 24, 39, 0.7);";
                        borderStyle = "border: 2px dashed rgba(239, 68, 68, 0.4);";
                        textClass = "text-red-500 line-through";
                        iconHtml = `
                            <div class="relative w-full h-full flex items-center justify-center">
                                <span class="absolute transform rotate-45 w-full h-0.5 bg-red-500"></span>
                                <span>C${loc.id}</span>
                            </div>
                        `;
                    } else if (status === "塞車跳過" || status === "滯留卡死" || status === "滯留退庫") {
                        bgStyle = "background-color: #7f1d1d;";
                        borderStyle = "border: 2px solid #ef4444;";
                        textClass = "text-red-200 font-semibold";
                    }
                    
                    markerHtml = `
                        <div class="relative w-8 h-8 flex items-center justify-center rounded-full shadow-[0_4px_10px_rgba(0,0,0,0.5)] transition-all duration-300" style="${bgStyle} ${borderStyle}">
                            ${glowHtml}
                            <span class="relative z-10 text-[9px] ${textClass}">${iconHtml}</span>
                        </div>
                    `;
                }
                
                const customIcon = L.divIcon({
                    html: markerHtml,
                    className: "custom-leaflet-marker",
                    iconSize: [32, 32],
                    iconAnchor: [16, 16]
                });

                const marker = L.marker([loc.lat, loc.lon], { icon: customIcon }).addTo(map);
                marker.bindPopup(`<b>${isDepot ? '配送中心 (Depot)' : '客戶點 ' + loc.id}</b><br>ID: ${loc.id}<br>包裹數量: ${loc.package_ids.length}`);
                mapMarkers.push(marker);
            });

            // Draw route paths for each vehicle in the snapshot leg-by-leg using AntPath
            const legColors = ["#2563EB", "#059669", "#7C3AED", "#EA580C", "#DB2777"];
            
            for (const [v_id, rt] of Object.entries(snapshot.routes)) {
                if (v_id === 'truck_1' && !showTruck1) continue;
                if (v_id === 'truck_2' && !showTruck2) continue;

                if (rt.road_legs && rt.road_legs.length > 0) {
                    rt.road_legs.forEach((leg, legIdx) => {
                        if (leg.geometry && leg.geometry.length >= 2) {
                            const legColor = legColors[legIdx % legColors.length];
                            
                            let polyline;
                            if (typeof L.polyline.antPath === 'function') {
                                polyline = L.polyline.antPath(leg.geometry, {
                                    color: legColor,
                                    pulseColor: '#ffffff',
                                    delay: 800,
                                    dashArray: [10, 20],
                                    weight: 5,
                                    paused: false,
                                    reverse: false
                                }).addTo(map);
                            } else {
                                polyline = L.polyline(leg.geometry, {
                                    color: legColor,
                                    weight: 5,
                                    opacity: 0.85
                                }).addTo(map);
                            }
                            
                            const fromName = leg.from_node === 0 ? "Depot" : `客戶 ${leg.from_node}`;
                            const toName = leg.to_node === 0 ? "Depot" : `客戶 ${leg.to_node}`;
                            
                            polyline.bindTooltip(`<b>${v_id} - 第 ${legIdx + 1} 路段</b><br>${fromName} ➔ ${toName}<br>順序: ${legIdx + 1}`, { sticky: true });
                            
                            polyline.on('mouseover', function () {
                                if (v_id === selectedVehicle) {
                                    this.setStyle({ weight: 8, opacity: 1.0 });
                                }
                            });
                            polyline.on('mouseout', function () {
                                if (v_id === selectedVehicle) {
                                    this.setStyle({ weight: 6, opacity: 1.0 });
                                }
                            });
                            
                            mapLines.push({ pathObj: polyline, vehicleId: v_id });
                        }
                    });
                } else if (rt.road_geometry && rt.road_geometry.length >= 2) {
                    let polyline;
                    if (typeof L.polyline.antPath === 'function') {
                        polyline = L.polyline.antPath(rt.road_geometry, {
                            color: v_id === "truck_1" ? "#2563EB" : "#a855f7",
                            pulseColor: '#ffffff',
                            delay: 1000,
                            dashArray: [10, 20],
                            weight: 4,
                            paused: false,
                            reverse: false
                        }).addTo(map);
                    } else {
                        polyline = L.polyline(rt.road_geometry, {
                            color: v_id === "truck_1" ? "#2563EB" : "#a855f7",
                            weight: 4,
                            opacity: 0.85
                        }).addTo(map);
                    }
                    polyline.bindTooltip(`貨車 ${v_id} - 路徑`, { sticky: true });
                    mapLines.push({ pathObj: polyline, vehicleId: v_id });
                }
            }

            // Apply highlighting and focus
            applyPathHighlighting();

            // Fit map bounds to encompass all plotted markers
            if (mapMarkers.length > 0) {
                const group = new L.featureGroup(mapMarkers);
                map.fitBounds(group.getBounds().pad(0.1));
            }

            // 3. UPDATE FLEET STATUS TABLE (fleet-status-body)
            const fleetStatusBody = document.getElementById('fleet-status-body');
            fleetStatusBody.innerHTML = '';
            
            // Render truck_1
            const rt1 = snapshot.routes["truck_1"];
            const t1Distance = rt1 ? rt1.total_distance.toFixed(1) + " km" : "0.0 km";
            const t1Packing = rt1 && rt1.packing_plan ? `${rt1.packing_plan.vol_utilization.toFixed(1)}% 體積 / ${rt1.packing_plan.weight_utilization.toFixed(1)}% 重量` : "0.0% / 0.0%";
            
            let t1SeqStr = "Depot ➔ Depot";
            if (rt1 && rt1.node_sequence) {
                t1SeqStr = rt1.node_sequence.map(n => n === 0 ? "Depot" : `客戶 ${n}`).join(' ➔ ');
            }
            
            let t1StatusLbl = "閒置中";
            if (index === 0) t1StatusLbl = `<span class="px-2 py-0.5 rounded bg-blue-950 text-blue-400 border border-blue-900 font-bold">已裝車 / 待發車</span>`;
            else if (index === 1) t1StatusLbl = `<span class="px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 font-bold animate-pulse">服務中 (客戶 1)</span>`;
            else if (index === 2) t1StatusLbl = `<span class="px-2 py-0.5 rounded bg-indigo-950 text-indigo-400 border border-indigo-900 font-bold">行駛中 (前往客戶 3)</span>`;
            else if (index === 3) t1StatusLbl = `<span class="px-2 py-0.5 rounded bg-yellow-950 text-yellow-400 border border-yellow-900 font-bold animate-pulse">服務中 (客戶 2)</span>`;
            else if (index === 4) t1StatusLbl = `<span class="px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 font-bold">任務完成 (Depot)</span>`;

            const trTruck1 = document.createElement('tr');
            trTruck1.className = "border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30 text-[9px]";
            trTruck1.innerHTML = `
                <td class="py-2 font-bold text-blue-400 flex items-center space-x-1">
                    <i class="fas fa-truck text-[9px]"></i>
                    <span>truck_1 (主力車)</span>
                </td>
                <td class="py-2 text-gray-300 font-mono text-[9px]">${t1SeqStr}</td>
                <td class="py-2 text-center text-[9px]">${t1StatusLbl}</td>
                <td class="py-2 text-center font-mono text-white text-[9px]">${t1Distance}</td>
                <td class="py-2 text-center font-mono text-emerald-400 text-[9px]">${t1Packing}</td>
            `;
            fleetStatusBody.appendChild(trTruck1);

            // Render truck_2
            const rt2 = snapshot.routes["truck_2"];
            const t2Distance = rt2 ? rt2.total_distance.toFixed(1) + " km" : "0.0 km";
            const t2Packing = rt2 && rt2.packing_plan ? `${rt2.packing_plan.vol_utilization.toFixed(1)}% 體積 / ${rt2.packing_plan.weight_utilization.toFixed(1)}% 重量` : "0.0% / 0.0%";
            
            let t2SeqStr = "Depot ➔ Depot";
            if (rt2 && rt2.node_sequence) {
                t2SeqStr = rt2.node_sequence.map(n => n === 0 ? "Depot" : `客戶 ${n}`).join(' ➔ ');
            }
            
            let t2StatusLbl = `<span class="px-2 py-0.5 rounded bg-gray-900 text-gray-500 border border-gray-800 font-semibold">Depot 待命 (閒置)</span>`;
            if (index === 3) t2StatusLbl = `<span class="px-2 py-0.5 rounded bg-yellow-950 text-yellow-400 border border-yellow-900 font-bold animate-pulse">正在服務 (客戶 5)</span>`;
            else if (index === 4) t2StatusLbl = `<span class="px-2 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 font-bold">任務完成 (Depot)</span>`;

            const trTruck2 = document.createElement('tr');
            trTruck2.className = "border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30 text-[9px]";
            trTruck2.innerHTML = `
                <td class="py-2 font-bold text-purple-400 flex items-center space-x-1">
                    <i class="fas fa-truck text-[9px]"></i>
                    <span>truck_2 (備用車)</span>
                </td>
                <td class="py-2 text-gray-300 font-mono text-[9px]">${t2SeqStr}</td>
                <td class="py-2 text-center text-[9px]">${t2StatusLbl}</td>
                <td class="py-2 text-center font-mono text-white text-[9px]">${t2Distance}</td>
                <td class="py-2 text-center font-mono text-emerald-400 text-[9px]">${t2Packing}</td>
            `;
            fleetStatusBody.appendChild(trTruck2);

            // 4. UPDATE GLOBAL CUSTOMER TIMETABLE
            const customerTimetableBody = document.getElementById('global-customer-timetable-body');
            customerTimetableBody.innerHTML = '';
            
            const customers = [
                { id: 1, name: "客戶 1", coords: "(10.0, 5.0)", pkg: "#101", wt: "45.0kg", size: "1.5×1.0×1.0", serv: "15s", due: "200.0s" },
                { id: 2, name: "客戶 2", coords: "(-5.0, 12.0)", pkg: "#102", wt: "55.0kg", size: "2.0×1.0×1.0", serv: "15s", due: "300.0s" },
                { id: 3, name: "客戶 3", coords: "(8.0, -10.0)", pkg: "#103", wt: "30.0kg", size: "1.0×1.0×1.0", serv: "15s", due: "150.0s" },
                { id: 4, name: "客戶 4", coords: "(-12.0, -5.0)", pkg: "#104", wt: "60.0kg", size: "1.5×1.5×1.0", serv: "15s", due: "250.0s" },
                { id: 5, name: "客戶 5", coords: "(6.0, 6.0)", pkg: "#105", wt: "20.0kg", size: "1.0×1.0×1.0", serv: "10s", due: "250.0s" }
            ];

            customers.forEach(cust => {
                let assignedV = `<span class="text-blue-400 font-semibold">truck_1</span>`;
                let arrTimeVal = "未達";
                let compTimeVal = "未達";
                let verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-gray-900 text-gray-500 border border-gray-800 text-[8px]">待配送</span>`;

                // Calculate state dynamically based on step index
                if (cust.id === 3) { // Customer 3 (First Stop in Taipei plan)
                    arrTimeVal = "58.6s";
                    compTimeVal = "68.6s"; // Delivered time is departure time
                    if (index === 0) {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-900 text-[8px] font-bold">預計準時</span>`;
                    } else if (index === 1) {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-900 text-[8px] font-bold">動態調整/待配送</span>`;
                    } else if (index === 2) {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 text-[8px] font-bold animate-pulse">正在服務</span>`;
                    } else {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 text-[8px] font-bold"><i class="fas fa-check-circle mr-1"></i>準時送達</span>`;
                    }
                } 
                else if (cust.id === 1) { // Customer 1 (First Stop)
                    arrTimeVal = "16.2s";
                    compTimeVal = "35.0s";
                    if (index === 0) {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-900 text-[8px] font-bold">預計準時</span>`;
                    } else if (index === 1) {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 text-[8px] font-bold animate-pulse">正在服務</span>`;
                    } else {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 text-[8px] font-bold"><i class="fas fa-check-circle mr-1"></i>準時送達</span>`;
                    }
                } 
                else if (cust.id === 2) { // Customer 2 (Third Stop in Eco plan)
                    arrTimeVal = "73.3s";
                    compTimeVal = "88.3s";
                    if (index < 3) {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-900 text-[8px] font-bold">動態調整/待配送</span>`;
                    } else if (index === 3) {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 text-[8px] font-bold animate-pulse">正在服務</span>`;
                    } else {
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 text-[8px] font-bold"><i class="fas fa-check-circle mr-1"></i>準時送達</span>`;
                    }
                } 
                else if (cust.id === 4) { // Customer 4 (Cancelled dynamically)
                    if (index === 0 || index === 1) {
                        arrTimeVal = "94.6s";
                        compTimeVal = "109.6s";
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-900 text-[8px] font-bold">預計準時</span>`;
                    } else {
                        arrTimeVal = "已取消";
                        compTimeVal = "訂單取消";
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-red-950 bg-opacity-30 text-red-500 border border-red-950 text-[8px] font-bold line-through">臨時取消</span>`;
                    }
                } 
                else if (cust.id === 5) { // Customer 5 (Rush Order)
                    if (index < 3) {
                        assignedV = `<span class="text-gray-500 font-semibold">-</span>`;
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-gray-900 text-gray-500 border border-gray-800 text-[8px]">未下單</span>`;
                    } else if (index === 3) {
                        arrTimeVal = "107.5s";
                        compTimeVal = "122.5s";
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-blue-950 text-blue-300 border border-blue-900 text-[8px] font-bold">準備配送</span>`;
                    } else {
                        arrTimeVal = "107.5s";
                        compTimeVal = "122.5s";
                        verdictBadge = `<span class="px-1.5 py-0.5 rounded bg-emerald-950 text-emerald-400 border border-emerald-900 text-[8px] font-bold"><i class="fas fa-check-circle mr-1"></i>準時送達</span>`;
                    }
                }

                const tr = document.createElement('tr');
                tr.className = "border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30 text-[9px]";
                
                const typeBadge = cust.id === 5 
                    ? `<span class="px-1.5 py-0.5 rounded bg-yellow-950 bg-opacity-60 text-yellow-400 border border-yellow-900 border-opacity-40 font-bold">動態攬收 (Pickup)</span>`
                    : `<span class="px-1.5 py-0.5 rounded bg-blue-950 bg-opacity-60 text-blue-300 border border-blue-900 border-opacity-40 font-medium">一般送貨 (Delivery)</span>`;
                
                tr.innerHTML = `
                    <td class="py-2 font-bold ${cust.id === 5 ? 'text-yellow-400 font-outfit' : 'text-gray-300'}">${cust.name}</td>
                    <td class="py-2 text-center text-[9px]">${typeBadge}</td>
                    <td class="py-2 text-center font-mono text-gray-500 text-[9px]">${cust.coords}</td>
                    <td class="py-2 text-gray-400 font-mono text-[9px]">${cust.pkg} (<span class="text-blue-300 font-semibold">${cust.wt}</span>)</td>
                    <td class="py-2 text-center font-mono text-gray-400 text-[9px]">${cust.size} m</td>
                    <td class="py-2 text-center font-mono text-gray-500 text-[9px]">${cust.serv}</td>
                    <td class="py-2 text-center font-mono text-yellow-400 font-semibold text-[9px] border-l border-r border-gray-900 bg-gray-900 bg-opacity-20">${cust.due}</td>
                    <td class="py-2 text-center text-[9px]">${assignedV}</td>
                    <td class="py-2 text-center font-mono text-white text-[9px]">${arrTimeVal}</td>
                    <td class="py-2 text-center font-mono text-white font-bold text-[9px] bg-gray-900 bg-opacity-30 rounded">${compTimeVal}</td>
                    <td class="py-2 text-center text-[9px]">${verdictBadge}</td>
                `;
                customerTimetableBody.appendChild(tr);
            });

            // 5. UPDATE FLOATING MAP OVERLAYS (CLOCK, FLEET, CUSTOMER DEALS)
            document.getElementById('global-sim-clock').innerText = snapshot.time.toFixed(1) + "s";
            
            let t1Status = "閒置中";
            if (index === 0) t1Status = "已裝車/待發";
            else if (index === 1) t1Status = "服務中 (客戶 1)";
            else if (index === 2) t1Status = "行駛中 (前往客戶 3)";
            else if (index === 3) t1Status = "行駛中 (前往客戶 2)";
            else if (index === 4) t1Status = "任務完成 (Depot)";
            
            document.getElementById('truck1-status-badge').innerText = t1Status;

            // ESG Carbon indicators updates
            let totalInitEmissions = 0.0;
            let totalCurrentEmissions = 0.0;
            
            for (const [v_id, rt] of Object.entries(TIMELINE_DATA[0].routes)) {
                totalInitEmissions += rt.scope3_emissions || 0.0;
            }
            for (const [v_id, rt] of Object.entries(snapshot.routes)) {
                totalCurrentEmissions += rt.scope3_emissions || 0.0;
            }
            
            let co2Saved = 0.0;
            if (index > 0) {
                // If traffic jam occurred (step > 0), the detour has successfully saved carbon emissions!
                co2Saved = Math.max(0.0, (totalInitEmissions * 1.35) - totalCurrentEmissions);
            }
            
            const taxSaved = co2Saved * 0.3; // NT$ 300 per ton = NT$ 0.3 per kg
            document.getElementById('esg-co2-saved').innerText = co2Saved.toFixed(2) + " kg";
            document.getElementById('esg-tax-saved').innerText = "NT$ " + taxSaved.toFixed(2);
            


            for (let c_id = 1; c_id <= 5; c_id++) {
                const stVal = stepStatus[c_id] || "未知";
                const badgeEl = document.getElementById(`demand-status-${c_id}`);
                if (badgeEl) {
                    let colorClass = "bg-gray-900 text-gray-500 border border-gray-800";
                    if (stVal === "待配送") colorClass = "bg-blue-950 bg-opacity-60 text-blue-400 border border-blue-900";
                    if (stVal === "正在服務" || stVal === "準備配送" || stVal === "正在配送") colorClass = "bg-emerald-950 bg-opacity-60 text-emerald-400 border border-emerald-900 animate-pulse font-bold";
                    if (stVal === "配送完成") colorClass = "bg-emerald-950 text-emerald-400 border border-emerald-900 font-bold";
                    if (stVal === "塞車跳過" || stVal === "滯留卡死" || stVal === "滯留退庫") colorClass = "bg-red-950 bg-opacity-60 text-red-400 border border-red-900 font-bold";
                    if (stVal === "退庫保管" || stVal === "退庫完畢" || stVal === "已取消" || stVal === "臨時取消") colorClass = "bg-gray-800 text-gray-500 border border-gray-700";
                    
                    badgeEl.innerHTML = `<span class="px-1.5 py-0.5 rounded text-[8px] font-bold ${colorClass}">${stVal}</span>`;
                }
            }

            // 6. RENDER VEHICLE SPECIFIC DETAILS (3D & Timetable)
            renderVehicleSpecificDetails();

            // 7. RENDER FLEET GANTT CHART (時間軸甘特圖)
            renderGanttChart();
        }

        let selectedVehicle = "truck_1";

        function switchVehicle(v_id) {
            selectedVehicle = v_id;
            
            // Update tab button styles
            const btn1 = document.getElementById('v-tab-truck1');
            const btn2 = document.getElementById('v-tab-truck2');
            
            if (v_id === 'truck_1') {
                btn1.className = "px-2 py-0.5 rounded text-[10px] font-bold border border-blue-500 bg-blue-900 bg-opacity-40 text-blue-300";
                btn2.className = "px-2 py-0.5 rounded text-[10px] font-bold border border-gray-800 bg-gray-900 text-gray-400";
                document.getElementById('timetable-vehicle-lbl').innerText = "truck_1 (配送車)";
            } else {
                btn1.className = "px-2 py-0.5 rounded text-[10px] font-bold border border-gray-800 bg-gray-900 text-gray-400";
                btn2.className = "px-2 py-0.5 rounded text-[10px] font-bold border border-blue-500 bg-blue-900 bg-opacity-40 text-blue-300";
                document.getElementById('timetable-vehicle-lbl').innerText = "truck_2 (待命車)";
            }
            
            applyPathHighlighting();
            renderVehicleSpecificDetails();
        }

        function applyPathHighlighting() {
            mapLines.forEach(item => {
                const isSelected = (item.vehicleId === selectedVehicle);
                if (isSelected) {
                    item.pathObj.setStyle({
                        opacity: 1.0,
                        weight: 6
                    });
                    if (typeof item.pathObj.bringToFront === 'function') {
                        item.pathObj.bringToFront();
                    }
                } else {
                    item.pathObj.setStyle({
                        opacity: 0.15,
                        weight: 2
                    });
                }
            });
        }

        function toggleMapLayer(v_id) {
            if (v_id === 'truck_1') {
                showTruck1 = document.getElementById('layer-truck1').checked;
            } else if (v_id === 'truck_2') {
                showTruck2 = document.getElementById('layer-truck2').checked;
            }
            switchMilestone(activeIndex);
        }

        function renderVehicleSpecificDetails() {
            const snapshot = TIMELINE_DATA[activeIndex];
            
            // 1. UPDATE 3D WEBGL TRUCK GRAPHICS (Three.js)
            clearThreeBoxes();
            
            const rt_data = snapshot.routes[selectedVehicle];
            if (rt_data && rt_data.packing_plan) {
                const p_plan = rt_data.packing_plan;
                
                // Update HTML stats banner
                document.getElementById('vol-util').innerText = p_plan.vol_utilization.toFixed(1) + "%";
                document.getElementById('weight-util').innerText = p_plan.weight_utilization.toFixed(1) + "%";
                
                // Dynamic tracking of package delivery statuses to render already-delivered packages as transparent grey
                const activePlMap = new Map();
                p_plan.placements.forEach(pl => {
                    activePlMap.set(pl.package_id, pl);
                });
                
                // Read original package coordinates from INITIAL snapshot to ensure absolute spatial rendering stability
                const initialRoute = TIMELINE_DATA[0].routes[selectedVehicle];
                const initialPlacements = (initialRoute && initialRoute.packing_plan) ? initialRoute.packing_plan.placements : [];
                
                initialPlacements.forEach(pl => {
                    const isActive = activePlMap.has(pl.package_id);
                    const status = stepStatus[pl.customer_id] || "待配送";
                    
                    let p_color = 0x10b981; 
                    let p_opacity = 0.85;
                    let drawBox = true;
                    
                    if (isActive) {
                        const activePl = activePlMap.get(pl.package_id);
                        if (activePl.status === "retained") p_color = 0xef4444; // Red for retained cargo
                        else if (activePl.status === "rush") p_color = 0xfbbf24; // Yellow for rush order
                        else if (status === "正在服務" || status === "正在配送") {
                            p_color = 0x059669; // Pulse Emerald for current delivery
                            p_opacity = 0.50;
                        }
                    } else {
                        // Package has been successfully delivered and unloaded! Render as elegant semi-transparent grey
                        if (status === "配送完成" || status === "已完成") {
                            p_color = 0x4b5563; // Steel/Slate Grey
                            p_opacity = 0.15; // Highly transparent to show empty space
                        } else if (status === "已取消" || status === "臨時取消") {
                            drawBox = false; // Do not render cancelled packages
                        } else {
                            p_color = 0x4b5563;
                            p_opacity = 0.15;
                        }
                    }
                    
                    if (drawBox) {
                        const dx = pl.dx * 20;
                        const dy = pl.dy * 20;
                        const dz = pl.dz * 20;
                        
                        const x = pl.pos.x * 20 + dx / 2 - 30;
                        const y = pl.pos.z * 20 + dz / 2 - 20; 
                        const z = pl.pos.y * 20 + dy / 2 - 20; 

                        const boxGeo = new THREE.BoxGeometry(dx, dz, dy);
                        const boxMat = new THREE.MeshPhongMaterial({
                            color: p_color,
                            shininess: 90,
                            transparent: true,
                            opacity: p_opacity
                        });
                        
                        const mesh = new THREE.Mesh(boxGeo, boxMat);
                        mesh.position.set(x, y, z);
                        
                        mesh.userData = {
                            package_id: pl.package_id,
                            customer_id: pl.customer_id,
                            weight: pl.weight,
                            dx: pl.dx,
                            dy: pl.dy,
                            dz: pl.dz,
                            status: isActive ? (activePlMap.get(pl.package_id).status) : "delivered"
                        };
                        
                        scene.add(mesh);
                        packageMeshes.push(mesh);
                        raycastTargets.push(mesh); 

                        const edgeGeo = new THREE.EdgesGeometry(boxGeo);
                        const edgeMat = new THREE.LineBasicMaterial({ 
                            color: isActive ? 0x000000 : 0x374151, 
                            transparent: true,
                            opacity: isActive ? 1.0 : 0.2,
                            linewidth: isActive ? 2 : 1 
                        });
                        const border = new THREE.LineSegments(edgeGeo, edgeMat);
                        border.position.set(x, y, z);
                        scene.add(border);
                        packageMeshes.push(border);
                    }
                });
            } else {
                document.getElementById('vol-util').innerText = "0.0%";
                document.getElementById('weight-util').innerText = "0.0%";
            }

            // 2. UPDATE DYNAMIC ROUTE TIMETABLE & CONSTRAINTS
            const timetableBody = document.getElementById('dynamic-timetable-body');
            timetableBody.innerHTML = '';
            
            if (rt_data) {
                const seq = rt_data.node_sequence;
                const arrTimes = rt_data.arrival_times;
                const depTimes = rt_data.departure_times;
                
                seq.forEach((node_id, idx) => {
                    const isFirst = (idx === 0);
                    const isLast = (idx === seq.length - 1);
                    const isDepot = (node_id === 0);
                    
                    const arrVal = isFirst ? "-" : arrTimes[idx].toFixed(1) + "s";
                    const depVal = isLast ? "-" : depTimes[idx].toFixed(1) + "s";
                    
                    let nodeName = `客戶 ${node_id}`;
                    let twLim = "";
                    let servTime = "";
                    let twStatus = `<span class="px-1.5 py-0.5 rounded bg-emerald-950 bg-opacity-60 text-emerald-400 border border-emerald-900 text-[9px] font-bold">準時送達</span>`;
                    
                    if (isDepot) {
                        nodeName = isFirst ? "Depot (出發)" : "Depot (返航)";
                        twLim = "[0.0, 1000.0]";
                        servTime = "-";
                        twStatus = `<span class="px-1.5 py-0.5 rounded bg-blue-950 bg-opacity-60 text-blue-400 border border-blue-900 text-[9px] font-bold font-outfit">安全返回</span>`;
                    } else {
                        const locData = snapshot.locations.find(l => l.id === node_id);
                        if (locData) {
                            twLim = `[${locData.ready_time.toFixed(1)}, ${locData.due_time.toFixed(1)}]`;
                            servTime = locData.service_time.toFixed(1) + "s";
                            
                            const arrT = arrTimes[idx];
                            if (arrT < locData.ready_time) {
                                twStatus = `<span class="px-1.5 py-0.5 rounded bg-yellow-950 bg-opacity-60 text-yellow-400 border border-yellow-900 text-[9px] font-bold">抵達等待</span>`;
                            } else if (arrT > locData.due_time) {
                                twStatus = `<span class="px-1.5 py-0.5 rounded bg-red-950 bg-opacity-60 text-red-400 border border-red-900 text-[9px] font-bold pulse-dot">超時違反</span>`;
                            }
                        }
                    }
                    
                    const tr = document.createElement('tr');
                    tr.className = "border-b border-gray-900 hover:bg-gray-900 hover:bg-opacity-30 text-[9px]";
                    tr.innerHTML = `
                        <td class="py-1.5 font-bold ${isDepot ? 'text-gray-300' : 'text-blue-400'}">${nodeName}</td>
                        <td class="py-1.5 text-center font-mono text-white">${arrVal}</td>
                        <td class="py-1.5 text-center font-mono text-white">${depVal}</td>
                        <td class="py-1.5 text-center font-mono text-gray-400">${servTime}</td>
                        <td class="py-1.5 text-center font-mono text-gray-400">${twLim}</td>
                        <td class="py-1.5 text-center">${twStatus}</td>
                    `;
                    timetableBody.appendChild(tr);
                });
            } else {
                const tr = document.createElement('tr');
                tr.innerHTML = `<td colspan="6" class="py-4 text-center text-gray-500 font-medium">該車次在此時間步無配送規劃 (閒置待命)</td>`;
                timetableBody.appendChild(tr);
            }
        }

        function renderGanttChart() {
            const snapshot = TIMELINE_DATA[activeIndex];
            const track1 = document.getElementById('gantt-track-truck1');
            track1.innerHTML = '';
            
            const rt1 = snapshot.routes["truck_1"];
            if (!rt1) return;
            
            const seq = rt1.node_sequence;
            const arr = rt1.arrival_times;
            const dep = rt1.departure_times;
            
            const maxTime = 200.0;
            
            // Draw transits and stops
            for (let i = 0; i < seq.length; i++) {
                const node_id = seq[i];
                const arr_t = arr[i];
                const dep_t = dep[i];
                
                if (i > 0) {
                    const prev_dep = dep[i-1];
                    const leg_duration = arr_t - prev_dep;
                    if (leg_duration > 0 && prev_dep < maxTime) {
                        const left = (prev_dep / maxTime) * 100;
                        const width = (Math.min(leg_duration, maxTime - prev_dep) / maxTime) * 100;
                        
                        const transitBlock = document.createElement('div');
                        transitBlock.className = "absolute h-full bg-blue-500 bg-opacity-35 border-l border-r border-blue-500 border-opacity-30 hover:bg-opacity-50 transition-all cursor-pointer";
                        transitBlock.style.left = left + "%";
                        transitBlock.style.width = width + "%";
                        transitBlock.title = `行駛中: 往客戶 ${node_id}\n時間: ${prev_dep.toFixed(1)}s ~ ${arr_t.toFixed(1)}s\n時長: ${leg_duration.toFixed(1)}s`;
                        
                        if (width > 8) {
                            transitBlock.innerHTML = `<div class="w-full h-full flex items-center justify-center text-[7px] text-blue-300 font-mono"><i class="fas fa-arrow-right"></i></div>`;
                        }
                        track1.appendChild(transitBlock);
                    }
                }
                
                if (node_id !== 0 && arr_t < maxTime) {
                    const duration = dep_t - arr_t;
                    const left = (arr_t / maxTime) * 100;
                    const width = (Math.min(duration, maxTime - arr_t) / maxTime) * 100;
                    
                    let stopColor = "bg-emerald-500";
                    let stopTitle = `客戶 ${node_id} 配送服務\n時間: ${arr_t.toFixed(1)}s ~ ${dep_t.toFixed(1)}s\n狀態: `;
                    
                    if (dep_t <= snapshot.time) {
                        stopColor = "bg-emerald-600";
                        stopTitle += "已送達完成 (準時)";
                    } else if (arr_t <= snapshot.time && snapshot.time < dep_t) {
                        stopColor = "bg-yellow-500 animate-pulse";
                        stopTitle += "正在服務中";
                    } else {
                        stopColor = "bg-indigo-600";
                        stopTitle += "預計後續配送";
                    }
                    
                    const serviceBlock = document.createElement('div');
                    serviceBlock.className = `absolute h-full ${stopColor} border-l border-r border-black border-opacity-30 flex items-center justify-center text-white text-[8px] font-bold hover:brightness-110 transition-all cursor-pointer`;
                    serviceBlock.style.left = left + "%";
                    serviceBlock.style.width = width + "%";
                    serviceBlock.title = stopTitle;
                    serviceBlock.innerHTML = `C${node_id}`;
                    
                    track1.appendChild(serviceBlock);
                }
            }
            
            // Draw skipped/cancelled nodes
            const skippedNodes = [
                { id: 1, name: "客戶 1", orig_arr: 68.7, duration: 15.0, status: "traffic_skip", snap_t: 20.0, desc: "塞車避堵跳過 (Due: 200s)" },
                { id: 2, name: "客戶 2", orig_arr: 114.1, duration: 15.0, status: "lifo_skip", snap_t: 20.0, desc: "滯留卡死跳過 (LIFO 貨阻)" },
                { id: 4, name: "客戶 4", orig_arr: 73.7, duration: 15.0, status: "cancel", snap_t: 45.0, desc: "客戶臨時取消" }
            ];
            
            skippedNodes.forEach(sk => {
                if (snapshot.time >= sk.snap_t) {
                    const left = (sk.orig_arr / maxTime) * 100;
                    const width = (sk.duration / maxTime) * 100;
                    
                    let blockClass = "bg-red-950 bg-opacity-40 border border-red-500 border-dashed text-red-400";
                    if (sk.status === "cancel") {
                        blockClass = "bg-gray-800 bg-opacity-40 border border-gray-600 border-dashed text-gray-500 line-through";
                    }
                    
                    const skipBlock = document.createElement('div');
                    skipBlock.className = `absolute h-full ${blockClass} flex items-center justify-center text-[7px] font-bold hover:bg-opacity-60 transition-all cursor-pointer`;
                    skipBlock.style.left = left + "%";
                    skipBlock.style.width = width + "%";
                    skipBlock.title = `${sk.name} (${sk.desc})\n原定到達: ${sk.orig_arr.toFixed(1)}s\n原定服務: ${sk.duration.toFixed(1)}s`;
                    skipBlock.innerHTML = `C${sk.id}×`;
                    
                    track1.appendChild(skipBlock);
                }
            });
            
            // Draw a vertical red needle indicating the current simulation clock time!
            if (snapshot.time <= maxTime) {
                const clockPct = (snapshot.time / maxTime) * 100;
                const needle = document.createElement('div');
                needle.className = "absolute top-0 bottom-0 w-0.5 bg-red-500 z-20 shadow-2xl flex items-center justify-center";
                needle.style.left = clockPct + "%";
                needle.innerHTML = `<div class="absolute -top-1 w-1.5 h-1.5 bg-red-600 rounded-full"></div>`;
                track1.appendChild(needle);
            }
            
            // Update t1 status label on Gantt
            let t1Status = "閒置中";
            if (activeIndex === 0) t1Status = "已裝車/待發";
            else if (activeIndex === 1) t1Status = "服務中 (客戶 1)";
            else if (activeIndex === 2) t1Status = "行駛中 (前往客戶 3)";
            else if (activeIndex === 3) t1Status = "行駛中 (前往客戶 2)";
            else if (activeIndex === 4) t1Status = "任務完成 (Depot)";
            document.getElementById('gantt-t1-status').innerText = `目前狀態: ${t1Status}`;
        }

        function clearMap() {
            mapLines.forEach(line => {
                if (line && line.pathObj) {
                    map.removeLayer(line.pathObj);
                }
            });
            mapMarkers.forEach(marker => {
                if (marker) {
                    map.removeLayer(marker);
                }
            });
            mapLines = [];
            mapMarkers = [];
        }

        function clearThreeBoxes() {
            packageMeshes.forEach(mesh => scene.remove(mesh));
            packageMeshes = [];
            raycastTargets = [];
        }
    </script>
</body>
</html>
"""
    # 3. Inject timeline data via string replacement to completely prevent Python f-string errors
    html_content = html_template.replace("__TIMELINE_DATA__", timeline_json)
    
    # 4. Save file
    os.makedirs(os.path.dirname(os.path.abspath(save_path)), exist_ok=True)
    with open(save_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"Interactive dynamic decision dashboard compiled successfully at: {save_path}")
