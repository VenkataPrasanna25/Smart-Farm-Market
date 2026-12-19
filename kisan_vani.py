"""Kisan Vani — multilingual AI & voice assistant for Smart Farm Market.

Supports:
- Live database-grounded Q&A for logged-in Farmers and Buyers.
- English (en-IN), Telugu (te-IN), and Hindi (hi-IN).
- Works out of the box with zero API keys via a built-in intent engine.
- Automatically upgrades to Gemini (including audio transcription) if
  ``GEMINI_API_KEY`` is configured in Streamlit Secrets or environment variables.
"""

from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from typing import Any

import streamlit as st

from db import (
    get_available_crops_df,
    get_buyer_requests_df,
    get_farmer_crops_df,
    get_farmer_incoming_requests_df,
    get_unread_notification_count,
)
from i18n import (
    STANDARD_CROPS,
    current_language,
    display_crop,
    display_farmer_name,
    display_location,
    display_status,
    display_unit,
)

SPEECH_LOCALE = {
    "English": "en-IN",
    "తెలుగు": "te-IN",
    "हिन्दी": "hi-IN",
}

UI_TEXT: dict[str, dict[str, str]] = {
    "English": {
        "tab_label": "🎙️ Kisan Vani",
        "title": "Kisan Vani — AI Voice Assistant",
        "subtitle_farmer": "Ask by voice or text about your listings, incoming requests, notifications, prices, or how to use the Farmer Portal.",
        "subtitle_buyer": "Ask by voice or text about available crops, market prices, your purchase requests, or how to order.",
        "badge_gemini": "Gemini AI + Voice Mode",
        "badge_builtin": "Built-in Smart Voice Assistant",
        "voice_btn": "Start Speaking",
        "listening": "Listening... Speak your question",
        "stop_btn": "Stop Speaking",
        "speak_reply": "Listen to Reply",
        "mic_hint": "Best in Chrome or Edge. Allow microphone access when prompted.",
        "mic_blocked": "Microphone access was blocked or unavailable in this browser frame. You can type or use the quick questions below.",
        "mic_unsupported": "Live browser speech recognition isn't supported in this browser. Use Chrome/Edge or type below.",
        "you_said": "You asked",
        "assistant_label": "Kisan Vani",
        "voice_placeholder": "Tap 'Start Speaking' and ask Kisan Vani anything...",
        "chat_heading": "Ask Kisan Vani (Chat & Quick Guide)",
        "chat_placeholder": "Type your question for Kisan Vani...",
        "quick_label": "Quick Questions",
        "clear_chat": "Clear Conversation",
        "audio_record_label": "Record a voice question (Gemini AI)",
        "audio_transcribing": "Kisan Vani is listening to your voice message...",
        "audio_only_gemini": "Tip: Add `GEMINI_API_KEY` in Secrets/env to enable recorded voice upload & full generative AI replies.",
        "guide_voice_intro": "Hello! I am Kisan Vani, your agricultural assistant. Tap Start Speaking and ask me about your crops, prices, requests, or how to use this portal.",
    },
    "తెలుగు": {
        "tab_label": "🎙️ కిసాన్ వాణి",
        "title": "కిసాన్ వాణి — AI వాయిస్ అసిస్టెంట్",
        "subtitle_farmer": "మీ పంట జాబితాలు, వచ్చిన అభ్యర్థనలు, నోటిఫికేషన్లు, ధరలు లేదా పోర్టల్ వినియోగం గురించి మాట్లాడి లేదా టైప్ చేసి అడగండి.",
        "subtitle_buyer": "అందుబాటులో ఉన్న పంటలు, మార్కెట్ ధరలు, మీ అభ్యర్థనలు లేదా ఆర్డర్ విధానం గురించి మాట్లాడి లేదా టైప్ చేసి అడగండి.",
        "badge_gemini": "జెమిని AI + వాయిస్ మోడ్",
        "badge_builtin": "అంతర్నిర్మిత స్మార్ట్ వాయిస్ అసిస్టెంట్",
        "voice_btn": "మాట్లాడటం ప్రారంభించండి",
        "listening": "వింటున్నాను... మీ ప్రశ్నను అడగండి",
        "stop_btn": "ఆపండి",
        "speak_reply": "సమాధానం వినండి",
        "mic_hint": "Chrome లేదా Edge లో బాగా పనిచేస్తుంది. అడిగినప్పుడు మైక్రోఫోన్ అనుమతి ఇవ్వండి.",
        "mic_blocked": "ఈ బ్రౌజర్ ఫ్రేమ్‌లో మైక్రోఫోన్ అనుమతి నిరోధించబడింది లేదా అందుబాటులో లేదు. క్రింద టైప్ చేసి లేదా త్వరిత ప్రశ్నలను ఉపయోగించి అడగండి.",
        "mic_unsupported": "ఈ బ్రౌజర్‌లో లైవ్ వాయిస్ గుర్తింపు అందుబాటులో లేదు. Chrome/Edge వాడండి లేదా క్రింద టైప్ చేయండి.",
        "you_said": "మీరు అడిగింది",
        "assistant_label": "కిసాన్ వాణి",
        "voice_placeholder": "'మాట్లాడటం ప్రారంభించండి' నొక్కి కిసాన్ వాణిని అడగండి...",
        "chat_heading": "కిసాన్ వాణిని అడగండి (చాట్ & మార్గదర్శి)",
        "chat_placeholder": "కిసాన్ వాణి కోసం మీ ప్రశ్నను టైప్ చేయండి...",
        "quick_label": "త్వరిత ప్రశ్నలు",
        "clear_chat": "చాట్ క్లియర్ చేయండి",
        "audio_record_label": "వాయిస్ ప్రశ్న రికార్డ్ చేయండి (జెమిని AI)",
        "audio_transcribing": "కిసాన్ వాణి మీ వాయిస్ సందేశాన్ని వింటోంది...",
        "audio_only_gemini": "సూచన: రికార్డ్ చేసిన వాయిస్ మరియు పూర్తి AI సమాధానాల కోసం `GEMINI_API_KEY` ను Secrets/env లో జోడించండి.",
        "guide_voice_intro": "నమస్కారం! నేను కిసాన్ వాణి, మీ వ్యవసాయ సహాయకురాలిని. మాట్లాడటం ప్రారంభించండి నొక్కి మీ పంటలు, ధరలు లేదా అభ్యర్థనల గురించి అడగండి.",
    },
    "हिन्दी": {
        "tab_label": "🎙️ किसान वाणी",
        "title": "किसान वाणी — AI वॉयस असिस्टेंट",
        "subtitle_farmer": "अपनी फसल सूचियों, प्राप्त अनुरोधों, सूचनाओं, कीमतों या पोर्टल के उपयोग के बारे में बोलकर या लिखकर पूछें।",
        "subtitle_buyer": "उपलब्ध फसलों, बाज़ार कीमतों, अपने खरीद अनुरोधों या ऑर्डर करने के तरीके के बारे में बोलकर या लिखकर पूछें।",
        "badge_gemini": "जेमिनी AI + वॉयस मोड",
        "badge_builtin": "बिल्ट-इन स्मार्ट वॉयस असिस्टेंट",
        "voice_btn": "बोलना शुरू करें",
        "listening": "सुन रहा हूँ... अपना प्रश्न पूछें",
        "stop_btn": "रोकें",
        "speak_reply": "उत्तर सुनें",
        "mic_hint": "Chrome या Edge में सबसे अच्छा चलता है। पूछे जाने पर माइक्रोफ़ोन की अनुमति दें।",
        "mic_blocked": "इस ब्राउज़र फ़्रेम में माइक्रोफ़ोन अनुमति अवरुद्ध या अनुपलब्ध है। कृपया नीचे टाइप करें या त्वरित प्रश्न चुनें।",
        "mic_unsupported": "इस ब्राउज़र में लाइव वॉयस पहचान समर्थित नहीं है। Chrome/Edge उपयोग करें या नीचे टाइप करें।",
        "you_said": "आपने पूछा",
        "assistant_label": "किसान वाणी",
        "voice_placeholder": "'बोलना शुरू करें' दबाएँ और किसान वाणी से कुछ भी पूछें...",
        "chat_heading": "किसान वाणी से पूछें (चैट और गाइड)",
        "chat_placeholder": "किसान वाणी के लिए अपना प्रश्न लिखें...",
        "quick_label": "त्वरित प्रश्न",
        "clear_chat": "बातचीत साफ़ करें",
        "audio_record_label": "वॉयस प्रश्न रिकॉर्ड करें (जेमिनी AI)",
        "audio_transcribing": "किसान वाणी आपका वॉयस संदेश सुन रहा है...",
        "audio_only_gemini": "सुझाव: रिकॉर्ड किए गए वॉयस और पूर्ण AI उत्तरों के लिए `GEMINI_API_KEY` को Secrets/env में जोड़ें।",
        "guide_voice_intro": "नमस्ते! मैं किसान वाणी हूँ, आपका कृषि सहायक। बोलना शुरू करें दबाएँ और अपनी फसलों, कीमतों या अनुरोधों के बारे में पूछें।",
    },
}

