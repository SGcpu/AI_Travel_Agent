"use client";

import { useState, useRef, useEffect } from "react";
import ReactMarkdown from "react-markdown";

type Message = {
  role: "user" | "assistant";
  content: string;
};

const GOOGLE_FONT = `@import url('https://fonts.googleapis.com/css2?family=Space+Mono:ital,wght@0,400;0,700;1,400&family=Syne:wght@700;800&family=DM+Sans:wght@300;400;500&display=swap');`;

const STYLES = `
${GOOGLE_FONT}

:root {
  --bg: #090C14;
  --bg2: #0E1221;
  --bg3: #141928;
  --surface: #181f30;
  --surface2: #1e2840;
  --border: rgba(255,255,255,0.07);
  --border2: rgba(255,255,255,0.13);
  --orange: #F97316;
  --orange-dim: rgba(249,115,22,0.12);
  --green: #22D3A0;
  --green-dim: rgba(34,211,160,0.1);
  --amber: #FBBF24;
  --blue: #60A5FA;
  --text: #E8EAF0;
  --text2: #8B91A8;
  --text3: #535870;
  --red: #F87171;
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
}

/* === ANIMATED BACKGROUND GRID === */
.bg-grid {
  position: fixed;
  inset: 0;
  pointer-events: none;
  z-index: 0;
  background-image:
    linear-gradient(rgba(249,115,22,0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(249,115,22,0.03) 1px, transparent 1px);
  background-size: 40px 40px;
  mask-image: radial-gradient(ellipse 80% 70% at 50% 0%, black 40%, transparent 100%);
}

.scan-line {
  position: fixed;
  left: 0; right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, rgba(249,115,22,0.4), transparent);
  animation: scanDown 8s linear infinite;
  pointer-events: none;
  z-index: 0;
}

@keyframes scanDown {
  0% { top: -2px; opacity: 0; }
  5% { opacity: 1; }
  95% { opacity: 1; }
  100% { top: 100vh; opacity: 0; }
}

/* === SIDEBAR === */
.sidebar {
  width: 280px;
  min-width: 280px;
  background: var(--bg2);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  z-index: 10;
  position: relative;
  overflow: hidden;
}

.sidebar::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, var(--orange), transparent);
  opacity: 0.6;
}

.sidebar-header {
  padding: 22px 20px 18px;
  border-bottom: 1px solid var(--border);
}

.logo-row {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 4px;
}

.logo-icon {
  width: 38px;
  height: 38px;
  background: var(--orange);
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  position: relative;
  overflow: hidden;
}

.logo-icon::after {
  content: '';
  position: absolute;
  inset: 0;
  background: linear-gradient(135deg, rgba(255,255,255,0.2), transparent);
}

.logo-text {
  font-family: 'Syne', sans-serif;
  font-weight: 800;
  font-size: 17px;
  letter-spacing: -0.3px;
  color: var(--text);
}

.logo-sub {
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  color: var(--orange);
  letter-spacing: 2px;
  text-transform: uppercase;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  background: var(--green-dim);
  border: 1px solid rgba(34,211,160,0.2);
  border-radius: 20px;
  padding: 4px 10px;
  font-family: 'Space Mono', monospace;
  font-size: 10px;
  color: var(--green);
  letter-spacing: 0.5px;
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
  50% { opacity: 0.5; transform: scale(0.8); }
}

.sidebar-body {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.sidebar-body::-webkit-scrollbar { width: 4px; }
.sidebar-body::-webkit-scrollbar-track { background: transparent; }
.sidebar-body::-webkit-scrollbar-thumb { background: var(--border2); border-radius: 2px; }

.new-chat-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  width: 100%;
  padding: 11px;
  background: var(--orange);
  color: white;
  border: none;
  border-radius: 10px;
  font-family: 'Syne', sans-serif;
  font-weight: 700;
  font-size: 13px;
  letter-spacing: 0.3px;
  cursor: pointer;
  transition: all 0.2s;
  position: relative;
  overflow: hidden;
}

.new-chat-btn::before {
  content: '';
  position: absolute;
  top: 0; left: -100%;
  width: 100%; height: 100%;
  background: linear-gradient(90deg, transparent, rgba(255,255,255,0.15), transparent);
  transition: left 0.4s;
}

.new-chat-btn:hover::before { left: 100%; }
.new-chat-btn:hover { background: #EA6A08; transform: translateY(-1px); }
.new-chat-btn:active { transform: translateY(0); }

.section-label {
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  color: var(--text3);
  letter-spacing: 2.5px;
  text-transform: uppercase;
  padding: 0 2px;
  margin-bottom: 8px;
}

.example-btn {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  width: 100%;
  padding: 10px 12px;
  background: transparent;
  border: 1px solid var(--border);
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s;
  text-align: left;
  margin-bottom: 6px;
}

.example-btn:hover {
  background: var(--surface);
  border-color: var(--border2);
  transform: translateX(2px);
}

.example-icon {
  width: 28px; height: 28px;
  background: var(--surface2);
  border-radius: 7px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 13px;
}

.example-text {
  font-size: 12px;
  color: var(--text2);
  line-height: 1.4;
  font-family: 'DM Sans', sans-serif;
  font-weight: 400;
  padding-top: 2px;
}

.session-box {
  margin-top: auto;
  padding: 10px 12px;
  background: var(--bg3);
  border: 1px solid var(--border);
  border-radius: 10px;
}

.session-label {
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  color: var(--text3);
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 4px;
}

.session-id {
  font-family: 'Space Mono', monospace;
  font-size: 10px;
  color: var(--text3);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* === MAIN CHAT === */
.chat-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  position: relative;
  z-index: 1;
}

/* === TICKER TAPE === */
.ticker-wrap {
  background: var(--bg2);
  border-bottom: 1px solid var(--border);
  overflow: hidden;
  height: 32px;
  display: flex;
  align-items: center;
}

.ticker-inner {
  display: flex;
  align-items: center;
  gap: 0;
  white-space: nowrap;
  animation: tickerMove 35s linear infinite;
}

@keyframes tickerMove {
  0% { transform: translateX(0); }
  100% { transform: translateX(-50%); }
}

.ticker-item {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 0 24px;
  font-family: 'Space Mono', monospace;
  font-size: 10px;
  color: var(--text3);
  border-right: 1px solid var(--border);
}

.ticker-badge {
  font-size: 9px;
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.badge-green { background: var(--green-dim); color: var(--green); }
.badge-orange { background: var(--orange-dim); color: var(--orange); }
.badge-red { background: rgba(248,113,113,0.1); color: var(--red); }

/* === MESSAGES === */
.messages-scroll {
  flex: 1;
  overflow-y: auto;
  padding: 28px 28px 100px;
  scroll-behavior: smooth;
}

.messages-scroll::-webkit-scrollbar { width: 4px; }
.messages-scroll::-webkit-scrollbar-track { background: transparent; }
.messages-scroll::-webkit-scrollbar-thumb { background: var(--border2); border-radius: 2px; }

.messages-inner {
  max-width: 820px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

/* === EMPTY STATE === */
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  min-height: 400px;
  text-align: center;
  padding: 40px 20px;
  animation: fadeInUp 0.6s ease-out forwards;
}

@keyframes fadeInUp {
  from { opacity: 0; transform: translateY(20px); }
  to { opacity: 1; transform: translateY(0); }
}

.hero-icon {
  width: 72px; height: 72px;
  background: var(--surface);
  border: 1px solid var(--border2);
  border-radius: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32px;
  margin-bottom: 20px;
  position: relative;
}

.hero-icon::after {
  content: '';
  position: absolute;
  inset: -1px;
  border-radius: 20px;
  border: 1px solid var(--orange);
  opacity: 0.3;
  animation: borderGlow 3s ease-in-out infinite;
}

@keyframes borderGlow {
  0%, 100% { opacity: 0.3; }
  50% { opacity: 0.7; }
}

.hero-title {
  font-family: 'Syne', sans-serif;
  font-weight: 800;
  font-size: 28px;
  color: var(--text);
  margin-bottom: 8px;
  letter-spacing: -0.5px;
}

.hero-sub {
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  color: var(--text2);
  max-width: 380px;
  line-height: 1.6;
}

.quick-chips {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  justify-content: center;
  margin-top: 24px;
}

.chip {
  padding: 8px 14px;
  background: var(--surface);
  border: 1px solid var(--border2);
  border-radius: 20px;
  font-size: 12px;
  color: var(--text2);
  cursor: pointer;
  transition: all 0.2s;
  font-family: 'Space Mono', monospace;
}

.chip:hover {
  background: var(--surface2);
  color: var(--orange);
  border-color: var(--orange);
  transform: translateY(-2px);
}

/* === MESSAGE BUBBLES === */
.msg-row {
  display: flex;
  animation: msgIn 0.35s cubic-bezier(0.34, 1.56, 0.64, 1) forwards;
}

@keyframes msgIn {
  from { opacity: 0; transform: translateY(14px) scale(0.97); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}

.msg-row.user { justify-content: flex-end; }
.msg-row.assistant { justify-content: flex-start; }

.msg-bubble {
  max-width: 78%;
  border-radius: 16px;
  padding: 13px 16px;
  position: relative;
}

.msg-row.user .msg-bubble {
  background: var(--orange);
  border-bottom-right-radius: 4px;
  color: white;
  font-size: 14px;
  line-height: 1.6;
  font-family: 'DM Sans', sans-serif;
}

.msg-row.assistant .msg-bubble {
  background: var(--surface);
  border: 1px solid var(--border);
  border-bottom-left-radius: 4px;
  font-size: 14px;
}

.msg-row.assistant .msg-bubble::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 1px;
  background: linear-gradient(90deg, var(--orange), transparent);
  border-radius: 16px 16px 0 0;
  opacity: 0.4;
}

.agent-tag {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  color: var(--orange);
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 8px;
}

.agent-dot {
  width: 5px; height: 5px;
  background: var(--orange);
  border-radius: 50%;
  animation: pulse 1.5s ease-in-out infinite;
}

/* Markdown styling inside assistant bubble */
.msg-bubble .prose { color: var(--text); }
.msg-bubble .prose p { margin-bottom: 8px; line-height: 1.65; }
.msg-bubble .prose p:last-child { margin-bottom: 0; }
.msg-bubble .prose strong { color: var(--orange); font-weight: 700; }
.msg-bubble .prose em { color: var(--amber); font-style: italic; }
.msg-bubble .prose code {
  background: var(--bg3);
  border: 1px solid var(--border2);
  border-radius: 5px;
  padding: 1px 6px;
  font-family: 'Space Mono', monospace;
  font-size: 11px;
  color: var(--green);
}
.msg-bubble .prose ul, .msg-bubble .prose ol {
  padding-left: 18px;
  margin-bottom: 8px;
}
.msg-bubble .prose li { margin-bottom: 4px; line-height: 1.5; }
.msg-bubble .prose h1, .msg-bubble .prose h2, .msg-bubble .prose h3 {
  font-family: 'Syne', sans-serif;
  font-weight: 700;
  color: var(--text);
  margin: 10px 0 6px;
}
.msg-bubble .prose h3 { font-size: 15px; color: var(--orange); }
.msg-bubble .prose table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
  margin-top: 8px;
}
.msg-bubble .prose th {
  background: var(--bg3);
  padding: 6px 10px;
  text-align: left;
  color: var(--orange);
  font-family: 'Space Mono', monospace;
  font-size: 10px;
  letter-spacing: 1px;
  text-transform: uppercase;
  border-bottom: 1px solid var(--border2);
}
.msg-bubble .prose td {
  padding: 6px 10px;
  border-bottom: 1px solid var(--border);
  color: var(--text2);
}
.msg-bubble .prose tr:last-child td { border-bottom: none; }

/* === TASK SPINNERS === */
.thinking-bubble {
  background: var(--surface);
  border: 1px solid var(--border);
  border-bottom-left-radius: 4px;
  border-radius: 16px;
  padding: 14px 18px;
  animation: msgIn 0.35s ease-out forwards;
  min-width: 200px;
}

.thinking-bubble::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 1px;
  background: linear-gradient(90deg, var(--orange), transparent);
  border-radius: 16px 16px 0 0;
  opacity: 0.4;
}

.spinner-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.spinner-text {
  font-family: 'Space Mono', monospace;
  font-size: 11px;
  color: var(--text2);
}

/* Radar spinner (for live status) */
.spinner-radar {
  width: 28px; height: 28px;
  position: relative;
  flex-shrink: 0;
}
.spinner-radar::before, .spinner-radar::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: 50%;
  border: 2px solid transparent;
}
.spinner-radar::before {
  border-top-color: var(--orange);
  animation: spin 1s linear infinite;
}
.spinner-radar::after {
  border-right-color: rgba(249,115,22,0.3);
  animation: spin 1.5s linear infinite reverse;
}
@keyframes spin { to { transform: rotate(360deg); } }

/* Train track spinner (for route) */
.spinner-track {
  display: flex;
  align-items: center;
  gap: 3px;
  flex-shrink: 0;
}
.track-dot {
  width: 7px; height: 7px;
  border-radius: 50%;
  background: var(--orange);
  animation: trackBounce 0.8s ease-in-out infinite;
}
.track-dot:nth-child(2) { animation-delay: 0.15s; }
.track-dot:nth-child(3) { animation-delay: 0.3s; }
.track-dot:nth-child(4) { animation-delay: 0.45s; }
@keyframes trackBounce {
  0%, 100% { transform: scaleY(1); opacity: 0.4; }
  50% { transform: scaleY(1.6); opacity: 1; }
}

/* Search spinner (for train info) */
.spinner-scan {
  width: 28px; height: 28px;
  position: relative;
  flex-shrink: 0;
  border: 1.5px solid var(--border2);
  border-radius: 6px;
  overflow: hidden;
}
.scan-bar {
  position: absolute;
  left: 0; right: 0;
  height: 2px;
  background: var(--green);
  box-shadow: 0 0 6px var(--green);
  animation: scanBar 1.2s ease-in-out infinite;
}
@keyframes scanBar {
  0% { top: 0; }
  50% { top: calc(100% - 2px); }
  100% { top: 0; }
}

/* Default thinking dots */
.think-dots {
  display: flex;
  gap: 5px;
  flex-shrink: 0;
}
.think-dot {
  width: 7px; height: 7px;
  background: var(--text3);
  border-radius: 50%;
  animation: thinkPop 1.2s ease-in-out infinite;
}
.think-dot:nth-child(2) { animation-delay: 0.2s; }
.think-dot:nth-child(3) { animation-delay: 0.4s; }
@keyframes thinkPop {
  0%, 100% { transform: scale(1); background: var(--text3); }
  50% { transform: scale(1.4); background: var(--orange); }
}

/* Loading state label */
.loading-label {
  font-family: 'Space Mono', monospace;
  font-size: 10px;
  color: var(--text3);
  margin-top: 8px;
  letter-spacing: 0.5px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.loading-progress {
  flex: 1;
  height: 2px;
  background: var(--border);
  border-radius: 1px;
  overflow: hidden;
}

.loading-bar {
  height: 100%;
  background: linear-gradient(90deg, var(--orange), var(--amber));
  border-radius: 1px;
  animation: loadingSlide 2s ease-in-out infinite;
  transform-origin: left;
}

@keyframes loadingSlide {
  0% { width: 0%; margin-left: 0%; }
  50% { width: 60%; margin-left: 20%; }
  100% { width: 0%; margin-left: 100%; }
}

/* === INPUT AREA === */
.input-outer {
  position: absolute;
  bottom: 0; left: 0; right: 0;
  background: linear-gradient(to top, var(--bg) 60%, transparent);
  padding: 16px 28px 24px;
}

.input-wrap {
  max-width: 820px;
  margin: 0 auto;
  position: relative;
}

.input-border {
  background: var(--surface);
  border: 1px solid var(--border2);
  border-radius: 14px;
  transition: border-color 0.2s, box-shadow 0.2s;
  overflow: hidden;
  position: relative;
}

.input-border:focus-within {
  border-color: var(--orange);
  box-shadow: 0 0 0 3px rgba(249,115,22,0.1);
}

.input-border::before {
  content: '';
  position: absolute;
  top: 0; left: 0; right: 0;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(249,115,22,0.5), transparent);
  opacity: 0;
  transition: opacity 0.2s;
}

.input-border:focus-within::before { opacity: 1; }

textarea.chat-input {
  width: 100%;
  background: transparent;
  border: none;
  outline: none;
  resize: none;
  color: var(--text);
  font-family: 'DM Sans', sans-serif;
  font-size: 14px;
  padding: 14px 56px 14px 16px;
  max-height: 120px;
  min-height: 50px;
  line-height: 1.6;
  display: block;
}

textarea.chat-input::placeholder { color: var(--text3); }

.send-btn {
  position: absolute;
  right: 10px;
  bottom: 10px;
  width: 36px; height: 36px;
  background: var(--orange);
  border: none;
  border-radius: 9px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  transition: all 0.2s;
  font-size: 15px;
}

.send-btn:hover:not(:disabled) {
  background: #EA6A08;
  transform: scale(1.05);
}

.send-btn:active:not(:disabled) { transform: scale(0.95); }
.send-btn:disabled { background: var(--surface2); color: var(--text3); cursor: not-allowed; }

.input-hint {
  text-align: center;
  margin-top: 8px;
  font-family: 'Space Mono', monospace;
  font-size: 9px;
  color: var(--text3);
  letter-spacing: 0.5px;
}

/* === MOBILE HEADER === */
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
  .messages-scroll { padding: 20px 16px 100px; }
  .input-outer { padding: 12px 16px 20px; }
}

.menu-btn {
  background: var(--surface);
  border: 1px solid var(--border);
  color: var(--text2);
  width: 34px; height: 34px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 18px;
}

/* === OVERLAY === */
.overlay {
  display: none;
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.5);
  z-index: 40;
  backdrop-filter: blur(2px);
}

.overlay.show { display: block; }
`;

