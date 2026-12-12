"use client";
import { useState, useRef, useEffect, useMemo } from "react";
import ReactMarkdown from "react-markdown";

type ToolEvent = {
  name: string;
  status: "running" | "done";
};

type Message = {
  role: "user" | "assistant";
  content: string;
  tools?: ToolEvent[];
};

type DomainMode = "all" | "air" | "rail";
type InputMode = "auto" | "flight" | "train" | "policy";

type BoardItem = {
  id: string;
  code: string;
  name: string;
  route: string;
  corridor: CorridorId | null;
  status: string;
  badge: "badge-green" | "badge-orange" | "badge-red";
  mode: "air" | "rail";
  query: string;
};

type CorridorId = "BOM-DEL" | "DEL-CCU" | "BLR-BOM" | "DEL-BLR" | "BOM-MAA";

const GOOGLE_FONT = `@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Space+Mono:wght@400;700&family=DM+Sans:wght@400;500&display=swap');`;

const BOARD_ITEMS: BoardItem[] = [
  {
    id: "ai864",
    code: "AI864",
    name: "BOM → DEL",
    route: "Air India · T2",
    corridor: "BOM-DEL",
    status: "ACTIVE",
    badge: "badge-green",
    mode: "air",
    query: "Check live status of flight AI864",
  },
  {
    id: "12951",
    code: "12951",
    name: "Mumbai Rajdhani",
    route: "MMCT → NDLS",
    corridor: "BOM-DEL",
    status: "ON TIME",
    badge: "badge-green",
    mode: "rail",
    query: "Live status of train 12951",
  },
  {
    id: "ai101",
    code: "AI101",
    name: "DEL → LHR",
    route: "Air India · T3",
    corridor: "BOM-DEL",
    status: "+15 MIN",
    badge: "badge-orange",
    mode: "air",
    query: "Check live status of flight AI101",
  },
  {
    id: "12301",
    code: "12301",
    name: "Howrah Rajdhani",
    route: "HWH → NDLS",
    corridor: "DEL-CCU",
    status: "+12 MIN",
    badge: "badge-orange",
    mode: "rail",
    query: "Live status of train 12301",
  },
  {
    id: "6e204",
    code: "6E204",
    name: "BLR → BOM",
    route: "IndiGo · T1",
    corridor: "BLR-BOM",
    status: "ON TIME",
    badge: "badge-green",
    mode: "air",
    query: "Check live status of flight 6E204",
  },
  {
    id: "11301",
    code: "11301",
    name: "Udyan Exp",
    route: "CSMT → SBC",
    corridor: "BLR-BOM",
    status: "ON TIME",
    badge: "badge-green",
    mode: "rail",
    query: "Show route of train 11301",
  },
  {
    id: "16031",
    code: "16031",
    name: "Andaman Exp",
    route: "MAS → SVDK",
    corridor: "BOM-MAA",
    status: "CANCELLED",
    badge: "badge-red",
    mode: "rail",
    query: "Live status of train 16031",
  },
];

const QUICK_CHIPS = [
  { label: "✈️ Flight AI864", query: "Check live status of flight AI864" },
  { label: "🧳 Air India Baggage", query: "What is Air India hand baggage weight and size limit?" },
  { label: "🚆 Train 22225", query: "Live status of train 22225" },
  { label: "🗺️ Route 11301", query: "Show route of train 11301" },
  { label: "📋 Denied Boarding Rules", query: "What compensation is provided for denied boarding?" },
];

const TOOL_LABELS: Record<string, { running: string; done: string }> = {
  get_flight_status: { running: "Fetching live flight status...", done: "Flight status retrieved" },
  lookup_airport: { running: "Resolving airport IATA code...", done: "Airport code resolved" },
  search_air_india_policy: { running: "Searching Air India policy PDFs...", done: "Policy rules retrieved" },
  get_train_info: { running: "Fetching train schedule...", done: "Train schedule retrieved" },
  check_live_status: { running: "Pinging live rail status...", done: "Live rail status retrieved" },
  web_search: { running: "Searching the web...", done: "Web results retrieved" },
  get_current_time: { running: "Checking current time...", done: "Time checked" },
};