QUICK_PROMPTS: dict[str, dict[str, list[str]]] = {
    "farmer": {
        "English": [
            "Show my crop listings",
            "How many unread notifications do I have?",
            "How do I add a new crop?",
            "What are the current market prices?",
            "How can I calculate transport cost?",
        ],
        "తెలుగు": [
            "నా పంట జాబితాలు చూపించు",
            "నాకు ఎన్ని చదవని నోటిఫికేషన్లు ఉన్నాయి?",
            "కొత్త పంటను ఎలా జోడించాలి?",
            "ప్రస్తుత మార్కెట్ ధరలు ఎంత?",
            "రవాణా ఖర్చును ఎలా లెక్కించాలి?",
        ],
        "हिन्दी": [
            "मेरी फसल सूचियाँ दिखाओ",
            "मेरी कितनी अपठित सूचनाएँ हैं?",
            "नई फसल कैसे जोड़ें?",
            "वर्तमान बाज़ार कीमतें क्या हैं?",
            "परिवहन लागत की गणना कैसे करें?",
        ],
    },
    "buyer": {
        "English": [
            "Which crops are available?",
            "What is the price of Tomato?",
            "Show my purchase requests",
            "How do I send a purchase request?",
            "How can I set a price alert?",
        ],
        "తెలుగు": [
            "ఏ పంటలు అందుబాటులో ఉన్నాయి?",
            "టమోటా ధర ఎంత?",
            "నా కొనుగోలు అభ్యర్థనలు చూపించు",
            "కొనుగోలు అభ్యర్థన ఎలా పంపాలి?",
            "ధర హెచ్చరికను ఎలా పెట్టాలి?",
        ],
        "हिन्दी": [
            "कौन सी फसलें उपलब्ध हैं?",
            "टमाटर की कीमत क्या है?",
            "मेरे खरीद अनुरोध दिखाओ",
            "खरीद अनुरोध कैसे भेजें?",
            "मूल्य अलर्ट कैसे सेट करें?",
        ],
    },
}


