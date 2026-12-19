"""Reusable Kisan Vani voice & chat assistant panel for Farmer and Buyer portals."""

from __future__ import annotations

import html
import json
from typing import Any, Callable

import streamlit as st
import streamlit.components.v1 as components

from i18n import current_language
from kisan_vani import (
    QUICK_PROMPTS,
    SPEECH_LOCALE,
    ask_kisan_vani,
    ask_kisan_vani_audio,
    build_context_snapshot,
    is_gemini_configured,
    kv_text,
)


def _render_live_voice_widget(role: str, user: dict[str, Any], lang: str) -> None:
    """Embed a browser Web Speech API live voice assistant widget (zero API keys needed)."""
    locale = SPEECH_LOCALE.get(lang, "en-IN")
    snapshot = build_context_snapshot(role, user, lang)

    config = {
        "locale": locale,
        "lang": lang,
        "role": role,
        "snapshot": snapshot,
        "labels": {
            "voiceBtn": kv_text("voice_btn", lang),
            "listening": kv_text("listening", lang),
            "stopBtn": kv_text("stop_btn", lang),
            "youSaid": kv_text("you_said", lang),
            "assistant": kv_text("assistant_label", lang),
            "placeholder": kv_text("voice_placeholder", lang),
            "micBlocked": kv_text("mic_blocked", lang),
            "micUnsupported": kv_text("mic_unsupported", lang),
            "intro": kv_text("guide_voice_intro", lang),
            "hint": kv_text("mic_hint", lang),
        },
    }
    config_json = json.dumps(config, ensure_ascii=False).replace("</", "<\\/")

    widget_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
      <meta charset="utf-8" />
      <style>
        body {{
          margin: 0;
          padding: 4px;
          font-family: 'Poppins', 'Noto Sans Telugu', 'Noto Sans Devanagari', sans-serif;
          background: transparent;
          color: #173F2A;
        }}
        .kv-box {{
          background: linear-gradient(135deg, #F0F7EE, #FFFFFF);
          border: 1.5px solid #A5D6A7;
          border-radius: 16px;
          padding: 18px 20px;
          box-shadow: 0 4px 12px rgba(23, 77, 49, 0.08);
        }}
        .kv-controls {{
          display: flex;
          gap: 10px;
          flex-wrap: wrap;
          align-items: center;
          margin-bottom: 12px;
        }}
        .kv-mic {{
          background: linear-gradient(135deg, #267344, #174D31);
          color: #FFFFFF;
          border: none;
          border-radius: 999px;
          padding: 11px 22px;
          font-size: 14.5px;
          font-weight: 700;
          cursor: pointer;
          transition: transform 0.15s ease, box-shadow 0.15s ease;
        }}
        .kv-mic:hover {{ transform: translateY(-1px); box-shadow: 0 4px 12px rgba(23, 77, 49, 0.25); }}
        .kv-mic.listening {{
          background: linear-gradient(135deg, #C62828, #8E0000);
          animation: pulse 1.2s infinite;
        }}
        .kv-stop {{
          background: #FFFFFF;
          color: #173F2A;
          border: 1.5px solid #79A982;
          border-radius: 999px;
          padding: 9px 16px;
          font-size: 13.5px;
          font-weight: 600;
          cursor: pointer;
        }}
        @keyframes pulse {{
          0% {{ box-shadow: 0 0 0 0 rgba(198, 40, 40, 0.55); }}
          70% {{ box-shadow: 0 0 0 12px rgba(198, 40, 40, 0); }}
          100% {{ box-shadow: 0 0 0 0 rgba(198, 40, 40, 0); }}
        }}
        .kv-status {{
          font-size: 13px;
          color: #4A634C;
          margin-bottom: 8px;
          min-height: 18px;
        }}
        .kv-transcript, .kv-reply {{
          background: #FFFFFF;
          border: 1px solid #DDE9D9;
          border-radius: 10px;
          padding: 10px 13px;
          margin-top: 8px;
          font-size: 14px;
          line-height: 1.5;
        }}
        .kv-label {{
          font-size: 11.5px;
          font-weight: 700;
          color: #267344;
          text-transform: uppercase;
          letter-spacing: 0.4px;
          margin-bottom: 3px;
        }}
      </style>
    </head>
    <body>
      <div class="kv-box">
        <div class="kv-controls">
          <button id="micBtn" class="kv-mic" type="button"></button>
          <button id="stopBtn" class="kv-stop" type="button"></button>
        </div>
        <div id="status" class="kv-status"></div>
        <div id="heardWrap" class="kv-transcript" style="display:none;">
          <div id="heardLabel" class="kv-label"></div>
          <div id="heardText"></div>
        </div>
        <div class="kv-reply">
          <div id="replyLabel" class="kv-label"></div>
          <div id="replyText"></div>
        </div>
      </div>

      <script>
        const CFG = {config_json};
        const micBtn = document.getElementById("micBtn");
        const stopBtn = document.getElementById("stopBtn");
        const statusEl = document.getElementById("status");
        const heardWrap = document.getElementById("heardWrap");
        const heardLabel = document.getElementById("heardLabel");
        const heardText = document.getElementById("heardText");
        const replyLabel = document.getElementById("replyLabel");
        const replyText = document.getElementById("replyText");

        micBtn.textContent = "🎙️ " + CFG.labels.voiceBtn;
        stopBtn.textContent = "⏹ " + CFG.labels.stopBtn;
        heardLabel.textContent = CFG.labels.youSaid;
        replyLabel.textContent = "🌾 " + CFG.labels.assistant;
        replyText.textContent = CFG.labels.intro;
        statusEl.textContent = CFG.labels.hint;

        function speak(text) {{
          if (!("speechSynthesis" in window)) return;
          window.speechSynthesis.cancel();
          const utter = new SpeechSynthesisUtterance(text);
          utter.lang = CFG.locale;
          utter.rate = 0.96;
          const voices = window.speechSynthesis.getVoices();
          const exact = voices.find(v => v.lang && v.lang.toLowerCase() === CFG.locale.toLowerCase());
          const prefix = voices.find(v => v.lang && v.lang.toLowerCase().startsWith(CFG.locale.slice(0, 2).toLowerCase()));
          if (exact) utter.voice = exact;
          else if (prefix) utter.voice = prefix;
          window.speechSynthesis.speak(utter);
        }}

        function localAnswer(rawQuestion) {{
          const q = (rawQuestion || "").toLowerCase();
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

          // Check specific crop mention (word-boundary safe so "price" never matches "rice")
          for (const m of market) {{
            if (hasWord(m.crop) || hasWord(m.crop_local)) {{
              if (lang === "తెలుగు") {{
                return `${{m.crop_local}} (${{m.unit_local}}): సగటు ధర ₹${{m.avg_price}}, కనిష్టం ₹${{m.min_price}} నుండి గరిష్టం ₹${{m.max_price}}. ప్రస్తుతం ${{m.listings}} జాబితాలు, మిగిలిన నిల్వ ${{m.remaining_qty}} ${{m.unit_local}} అందుబాటులో ఉన్నాయి.`;
              }}
              if (lang === "हिन्दी") {{
                return `${{m.crop_local}} (${{m.unit_local}}): औसत कीमत ₹${{m.avg_price}}, न्यूनतम ₹${{m.min_price}} से अधिकतम ₹${{m.max_price}}। अभी ${{m.listings}} सूचियाँ और ${{m.remaining_qty}} ${{m.unit_local}} उपलब्ध हैं।`;
              }}
              return `${{m.crop}} (${{m.unit}}): average price ₹${{m.avg_price}}, ranging ₹${{m.min_price}} to ₹${{m.max_price}}. There are ${{m.listings}} listing(s) with ${{m.remaining_qty}} ${{m.unit}} remaining.`;
            }}
          }}

          // Specific tool intents first
          if (has(["transport", "distance", "trip", "రవాణా", "దూరం", "परिवहन", "दूरी"])) {{
            if (lang === "తెలుగు") return "సైడ్‌బార్‌లో 'రవాణా కాలిక్యులేటర్' తెరిచి దూరం, వాహన సామర్థ్యం మరియు ట్రిప్పుల ప్రకారం ఖర్చును లెక్కించండి.";
            if (lang === "हिन्दी") return "साइडबार में 'परिवहन कैलकुलेटर' खोलकर दूरी, वाहन क्षमता और फेरों के हिसाब से खर्च निकालें।";
            return "Open Transport Calculator from the sidebar to estimate trips, distance, transport expenses, and net earnings.";
          }}

          if (has(["bag", "pack", "jute", "సంచి", "ప్యాక్", "बैग", "पैक"])) {{
            if (lang === "తెలుగు") return "సైడ్‌బార్‌లో 'సంచులు మరియు ప్యాకేజింగ్' తెరిచి మీ పంటకు ఎన్ని సంచులు మరియు ఎంత ఖర్చు అవుతుందో అంచనా వేయండి.";
            if (lang === "हिन्दी") return "साइडबार में 'बैग और पैकेजिंग' खोलकर आवश्यक बैग और कुल खर्च का अनुमान लगाएँ।";
            return "Open Bags and Packaging from the sidebar to compare bag types and estimate how many bags you need.";
          }}

          if (has(["price alert", "target price", "ధర హెచ్చరిక", "లక్ష్య ధర", "मूल्य अलर्ट", "लक्ष्य मूल्य"])) {{
            if (lang === "తెలుగు") return "సైడ్‌బార్‌లో 'ధర హెచ్చరికలు' తెరిచి మీ వ్యక్తిగత లక్ష్య ధర అలర్ట్‌ను సేవ్ చేయండి.";
            if (lang === "हिन्दी") return "साइडबार में 'मूल्य अलर्ट' खोलकर अपना व्यक्तिगत लक्ष्य मूल्य अलर्ट सहेजें।";
            return "Open Price Alerts from the sidebar to save a personal target-price alert.";
          }}

          if (s.role === "farmer") {{
            if (has(["notification", "unread", "update", "నోటిఫికేషన్", "చదవని", "सूचना", "अपठित"])) {{
              if (lang === "తెలుగు") return `మీకు ${{s.unread_notifications}} చదవని నోటిఫికేషన్లు మరియు ${{s.pending_requests_count}} పెండింగ్ అభ్యర్థనలు ఉన్నాయి. వివరాల కోసం 'నా అప్‌డేట్లను చూడండి' నొక్కండి.`;
              if (lang === "हिन्दी") return `आपकी ${{s.unread_notifications}} अपठित सूचनाएँ और ${{s.pending_requests_count}} लंबित अनुरोध हैं। विवरण के लिए 'मेरे अपडेट देखें' दबाएँ।`;
              return `You have ${{s.unread_notifications}} unread notification(s) and ${{s.pending_requests_count}} pending purchase request(s). Tap Check My Updates below to read them.`;
            }}
            if (has(["add", "new crop", "how to list", "జోడించాలి", "కొత్త పంట", "जोड़ें", "नई फसल"])) {{
              if (lang === "తెలుగు") return "కొత్త పంట జోడించడానికి 'నా పంటలు' ట్యాబ్‌లో పంట పేరు, యూనిట్, పరిమాణం, ధర మరియు ప్రాంతం నమోదు చేసి 'పంట జాబితా జోడించండి' నొక్కండి.";
              if (lang === "हिन्दी") return "नई फसल जोड़ने के लिए 'मेरी फसलें' टैब में फसल का नाम, इकाई, मात्रा, कीमत और स्थान भरकर 'फसल सूची जोड़ें' दबाएँ।";
              return "Open the My Crops tab, choose your crop and unit, enter quantity, expected price, and location, then tap Add Crop Listing.";
            }}
            if (has(["my crop", "listing", "పంట", "జాబితా", "फसल", "सूची"])) {{
              if (lang === "తెలుగు") return `మీకు మొత్తం ${{s.my_listings_count}} పంట జాబితాలు మరియు ${{s.incoming_requests_count}} కొనుగోలు అభ్యర్థనలు ఉన్నాయి.`;
              if (lang === "हिन्दी") return `आपकी कुल ${{s.my_listings_count}} फसल सूचियाँ और ${{s.incoming_requests_count}} खरीद अनुरोध हैं।`;
              return `You currently have ${{s.my_listings_count}} crop listing(s) and ${{s.incoming_requests_count}} incoming purchase request(s).`;
            }}
            if (has(["request", "buyer", "అభ్యర్థన", "కొనుగోలు", "अनुरोध", "खरीदार"])) {{
              if (lang === "తెలుగు") return `మీ పంటలపై ${{s.incoming_requests_count}} కొనుగోలు అభ్యర్థనలు వచ్చాయి. అందులో ${{s.pending_requests_count}} పెండింగ్‌లో ఉన్నాయి.`;
              if (lang === "हिन्दी") return `आपकी फसलों पर ${{s.incoming_requests_count}} खरीद अनुरोध हैं, जिनमें ${{s.pending_requests_count}} लंबित हैं।`;
              return `You have ${{s.incoming_requests_count}} incoming purchase request(s), with ${{s.pending_requests_count}} pending your action.`;
            }}
          }} else {{
            if (has(["my request", "order", "track", "నా అభ్యర్థన", "ఆర్డర్", "मेरे अनुरोध", "ऑर्डर"])) {{
              if (lang === "తెలుగు") return `మీరు ఇప్పటివరకు ${{s.my_requests_count}} కొనుగోలు అభ్యర్థనలు పంపారు. 'నా అభ్యర్థనలు' ట్యాబ్‌లో స్థితిని చూడండి.`;
              if (lang === "हिन्दी") return `आपने अब तक ${{s.my_requests_count}} खरीद अनुरोध भेजे हैं। स्थिति 'मेरे अनुरोध' टैब में देखें।`;
              return `You have submitted ${{s.my_requests_count}} purchase request(s). Check their status inside the My Requests tab.`;
            }}
            if (has(["how do i send", "how to send", "how to buy", "how to order", "send a purchase", "ఎలా పంపాలి", "కొనాలి", "कैसे भेजें", "कैसे खरीदें"])) {{
              if (lang === "తెలుగు") return "'పంటలను చూడండి' ట్యాబ్‌లో పంటను ఎంచుకుని, క్రింద ఉన్న ఫారమ్‌లో కావలసిన పరిమాణం నమోదు చేసి కొనుగోలు అభ్యర్థన పంపండి.";
              if (lang === "हिन्दी") return "'फसलें देखें' टैब में फसल चुनें और नीचे दिए गए फ़ॉर्म से खरीद अनुरोध सबमिट करें।";
              return "Go to Browse Crops, filter listings, pick one under Send Purchase Request, enter your quantity, and click Submit Purchase Request.";
            }}
          }}

          if (has(["price", "rate", "market", "available", "ధర", "మార్కెట్", "అందుబాటు", "कीमत", "बाज़ार", "उपलब्ध"])) {{
            const sample = market.slice(0, 4).map(m =>
              `${{lang === "English" ? m.crop : m.crop_local}} ₹${{m.avg_price}}/${{lang === "English" ? m.unit : m.unit_local}}`
            ).join(", ");
            if (lang === "తెలుగు") return `ప్రస్తుతం ${{s.total_available_listings}} జాబితాలు అందుబాటులో ఉన్నాయి. కొన్ని సగటు ధరలు: ${{sample}}.`;
            if (lang === "हिन्दी") return `अभी ${{s.total_available_listings}} सूचियाँ उपलब्ध हैं। कुछ औसत कीमतें: ${{sample}}।`;
            return `There are ${{s.total_available_listings}} active listings. Sample averages: ${{sample}}.`;
          }}

          if (lang === "తెలుగు") return "నేను పంటలు, ధరలు, అభ్యర్థనలు, నోటిఫికేషన్లు, రవాణా ఖర్చులు మరియు ప్యాకేజింగ్ గురించి సహాయం చేయగలను. దయచేసి మళ్లీ అడగండి.";
          if (lang === "हिन्दी") return "मैं फसलों, कीमतों, अनुरोधों, सूचनाओं, परिवहन लागत और पैकेजिंग में मदद कर सकता हूँ। कृपया दोबारा पूछें।";
          return "I can help with crop listings, market prices, purchase requests, notifications, transport costs, and packaging. Please ask one of those!";
        }}

        const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
        let recognition = null;
        let isListening = false;

        if (!SpeechRec) {{
          micBtn.disabled = true;
          micBtn.style.opacity = "0.55";
          statusEl.textContent = CFG.labels.micUnsupported;
        }} else {{
          recognition = new SpeechRec();
          recognition.lang = CFG.locale;
          recognition.interimResults = false;
          recognition.maxAlternatives = 1;

          recognition.onstart = () => {{
            isListening = true;
            micBtn.classList.add("listening");
            statusEl.textContent = CFG.labels.listening;
          }};

          recognition.onresult = (event) => {{
            const transcript = event.results[0][0].transcript;
            heardWrap.style.display = "block";
            heardText.textContent = transcript;
            const answer = localAnswer(transcript);
            replyText.textContent = answer;
            speak(answer);
          }};

          recognition.onerror = (event) => {{
            isListening = false;
            micBtn.classList.remove("listening");
            if (event.error === "not-allowed" || event.error === "service-not-allowed") {{
              statusEl.textContent = CFG.labels.micBlocked;
            }} else {{
              statusEl.textContent = CFG.labels.hint + " (" + event.error + ")";
            }}
          }};

          recognition.onend = () => {{
            isListening = false;
            micBtn.classList.remove("listening");
            if (statusEl.textContent === CFG.labels.listening) {{
              statusEl.textContent = CFG.labels.hint;
            }}
          }};
        }}

        micBtn.addEventListener("click", () => {{
          if (!recognition) return;
          try {{
            if (isListening) {{
              recognition.stop();
            }} else {{
              if ("speechSynthesis" in window) window.speechSynthesis.cancel();
              recognition.lang = CFG.locale;
              recognition.start();
            }}
          }} catch (err) {{
            statusEl.textContent = CFG.labels.micBlocked;
          }}
        }});

        stopBtn.addEventListener("click", () => {{
          if (recognition && isListening) recognition.stop();
          if ("speechSynthesis" in window) window.speechSynthesis.cancel();
          statusEl.textContent = CFG.labels.hint;
        }});
      </script>
    </body>
    </html>
    """
    components.html(widget_html, height=255, scrolling=False)


def _render_speak_button(text: str, lang: str, widget_id: str) -> None:
    """Render a compact Listen / Stop TTS button for an assistant chat message."""
    locale = SPEECH_LOCALE.get(lang, "en-IN")
    payload = json.dumps(
        {
            "text": text,
            "locale": locale,
            "listen": kv_text("speak_reply", lang),
            "stop": kv_text("stop_btn", lang),
        },
        ensure_ascii=False,
    ).replace("</", "<\\/")
    components.html(
        f"""
        <!DOCTYPE html><html><body style="margin:0;padding:0;background:transparent;">
        <button id="b_{widget_id}" type="button"
          style="background:#EBF4E9;color:#173F2A;border:1px solid #9EC8A1;border-radius:999px;
                 padding:4px 12px;font-size:12.5px;font-weight:600;cursor:pointer;font-family:sans-serif;">
        </button>
        <button id="s_{widget_id}" type="button"
          style="background:#FFFFFF;color:#173F2A;border:1px solid #C8DEC9;border-radius:999px;
                 padding:4px 10px;font-size:12px;cursor:pointer;margin-left:6px;font-family:sans-serif;">
        </button>
        <script>
          const d = {payload};
          const b = document.getElementById("b_{widget_id}");
          const s = document.getElementById("s_{widget_id}");
          b.textContent = "🔊 " + d.listen;
          s.textContent = "⏹ " + d.stop;
          b.onclick = () => {{
            if (!("speechSynthesis" in window)) return;
            window.speechSynthesis.cancel();
            const u = new SpeechSynthesisUtterance(d.text);
            u.lang = d.locale;
            u.rate = 0.96;
            const vs = window.speechSynthesis.getVoices();
            const v = vs.find(x => x.lang && x.lang.toLowerCase() === d.locale.toLowerCase())
                   || vs.find(x => x.lang && x.lang.toLowerCase().startsWith(d.locale.slice(0,2).toLowerCase()));
            if (v) u.voice = v;
            window.speechSynthesis.speak(u);
          }};
          s.onclick = () => {{ if ("speechSynthesis" in window) window.speechSynthesis.cancel(); }};
        </script>
        </body></html>
        """,
        height=34,
        scrolling=False,
    )


def render_kisan_vani_panel(
    role: str,
    user: dict[str, Any],
    navigate_to: Callable[[str], None] | None = None,
) -> None:
    """Render Kisan Vani voice & chat assistant inside Farmer or Buyer login."""
    lang = current_language()
    gemini_on = is_gemini_configured()
    badge = kv_text("badge_gemini", lang) if gemini_on else kv_text("badge_builtin", lang)
    subtitle_key = "subtitle_farmer" if role == "farmer" else "subtitle_buyer"

    st.markdown(
        f"""
        <div style="background:linear-gradient(120deg,#174D31,#2F7347);padding:20px 24px;
                    border-radius:16px;color:#FFFFFF;margin-bottom:16px;">
            <div style="font-size:12px;font-weight:700;opacity:0.9;margin-bottom:4px;">
                ✨ {html.escape(badge)}
            </div>
            <div style="font-size:24px;font-weight:800;line-height:1.25;">
                {html.escape(kv_text("title", lang))}
            </div>
            <div style="font-size:14px;color:#E3F1E3;margin-top:6px;">
                {html.escape(kv_text(subtitle_key, lang))}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 1. Live Voice Mode widget (Browser SpeechRecognition + speechSynthesis)
    _render_live_voice_widget(role, user, lang)

    # 2. Optional multimodal voice recorder when Gemini API key is configured
    history_key = f"kisan_vani_history_{role}_{user['id']}"
    history: list[dict[str, str]] = st.session_state.setdefault(history_key, [])

    if gemini_on:
        audio_clip = st.audio_input(
            kv_text("audio_record_label", lang),
            key=f"kv_audio_{role}_{user['id']}",
        )
        if audio_clip is not None:
            audio_bytes = audio_clip.getvalue()
            last_hash_key = f"kv_last_audio_len_{role}_{user['id']}"
            sig = hash(audio_bytes)
            if st.session_state.get(last_hash_key) != sig:
                st.session_state[last_hash_key] = sig
                with st.spinner(kv_text("audio_transcribing", lang)):
                    result = ask_kisan_vani_audio(
                        audio_bytes=audio_bytes,
                        mime_type=getattr(audio_clip, "type", "audio/wav") or "audio/wav",
                        role=role,
                        user=user,
                        lang=lang,
                    )
                if result:
                    reply_text, _ = result
                    history.append({"role": "user", "content": "🎙️ (Voice message)"})
                    history.append({"role": "assistant", "content": reply_text})
                    st.rerun()
    else:
        st.caption(kv_text("audio_only_gemini", lang))

    st.divider()
    st.markdown(f"### 💬 {kv_text('chat_heading', lang)}")

    # Quick question buttons
    prompts = QUICK_PROMPTS.get(role, QUICK_PROMPTS["farmer"]).get(
        lang, QUICK_PROMPTS[role]["English"]
    )
    st.caption(kv_text("quick_label", lang))
    pcols = st.columns(2)
    for idx, prompt_text in enumerate(prompts):
        with pcols[idx % 2]:
            if st.button(
                prompt_text,
                key=f"kv_quick_{role}_{idx}",
                use_container_width=True,
            ):
                reply_text, _ = ask_kisan_vani(prompt_text, role, user, lang)
                history.append({"role": "user", "content": prompt_text})
                history.append({"role": "assistant", "content": reply_text})
                st.rerun()

    # Conversation history with Listen buttons
    for idx, msg in enumerate(history):
        with st.chat_message(msg["role"], avatar="🌾" if msg["role"] == "assistant" else "👤"):
            st.write(msg["content"])
            if msg["role"] == "assistant":
                _render_speak_button(msg["content"], lang, f"{role}_{idx}")

    # Scoped form input so it stays neatly inside the Kisan Vani tab
    with st.form(f"kv_ask_form_{role}_{user['id']}", clear_on_submit=True):
        fcol1, fcol2 = st.columns([4, 1])
        with fcol1:
            typed_question = st.text_input(
                kv_text("chat_placeholder", lang),
                placeholder=kv_text("chat_placeholder", lang),
                label_visibility="collapsed",
                key=f"kv_text_input_{role}_{user['id']}",
            )
        with fcol2:
            send_clicked = st.form_submit_button("➤", use_container_width=True)

        if send_clicked and typed_question.strip():
            reply_text, _ = ask_kisan_vani(typed_question.strip(), role, user, lang)
            history.append({"role": "user", "content": typed_question.strip()})
            history.append({"role": "assistant", "content": reply_text})
            st.rerun()

    if history:
        if st.button(kv_text("clear_chat", lang), key=f"kv_clear_{role}"):
            st.session_state[history_key] = []
            st.rerun()
