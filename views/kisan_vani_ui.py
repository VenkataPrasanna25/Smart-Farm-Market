"""Floating Ringg-style Kisan Vani crop voice & chat bot for Farmer & Buyer portals."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

from i18n import current_language
from kisan_vani import (
    QUICK_PROMPTS,
    SPEECH_LOCALE,
    build_context_snapshot,
    kv_text,
)

_POPUP_LABELS: dict[str, dict[str, str]] = {
    "English": {
        "name": "Kisan Vani",
        "sub": "24/7 voice & chat guide for your crops, prices, requests, and marketplace help.",
        "chat": "Chat",
        "call": "Call",
        "online": "Online",
        "typePh": "Ask Kisan Vani...",
        "send": "Send",
        "calling": "Voice Call Active",
        "listening": "Listening... Speak now",
        "speaking": "Speaking...",
        "tapMic": "Tap mic to speak",
        "endCall": "End Call",
        "mute": "Mute",
        "unmute": "Speak",
        "stopSpeak": "Stop",
        "micBlocked": "Microphone blocked in browser frame — switch to Chat to type or tap quick questions.",
        "micUnsupported": "Voice recognition needs Chrome or Edge. Switch to Chat below.",
        "footer": "English · తెలుగు · हिन्दी · Smart Farm Market",
        "greet": "Hi {name}! I'm Kisan Vani. Ask me anything about crops, prices, requests, transport, or packaging.",
        "fabOpen": "🌾 Kisan Vani",
        "fabClose": "✕",
        "callHint": "Best in Chrome or Edge — allow mic access when asked.",
    },
    "తెలుగు": {
        "name": "కిసాన్ వాణి",
        "sub": "మీ పంటలు, ధరలు, అభ్యర్థనలు మరియు మార్కెట్ సహాయం కోసం 24/7 వాయిస్ & చాట్ గైడ్.",
        "chat": "చాట్",
        "call": "కాల్",
        "online": "ఆన్‌లైన్",
        "typePh": "కిసాన్ వాణిని అడగండి...",
        "send": "పంపు",
        "calling": "వాయిస్ కాల్ జరుగుతోంది",
        "listening": "వింటున్నాను... మాట్లాడండి",
        "speaking": "మాట్లాడుతున్నాను...",
        "tapMic": "మాట్లాడటానికి మైక్ నొక్కండి",
        "endCall": "కాల్ ముగించు",
        "mute": "మ్యూట్",
        "unmute": "మాట్లాడు",
        "stopSpeak": "ఆపు",
        "micBlocked": "మైక్రోఫోన్ అనుమతి నిరోధించబడింది — చాట్‌లో టైప్ చేయండి లేదా త్వరిత ప్రశ్నలను నొక్కండి.",
        "micUnsupported": "వాయిస్ గుర్తింపుకు Chrome లేదా Edge వాడండి. చాట్‌కు మారండి.",
        "footer": "English · తెలుగు · हिन्दी · స్మార్ట్ ఫార్మ్ మార్కెట్",
        "greet": "నమస్కారం {name}! నేను కిసాన్ వాణి. పంటలు, ధరలు, అభ్యర్థనలు, రవాణా లేదా ప్యాకేజింగ్ గురించి నన్ను అడగండి.",
        "fabOpen": "🌾 కిసాన్ వాణి",
        "fabClose": "✕",
        "callHint": "Chrome లేదా Edge లో బాగా పనిచేస్తుంది — మైక్ అనుమతి ఇవ్వండి.",
    },
    "हिन्दी": {
        "name": "किसान वाणी",
        "sub": "आपकी फसलों, कीमतों, अनुरोधों और बाज़ार सहायता के लिए 24/7 वॉयस और चैट गाइड।",
        "chat": "चैट",
        "call": "कॉल",
        "online": "ऑनलाइन",
        "typePh": "किसान वाणी से पूछें...",
        "send": "भेजें",
        "calling": "वॉयस कॉल चालू है",
        "listening": "सुन रहा हूँ... बोलिए",
        "speaking": "बोल रहा हूँ...",
        "tapMic": "बोलने के लिए माइक दबाएँ",
        "endCall": "कॉल समाप्त करें",
        "mute": "म्यूट",
        "unmute": "बोलें",
        "stopSpeak": "रोकें",
        "micBlocked": "माइक्रोफ़ोन अवरुद्ध है — टाइप करने के लिए चैट पर जाएँ या त्वरित प्रश्न चुनें।",
        "micUnsupported": "वॉयस पहचान के लिए Chrome या Edge उपयोग करें। नीचे चैट चुनें।",
        "footer": "English · తెలుగు · हिन्दी · स्मार्ट फार्म मार्केट",
        "greet": "नमस्ते {name}! मैं किसान वाणी हूँ। फसलों, कीमतों, अनुरोधों, परिवहन या पैकेजिंग के बारे में पूछें।",
        "fabOpen": "🌾 किसान वाणी",
        "fabClose": "✕",
        "callHint": "Chrome या Edge में सबसे अच्छा चलता है — माइक की अनुमति दें।",
    },
}


def _build_popup_html(role: str, user: dict[str, Any], lang: str) -> str:
    snapshot = build_context_snapshot(role, user, lang)
    labels = dict(_POPUP_LABELS.get(lang, _POPUP_LABELS["English"]))
    labels["greet"] = labels["greet"].format(name=snapshot.get("user_name") or "")
    prompts = QUICK_PROMPTS.get(role, QUICK_PROMPTS["farmer"]).get(
        lang, QUICK_PROMPTS[role]["English"]
    )[:4]

    cfg = {
        "locale": SPEECH_LOCALE.get(lang, "en-IN"),
        "lang": lang,
        "role": role,
        "snapshot": snapshot,
        "labels": labels,
        "prompts": prompts,
    }
    cfg_json = json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")

    # Crisp inline SVG crop/wheat emblem inside a rounded forest-green tile
    crop_svg = (
        '<svg viewBox="0 0 64 64" width="34" height="34" fill="none" '
        'xmlns="http://www.w3.org/2000/svg">'
        '<path d="M32 54V16" stroke="#F4D35E" stroke-width="3.2" stroke-linecap="round"/>'
        '<path d="M32 14C28 19 28 24 32 28C36 24 36 19 32 14Z" fill="#F4D35E"/>'
        '<path d="M31 27C23 23 19 25 18 30C24 32 28 31 31 27Z" fill="#FFE082"/>'
        '<path d="M33 27C41 23 45 25 46 30C40 32 36 31 33 27Z" fill="#FFE082"/>'
        '<path d="M31 37C22 33 17 35 16 41C23 43 28 41 31 37Z" fill="#FFD54F"/>'
        '<path d="M33 37C42 33 47 35 48 41C41 43 36 41 33 37Z" fill="#FFD54F"/>'
        '<path d="M31 46C24 44 20 46 19 50C25 51 29 50 31 46Z" fill="#C5E1A5"/>'
        '<path d="M33 46C40 44 44 46 45 50C39 51 35 50 33 46Z" fill="#C5E1A5"/>'
        '</svg>'
    )

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@400;600;700&family=Noto+Sans+Telugu:wght@400;600;700&family=Poppins:wght@400;500;600;700;800&display=swap');
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0; height: 100%; width: 100%;
    background: transparent;
    font-family: 'Poppins', 'Noto Sans Telugu', 'Noto Sans Devanagari', sans-serif;
    color: #173F2A;
    overflow: hidden;
  }}
  .card {{
    height: 100%;
    background: #FFFFFF;
    border-radius: 22px;
    border: 1px solid #DDE8DA;
    box-shadow: 0 18px 48px rgba(15, 45, 28, 0.22);
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }}
  .view {{ display: none; height: 100%; flex-direction: column; }}
  .view.active {{ display: flex; }}

  /* HOME (Ringg-style welcome card) */
  .home-body {{
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 28px 26px 14px 26px;
  }}
  .brand-tile {{
    width: 68px;
    height: 68px;
    border-radius: 18px;
    background: linear-gradient(145deg, #174D31, #2E7D4A);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 10px 24px rgba(23, 77, 49, 0.28);
    margin-bottom: 18px;
  }}
  .home-title {{
    font-size: 20px;
    font-weight: 800;
    color: #132F20;
    margin: 0 0 8px 0;
  }}
  .home-sub {{
    font-size: 13.5px;
    line-height: 1.55;
    color: #5D6E5C;
    max-width: 265px;
    margin: 0 0 28px 0;
  }}
  .cta-row {{
    display: flex;
    gap: 12px;
    width: 100%;
    padding: 0 18px;
  }}
  .cta-btn {{
    flex: 1;
    background: #173F2A;
    color: #FFFFFF;
    border: none;
    border-radius: 999px;
    padding: 13px 14px;
    font-size: 14.5px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    transition: transform 0.15s ease, background 0.15s ease, box-shadow 0.15s ease;
    box-shadow: 0 6px 14px rgba(23, 63, 42, 0.22);
  }}
  .cta-btn:hover {{
    background: #24633B;
    transform: translateY(-1px);
  }}
  .cta-btn.call-btn {{
    background: linear-gradient(135deg, #1E6B3C, #144329);
  }}
  .home-footer {{
    text-align: center;
    font-size: 11px;
    color: #7C8B7A;
    padding: 14px 16px 18px 16px;
  }}

  /* SUB-HEADER (Chat & Call) */
  .topbar {{
    background: linear-gradient(120deg, #174D31, #2C7346);
    color: #FFFFFF;
    padding: 12px 14px;
    display: flex;
    align-items: center;
    gap: 10px;
  }}
  .back-btn {{
    background: rgba(255,255,255,0.16);
    border: none;
    color: #FFFFFF;
    width: 30px; height: 30px;
    border-radius: 50%;
    cursor: pointer;
    font-size: 15px;
    font-weight: 700;
    display: inline-flex; align-items: center; justify-content: center;
  }}
  .back-btn:hover {{ background: rgba(255,255,255,0.28); }}
  .mini-tile {{
    width: 34px; height: 34px;
    border-radius: 10px;
    background: rgba(255,255,255,0.14);
    display: flex; align-items: center; justify-content: center;
  }}
  .mini-tile svg {{ width: 22px; height: 22px; }}
  .top-meta {{ flex: 1; min-width: 0; }}
  .top-name {{ font-size: 14.5px; font-weight: 700; line-height: 1.2; }}
  .top-status {{ font-size: 11px; color: #D5F0D6; display: flex; align-items: center; gap: 5px; }}
  .dot {{ width: 7px; height: 7px; border-radius: 50%; background: #81E68A; display: inline-block; }}

  /* CHAT VIEW */
  .msgs {{
    flex: 1;
    overflow-y: auto;
    padding: 12px;
    background: #F6F8F3;
    display: flex;
    flex-direction: column;
    gap: 9px;
  }}
  .bubble {{
    max-width: 86%;
    padding: 9px 12px;
    border-radius: 14px;
    font-size: 13px;
    line-height: 1.48;
    word-wrap: break-word;
  }}
  .bubble.bot {{
    align-self: flex-start;
    background: #FFFFFF;
    color: #173F2A;
    border: 1px solid #DDE8DA;
    border-bottom-left-radius: 4px;
  }}
  .bubble.user {{
    align-self: flex-end;
    background: #1E633A;
    color: #FFFFFF;
    border-bottom-right-radius: 4px;
  }}
  .speak-mini {{
    display: inline-block;
    margin-top: 5px;
    background: #EAF4E8;
    color: #173F2A;
    border: 1px solid #B7D8B9;
    border-radius: 999px;
    padding: 2px 9px;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
  }}
  .chips {{
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    padding: 7px 10px;
    background: #FFFFFF;
    border-top: 1px solid #E6EEE3;
  }}
  .chip {{
    background: #F0F6EE;
    color: #1C4A2F;
    border: 1px solid #C9E0C8;
    border-radius: 999px;
    padding: 4px 9px;
    font-size: 11.2px;
    cursor: pointer;
    font-weight: 500;
  }}
  .chip:hover {{ background: #DCEDD9; }}
  .composer {{
    display: flex;
    gap: 6px;
    padding: 9px 10px;
    background: #FFFFFF;
    border-top: 1px solid #DDE8DA;
  }}
  .composer input {{
    flex: 1;
    border: 1.5px solid #C6DAC4;
    border-radius: 999px;
    padding: 8px 13px;
    font-size: 13px;
    outline: none;
    color: #173F2A;
    font-family: inherit;
  }}
  .composer input:focus {{ border-color: #267344; }}
  .send-btn {{
    background: #173F2A;
    color: #FFFFFF;
    border: none;
    border-radius: 999px;
    padding: 0 15px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
  }}

  /* CALL VIEW */
  .call-body {{
    flex: 1;
    background: linear-gradient(180deg, #F3F8F1 0%, #FFFFFF 100%);
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: space-between;
    padding: 20px 18px 18px 18px;
    text-align: center;
  }}
  .orb-wrap {{
    position: relative;
    width: 96px;
    height: 96px;
    display: flex;
    align-items: center;
    justify-content: center;
    margin: 4px auto 8px auto;
  }}
  .orb {{
    width: 82px;
    height: 82px;
    border-radius: 26px;
    background: linear-gradient(145deg, #174D31, #2E7D4A);
    display: flex;
    align-items: center;
    justify-content: center;
    box-shadow: 0 10px 26px rgba(23, 77, 49, 0.3);
    z-index: 2;
  }}
  .orb svg {{ width: 46px; height: 46px; }}
  .orb-ring {{
    position: absolute;
    inset: 0;
    border-radius: 30px;
    border: 3px solid rgba(46, 125, 74, 0.45);
    opacity: 0;
  }}
  .orb-wrap.active .orb-ring {{
    animation: ringPulse 1.4s ease-out infinite;
  }}
  @keyframes ringPulse {{
    0% {{ transform: scale(0.92); opacity: 0.85; }}
    100% {{ transform: scale(1.28); opacity: 0; }}
  }}
  .call-timer {{
    font-size: 13px;
    font-weight: 700;
    color: #267344;
    letter-spacing: 0.8px;
  }}
  .call-status {{
    font-size: 13px;
    font-weight: 600;
    color: #3B5540;
    min-height: 18px;
    margin-top: 2px;
  }}
  .call-caption {{
    width: 100%;
    background: #F6F9F4;
    border: 1px solid #DDE8DA;
    border-radius: 12px;
    padding: 9px 11px;
    font-size: 12.2px;
    line-height: 1.45;
    color: #173F2A;
    max-height: 104px;
    overflow-y: auto;
    text-align: left;
  }}
  .call-controls {{
    display: flex;
    gap: 14px;
    align-items: center;
    justify-content: center;
    width: 100%;
  }}
  .ctrl {{
    border: none;
    border-radius: 999px;
    padding: 11px 16px;
    font-size: 13px;
    font-weight: 700;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }}
  .ctrl.mic {{
    background: #173F2A;
    color: #FFFFFF;
  }}
  .ctrl.stop {{
    background: #EAF2E9;
    color: #173F2A;
    border: 1px solid #BFD7BE;
  }}
  .ctrl.end {{
    background: #C62828;
    color: #FFFFFF;
  }}
</style>
</head>
<body>
<div class="card">
  <!-- HOME VIEW (Ringg-style crop support card) -->
  <div id="viewHome" class="view active">
    <div class="home-body">
      <div class="brand-tile">{crop_svg}</div>
      <div id="homeTitle" class="home-title"></div>
      <div id="homeSub" class="home-sub"></div>
      <div class="cta-row">
        <button id="openChatBtn" class="cta-btn" type="button">💬 <span id="chatBtnTxt"></span></button>
        <button id="openCallBtn" class="cta-btn call-btn" type="button">📞 <span id="callBtnTxt"></span></button>
      </div>
    </div>
    <div id="homeFooter" class="home-footer"></div>
  </div>

  <!-- CHAT VIEW -->
  <div id="viewChat" class="view">
    <div class="topbar">
      <button id="chatBack" class="back-btn" type="button">←</button>
      <div class="mini-tile">{crop_svg}</div>
      <div class="top-meta">
        <div id="chatTitle" class="top-name"></div>
        <div class="top-status"><span class="dot"></span><span id="chatOnline"></span></div>
      </div>
    </div>
    <div id="msgs" class="msgs"></div>
    <div id="chips" class="chips"></div>
    <div class="composer">
      <input id="chatInput" type="text" />
      <button id="sendBtn" class="send-btn" type="button"></button>
    </div>
  </div>

  <!-- CALL VIEW -->
  <div id="viewCall" class="view">
    <div class="topbar">
      <button id="callBack" class="back-btn" type="button">←</button>
      <div class="mini-tile">{crop_svg}</div>
      <div class="top-meta">
        <div id="callTitle" class="top-name"></div>
        <div class="top-status"><span class="dot"></span><span id="callHeaderStatus"></span></div>
      </div>
    </div>
    <div class="call-body">
      <div>
        <div id="orbWrap" class="orb-wrap">
          <div class="orb-ring"></div>
          <div class="orb">{crop_svg}</div>
        </div>
        <div id="callTimer" class="call-timer">00:00</div>
        <div id="callStatus" class="call-status"></div>
      </div>
      <div id="callCaption" class="call-caption"></div>
      <div class="call-controls">
        <button id="callMicBtn" class="ctrl mic" type="button"></button>
        <button id="callStopBtn" class="ctrl stop" type="button"></button>
        <button id="callEndBtn" class="ctrl end" type="button"></button>
      </div>
    </div>
  </div>
</div>

<script>
  const CFG = {cfg_json};
  const L = CFG.labels;

  // Bind localized text
  document.getElementById("homeTitle").textContent = L.name;
  document.getElementById("homeSub").textContent = L.sub;
  document.getElementById("chatBtnTxt").textContent = L.chat;
  document.getElementById("callBtnTxt").textContent = L.call;
  document.getElementById("homeFooter").textContent = L.footer;
  document.getElementById("chatTitle").textContent = L.name;
  document.getElementById("chatOnline").textContent = L.online;
  document.getElementById("callTitle").textContent = L.name;
  document.getElementById("callHeaderStatus").textContent = L.calling;
  document.getElementById("chatInput").placeholder = L.typePh;
  document.getElementById("sendBtn").textContent = L.send;
  document.getElementById("callMicBtn").textContent = "🎙️ " + L.unmute;
  document.getElementById("callStopBtn").textContent = "⏹ " + L.stopSpeak;
  document.getElementById("callEndBtn").textContent = "📞 " + L.endCall;
  document.getElementById("callStatus").textContent = L.callHint;
  document.getElementById("callCaption").textContent = L.greet;

  const viewHome = document.getElementById("viewHome");
  const viewChat = document.getElementById("viewChat");
  const viewCall = document.getElementById("viewCall");
  const msgsEl = document.getElementById("msgs");
  const chipsEl = document.getElementById("chips");
  const chatInput = document.getElementById("chatInput");
  const orbWrap = document.getElementById("orbWrap");
  const callTimerEl = document.getElementById("callTimer");
  const callStatusEl = document.getElementById("callStatus");
  const callCaptionEl = document.getElementById("callCaption");

  function showView(name) {{
    viewHome.classList.toggle("active", name === "home");
    viewChat.classList.toggle("active", name === "chat");
    viewCall.classList.toggle("active", name === "call");
  }}

  function speak(text, onEnd) {{
    if (!("speechSynthesis" in window)) {{
      if (onEnd) onEnd();
      return;
    }}
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = CFG.locale;
    u.rate = 0.96;
    const voices = window.speechSynthesis.getVoices();
    const v = voices.find(x => x.lang && x.lang.toLowerCase() === CFG.locale.toLowerCase())
           || voices.find(x => x.lang && x.lang.toLowerCase().startsWith(CFG.locale.slice(0,2).toLowerCase()));
    if (v) u.voice = v;
    u.onend = () => {{ if (onEnd) onEnd(); }};
    u.onerror = () => {{ if (onEnd) onEnd(); }};
    window.speechSynthesis.speak(u);
  }}

  function answerFor(raw) {{
    const q = (raw || "").toLowerCase();
    const s = CFG.snapshot;
    const lang = CFG.lang;
    const market = s.market_summary || [];
    const has = (arr) => arr.some(k => q.includes(k));
    const hasWord = (w) => {{
      if (!w) return false;
      const clean = w.toLowerCase().trim();
      if (/^[a-z0-9 ]+$/.test(clean)) {{
        const esc = clean.replace(/[.*+?^${{}}()|[\\]\\\\]/g, "\\\\$&");
        return new RegExp("\\\\b" + esc + "\\\\b").test(q);
      }}
      return q.includes(clean);
    }};

    if (has(["hello", "hi", "hey", "namaste", "namaskaram", "నమస్కారం", "హలో", "नमस्ते", "हैलो"])) {{
      return L.greet;
    }}

    for (const m of market) {{
      if (hasWord(m.crop) || hasWord(m.crop_local)) {{
        if (lang === "తెలుగు") return `${{m.crop_local}} (${{m.unit_local}}): సగటు ధర ₹${{m.avg_price}}, కనిష్టం ₹${{m.min_price}} – గరిష్టం ₹${{m.max_price}}, ${{m.listings}} జాబితాలు, మిగిలిన నిల్వ ${{m.remaining_qty}} ${{m.unit_local}}.`;
        if (lang === "हिन्दी") return `${{m.crop_local}} (${{m.unit_local}}): औसत ₹${{m.avg_price}}, न्यूनतम ₹${{m.min_price}} – अधिकतम ₹${{m.max_price}}, ${{m.listings}} सूचियाँ, शेष ${{m.remaining_qty}} ${{m.unit_local}}।`;
        return `${{m.crop}} (${{m.unit}}): avg ₹${{m.avg_price}} (₹${{m.min_price}}–₹${{m.max_price}}), ${{m.listings}} listing(s), ${{m.remaining_qty}} ${{m.unit}} remaining.`;
      }}
    }}

    if (has(["transport", "distance", "trip", "రవాణా", "దూరం", "परिवहन", "दूरी"])) {{
      if (lang === "తెలుగు") return "సైడ్‌బార్‌లో 'రవాణా కాలిక్యులేటర్' తెరిచి దూరం, ట్రిప్పులు మరియు ప్యాకేజింగ్ ఖర్చులను లెక్కించండి.";
      if (lang === "हिन्दी") return "साइडबार में 'परिवहन कैलकुलेटर' खोलकर दूरी, फेरे और पैकेजिंग खर्च निकालें।";
      return "Open Transport Calculator in the sidebar to estimate trips, transport costs, and net earnings.";
    }}
    if (has(["bag", "pack", "jute", "సంచి", "ప్యాక్", "बैग", "जूट"])) {{
      if (lang === "తెలుగు") return "సైడ్‌బార్‌లో 'సంచులు మరియు ప్యాకేజింగ్' తెరిచి అవసరమైన సంచులు మరియు ఖర్చును అంచనా వేయండి.";
      if (lang === "हिन्दी") return "साइडबार में 'बैग और पैकेजिंग' खोलकर आवश्यक बैग और खर्च का अनुमान लगाएँ।";
      return "Open Bags & Packaging in the sidebar to compare bag types and estimate packaging costs.";
    }}
    if (has(["price alert", "target price", "ధర హెచ్చరిక", "లక్ష్య ధర", "मूल्य अलर्ट", "लक्ष्य मूल्य"])) {{
      if (lang === "తెలుగు") return "సైడ్‌బార్‌లో 'ధర హెచ్చరికలు' తెరిచి మీ వ్యక్తిగత లక్ష్య ధర అలర్ట్‌ను సేవ్ చేయండి.";
      if (lang === "हिन्दी") return "साइडबार में 'मूल्य अलर्ट' खोलकर अपना व्यक्तिगत लक्ष्य मूल्य अलर्ट सहेजें।";
      return "Open Price Alerts in the sidebar to save a target-price alert for any crop and unit.";
    }}

    if (s.role === "farmer") {{
      if (has(["notification", "unread", "update", "నోటిఫికేషన్", "చదవని", "सूचना", "अपठित"])) {{
        if (lang === "తెలుగు") return `మీకు ${{s.unread_notifications}} చదవని నోటిఫికేషన్లు మరియు ${{s.pending_requests_count}} పెండింగ్ అభ్యర్థనలు ఉన్నాయి.`;
        if (lang === "हिन्दी") return `आपकी ${{s.unread_notifications}} अपठित सूचनाएँ और ${{s.pending_requests_count}} लंबित अनुरोध हैं।`;
        return `You have ${{s.unread_notifications}} unread notification(s) and ${{s.pending_requests_count}} pending request(s).`;
      }}
      if (has(["add", "new crop", "how to list", "జోడించాలి", "కొత్త పంట", "जोड़ें", "नई फसल"])) {{
        if (lang === "తెలుగు") return "'నా పంటలు' ట్యాబ్‌లో పంట పేరు, యూనిట్, పరిమాణం, ధర మరియు ప్రాంతం నమోదు చేసి 'పంట జాబితా జోడించండి' నొక్కండి.";
        if (lang === "हिन्दी") return "'मेरी फसलें' टैब में फसल, इकाई, मात्रा, कीमत और स्थान भरकर 'फसल सूची जोड़ें' दबाएँ।";
        return "Open My Crops, pick your crop and unit, enter quantity, price, and location, then tap Add Crop Listing.";
      }}
      if (has(["my crop", "listing", "పంట", "జాబితా", "फसल", "सूची"])) {{
        const items = (s.my_listings || []).slice(0, 3).map(it =>
          `${{lang === "English" ? it.crop : it.crop_local}} ${{it.remaining}}/${{it.qty}} @ ₹${{it.price}}`
        ).join("; ");
        if (lang === "తెలుగు") return `మీకు ${{s.my_listings_count}} జాబితాలు ఉన్నాయి. ${{items}}`;
        if (lang === "हिन्दी") return `आपकी ${{s.my_listings_count}} सूचियाँ हैं। ${{items}}`;
        return `You have ${{s.my_listings_count}} listing(s). ${{items}}`;
      }}
      if (has(["request", "buyer", "అభ్యర్థన", "కొనుగోలు", "अनुरोध", "खरीदार"])) {{
        if (lang === "తెలుగు") return `మీకు ${{s.incoming_requests_count}} అభ్యర్థనలు వచ్చాయి (${{s.pending_requests_count}} పెండింగ్).`;
        if (lang === "हिन्दी") return `आपको ${{s.incoming_requests_count}} अनुरोध मिले हैं (${{s.pending_requests_count}} लंबित)।`;
        return `You have ${{s.incoming_requests_count}} incoming request(s) (${{s.pending_requests_count}} pending).`;
      }}
    }} else {{
      if (has(["my request", "order", "track", "నా అభ్యర్థన", "ఆర్డర్", "मेरे अनुरोध", "ऑर्डर"])) {{
        if (lang === "తెలుగు") return `మీరు ${{s.my_requests_count}} కొనుగోలు అభ్యర్థనలు పంపారు. 'నా అభ్యర్థనలు' ట్యాబ్‌లో స్థితిని చూడండి.`;
        if (lang === "हिन्दी") return `आपने ${{s.my_requests_count}} अनुरोध भेजे हैं। 'मेरे अनुरोध' टैब में स्थिति देखें।`;
        return `You have submitted ${{s.my_requests_count}} purchase request(s). Check their status in My Requests.`;
      }}
      if (has(["how do i send", "how to send", "how to buy", "how to order", "ఎలా పంపాలి", "కొనాలి", "कैसे भेजें", "कैसे खरीदें"])) {{
        if (lang === "తెలుగు") return "'పంటలను చూడండి' ట్యాబ్‌లో పంటను ఎంచుకుని క్రింద ఉన్న ఫారమ్ నుండి అభ్యర్థన పంపండి.";
        if (lang === "हिन्दी") return "'फसलें देखें' टैब में फसल चुनकर नीचे दिए फ़ॉर्म से खरीद अनुरोध भेजें।";
        return "Go to Browse Crops, pick a listing under Send Purchase Request, enter quantity, and submit.";
      }}
    }}

    if (has(["price", "rate", "market", "available", "ధర", "మార్కెట్", "అందుబాటు", "कीमत", "बाज़ार", "उपलब्ध"])) {{
      const sample = market.slice(0, 4).map(m =>
        `${{lang === "English" ? m.crop : m.crop_local}} ₹${{m.avg_price}}/${{lang === "English" ? m.unit : m.unit_local}}`
      ).join(", ");
      if (lang === "తెలుగు") return `ప్రస్తుతం ${{s.total_available_listings}} జాబితాలు అందుబాటులో ఉన్నాయి: ${{sample}}.`;
      if (lang === "हिन्दी") return `अभी ${{s.total_available_listings}} सूचियाँ उपलब्ध हैं: ${{sample}}।`;
      return `${{s.total_available_listings}} listings available right now. Averages: ${{sample}}.`;
    }}

    if (lang === "తెలుగు") return "నేను పంటలు, ధరలు, అభ్యర్థనలు, నోటిఫికేషన్లు, రవాణా మరియు ప్యాకేజింగ్ గురించి సహాయం చేయగలను.";
    if (lang === "हिन्दी") return "मैं फसलों, कीमतों, अनुरोधों, सूचनाओं, परिवहन और पैकेजिंग में सहायता कर सकता हूँ।";
    return "I can help with crop listings, market prices, purchase requests, notifications, transport, and packaging!";
  }}

  // --- CHAT MODE ---
  function appendMsg(role, text) {{
    const div = document.createElement("div");
    div.className = "bubble " + role;
    const span = document.createElement("div");
    span.textContent = text;
    div.appendChild(span);
    if (role === "bot") {{
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "speak-mini";
      btn.textContent = "🔊 " + L.unmute;
      btn.onclick = () => speak(text);
      div.appendChild(btn);
    }}
    msgsEl.appendChild(div);
    msgsEl.scrollTop = msgsEl.scrollHeight;
  }}

  function sendChat(text) {{
    const clean = (text || "").trim();
    if (!clean) return;
    appendMsg("user", clean);
    chatInput.value = "";
    const reply = answerFor(clean);
    setTimeout(() => appendMsg("bot", reply), 180);
  }}

  let chatInitialized = false;
  function initChat() {{
    if (chatInitialized) return;
    chatInitialized = true;
    appendMsg("bot", L.greet);
    CFG.prompts.forEach(p => {{
      const c = document.createElement("button");
      c.type = "button";
      c.className = "chip";
      c.textContent = p;
      c.onclick = () => sendChat(p);
      chipsEl.appendChild(c);
    }});
  }}

  document.getElementById("openChatBtn").onclick = () => {{
    initChat();
    showView("chat");
  }};
  document.getElementById("chatBack").onclick = () => {{
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    showView("home");
  }};
  document.getElementById("sendBtn").onclick = () => sendChat(chatInput.value);
  chatInput.addEventListener("keydown", (e) => {{
    if (e.key === "Enter") sendChat(chatInput.value);
  }});

  // --- VOICE CALL MODE ---
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  let rec = null;
  let callActive = false;
  let timerId = null;
  let seconds = 0;

  function updateTimer() {{
    seconds += 1;
    const mm = String(Math.floor(seconds / 60)).padStart(2, "0");
    const ss = String(seconds % 60).padStart(2, "0");
    callTimerEl.textContent = `${{mm}}:${{ss}}`;
  }}

  function stopListening() {{
    orbWrap.classList.remove("active");
    if (rec) {{
      try {{ rec.stop(); }} catch (_) {{}}
    }}
  }}

  function startListening() {{
    if (!SpeechRec) {{
      callStatusEl.textContent = L.micUnsupported;
      return;
    }}
    if (!rec) {{
      rec = new SpeechRec();
      rec.lang = CFG.locale;
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      rec.onstart = () => {{
        orbWrap.classList.add("active");
        callStatusEl.textContent = L.listening;
      }};
      rec.onresult = (event) => {{
        const transcript = event.results[0][0].transcript;
        const reply = answerFor(transcript);
        callCaptionEl.textContent = `👤 ${{transcript}}\\n🌾 ${{reply}}`;
        callCaptionEl.style.whiteSpace = "pre-line";
        orbWrap.classList.add("active");
        callStatusEl.textContent = L.speaking;
        speak(reply, () => {{
          orbWrap.classList.remove("active");
          if (callActive) callStatusEl.textContent = L.tapMic;
        }});
      }};
      rec.onerror = (event) => {{
        orbWrap.classList.remove("active");
        if (event.error === "not-allowed" || event.error === "service-not-allowed") {{
          callStatusEl.textContent = L.micBlocked;
        }} else {{
          callStatusEl.textContent = L.tapMic;
        }}
      }};
      rec.onend = () => {{
        if (callStatusEl.textContent === L.listening) {{
          orbWrap.classList.remove("active");
          callStatusEl.textContent = L.tapMic;
        }}
      }};
    }}
    try {{
      if ("speechSynthesis" in window) window.speechSynthesis.cancel();
      rec.lang = CFG.locale;
      rec.start();
    }} catch (_) {{
      callStatusEl.textContent = L.micBlocked;
    }}
  }}

  function endCall() {{
    callActive = false;
    stopListening();
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    if (timerId) {{ clearInterval(timerId); timerId = null; }}
    showView("home");
  }}

  document.getElementById("openCallBtn").onclick = () => {{
    callActive = true;
    seconds = 0;
    callTimerEl.textContent = "00:00";
    if (timerId) clearInterval(timerId);
    timerId = setInterval(updateTimer, 1000);
    callCaptionEl.textContent = L.greet;
    showView("call");
    orbWrap.classList.add("active");
    callStatusEl.textContent = L.speaking;
    speak(L.greet, () => {{
      if (callActive) startListening();
    }});
  }};
  document.getElementById("callMicBtn").onclick = () => startListening();
  document.getElementById("callStopBtn").onclick = () => {{
    stopListening();
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    callStatusEl.textContent = L.tapMic;
  }};
  document.getElementById("callEndBtn").onclick = endCall;
  document.getElementById("callBack").onclick = endCall;
</script>
</body>
</html>"""


def render_kisan_vani_panel(
    role: str,
    user: dict[str, Any],
    navigate_to: Any = None,
) -> None:
    """Render the floating bottom-right Ringg-style Kisan Vani crop voice bot."""
    lang = current_language()
    labels = _POPUP_LABELS.get(lang, _POPUP_LABELS["English"])
    open_key = f"kv_widget_open_{role}"
    is_open = bool(st.session_state.get(open_key, False))

    # Popup card (only mounted when open so it never blocks page clicks when closed)
    if is_open:
        st.markdown('<div class="kv-popup-marker"></div>', unsafe_allow_html=True)
        components.html(
            _build_popup_html(role, user, lang),
            height=450,
            scrolling=False,
        )

    # Floating bottom-right crop launcher / close button
    st.markdown('<div class="kv-fab-marker"></div>', unsafe_allow_html=True)
    fab_label = labels["fabClose"] if is_open else labels["fabOpen"]
    if st.button(fab_label, key=f"kv_fab_toggle_{role}"):
        st.session_state[open_key] = not is_open
        st.rerun()