function detectCorridor(text: string): CorridorId | null {
  const t = text.toLowerCase();
  if (!t.trim()) return null;
  if (t.includes("ai864") || t.includes("12951") || t.includes("ai101") || (t.includes("bom") && t.includes("del")) || (t.includes("mumbai") && t.includes("delhi"))) {
    return "BOM-DEL";
  }
  if (t.includes("12301") || t.includes("howrah") || t.includes("ccu") || t.includes("kolkata")) {
    return "DEL-CCU";
  }
  if (t.includes("6e204") || t.includes("11301") || t.includes("udyan") || t.includes("bengaluru") || t.includes("blr")) {
    return "BLR-BOM";
  }
  if (t.includes("16031") || t.includes("maa") || t.includes("chennai")) {
    return "BOM-MAA";
  }
  if (t.includes("del") || t.includes("delhi")) return "BOM-DEL";
  if (t.includes("bom") || t.includes("mumbai")) return "BLR-BOM";
  return null;
}

function detectTask(text: string) {
  const t = text.toLowerCase();
  if (t.includes("flight") || t.includes("airport") || t.includes("iata") || t.includes("ai864") || t.includes("ai101") || t.includes("6e204")) return "flight";
  if (t.includes("baggage") || t.includes("policy") || t.includes("refund") || t.includes("cancel") || t.includes("air india") || t.includes("denied")) return "policy";
  if (t.includes("live") || t.includes("status") || t.includes("running")) return "live";
  if (t.includes("route") || t.includes("stops") || t.includes("station")) return "route";
  return "search";
}