const TICKER_DATA = [
  { train: "22225", name: "Rajdhani Exp", status: "ON TIME", badge: "badge-green" },
  { train: "12301", name: "Howrah Rajdhani", delay: "+12 MIN", badge: "badge-orange" },
  { train: "11301", name: "Udyan Exp", status: "ON TIME", badge: "badge-green" },
  { train: "12951", name: "Mumbai Rajdhani", status: "ON TIME", badge: "badge-green" },
  { train: "12002", name: "Bhopal Shatabdi", delay: "+5 MIN", badge: "badge-orange" },
  { train: "16031", name: "Mumbai Exp", status: "CANCELLED", badge: "badge-red" },
];

const EXAMPLES = [
  { text: "What is train 22225?", icon: "🔍" },
  { text: "Show route of train 11301", icon: "🗺️" },
  { text: "Live status of train 22225", icon: "📡" },
  { text: "Trains from Mumbai to Delhi", icon: "🚆" },
];

const QUICK_CHIPS = [
  "Train 22225", "Route 11301", "Live Status", "IRCTC Info",
];

function detectTask(text: string) {
  const t = text.toLowerCase();
  if (t.includes("live") || t.includes("status") || t.includes("running")) return "live";
  if (t.includes("route") || t.includes("stops") || t.includes("station")) return "route";
  if (t.includes("schedule") || t.includes("time") || t.includes("timetable")) return "schedule";
  return "search";
}