def kv_text(key: str, lang: str | None = None) -> str:
    active = lang or current_language()
    return UI_TEXT.get(active, UI_TEXT["English"]).get(
        key, UI_TEXT["English"].get(key, key)
    )


def _read_secret(name: str) -> str:
    try:
        if name in st.secrets:
            val = st.secrets[name]
            if val is not None:
                return str(val).strip()
    except Exception:
        pass
    return os.getenv(name, "").strip()


def is_gemini_configured() -> bool:
    return bool(_read_secret("GEMINI_API_KEY"))


def _get_gemini_model() -> str:
    return _read_secret("GEMINI_MODEL") or "gemini-2.5-flash"


def build_context_snapshot(role: str, user: dict[str, Any], lang: str | None = None) -> dict[str, Any]:
    """Build a safe, non-sensitive live snapshot for Kisan Vani."""
    active_lang = lang or current_language()
    available_df = get_available_crops_df()

    market_items: list[dict[str, Any]] = []
    if not available_df.empty:
        grouped = (
            available_df.groupby(["crop_name", "unit"], as_index=False)
            .agg(
                count=("listing_id", "count"),
                min_price=("expected_price", "min"),
                max_price=("expected_price", "max"),
                avg_price=("expected_price", "mean"),
                total_remaining=("remaining_qty", "sum"),
            )
        )
        for row in grouped.itertuples(index=False):
            market_items.append(
                {
                    "crop": str(row.crop_name),
                    "crop_local": _local_crop_name(str(row.crop_name), active_lang),
                    "unit": str(row.unit),
                    "unit_local": _local_unit_name(str(row.unit), active_lang),
                    "listings": int(row.count),
                    "min_price": round(float(row.min_price), 2),
                    "max_price": round(float(row.max_price), 2),
                    "avg_price": round(float(row.avg_price), 2),
                    "remaining_qty": round(float(row.total_remaining), 2),
                }
            )

    snapshot: dict[str, Any] = {
        "role": role,
        "language": active_lang,
        "user_name": display_farmer_name(user.get("name", "")) if role == "farmer" else str(user.get("name", "")),
        "total_available_listings": int(len(available_df)),
        "market_summary": market_items,
    }

    if role == "farmer":
        fid = int(user["id"])
        my_crops = get_farmer_crops_df(fid)
        incoming = get_farmer_incoming_requests_df(fid)
        unread = get_unread_notification_count(fid)
        snapshot["account_status"] = str(user.get("account_status", ""))
        snapshot["village"] = display_location(user.get("village", ""))
        snapshot["unread_notifications"] = unread
        snapshot["my_listings_count"] = int(len(my_crops))
        snapshot["my_listings"] = [
            {
                "id": int(r.listing_id),
                "crop": str(r.crop_name),
                "crop_local": display_crop(r.crop_name),
                "qty": float(r.quantity),
                "remaining": float(r.remaining_qty),
                "unit": str(r.unit),
                "unit_local": display_unit(r.unit),
                "price": float(r.expected_price),
                "status": str(r.status),
                "status_local": display_status(r.status),
            }
            for r in my_crops.head(10).itertuples(index=False)
        ]
        snapshot["incoming_requests_count"] = int(len(incoming))
        snapshot["pending_requests_count"] = (
            int((incoming["status"] == "Pending").sum()) if not incoming.empty else 0
        )
    else:
        bid = int(user["id"])
        my_reqs = get_buyer_requests_df(bid, str(user.get("phone", "")))
        snapshot["my_requests_count"] = int(len(my_reqs))
        snapshot["my_requests"] = [
            {
                "id": int(r.request_id),
                "crop": str(r.crop_name),
                "crop_local": display_crop(r.crop_name),
                "qty": float(r.requested_quantity),
                "unit": str(r.unit),
                "unit_local": display_unit(r.unit),
                "status": str(r.status),
                "status_local": display_status(r.status),
            }
            for r in my_reqs.head(10).itertuples(index=False)
        ]

    return snapshot