const STYLES = `
${GOOGLE_FONT}

:root {
  --bg: #09090B;
  --bg2: #0F0F12;
  --bg3: #141418;
  --surface: #18181B;
  --surface2: #27272A;
  --border: rgba(255,255,255,0.08);
  --border2: rgba(255,255,255,0.15);
  --accent: #38BDF8;
  --accent-dim: rgba(56,189,248,0.12);
  --accent-glow: rgba(56,189,248,0.28);
  --amber: #F59E0B;
  --amber-dim: rgba(245,158,11,0.14);
  --green: #10B981;
  --green-dim: rgba(16,185,129,0.12);
  --red: #F87171;
  --text: #FAFAFA;
  --text2: #D4D4D8;
  --text3: #94A3B8;
}

/* Mode-based visual identity overrides */
.theme-air {
  --accent: #38BDF8;
  --accent-dim: rgba(56,189,248,0.14);
  --accent-glow: rgba(56,189,248,0.3);
}

.theme-rail {
  --accent: #10B981;
  --accent-dim: rgba(16,185,129,0.14);
  --accent-glow: rgba(16,185,129,0.3);
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body, #root {
  background: var(--bg);
  color: var(--text);
  font-family: 'DM Sans', sans-serif;
  height: 100vh;
  overflow: hidden;
}

.app {
  display: flex;
  height: 100vh;
  overflow: hidden;
  position: relative;
  background: var(--bg);
}

/* === BACKGROUND MOTIFS (RAIL GRID vs AIR RADAR) === */
.bg-grid {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
  background-image:
    linear-gradient(rgba(255,255,255,0.025) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255,255,255,0.025) 1px, transparent 1px);
  background-size: 44px 44px;
  mask-image: radial-gradient(ellipse 85% 75% at 55% 40%, black 35%, transparent 100%);
  transition: opacity 0.4s;
}

.theme-rail .bg-grid {
  background-image:
    linear-gradient(rgba(16,185,129,0.05) 1px, transparent 1px),
    linear-gradient(90deg, rgba(16,185,129,0.05) 1px, transparent 1px);
  background-size: 36px 36px;
}

.radar-rings {
  position: fixed;
  right: 8%;
  top: 18%;
  width: 560px;
  height: 560px;
  pointer-events: none;
  z-index: 0;
  opacity: 0.16;
  transition: opacity 0.5s ease;
}

.theme-air .radar-rings { opacity: 0.35; }
.theme-rail .radar-rings { opacity: 0.08; }

/* === SIDEBAR (WATCHLIST) === */
.sidebar {
  width: 280px;
  min-width: 280px;
  background: var(--bg2);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  z-index: 10;
  position: relative;
}

.sidebar::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, var(--accent), transparent);
  opacity: 0.7;
  transition: background 0.3s;
}

.sidebar-header {
  padding: 20px 18px 16px;
  border-bottom: 1px solid var(--border);
}

.logo-row {
  display: flex;
  align-items: center;
  gap: 11px;
}

.logo-icon {
  width: 36px;
  height: 36px;
  background: var(--accent);
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  color: #080B12;
  font-weight: 700;
  transition: background 0.3s;
}

.logo-text {
  font-family: 'Space Grotesk', sans-serif;
  font-weight: 700;
  font-size: 17px;
  letter-spacing: -0.4px;
  color: var(--text);
}

.logo-sub {
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  color: var(--accent);
  letter-spacing: 1.8px;
  text-transform: uppercase;
  margin-top: 1px;
  transition: color 0.3s;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--green-dim);
  border: 1px solid rgba(34,211,160,0.22);
  border-radius: 20px;
  padding: 4px 10px;
  font-family: 'Space Mono', monospace;
  font-size: 9.5px;
  color: var(--green);
  letter-spacing: 0.6px;
  margin-top: 12px;
}

.status-dot {
  width: 6px; height: 6px;
  background: var(--green);
  border-radius: 50%;
  animation: pulse 2s ease-in-out infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.45; transform: scale(0.8); }
}

.sidebar-body {
  flex: 1;
  overflow-y: auto;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.new-chat-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: 100%;
  padding: 10px;
  background: var(--accent);
  color: #080B12;
  border: none;
  border-radius: 10px;
  font-family: 'Space Grotesk', sans-serif;
  font-weight: 700;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
}

.new-chat-btn:hover { filter: brightness(1.08); transform: translateY(-1px); }

.section-label {
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  color: var(--text3);
  letter-spacing: 2px;
  text-transform: uppercase;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.mode-tabs {
  display: flex;
  gap: 5px;
  margin-bottom: 10px;
}

.mode-tab {
  flex: 1;
  padding: 6px 6px;
  border-radius: 8px;
  border: 1px solid var(--border);
  background: var(--bg3);
  color: var(--text3);
  font-family: 'Space Mono', monospace;
  font-size: 9.5px;
  letter-spacing: 0.6px;
  cursor: pointer;
  transition: all 0.2s;
}

.mode-tab.active {
  background: var(--accent-dim);
  border-color: var(--accent);
  color: var(--accent);
}

/* Watchlist Cards */
.watch-card {
  width: 100%;
  padding: 10px 11px;
  background: var(--bg3);
  border: 1px solid var(--border);
  border-radius: 10px;
  cursor: pointer;
  text-align: left;
  transition: all 0.2s;
  margin-bottom: 7px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.watch-card:hover {
  background: var(--surface);
  border-color: var(--accent);
  transform: translateX(2px);
}

.watch-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
}

.watch-code {
  font-family: 'Space Mono', monospace;
  font-size: 11px;
  font-weight: 700;
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 6px;
}

.watch-sub {
  font-size: 11px;
  color: var(--text2);
  display: flex;
  justify-content: space-between;
}

.sidebar-footer {
  margin-top: auto;
  margin-bottom: 44px;
  padding: 10px 12px;
  background: var(--bg3);
  border: 1px solid var(--border);
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  font-family: 'Space Mono', monospace;
  font-size: 10px;
  color: var(--text3);
}

/* === MAIN CHAT AREA === */
.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  position: relative;
}

/* === SOLARI SPLIT-FLAP DEPARTURE BOARD === */
.solari-bar {
  background: #06080E;
  border-bottom: 1px solid var(--border2);
  padding: 7px 14px;
  display: flex;
  align-items: center;
  gap: 10px;
  z-index: 5;
  overflow-x: auto;
  scrollbar-width: none;
}

.solari-bar::-webkit-scrollbar { display: none; }

.solari-tag {
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  color: var(--accent);
  letter-spacing: 1.5px;
  padding: 4px 8px;
  border: 1px solid var(--accent-dim);
  background: var(--accent-dim);
  border-radius: 5px;
  white-space: nowrap;
  flex-shrink: 0;
}

.solari-list {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.solari-flap {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 10px;
  background: linear-gradient(180deg, #151A2B 0%, #101422 49%, #0B0E18 51%, #121728 100%);
  border: 1px solid rgba(255,255,255,0.1);
  border-radius: 6px;
  cursor: pointer;
  white-space: nowrap;
  transition: all 0.2s;
  position: relative;
  animation: solariFlip 0.55s ease-out;
}

.solari-flap::after {
  content: '';
  position: absolute;
  left: 0; right: 0;
  top: 50%;
  height: 1px;
  background: rgba(0,0,0,0.55);
  pointer-events: none;
}

.solari-flap:hover {
  border-color: var(--accent);
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.4);
}

@keyframes solariFlip {
  0% { transform: rotateX(-75deg); opacity: 0.4; }
  60% { transform: rotateX(12deg); opacity: 1; }
  100% { transform: rotateX(0deg); }
}

.flap-code {
  font-family: 'Space Mono', monospace;
  font-size: 11px;
  font-weight: 700;
  color: #FBBF24;
  letter-spacing: 0.5px;
}

.flap-name {
  font-family: 'DM Sans', sans-serif;
  font-size: 11px;
  color: var(--text2);
}

.ticker-badge {
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 700;
  letter-spacing: 0.4px;
}

.badge-green { background: rgba(16,185,129,0.15); color: var(--green); }
.badge-orange { background: var(--amber-dim); color: var(--amber); }
.badge-red { background: rgba(248,113,113,0.16); color: var(--red); }

/* === MESSAGES & HERO STAGE === */
.stage {
  flex: 1;
  position: relative;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  z-index: 2;
}

.messages-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 24px 28px 140px;
}

.messages-scroll::-webkit-scrollbar { width: 5px; }
.messages-scroll::-webkit-scrollbar-thumb { background: var(--border2); border-radius: 3px; }

.messages-inner {
  max-width: 800px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.hero-center {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 24px 24px 48px;
  z-index: 3;
}

.hero-badge {
  font-family: 'Space Mono', monospace;
  font-size: 10px;
  letter-spacing: 2px;
  text-transform: uppercase;
  color: var(--accent);
  background: var(--accent-dim);
  border: 1px solid rgba(255,255,255,0.08);
  padding: 5px 12px;
  border-radius: 20px;
  margin-bottom: 16px;
}

.hero-title {
  font-family: 'Space Grotesk', sans-serif;
  font-weight: 700;
  font-size: clamp(28px, 4vw, 40px);
  letter-spacing: -0.03em;
  line-height: 1.15;
  color: var(--text);
  text-align: center;
  margin-bottom: 10px;
}

.hero-sub {
  font-size: 14px;
  color: var(--text2);
  text-align: center;
  max-width: 520px;
  line-height: 1.6;
  margin-bottom: 26px;
}

.quick-chips {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 8px;
  margin-top: 18px;
  max-width: 680px;
}

.chip {
  font-family: 'DM Sans', sans-serif;
  font-size: 12px;
  padding: 7px 13px;
  background: rgba(22,28,46,0.85);
  backdrop-filter: blur(8px);
  border: 1px solid var(--border2);
  border-radius: 20px;
  color: var(--text2);
  cursor: pointer;
  transition: all 0.2s;
}

.chip:hover {
  border-color: var(--accent);
  color: var(--text);
  background: var(--accent-dim);
  transform: translateY(-1px);
}

/* === CHAT BUBBLES === */
.msg-row {
  display: flex;
  animation: fadeUp 0.25s ease-out;
}

@keyframes fadeUp {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

.msg-row.user { justify-content: flex-end; }
.msg-row.assistant { justify-content: flex-start; }

.msg-bubble {
  max-width: 85%;
  border-radius: 16px;
  padding: 14px 18px;
  font-size: 14px;
  line-height: 1.65;
}

.msg-row.user .msg-bubble {
  background: var(--surface2);
  border: 1px solid var(--border2);
  color: var(--text);
  border-bottom-right-radius: 4px;
}

.msg-row.assistant .msg-bubble {
  background: rgba(17,22,36,0.92);
  backdrop-filter: blur(10px);
  border: 1px solid var(--border);
  color: var(--text);
  border-bottom-left-radius: 4px;
  width: 100%;
}

.agent-tag {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: 'Space Mono', monospace;
  font-size: 9.5px;
  color: var(--accent);
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 8px;
}

.agent-dot {
  width: 6px; height: 6px;
  border-radius: 50%;
  background: var(--accent);
}

/* === PROSE === */
.prose p { margin-bottom: 10px; }
.prose p:last-child { margin-bottom: 0; }
.prose ul, .prose ol { margin: 8px 0 10px 20px; }
.prose li { margin-bottom: 4px; }
.prose strong { color: #fff; font-weight: 600; }
.prose code {
  font-family: 'Space Mono', monospace;
  font-size: 12px;
  background: var(--surface2);
  padding: 2px 6px;
  border-radius: 4px;
  color: #FBBF24;
}
.prose table {
  width: 100%;
  border-collapse: collapse;
  margin: 10px 0;
  font-size: 12.5px;
}
.prose th, .prose td {
  border: 1px solid var(--border2);
  padding: 7px 10px;
  text-align: left;
}
.prose th { background: var(--surface); font-family: 'Space Mono', monospace; font-size: 11px; }

/* === TOOL PILLS === */
.tool-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 10px;
}

.tool-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 20px;
  font-family: 'Space Mono', monospace;
  font-size: 10px;
  border: 1px solid var(--border2);
  background: var(--bg3);
}

.tool-pill.running {
  border-color: rgba(56,189,248,0.4);
  background: var(--accent-dim);
  color: var(--accent);
}

.tool-pill.done {
  border-color: rgba(16,185,129,0.3);
  background: var(--green-dim);
  color: var(--green);
}

.tool-dot {
  width: 6px; height: 6px;
  border-radius: 50%;
  background: currentColor;
  animation: pulse 1.1s ease-in-out infinite;
}

.thinking-bubble {
  background: rgba(17,22,36,0.92);
  border: 1px solid var(--border);
  border-radius: 16px;
  padding: 14px 18px;
  width: 100%;
}

.spinner-row { display: flex; align-items: center; gap: 10px; }
.spinner-text { font-family: 'Space Mono', monospace; font-size: 11px; color: var(--text2); }
.think-dots { display: flex; gap: 4px; }
.think-dot {
  width: 6px; height: 6px; border-radius: 50%;
  background: var(--accent);
  animation: pulse 1s ease-in-out infinite;
}
.think-dot:nth-child(2) { animation-delay: 0.2s; }
.think-dot:nth-child(3) { animation-delay: 0.4s; }

/* === INPUT SHELL (CENTERED OR PINNED BOTTOM) === */
.input-shell {
  width: 100%;
  max-width: 760px;
  transition: all 0.4s cubic-bezier(0.22, 1, 0.36, 1);
  z-index: 6;
}

.input-docked {
  position: absolute;
  bottom: 0; left: 0; right: 0;
  background: linear-gradient(to top, var(--bg) 68%, transparent);
  padding: 14px 28px 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  z-index: 6;
}

.input-card {
  width: 100%;
  background: rgba(22,28,46,0.92);
  backdrop-filter: blur(14px);
  border: 1px solid var(--border2);
  border-radius: 16px;
  transition: border-color 0.2s, box-shadow 0.2s;
  overflow: hidden;
  box-shadow: 0 16px 40px rgba(0,0,0,0.45);
}

.input-card:focus-within {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-dim), 0 16px 40px rgba(0,0,0,0.5);
}

.input-modes {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 9px 12px 0;
}

.input-mode-chip {
  font-family: 'Space Mono', monospace;
  font-size: 10px;
  padding: 4px 10px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: transparent;
  color: var(--text3);
  cursor: pointer;
  transition: all 0.2s;
}

.input-mode-chip:hover { color: var(--text2); border-color: var(--border2); }
.input-mode-chip.active {
  background: var(--accent-dim);
  border-color: var(--accent);
  color: var(--accent);
}

.input-row {
  position: relative;
  display: flex;
  align-items: flex-end;
}

textarea.chat-input {
  width: 100%;
  background: transparent;
  border: none;
  outline: none;
  resize: none;
  color: var(--text);
  font-family: 'DM Sans', sans-serif;
  font-size: 14.5px;
  padding: 12px 54px 14px 14px;
  max-height: 120px;
  min-height: 48px;
  line-height: 1.5;
}

textarea.chat-input::placeholder { color: var(--text3); }

.send-btn, .stop-btn {
  position: absolute;
  right: 10px;
  bottom: 10px;
  width: 36px; height: 36px;
  border-radius: 10px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all 0.2s;
}

.send-btn {
  background: var(--accent);
  border: none;
  color: #080B12;
  font-weight: 700;
  font-size: 16px;
}

.send-btn:hover:not(:disabled) { filter: brightness(1.08); transform: scale(1.04); }
.send-btn:disabled { background: var(--surface2); color: var(--text3); cursor: not-allowed; }

.stop-btn {
  background: var(--surface2);
  border: 1px solid rgba(248,113,113,0.45);
  color: var(--red);
  font-size: 12px;
}

.input-hint {
  text-align: center;
  margin-top: 8px;
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  color: var(--text3);
  letter-spacing: 0.5px;
}

/* === MOBILE === */
.mobile-header {
  display: none;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: var(--bg2);
  border-bottom: 1px solid var(--border);
  z-index: 10;
}

@media (max-width: 768px) {
  .sidebar { display: none; }
  .sidebar.open { display: flex; position: fixed; inset-y: 0; left: 0; z-index: 50; }
  .mobile-header { display: flex; }
  .messages-scroll { padding: 18px 14px 140px; }
  .input-docked { padding: 12px 14px 16px; }
}

.menu-btn {
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--text2);
  width: 34px; height: 34px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 18px;
}

.overlay {
  display: none;
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.55);
  z-index: 40;
  backdrop-filter: blur(2px);
}
.overlay.show { display: block; }
`;

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState("");
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [sidebarMode, setSidebarMode] = useState<DomainMode>("all");
  const [inputMode, setInputMode] = useState<InputMode>("auto");
  const [activeTools, setActiveTools] = useState<ToolEvent[]>([]);
  const [streamingContent, setStreamingContent] = useState("");
  const [pinnedIds, setPinnedIds] = useState<string[]>(["ai864", "12951", "12301", "11301"]);
  const [lastActiveCorridor, setLastActiveCorridor] = useState<CorridorId | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const STREAM_URL = "http://localhost:8000/api/chat/stream";

  useEffect(() => {
    setSessionId(crypto.randomUUID());
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading, streamingContent, activeTools]);

  // Reactive corridor: highlights immediately while typing, or retains last queried corridor
  const typedCorridor = useMemo(() => detectCorridor(input), [input]);
  const activeCorridor = typedCorridor || lastActiveCorridor;

  // Determine visual theme from sidebar mode or inline input mode
  const visualThemeClass = useMemo(() => {
    if (sidebarMode === "air" || inputMode === "flight" || inputMode === "policy") return "theme-air";
    if (sidebarMode === "rail" || inputMode === "train") return "theme-rail";
    return "";
  }, [sidebarMode, inputMode]);

  const handleNewChat = () => {
    abortRef.current?.abort();
    setSessionId(crypto.randomUUID());
    setMessages([]);
    setActiveTools([]);
    setStreamingContent("");
    setLastActiveCorridor(null);
    setIsLoading(false);
    setIsSidebarOpen(false);
  };

  const handleStop = () => abortRef.current?.abort();

  const handleSend = async (rawText: string, overrideCorridor?: CorridorId | null) => {
    if (!rawText.trim() || isLoading) return;

    // Prefix subtle domain context if user explicitly toggled an inline mode chip
    let queryText = rawText.trim();
    if (inputMode === "flight" && !queryText.toLowerCase().includes("flight")) {
      queryText = `Flight query: ${queryText}`;
    } else if (inputMode === "train" && !queryText.toLowerCase().includes("train")) {
      queryText = `Indian Railways train query: ${queryText}`;
    } else if (inputMode === "policy" && !queryText.toLowerCase().includes("air india")) {
      queryText = `Air India policy: ${queryText}`;
    }

    const corridor = overrideCorridor ?? detectCorridor(queryText);
    if (corridor) setLastActiveCorridor(corridor);

    const userMessage: Message = { role: "user", content: rawText.trim() };
    setMessages(prev => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);
    setActiveTools([]);
    setStreamingContent("");

    const controller = new AbortController();
    abortRef.current = controller;

    let accText = "";
    let accTools: ToolEvent[] = [];

    try {
      const response = await fetch(STREAM_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: queryText, session_id: sessionId }),
        signal: controller.signal,
      });
      if (!response.ok || !response.body) {
        throw new Error("Failed to reach the backend. Is FastAPI running?");
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        const lines = buffer.split("\n\n");
        buffer = lines.pop() || "";

        for (const block of lines) {
          const line = block.trim();
          if (!line.startsWith("data:")) continue;
          const payload = JSON.parse(line.slice(5).trim());

          if (payload.type === "token") {
            accText += payload.content;
            setStreamingContent(accText);
          } else if (payload.type === "tool_start") {
            accTools = [...accTools, { name: payload.tool, status: "running" }];
            setActiveTools(accTools);
          } else if (payload.type === "tool_end") {
            accTools = accTools.map(t =>
              t.name === payload.tool && t.status === "running" ? { ...t, status: "done" } : t
            );
            setActiveTools(accTools);
          } else if (payload.type === "error") {
            throw new Error(payload.detail || "Streaming error");
          }
        }
      }

      setMessages(prev => [
        ...prev,
        {
          role: "assistant",
          content: accText || "No response received.",
          tools: accTools.length ? accTools : undefined,
        },
      ]);
    } catch (error: any) {
      if (error.name === "AbortError") {
        setMessages(prev => [
          ...prev,
          {
            role: "assistant",
            content: accText ? `${accText}\n\n*(Stopped by user)*` : "*(Generation stopped)*",
            tools: accTools.length ? accTools : undefined,
          },
        ]);
      } else {
        setMessages(prev => [
          ...prev,
          {
            role: "assistant",
            content: `**Error:** ${error.message || "Something went wrong."}\n\nMake sure FastAPI is running via \`python run.py\``,
          },
        ]);
      }
    } finally {
      abortRef.current = null;
      setStreamingContent("");
      setActiveTools([]);
      setIsLoading(false);
    }
  };

  const handleBoardClick = (item: BoardItem) => {
    setPinnedIds(prev => (prev.includes(item.id) ? prev : [item.id, ...prev].slice(0, 6)));
    handleSend(item.query, item.corridor);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend(input);
    }
  };

  const isChatStarted = messages.length > 0 || isLoading;

  const watchlistItems = BOARD_ITEMS.filter(
    item => pinnedIds.includes(item.id) && (sidebarMode === "all" || item.mode === sidebarMode)
  );

  const renderInputCard = () => (
    <div className="input-shell">
      <div className="input-card">
        <div className="input-modes">
          {(
            [
              { id: "auto", label: "✦ Auto" },
              { id: "flight", label: "✈️ Flight" },
              { id: "train", label: "🚆 Train" },
              { id: "policy", label: "📋 Policy" },
            ] as const
          ).map(m => (
            <button
              key={m.id}
              type="button"
              className={`input-mode-chip ${inputMode === m.id ? "active" : ""}`}
              onClick={() => setInputMode(m.id)}
            >
              {m.label}
            </button>
          ))}
        </div>
        <div className="input-row">
          <textarea
            className="chat-input"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={isLoading}
            placeholder={
              inputMode === "flight"
                ? "Enter flight number (e.g. AI864) or airport code (BOM, DEL)..."
                : inputMode === "train"
                  ? "Enter 5-digit train number (e.g. 12951, 11301) or route..."
                  : inputMode === "policy"
                    ? "Ask about Air India hand baggage, refunds, or denied boarding..."
                    : "Ask about trains, flights (e.g. AI864), airports, or Air India policies..."
            }
            rows={1}
          />
          {isLoading ? (
            <button type="button" className="stop-btn" onClick={handleStop} title="Stop generating">
              ■
            </button>
          ) : (
            <button
              type="button"
              className="send-btn"
              onClick={() => handleSend(input)}
              disabled={!input.trim()}
            >
              ↑
            </button>
          )}
        </div>
      </div>
      <div className="input-hint">
        ENTER to send · SHIFT+ENTER for new line{activeCorridor ? ` · CORRIDOR LOCKED: ${activeCorridor}` : ""}
      </div>
    </div>
  );

  return (
    <>
      <style dangerouslySetInnerHTML={{ __html: STYLES }} />
      <div className={`app ${visualThemeClass}`}>
        <div className="bg-grid" />

        {/* Air Mode Radar Rings Motif */}
        <svg className="radar-rings" viewBox="0 0 200 200" aria-hidden="true">
          <circle cx="100" cy="100" r="32" fill="none" stroke="rgba(56,189,248,0.24)" strokeWidth="0.6" strokeDasharray="3 3" />
          <circle cx="100" cy="100" r="62" fill="none" stroke="rgba(56,189,248,0.16)" strokeWidth="0.6" />
          <circle cx="100" cy="100" r="92" fill="none" stroke="rgba(56,189,248,0.1)" strokeWidth="0.6" strokeDasharray="4 4" />
        </svg>

        {/* Sidebar Overlay (mobile) */}
        <div className={`overlay ${isSidebarOpen ? "show" : ""}`} onClick={() => setIsSidebarOpen(false)} />

        {/* Sidebar — Pinned Trips / Live Watchlist */}
        <aside className={`sidebar ${isSidebarOpen ? "open" : ""}`}>
          <div className="sidebar-header">
            <div className="logo-row">
              <div className="logo-icon">TM</div>
              <div>
                <div className="logo-text">TrackMind</div>
                <div className="logo-sub">CONTROL ROOM · RAIL & AIR</div>
              </div>
            </div>
            <div className="status-pill">
              <div className="status-dot" />
              Live Data Connected
            </div>
          </div>

          <div className="sidebar-body">
            <button className="new-chat-btn" onClick={handleNewChat}>
              <span>+</span> New Session
            </button>

            <div>
              <div className="section-label">
                <span>Live Watchlist</span>
                <span>{watchlistItems.length}</span>
              </div>
              <div className="mode-tabs">
                {(["all", "air", "rail"] as const).map(m => (
                  <button
                    key={m}
                    className={`mode-tab ${sidebarMode === m ? "active" : ""}`}
                    onClick={() => setSidebarMode(m)}
                  >
                    {m === "all" ? "ALL" : m === "air" ? "✈ AIR" : "🚆 RAIL"}
                  </button>
                ))}
              </div>

              {watchlistItems.map(item => (
                <button
                  key={item.id}
                  className="watch-card"
                  onClick={() => {
                    handleBoardClick(item);
                    setIsSidebarOpen(false);
                  }}
                >
                  <div className="watch-top">
                    <span className="watch-code">
                      <span>{item.mode === "air" ? "✈️" : "🚆"}</span>
                      <span>{item.code}</span>
                    </span>
                    <span className={`ticker-badge ${item.badge}`}>{item.status}</span>
                  </div>
                  <div className="watch-sub">
                    <span>{item.name}</span>
                    <span style={{ fontFamily: "'Space Mono', monospace", fontSize: 10 }}>{item.route}</span>
                  </div>
                </button>
              ))}
            </div>

            <div className="sidebar-footer">
              <span>Live Travel Assistant</span>
              <span style={{ color: "var(--green)" }}>● Ready</span>
            </div>
          </div>
        </aside>

        {/* Main Area */}
        <main className="chat-area">
          {/* Mobile Header */}
          <div className="mobile-header">
            <div className="logo-row" style={{ gap: 8 }}>
              <div className="logo-icon" style={{ width: 30, height: 30, borderRadius: 8, fontSize: 12 }}>TM</div>
              <div className="logo-text" style={{ fontSize: 15 }}>TrackMind</div>
            </div>
            <button className="menu-btn" onClick={() => setIsSidebarOpen(true)}>☰</button>
          </div>

          {/* Solari Split-Flap Departure Board (Clickable) */}
          <div className="solari-bar">
            <span className="solari-tag">LIVE BOARD</span>
            <div className="solari-list">
              {BOARD_ITEMS.filter(i => sidebarMode === "all" || i.mode === sidebarMode).map(item => (
                <button
                  key={item.id}
                  type="button"
                  className="solari-flap"
                  onClick={() => handleBoardClick(item)}
                  title={`Click to track ${item.code}`}
                >
                  <span className="flap-code">{item.code}</span>
                  <span className="flap-name">{item.name}</span>
                  <span className={`ticker-badge ${item.badge}`}>{item.status}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Stage: Hero or Messages */}
          <div className="stage">
            {!isChatStarted ? (
              <div className="hero-center">
                <div className="hero-badge">RAILWAYS · FLIGHTS · AIR INDIA POLICIES</div>
                <h1 className="hero-title">What&apos;s your journey?</h1>
                <p className="hero-sub">
                  Real-time Indian Railways tracking, live flight status, and verified Air India policy answers.
                </p>

                {renderInputCard()}

                <div className="quick-chips">
                  {QUICK_CHIPS.map((chip, i) => (
                    <button key={i} className="chip" onClick={() => handleSend(chip.query)}>
                      {chip.label}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <>
                <div className="messages-scroll">
                  <div className="messages-inner">
                    {messages.map((msg, idx) => (
                      <div key={idx} className={`msg-row ${msg.role}`}>
                        <div className="msg-bubble">
                          {msg.role === "assistant" && (
                            <div className="agent-tag">
                              <div className="agent-dot" />
                              TrackMind Agent
                            </div>
                          )}
                          {msg.tools && msg.tools.length > 0 && (
                            <div className="tool-pills">
                              {msg.tools.map((t, ti) => (
                                <span key={ti} className={`tool-pill ${t.status}`}>
                                  {t.status === "done" ? "✓" : <span className="tool-dot" />}
                                  {TOOL_LABELS[t.name]?.[t.status] || t.name}
                                </span>
                              ))}
                            </div>
                          )}
                          {msg.role === "user" ? (
                            <p style={{ whiteSpace: "pre-wrap" }}>{msg.content}</p>
                          ) : (
                            <div className="prose">
                              <ReactMarkdown>{msg.content}</ReactMarkdown>
                            </div>
                          )}
                        </div>
                      </div>
                    ))}

                    {isLoading && (
                      <div className="msg-row assistant">
                        <div className="thinking-bubble">
                          <div className="agent-tag">
                            <div className="agent-dot" />
                            TrackMind Agent
                          </div>
                          {activeTools.length > 0 && (
                            <div className="tool-pills">
                              {activeTools.map((t, ti) => (
                                <span key={ti} className={`tool-pill ${t.status}`}>
                                  {t.status === "done" ? "✓" : <span className="tool-dot" />}
                                  {TOOL_LABELS[t.name]?.[t.status] || t.name}
                                </span>
                              ))}
                            </div>
                          )}
                          {streamingContent ? (
                            <div className="prose">
                              <ReactMarkdown>{streamingContent}</ReactMarkdown>
                            </div>
                          ) : (
                            <div className="spinner-row">
                              <div className="think-dots">
                                {[0, 1, 2].map(i => <div key={i} className="think-dot" />)}
                              </div>
                              <span className="spinner-text">
                                {detectTask(messages[messages.length - 1]?.content || "") === "flight"
                                  ? "Querying flight telemetry..."
                                  : detectTask(messages[messages.length - 1]?.content || "") === "policy"
                                    ? "Searching Air India policy docs..."
                                    : "Querying travel network..."}
                              </span>
                            </div>
                          )}
                        </div>
                      </div>
                    )}

                    <div ref={messagesEndRef} />
                  </div>
                </div>

                <div className="input-docked">
                  {renderInputCard()}
                </div>
              </>
            )}
          </div>
        </main>
      </div>
    </>
  );
}