function TaskSpinner({ task }: { task: string }) {
  if (task === "live") {
    return (
      <div>
        <div className="spinner-row">
          <div className="spinner-radar" />
          <span className="spinner-text">Pinging live feed...</span>
        </div>
        <div className="loading-label">
          <span>FETCHING</span>
          <div className="loading-progress"><div className="loading-bar" /></div>
        </div>
      </div>
    );
  }
  if (task === "route") {
    return (
      <div>
        <div className="spinner-row">
          <div className="spinner-track">
            {[0,1,2,3].map(i => <div key={i} className="track-dot" style={{ animationDelay: `${i * 0.15}s` }} />)}
          </div>
          <span className="spinner-text">Mapping route...</span>
        </div>
        <div className="loading-label">
          <span>STATIONS</span>
          <div className="loading-progress"><div className="loading-bar" /></div>
        </div>
      </div>
    );
  }
  if (task === "schedule") {
    return (
      <div>
        <div className="spinner-row">
          <div className="spinner-scan"><div className="scan-bar" /></div>
          <span className="spinner-text">Scanning schedule...</span>
        </div>
        <div className="loading-label">
          <span>TIMETABLE</span>
          <div className="loading-progress"><div className="loading-bar" /></div>
        </div>
      </div>
    );
  }
  return (
    <div>
      <div className="spinner-row">
        <div className="think-dots">
          {[0,1,2].map(i => <div key={i} className="think-dot" />)}
        </div>
        <span className="spinner-text">Agent thinking...</span>
      </div>
      <div className="loading-label">
        <span>PROCESSING</span>
        <div className="loading-progress"><div className="loading-bar" /></div>
      </div>
    </div>
  );
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [sessionId, setSessionId] = useState("");
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);
  const [lastTask, setLastTask] = useState("search");
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const API_URL = "http://localhost:8000/api/chat";

  useEffect(() => { setSessionId(crypto.randomUUID()); }, []);
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  const handleNewChat = () => {
    setSessionId(crypto.randomUUID());
    setMessages([]);
    setIsSidebarOpen(false);
  };

  const handleSend = async (text: string) => {
    if (!text.trim()) return;
    const task = detectTask(text);
    setLastTask(task);
    const userMessage = { role: "user", content: text.trim() };
    setMessages(prev => [...prev, userMessage]);
    setInput("");
    setIsLoading(true);
    try {
      const response = await fetch(API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMessage.content, session_id: sessionId }),
      });
      if (!response.ok) throw new Error("Failed to reach the backend. Is FastAPI running?");
      const data = await response.json();
      setMessages(prev => [...prev, { role: "assistant", content: data.response || "No response received." }]);
    } catch (error: any) {
      setMessages(prev => [...prev, {
        role: "assistant",
        content: `**Error:** ${error.message || "Something went wrong."}\n\nMake sure FastAPI is running via \`uvicorn app.main:app --reload\``,
      }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSend(input); }
  };

  const tickerItems = [...TICKER_DATA, ...TICKER_DATA];

  return (
    <>
      <style dangerouslySetInnerHTML={{ __html: STYLES }} />
      <div className="app">
        <div className="bg-grid" />
        <div className="scan-line" />

        {/* Sidebar Overlay (mobile) */}
        <div className={`overlay ${isSidebarOpen ? "show" : ""}`} onClick={() => setIsSidebarOpen(false)} />

        {/* Sidebar */}
        <div className={`sidebar ${isSidebarOpen ? "open" : ""}`}>
          <div className="sidebar-header">
            <div className="logo-row">
              <div className="logo-icon">
                <span style={{ fontSize: 20 }}>🚆</span>
              </div>
              <div>
                <div className="logo-text">TrackMind</div>
                <div className="logo-sub">AI Rail Agent</div>
              </div>
            </div>
            <div className="status-pill">
              <div className="status-dot" />
              AGENT ONLINE
            </div>
          </div>

          <div className="sidebar-body">
            <button className="new-chat-btn" onClick={handleNewChat}>
              <span style={{ fontSize: 16 }}>+</span>
              New Session
            </button>

            <div>
              <div className="section-label">Quick Queries</div>
              {EXAMPLES.map((ex, i) => (
                <button key={i} className="example-btn" onClick={() => { handleSend(ex.text); setIsSidebarOpen(false); }}>
                  <div className="example-icon">{ex.icon}</div>
                  <span className="example-text">{ex.text}</span>
                </button>
              ))}
            </div>

            <div className="session-box">
              <div className="session-label">Session ID</div>
              <div className="session-id" title={sessionId}>{sessionId || "Initializing..."}</div>
            </div>
          </div>
        </div>

        {/* Main Area */}
        <div className="chat-area">
          {/* Mobile Header */}
          <div className="mobile-header">
            <div className="logo-row" style={{ gap: 8 }}>
              <div className="logo-icon" style={{ width: 30, height: 30, borderRadius: 8 }}>
                <span style={{ fontSize: 15 }}>🚆</span>
              </div>
              <div>
                <div className="logo-text" style={{ fontSize: 15 }}>TrackMind</div>
              </div>
            </div>
            <button className="menu-btn" onClick={() => setIsSidebarOpen(true)}>☰</button>
          </div>

          {/* Ticker Tape */}
          <div className="ticker-wrap">
            <div className="ticker-inner">
              {tickerItems.map((item, i) => (
                <div key={i} className="ticker-item">
                  <span style={{ fontFamily: "'Space Mono', monospace", color: "var(--orange)", fontSize: 10 }}>{item.train}</span>
                  <span>{item.name}</span>
                  <span className={`ticker-badge ${item.badge}`}>{item.status || item.delay}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Messages */}
          <div className="messages-scroll">
            <div className="messages-inner">
              {messages.length === 0 ? (
                <div className="empty-state">
                  <div className="hero-icon">🚄</div>
                  <div className="hero-title">What&apos;s your journey?</div>
                  <p className="hero-sub">Ask me about Indian Railways — live status, routes, schedules, delays, and more. Powered by AI.</p>
                  <div className="quick-chips">
                    {QUICK_CHIPS.map((chip, i) => (
                      <button key={i} className="chip" onClick={() => handleSend(chip)}>{chip}</button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map((msg, idx) => (
                  <div key={idx} className={`msg-row ${msg.role}`}>
                    <div className="msg-bubble">
                      {msg.role === "assistant" && (
                        <div className="agent-tag">
                          <div className="agent-dot" />
                          TrackMind Agent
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
                ))
              )}

              {isLoading && (
                <div className="msg-row assistant">
                  <div className="thinking-bubble" style={{ position: "relative" }}>
                    <div className="agent-tag">
                      <div className="agent-dot" />
                      TrackMind Agent
                    </div>
                    <TaskSpinner task={lastTask} />
                  </div>
                </div>
              )}

              <div ref={messagesEndRef} />
            </div>
          </div>

          {/* Input */}
          <div className="input-outer">
            <div className="input-wrap">
              <div className="input-border">
                <textarea
                  className="chat-input"
                  value={input}
                  onChange={e => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  disabled={isLoading}
                  placeholder="Ask about a train, route, or live status..."
                  rows={1}
                />
                <button
                  className="send-btn"
                  onClick={() => handleSend(input)}
                  disabled={!input.trim() || isLoading}
                >
                  ↑
                </button>
              </div>
              <div className="input-hint">ENTER to send · SHIFT+ENTER for new line · AI may make errors</div>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}