def _local_crop_name(crop: str, lang: str) -> str:
    if lang == "English":
        return crop
    from i18n import CROP_TRANSLATIONS

    return CROP_TRANSLATIONS.get(lang, {}).get(crop, crop)


def _local_unit_name(unit: str, lang: str) -> str:
    if lang == "English":
        return unit
    from i18n import UNIT_TRANSLATIONS

    return UNIT_TRANSLATIONS.get(lang, {}).get(unit, unit)


def _find_mentioned_crop(q_lower: str) -> str | None:
    """Match a crop mentioned in English (word-boundary safe), Telugu, or Hindi."""
    from i18n import CROP_TRANSLATIONS

    # Check longer English crop names first using word boundaries so "price" never matches "rice".
    for crop in sorted(STANDARD_CROPS, key=len, reverse=True):
        if re.search(r"\b" + re.escape(crop.casefold()) + r"\b", q_lower):
            return crop

    for lang_map in CROP_TRANSLATIONS.values():
        for eng, local in sorted(lang_map.items(), key=lambda kv: len(kv[1]), reverse=True):
            if local.casefold() in q_lower:
                return eng
            if re.search(r"\b" + re.escape(eng.casefold()) + r"\b", q_lower):
                return eng
    return None


def _matches_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(kw in text for kw in keywords)


def answer_offline(question: str, role: str, snapshot: dict[str, Any], lang: str) -> str:
    """Deterministic multilingual assistant grounded in live database snapshot."""
    q = question.strip().casefold()
    name = snapshot.get("user_name") or ""
    market = snapshot.get("market_summary", [])

    # Greetings / identity
    if _matches_any(q, ("hello", "hi", "hey", "namaste", "namaskaram", "నమస్కారం", "హలో", "नमस्ते", "हैलो", "who are you", "నీవు ఎవరు", "कौन हो")):
        if lang == "తెలుగు":
            return f"నమస్కారం {name}! నేను కిసాన్ వాణి, మీ స్మార్ట్ ఫార్మ్ మార్కెట్ సహాయకురాలిని. పంటలు, ధరలు, అభ్యర్థనలు, రవాణా ఖర్చులు లేదా ప్యాకేజింగ్ గురించి నన్ను అడగండి."
        if lang == "हिन्दी":
            return f"नमस्ते {name}! मैं किसान वाणी हूँ, आपकी स्मार्ट फार्म मार्केट सहायक। आप मुझसे फसलों, कीमतों, अनुरोधों, परिवहन लागत या पैकेजिंग के बारे में पूछ सकते हैं।"
        return f"Hello {name}! I am Kisan Vani, your Smart Farm Market assistant. Ask me about crops, prices, requests, transport costs, packaging, or how to use this portal."

    # Specific crop price lookup
    mentioned_crop = _find_mentioned_crop(q)
    if mentioned_crop and _matches_any(q, ("price", "rate", "cost", "how much", "available", "ధర", "రేటు", "ఎంత", "అందుబాటు", "कीमत", "भाव", "दर", "कितना", "उपलब्ध")):
        matches = [m for m in market if m["crop"].casefold() == mentioned_crop.casefold()]
        crop_loc = _local_crop_name(mentioned_crop, lang)
        if not matches:
            if lang == "తెలుగు":
                return f"ప్రస్తుతం {crop_loc} కోసం అందుబాటులో ఉన్న జాబితాలు లేవు. మీరు ధర హెచ్చరికలు పేజీలో అలర్ట్ సెట్ చేసుకోవచ్చు."
            if lang == "हिन्दी":
                return f"वर्तमान में {crop_loc} के लिए कोई सक्रिय सूची उपलब्ध नहीं है। आप मूल्य अलर्ट पेज पर अलर्ट सेट कर सकते हैं।"
            return f"There are currently no active listings for {mentioned_crop}. You can save a target in Price Alerts to track it."
        parts = []
        for m in matches:
            c_name = _local_crop_name(m["crop"], lang)
            u_name = _local_unit_name(m["unit"], lang)
            if lang == "తెలుగు":
                parts.append(
                    f"{c_name} ({u_name}): సగటు ₹{m['avg_price']:g} (కనిష్టం ₹{m['min_price']:g} నుండి గరిష్టం ₹{m['max_price']:g}), {m['listings']} జాబితాలు, మిగిలిన నిల్వ {m['remaining_qty']:g} {u_name}."
                )
            elif lang == "हिन्दी":
                parts.append(
                    f"{c_name} ({u_name}): औसत ₹{m['avg_price']:g} (न्यूनतम ₹{m['min_price']:g} से अधिकतम ₹{m['max_price']:g}), {m['listings']} सूचियाँ, शेष मात्रा {m['remaining_qty']:g} {u_name}।"
                )
            else:
                parts.append(
                    f"{m['crop']} ({m['unit']}): average ₹{m['avg_price']:g} (₹{m['min_price']:g}–₹{m['max_price']:g}) across {m['listings']} listing(s), remaining {m['remaining_qty']:g} {m['unit']}."
                )
        return " ".join(parts)

    # Specific tool intents first (so "How can I calculate transport cost?" matches transport!)
    if _matches_any(q, ("transport", "truck", "distance", "trip", "delivery", "రవాణా", "దూరం", "ట్రిప్", "परिवहन", "दूरी", "किराया")):
        if lang == "తెలుగు":
            return "సైడ్‌బార్‌లో 'రవాణా కాలిక్యులేటర్' తెరవండి. అక్కడ మీరు పంట జాబితా నుండి వివరాలు నింపుకుని దూరం, వాహన సామర్థ్యం, ట్రిప్పులు మరియు ప్యాకేజింగ్ ఖర్చులను కలుపుకుని నికర ఆదాయాన్ని లెక్కించవచ్చు."
        if lang == "हिन्दी":
            return "साइडबार में 'परिवहन कैलकुलेटर' खोलें। आप किसी सूची से विवरण भरकर दूरी, वाहन क्षमता, फेरे और पैकेजिंग खर्च के साथ शुद्ध आय की गणना कर सकते हैं।"
        return "Open 'Transport Calculator' from the sidebar. You can prefill from a live listing, pick Kg/Quintal/Tonne, set vehicle capacity to calculate trips, and optionally include packaging costs to see your net earnings."

    if _matches_any(q, ("bag", "bags", "packaging", "jute", "hdpe", "mesh", "సంచి", "సంచులు", "ప్యాక్", "बैग", "जूट", "पैक")):
        if lang == "తెలుగు":
            return "సైడ్‌బార్‌లో 'సంచులు మరియు ప్యాకేజింగ్' తెరిచి జనపనార, HDPE, PP నేసిన లేదా మెష్ సంచులలో మీకు కావాల్సిన రకాన్ని ఎంచుకోండి. మొత్తం పంట బరువును నమోదు చేస్తే ఎన్ని సంచులు మరియు ఎంత ఖర్చు అవుతుందో చెబుతుంది."
        if lang == "हिन्दी":
            return "साइडबार में 'बैग और पैकेजिंग' खोलकर जूट, HDPE, PP बुने हुए या जालीदार बैग चुनें। कुल वजन दर्ज करें और आवश्यक बैग व कुल खर्च देखें।"
        return "Open 'Bags & Packaging' in the sidebar to compare Jute, HDPE, PP Woven, Mesh, and Small Produce bags, and calculate exactly how many bags you need and their total cost."

    if _matches_any(q, ("price alert", "target price", "notify me", "ధర హెచ్చరిక", "లక్ష్య ధర", "मूल्य अलर्ट", "लक्ष्य मूल्य")):
        if lang == "తెలుగు":
            return "సైడ్‌బార్‌లో 'ధర హెచ్చరికలు' తెరవండి. మీరు ఇప్పటికే లాగిన్ అయినందున మీ వ్యక్తిగత లక్ష్య ధర అలర్ట్‌ను ఏ పంటకైనా సేవ్ చేసుకోవచ్చు."
        if lang == "हिन्दी":
            return "साइडबार में 'मूल्य अलर्ट' खोलें। लॉगिन होने के कारण आप किसी भी फसल के लिए अपना व्यक्तिगत लक्ष्य मूल्य अलर्ट सहेज सकते हैं।"
        return "Open 'Price Alerts' from the sidebar. Since you're logged in, you can save personal target-price alerts for any crop and unit and see matching live listings right away."

    # Farmer-specific intents
    if role == "farmer":
        if _matches_any(q, ("notification", "alert", "unread", "update", "నోటిఫికేషన్", "చదవని", "అప్‌డేట్", "सूचना", "अपठित", "अपडेट")):
            unread = snapshot.get("unread_notifications", 0)
            pending = snapshot.get("pending_requests_count", 0)
            if lang == "తెలుగు":
                return f"మీకు {unread} చదవని నోటిఫికేషన్లు మరియు {pending} పెండింగ్ కొనుగోలు అభ్యర్థనలు ఉన్నాయి. పూర్తి వివరాల కోసం 'నా అప్‌డేట్లను చూడండి' బటన్‌ను నొక్కండి."
            if lang == "हिन्दी":
                return f"आपकी {unread} अपठित सूचनाएँ और {pending} लंबित खरीद अनुरोध हैं। विवरण देखने के लिए 'मेरे अपडेट देखें' बटन दबाएँ।"
            return f"You have {unread} unread notification(s) and {pending} pending purchase request(s). Scroll down and tap 'Check My Updates' to read them."

        if _matches_any(q, ("add", "list a crop", "new crop", "how to list", "post crop", "ఎలా జోడించాలి", "కొత్త పంట", "కైసే జోడేం", "कैसे जोड़ें", "नई फसल", "सूची कैसे")):
            if lang == "తెలుగు":
                return "కొత్త పంటను జోడించడానికి 'నా పంటలు' ట్యాబ్ తెరిచి, పంట పేరు మరియు యూనిట్ (కి.లో., క్వింటాల్, టన్ను) ఎంచుకోండి. పరిమాణం, ఆశించిన ధర మరియు ప్రాంతం నమోదు చేసి 'పంట జాబితా జోడించండి' నొక్కండి."
            if lang == "हिन्दी":
                return "नई फसल जोड़ने के लिए 'मेरी फसलें' टैब खोलें, फसल का नाम और इकाई (किग्रा, क्विंटल, टन) चुनें। मात्रा, अपेक्षित कीमत और स्थान भरकर 'फसल सूची जोड़ें' दबाएँ।"
            return "To add a crop, open the 'My Crops' tab, select your crop and unit (Kg, Quintal, or Tonne), enter quantity, expected price, and location, then tap 'Add Crop Listing'. Choose 'Other' if your crop isn't listed."

        if _matches_any(q, ("my crop", "my listing", "listings", "status", "నా పంట", "జాబితాలు", "మేరీ ఫసల్", "मेरी फसल", "सूचियाँ")):
            items = snapshot.get("my_listings", [])
            if not items:
                if lang == "తెలుగు":
                    return "మీరు ఇంకా ఏ పంట జాబితాను జోడించలేదు. 'నా పంటలు' ట్యాబ్‌కు వెళ్లి మీ మొదటి పంటను నమోదు చేయండి."
                if lang == "हिन्दी":
                    return "आपने अभी तक कोई फसल सूची नहीं जोड़ी है। 'मेरी फसलें' टैब में जाकर अपनी पहली फसल जोड़ें।"
                return "You haven't added any crop listings yet. Go to the 'My Crops' tab to add your first listing."
            lines = [
                f"#{it['id']} {it['crop_local'] if lang != 'English' else it['crop']}: {it['remaining']:g}/{it['qty']:g} {it['unit_local'] if lang != 'English' else it['unit']} @ ₹{it['price']:g} ({it['status_local'] if lang != 'English' else it['status']})"
                for it in items[:5]
            ]
            if lang == "తెలుగు":
                return f"మీకు మొత్తం {snapshot['my_listings_count']} జాబితాలు ఉన్నాయి. ప్రధానమైనవి: " + "; ".join(lines) + "."
            if lang == "हिन्दी":
                return f"आपकी कुल {snapshot['my_listings_count']} सूचियाँ हैं। प्रमुख: " + "; ".join(lines) + "।"
            return f"You have {snapshot['my_listings_count']} listing(s). Recent ones: " + "; ".join(lines) + "."

        if _matches_any(q, ("request", "order", "buyer", "accept", "reject", "అభ్యర్థన", "కొనుగోలుదారు", "अनुरोध", "खरीदार", "स्वीकार")):
            total = snapshot.get("incoming_requests_count", 0)
            pending = snapshot.get("pending_requests_count", 0)
            if lang == "తెలుగు":
                return f"మీ పంటలపై మొత్తం {total} కొనుగోలు అభ్యర్థనలు ఉన్నాయి ({pending} పెండింగ్). 'వచ్చిన అభ్యర్థనలు' ట్యాబ్‌లో వాటిని ఆమోదించవచ్చు, తిరస్కరించవచ్చు లేదా పూర్తి చేయవచ్చు."
            if lang == "हिन्दी":
                return f"आपकी फसलों पर कुल {total} खरीद अनुरोध हैं ({pending} लंबित)। 'प्राप्त अनुरोध' टैब में आप इन्हें स्वीकार, अस्वीकार या पूर्ण कर सकते हैं।"
            return f"You have {total} incoming purchase request(s) ({pending} pending). Open the 'Incoming Requests' tab to accept, reject, or complete them."

    # Buyer-specific intents
    if role == "buyer":
        if _matches_any(q, ("my request", "my order", "status", "track", "నా అభ్యర్థన", "నా ఆర్డర్", "मेरे अनुरोध", "ऑर्डर")):
            reqs = snapshot.get("my_requests", [])
            if not reqs:
                if lang == "తెలుగు":
                    return "మీరు ఇంకా ఏ కొనుగోలు అభ్యర్థనను పంపలేదు. 'పంటలను చూడండి' ట్యాబ్‌లో పంటను ఎంచుకుని అభ్యర్థన పంపండి."
                if lang == "हिन्दी":
                    return "आपने अभी तक कोई खरीद अनुरोध नहीं भेजा है। 'फसलें देखें' टैब में जाकर अनुरोध भेजें।"
                return "You haven't submitted any purchase requests yet. Open 'Browse Crops' to select a listing and submit one."
            lines = [
                f"#{r['id']} {r['crop_local'] if lang != 'English' else r['crop']} ({r['qty']:g} {r['unit_local'] if lang != 'English' else r['unit']}) — {r['status_local'] if lang != 'English' else r['status']}"
                for r in reqs[:5]
            ]
            if lang == "తెలుగు":
                return f"మీకు {snapshot['my_requests_count']} అభ్యర్థనలు ఉన్నాయి: " + "; ".join(lines) + "."
            if lang == "हिन्दी":
                return f"आपके {snapshot['my_requests_count']} अनुरोध हैं: " + "; ".join(lines) + "।"
            return f"You have {snapshot['my_requests_count']} request(s): " + "; ".join(lines) + "."

        if _matches_any(q, ("how do i send", "how to send", "how to buy", "how to order", "send a purchase", "purchase request guide", "ఎలా పంపాలి", "కొనాలి", "कैसे भेजें", "कैसे खरीदें")):
            if lang == "తెలుగు":
                return "కొనుగోలు అభ్యర్థన పంపడానికి 'పంటలను చూడండి' ట్యాబ్‌లో పంటను ఫిల్టర్ చేయండి. క్రింద ఉన్న 'కొనుగోలు అభ్యర్థన పంపండి' ఫారమ్‌లో జాబితా మరియు పరిమాణాన్ని ఎంచుకుని సమర్పించండి."
            if lang == "हिन्दी":
                return "खरीद अनुरोध भेजने के लिए 'फसलें देखें' टैब में फसल चुनें और नीचे 'खरीद अनुरोध भेजें' फ़ॉर्म में मात्रा दर्ज करके सबमिट करें।"
            return "To send a purchase request, filter listings in the 'Browse Crops' tab, pick a listing under 'Send Purchase Request', enter a quantity within remaining stock, and click 'Submit Purchase Request'."

    # Shared intents: available crops / market summary
    if _matches_any(q, ("available", "market", "price", "rate", "crop", "ధర", "పంట", "మార్కెట్", "फसल", "कीमत", "बाज़ार", "भाव", "उपलब्ध")):
        if not market:
            if lang == "తెలుగు":
                return "ప్రస్తుతం అందుబాటులో ఉన్న పంట జాబితాలు లేవు."
            if lang == "हिन्दी":
                return "वर्तमान में कोई फसल सूची उपलब्ध नहीं है।"
            return "There are currently no available crop listings in the marketplace."
        sample = market[:5]
        summary_text = "; ".join(
            f"{_local_crop_name(m['crop'], lang)} ₹{m['avg_price']:g}/{_local_unit_name(m['unit'], lang)}"
            for m in sample
        )
        if lang == "తెలుగు":
            return f"ప్రస్తుతం {snapshot['total_available_listings']} జాబితాలు అందుబాటులో ఉన్నాయి. కొన్ని సగటు ధరలు: {summary_text}. పూర్తి వివరాలకు 'మార్కెట్ సమాచారం' పేజీని చూడండి."
        if lang == "हिन्दी":
            return f"अभी {snapshot['total_available_listings']} सूचियाँ उपलब्ध हैं। कुछ औसत कीमतें: {summary_text}। पूरा विश्लेषण 'बाज़ार जानकारी' पेज पर देखें।"
        return f"There are {snapshot['total_available_listings']} active listings. Sample averages: {summary_text}. Open 'Market Intelligence' for unit-safe comparisons and CSV export."

    # Fallback helpful guide
    if lang == "తెలుగు":
        return "నేను మీకు పంట జాబితాలు, మార్కెట్ ధరలు, కొనుగోలు అభ్యర్థనలు, నోటిఫికేషన్లు, రవాణా ఖర్చులు, ప్యాకేజింగ్ మరియు ధర హెచ్చరికల గురించి సహాయం చేయగలను. దయచేసి వీటిలో ఏదైనా అడగండి!"
    if lang == "हिन्दी":
        return "मैं आपकी फसल सूचियों, बाज़ार कीमतों, खरीद अनुरोधों, सूचनाओं, परिवहन लागत, पैकेजिंग और मूल्य अलर्ट में मदद कर सकता हूँ। कृपया इनमें से कोई प्रश्न पूछें!"
    return "I can help you with crop listings, current market prices, purchase requests, unread notifications, transport cost estimates, bags & packaging, and price alerts. Try asking one of those!"


def _call_gemini(
    prompt_parts: list[dict[str, Any]],
    system_instruction: str,
) -> str | None:
    """Call Gemini REST API via stdlib urllib (no extra dependencies required)."""
    api_key = _read_secret("GEMINI_API_KEY")
    if not api_key:
        return None
    model = _get_gemini_model()
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    payload = {
        "system_instruction": {"parts": [{"text": system_instruction}]},
        "contents": [{"role": "user", "parts": prompt_parts}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 400},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidates = data.get("candidates") or []
        if not candidates:
            return None
        parts = candidates[0].get("content", {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts).strip()
        return text or None
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
        return None


def _system_prompt(role: str, snapshot: dict[str, Any], lang: str) -> str:
    return (
        f"You are Kisan Vani, a friendly, concise agricultural marketplace AI voice assistant "
        f"inside Smart Farm Market. You are currently assisting a logged-in {role}. "
        f"Always reply strictly in {lang} in 2–4 short, natural spoken sentences suitable for text-to-speech. "
        f"Do not use markdown tables, heavy bullet symbols, or invent prices. "
        f"Base all marketplace numbers only on this live data snapshot: {json.dumps(snapshot, ensure_ascii=False)}"
    )


def ask_kisan_vani(
    question: str,
    role: str,
    user: dict[str, Any],
    lang: str | None = None,
) -> tuple[str, str]:
    """Answer a text question for a logged-in farmer or buyer.

    Returns ``(reply_text, mode_used)`` where mode_used is ``"gemini"`` or ``"builtin"``.
    """
    active_lang = lang or current_language()
    snapshot = build_context_snapshot(role, user, active_lang)
    if is_gemini_configured():
        ai_reply = _call_gemini(
            [{"text": question.strip()}],
            _system_prompt(role, snapshot, active_lang),
        )
        if ai_reply:
            return ai_reply, "gemini"
    return answer_offline(question, role, snapshot, active_lang), "builtin"


def ask_kisan_vani_audio(
    audio_bytes: bytes,
    mime_type: str,
    role: str,
    user: dict[str, Any],
    lang: str | None = None,
) -> tuple[str, str] | None:
    """Process a recorded voice clip directly with Gemini multimodal audio."""
    if not is_gemini_configured() or not audio_bytes:
        return None
    active_lang = lang or current_language()
    snapshot = build_context_snapshot(role, user, active_lang)
    encoded = base64.b64encode(audio_bytes).decode("ascii")
    parts: list[dict[str, Any]] = [
        {"inline_data": {"mime_type": mime_type or "audio/wav", "data": encoded}},
        {
            "text": (
                f"Listen to the user's voice question (may be English, Telugu, or Hindi) "
                f"and answer it helpfully in {active_lang} as Kisan Vani."
            )
        },
    ]
    ai_reply = _call_gemini(parts, _system_prompt(role, snapshot, active_lang))
    if ai_reply:
        return ai_reply, "gemini"
    return None
