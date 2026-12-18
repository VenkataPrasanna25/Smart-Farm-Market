import streamlit as st
import sqlite3
import pandas as pd
import math
import re
import hashlib
import secrets
LANGUAGE_CODES = {
    "English": "en",
    "తెలుగు": "te",
    "हिन्दी": "hi",
    
}
TRANSPORT_TRANSLATIONS = {
    "Telugu": {
       "Crop Details": "పంట వివరాలు",
       "Transport Cost Calculator": "రవాణా ఖర్చుల కాలిక్యులేటర్",
        "Estimate transportation expenses and calculate the amount remaining after transport costs.": "రవాణా ఖర్చులను అంచనా వేసి, ఖర్చుల తర్వాత మిగిలే మొత్తాన్ని లెక్కించండి.",
        "Enter your own distance and transport rate. The default rate is only an example, not a market quotation.": "మీ దూరం మరియు రవాణా రేటును నమోదు చేయండి. డిఫాల్ట్ రేటు కేవలం ఒక ఉదాహరణ మాత్రమే."
    },
    "Hindi": {
       "Crop Details": "फसल का विवरण",
        "Transport Cost Calculator": "परिवहन लागत कैलकुलेटर",
        "Estimate transportation expenses and calculate the amount remaining after transport costs.": "परिवहन खर्च का अनुमान लगाएं और खर्च घटाने के बाद बची राशि की गणना करें।",
       "Enter your own distance and transport rate. The default rate is only an example, not a market quotation.": "अपनी दूरी और परिवहन दर दर्ज करें। डिफ़ॉल्ट दर केवल एक उदाहरण है।"
    }
}
@st.cache_data(show_spinner=False)
def auto_translate(text, language):
    return str(text)
    if language == "English":
        return text

    if language not in LANGUAGE_CODES:
        return text

    try:
        result = GoogleTranslator(
            source="auto",
            target=LANGUAGE_CODES[language]
        ).translate(text)

        return result if result else text

    except Exception as e:
        print("Translation error:", e)
def tr(text):
    language = st.session_state.get("selected_language", "English")

    if language == "English":
        return str(text)

    translated = TRANSPORT_TRANSLATIONS.get(language, {}).get(str(text))

    return translated if translated is not None else str(text)
try:
    from aksharamukha import transliterate as _akshara_transliterate
except ImportError:
    _akshara_transliterate = None

# ==========================================
# 1. PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Smart Farm Market",
    page_icon="🌾",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# 2. NAVIGATION
# ==========================================

if "navigation" not in st.session_state:
    st.session_state["navigation"] = "🏠 Home"
    # ==========================================
# FARMER LOGIN SESSION
# ==========================================

if "farmer_logged_in" not in st.session_state:
    st.session_state["farmer_logged_in"] = False

if "farmer_details" not in st.session_state:
    st.session_state["farmer_details"] = None

def navigate_to(target):
    st.session_state["navigation"] = target

    language = st.session_state.get(
        "selected_language", "English"
    )

    page_translation_keys = {
        "🏠 Home": "home",
        "👨‍🌾 Farmer Portal": "farmer",
        "🛒 Buyer Portal": "buyer",
        "📊 Market Intelligence": "market",
        "🚚 Transport Calculator": "transport",
        "🔔 Price Alerts": "alerts",
        "⚙️ Admin Dashboard": "admin",
        "🛍️ Bags & Packaging": "packaging"
    }

    nav_key = f"translated_navigation_{language}"

    if target in page_translation_keys:
        translated_label = TRANSLATIONS[language][
            page_translation_keys[target]
        ]

        st.session_state[nav_key] = translated_label


# ==========================================
# 3. DATABASE SETUP
# ==========================================

DB_PATH = "smart_farm.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

# ==========================================
# BUYER AUTHENTICATION
# ==========================================

def hash_password(password, salt=None):
    if salt is None:
        salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        salt.encode(),
        200000
    ).hex()

    return f"{salt}${password_hash}"


def verify_password(password, stored_hash):
    try:
        salt, original_hash = stored_hash.split("$")

        return secrets.compare_digest(
            hash_password(password, salt).split("$")[1],
            original_hash
        )

    except ValueError:
        return False


def register_buyer(name, phone, email, password):
    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO buyers
            (name, phone, email, password_hash)
            VALUES (?, ?, ?, ?)
        """, (
            name.strip(),
            phone.strip(),
            email.strip().lower(),
            hash_password(password)
        ))

        conn.commit()
        return True, "Registration successful!"

    except sqlite3.IntegrityError:
        return False, "Phone number or email is already registered."

    finally:
        conn.close()


def authenticate_buyer(identifier, password):
    conn = get_connection()

    buyer = conn.execute("""
        SELECT * FROM buyers
        WHERE phone = ? OR email = ?
    """, (
        identifier.strip(),
        identifier.strip().lower()
    )).fetchone()

    conn.close()

    if buyer and verify_password(password, buyer["password_hash"]):
        return dict(buyer)

    return None
    # ==========================================
# FARMER AUTHENTICATION
# ==========================================

def register_farmer(name, phone, village, password):

    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO farmers
            (name, phone, village, password_hash, account_status)
            VALUES (?, ?, ?, ?, 'Pending')
        """, (
            name.strip(),
            phone.strip(),
            village.strip(),
            hash_password(password)
        ))

        conn.commit()

        return True, "Registration submitted successfully!"

    except sqlite3.IntegrityError:

        return False, "This phone number is already registered."

    finally:
        conn.close()


def authenticate_farmer(phone, password):

    conn = get_connection()

    farmer = conn.execute("""
        SELECT *
        FROM farmers
        WHERE phone = ?
    """, (phone.strip(),)).fetchone()

    conn.close()

    if not farmer:
        return None, "Farmer account not found."

    if not farmer["password_hash"]:
        return None, "Please contact the administrator to activate your account."

    if not verify_password(password, farmer["password_hash"]):
        return None, "Incorrect phone number or password."

    if farmer["account_status"] != "Approved":
        return None, f"Your account is {farmer['account_status']}."

    return dict(farmer), "Login successful!"
def init_db():
    conn = get_connection()

    conn.executescript("""
        CREATE TABLE IF NOT EXISTS farmers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            village TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
         CREATE TABLE IF NOT EXISTS buyers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS crops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_id INTEGER NOT NULL,
            crop_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            location TEXT NOT NULL,
            expected_price REAL NOT NULL,
            status TEXT DEFAULT 'Available',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (farmer_id) REFERENCES farmers(id)
        );

        CREATE TABLE IF NOT EXISTS purchase_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crop_id INTEGER NOT NULL,
            buyer_name TEXT NOT NULL,
            buyer_phone TEXT NOT NULL,
            requested_quantity REAL NOT NULL,
            status TEXT DEFAULT 'Pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (crop_id) REFERENCES crops(id)
        );

        CREATE TABLE IF NOT EXISTS price_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            crop_name TEXT NOT NULL,
            unit TEXT NOT NULL,
            target_price REAL NOT NULL,
            condition TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS farmer_notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            farmer_id INTEGER NOT NULL,
            purchase_request_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            is_read INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (farmer_id) REFERENCES farmers(id),
            FOREIGN KEY (purchase_request_id)
                REFERENCES purchase_requests(id)
        );
    """)
        # FARMER ACCOUNT MIGRATION

    farmer_columns = [
        row["name"]
        for row in conn.execute(
            "PRAGMA table_info(farmers)"
        ).fetchall()
    ]

    if "password_hash" not in farmer_columns:
        conn.execute("""
            ALTER TABLE farmers
            ADD COLUMN password_hash TEXT
        """)

    if "account_status" not in farmer_columns:
        conn.execute("""
            ALTER TABLE farmers
            ADD COLUMN account_status TEXT
            NOT NULL DEFAULT 'Approved'
        """)
    conn.commit()
    conn.close()


init_db()
conn = get_connection()

columns = [
    row["name"]
    for row in conn.execute(
        "PRAGMA table_info(purchase_requests)"
    ).fetchall()
]

if "buyer_id" not in columns:
    conn.execute("""
        ALTER TABLE purchase_requests
        ADD COLUMN buyer_id INTEGER REFERENCES buyers(id)
    """)

conn.commit()
conn.close()
def add_demo_data():
    conn = get_connection()

    demo_farmers = [
        ("Suresh", "0000000011", "Guntakal"),
        ("Venkat", "0000000012", "Uravakonda"),
        ("Padma", "0000000013", "Rayadurg"),
        ("Ravi", "0000000014", "Hindupur"),
        ("Sarala", "0000000015", "Dharmavaram"),
        ("Mohan", "0000000016", "Penukonda"),
        ("Anitha", "0000000017", "Kadiri"),
        ("Raghu", "0000000018", "Puttaparthi"),
        ("Shankar", "0000000019", "Gooty"),
        ("Geetha", "0000000020", "Singanamala")
    ]

    for farmer in demo_farmers:
        conn.execute("""
            INSERT OR IGNORE INTO farmers (name, phone, village)
            VALUES (?, ?, ?)
        """, farmer)

    demo_crops = [
        ("0000000011", "Tomato", 600, "Kg", "Guntakal", 20),
        ("0000000011", "Onion", 400, "Kg", "Guntakal", 25),

        ("0000000012", "Groundnut", 800, "Kg", "Uravakonda", 65),
        ("0000000012", "Bengal Gram", 300, "Kg", "Uravakonda", 72),

        ("0000000013", "Rice", 1000, "Kg", "Rayadurg", 35),
        ("0000000013", "Chilli", 250, "Kg", "Rayadurg", 90),

        ("0000000014", "Maize", 700, "Kg", "Hindupur", 28),
        ("0000000014", "Tomato", 500, "Kg", "Hindupur", 18),

        ("0000000015", "Sunflower", 450, "Kg", "Dharmavaram", 55),
        ("0000000015", "Groundnut", 600, "Kg", "Dharmavaram", 63),

        ("0000000016", "Millets", 350, "Kg", "Penukonda", 45),
        ("0000000016", "Rice", 900, "Kg", "Penukonda", 34),

        ("0000000017", "Onion", 550, "Kg", "Kadiri", 24),
        ("0000000017", "Chilli", 200, "Kg", "Kadiri", 95),

        ("0000000018", "Maize", 650, "Kg", "Puttaparthi", 27),
        ("0000000018", "Groundnut", 500, "Kg", "Puttaparthi", 62),

        ("0000000019", "Tomato", 750, "Kg", "Gooty", 19),
        ("0000000019", "Bengal Gram", 400, "Kg", "Gooty", 70),

        ("0000000020", "Rice", 850, "Kg", "Singanamala", 33),
        ("0000000020", "Sunflower", 300, "Kg", "Singanamala", 56)
    ]
    if "buyer_logged_in" not in st.session_state:
       st.session_state["buyer_logged_in"] = False

    if "buyer_details" not in st.session_state:
        st.session_state["buyer_details"] = None
    for phone, crop, quantity, unit, location, price in demo_crops:
        farmer = conn.execute(
            "SELECT id FROM farmers WHERE phone = ?",
            (phone,)
        ).fetchone()

        if farmer:
            exists = conn.execute("""
                SELECT id FROM crops
                WHERE farmer_id = ? AND crop_name = ?
            """, (farmer["id"], crop)).fetchone()

            if not exists:
                conn.execute("""
                    INSERT INTO crops
                    (farmer_id, crop_name, quantity, unit, location, expected_price)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    farmer["id"], crop, quantity,
                    unit, location, price
                ))

    conn.commit()
    conn.close()


add_demo_data()

    


# ==========================================
# 3A. MULTILINGUAL TRANSLATION SYSTEM
# ==========================================

LANGUAGES = [
    "English",
    "తెలుగు",
    "हिन्दी"
]

TRANSLATIONS = {
    "English": {
        "language": "🌐 Select Language",
        "navigation": "NAVIGATION",
        "home": "🏠 Home",
        "farmer": "👨‍🌾 Farmer Portal",
        "buyer": "🛒 Buyer Portal",
        "market": "📊 Market Intelligence",
        "transport": "🚚 Transport Calculator",
        "alerts": "🔔 Price Alerts",
        "admin": "⚙️ Admin Dashboard",
        "packaging": "🛍️ Bags & Packaging",
        "mission": "🌱 Our Mission",
        "mission_text": "Empowering farmers with technology, transparent prices and better opportunities.",
        "tagline": "Smart Decisions. Fair Prices."
    },

    "తెలుగు": {
        "language": "🌐 భాషను ఎంచుకోండి",
        "navigation": "నావిగేషన్",
        "home": "🏠 హోమ్",
        "farmer": "👨‍🌾 రైతు పోర్టల్",
        "buyer": "🛒 కొనుగోలుదారు పోర్టల్",
        "market": "📊 మార్కెట్ సమాచారం",
        "transport": "🚚 రవాణా ఖర్చుల కాలిక్యులేటర్",
        "alerts": "🔔 ధర హెచ్చరికలు",
        "admin": "⚙️ నిర్వాహక డాష్‌బోర్డ్",
        "packaging": "🛍️ సంచులు మరియు ప్యాకేజింగ్",
        "mission": "🌱 మా లక్ష్యం",
        "mission_text": "సాంకేతికత, పారదర్శక ధరలు మరియు మెరుగైన అవకాశాలతో రైతులకు సాధికారత కల్పించడం.",
        "tagline": "తెలివైన నిర్ణయాలు. న్యాయమైన ధరలు."
    },

    "हिन्दी": {
        "language": "🌐 भाषा चुनें",
        "navigation": "नेविगेशन",
        "home": "🏠 होम",
        "farmer": "👨‍🌾 किसान पोर्टल",
        "buyer": "🛒 खरीदार पोर्टल",
        "market": "📊 बाजार जानकारी",
        "transport": "🚚 परिवहन कैलकुलेटर",
        "alerts": "🔔 मूल्य अलर्ट",
        "admin": "⚙️ एडमिन डैशबोर्ड",
        "packaging": "🛍️ बैग और पैकेजिंग",
        "mission": "🌱 हमारा उद्देश्य",
        "mission_text": "तकनीक, पारदर्शी कीमतों और बेहतर अवसरों के माध्यम से किसानों को सशक्त बनाना।",
        "tagline": "स्मार्ट निर्णय। उचित कीमतें।"
    },
}


if st.session_state.get("selected_language") not in LANGUAGES:
    st.session_state["selected_language"] = "English"


def t(key):
    language = st.session_state.get(
        "selected_language", "English"
    )

    return TRANSLATIONS.get(
        language, TRANSLATIONS["English"]
    ).get(
        key,
        TRANSLATIONS["English"].get(key, key)
    )
# ==========================================
# FARMER PORTAL TRANSLATIONS
# ==========================================

FARMER_TRANSLATIONS = {
    "English": {
        "title": "Farmer Portal",
        "subtitle": "Register, list your crops and manage your produce.",
        "registration": "📝 Farmer Registration",
        "crop_tab": "🌾 Add Crop Listing",
        "register_title": "Register as a Farmer",
        "name": "Farmer Name",
        "phone": "Phone Number",
        "village": "Village / Location",
        "register": "Register Farmer",
        "fill_fields": "Please fill in all fields.",
        "invalid_phone": "Enter a valid phone number containing 7–15 digits.",
        "registered": "Farmer registered successfully!",
        "duplicate_phone": "This phone number is already registered.",
        "registered_farmers": "Registered Farmers",
        "no_farmers": "No farmers registered yet.",
        "total_farmers": "Total Registered Farmers",
        "add_produce": "Add Your Agricultural Produce",
        "register_first": "Please register a farmer before adding a crop listing.",
        "select_farmer": "Select Farmer",
        "crop_name": "Crop Name",
        "other_crop": "Enter Crop Name",
        "quantity": "Quantity",
        "unit": "Quantity Unit",
        "listing_id": "Listing ID",
        "farmer": "Farmer",
        "crop": "Crop",
        "expected_price": "Expected Price (₹ per unit)",
        "location": "Market / Selling Location",
        "add_listing": "Add Crop Listing 🌾",
        "complete_crop": "Please complete all crop details.",
        "positive_values": "Quantity and expected price must be greater than zero.",
        "crop_added": "Crop listing added successfully!",
        "available_listings": "Available Crop Listings",
        "no_listings": "No crop listings available yet.",
        "total_listings": "Total Crop Listings",
        "notifications": "🔔 Purchase Request Notifications",
        "notification_help": "Enter your registered phone number to view purchase request updates.",
        "notification_description": "View purchase request updates for your account.",
        "purchase_updates": "Your Purchase Request Updates",
        "check_updates": "🔔 Check My Updates",
        "enter_phone": "Please enter your registered phone number.",
        "farmer_not_found": "Farmer not found.",
        "no_updates": "No purchase request updates yet.",
        "unread": "Unread notifications",
        "buyer": "Buyer",
        "requested_quantity": "Quantity",
        "date": "Date",
        "accepted": "✅ Your request has been ACCEPTED!",
        "rejected": "❌ Your request has been REJECTED.",
        "completed": "🎉 Your request has been COMPLETED!",
        "pending": "⏳ Your request is PENDING.",
        "new": "🆕 New notification",
        "read": "✓ Already read",
        "mark_read": "✓ Mark All as Read",
        "marked_read": "All notifications marked as read!",
        "my_account": "👤 My Account",
        "my_crops": "🌱 My Crops",
        "my_farmer_account": "My Farmer Account",
        "account_status": "Account Status",
        "welcome": "Welcome"
    },

    "తెలుగు": {
        "title": "రైతు పోర్టల్",
        "subtitle": "నమోదు చేసుకోండి, పంటలను జాబితా చేయండి మరియు నిర్వహించండి.",
        "registration": "📝 రైతు నమోదు",
        "crop_tab": "🌾 పంట జాబితా చేర్చండి",
        "register_title": "రైతుగా నమోదు చేసుకోండి",
        "name": "రైతు పేరు",
        "phone": "ఫోన్ నంబర్",
        "village": "గ్రామం / ప్రాంతం",
        "register": "రైతును నమోదు చేయండి",
        "fill_fields": "దయచేసి అన్ని వివరాలను నమోదు చేయండి.",
        "invalid_phone": "7–15 అంకెల సరైన ఫోన్ నంబర్ నమోదు చేయండి.",
        "registered": "రైతు విజయవంతంగా నమోదు అయ్యారు!",
        "duplicate_phone": "ఈ ఫోన్ నంబర్ ఇప్పటికే నమోదు చేయబడింది.",
        "registered_farmers": "నమోదైన రైతులు",
        "no_farmers": "ఇంకా రైతులు నమోదు కాలేదు.",
        "total_farmers": "మొత్తం నమోదైన రైతులు",
        "add_produce": "మీ పంట వివరాలను చేర్చండి",
        "register_first": "పంట జాబితా చేర్చడానికి ముందుగా రైతును నమోదు చేయండి.",
        "select_farmer": "రైతును ఎంచుకోండి",
        "crop_name": "పంట పేరు",
        "other_crop": "పంట పేరు నమోదు చేయండి",
        "quantity": "పరిమాణం",
        "unit": "పరిమాణ యూనిట్",
        "expected_price": "ఆశించిన ధర (₹ / యూనిట్)",
        "location": "మార్కెట్ / విక్రయ స్థలం",
        "add_listing": "పంట జాబితా చేర్చండి 🌾",
        "complete_crop": "దయచేసి పంట వివరాలన్నీ నమోదు చేయండి.",
        "positive_values": "పరిమాణం మరియు ధర సున్నా కంటే ఎక్కువగా ఉండాలి.",
        "crop_added": "పంట జాబితా విజయవంతంగా చేర్చబడింది!",
        "available_listings": "అందుబాటులో ఉన్న పంట జాబితాలు",
        "no_listings": "ఇంకా పంట జాబితాలు అందుబాటులో లేవు.",
        "total_listings": "మొత్తం పంట జాబితాలు",
        "notifications": "🔔 కొనుగోలు అభ్యర్థనల సమాచారం",
        "notification_help": "అభ్యర్థనల వివరాల కోసం మీ నమోదిత ఫోన్ నంబర్ నమోదు చేయండి.",
        "notification_description": "మీ ఖాతా కోసం కొనుగోలు అభ్యర్థనల నవీకరణలను చూడండి.",
        "purchase_updates": "మీ కొనుగోలు అభ్యర్థనల నవీకరణలు",
        "listing_id": "జాబితా ID",
        "farmer": "రైతు",
        "crop": "పంట",
        "check_updates": "🔔 తాజా వివరాలు చూడండి",
        "enter_phone": "దయచేసి మీ నమోదిత ఫోన్ నంబర్ నమోదు చేయండి.",
        "farmer_not_found": "రైతు కనుగొనబడలేదు.",
        "no_updates": "కొనుగోలు అభ్యర్థనల వివరాలు ఇంకా లేవు.",
        "unread": "చదవని నోటిఫికేషన్లు",
        "buyer": "కొనుగోలుదారు",
        "requested_quantity": "పరిమాణం",
        "date": "తేదీ",
        "accepted": "✅ మీ అభ్యర్థన ఆమోదించబడింది!",
        "rejected": "❌ మీ అభ్యర్థన తిరస్కరించబడింది.",
        "completed": "🎉 మీ అభ్యర్థన పూర్తయింది!",
        "pending": "⏳ మీ అభ్యర్థన పెండింగ్‌లో ఉంది.",
        "new": "🆕 కొత్త నోటిఫికేషన్",
        "read": "✓ ఇప్పటికే చదివారు",
        "mark_read": "✓ అన్నింటినీ చదివినట్లుగా గుర్తించండి",
        "marked_read": "అన్ని నోటిఫికేషన్లు చదివినట్లుగా గుర్తించబడ్డాయి!",
        "my_account": "👤 నా ఖాతా",
        "my_crops": "🌱 నా పంటలు",
        "my_farmer_account": "నా రైతు ఖాతా",
        "account_status": "ఖాతా స్థితి",
        "welcome": "స్వాగతం"
    },

    "हिन्दी": {
        "title": "किसान पोर्टल",
        "subtitle": "पंजीकरण करें, फसलें सूचीबद्ध करें और अपनी उपज प्रबंधित करें।",
        "registration": "📝 किसान पंजीकरण",
        "crop_tab": "🌾 फसल सूची जोड़ें",
        "register_title": "किसान के रूप में पंजीकरण करें",
        "name": "किसान का नाम",
        "phone": "फोन नंबर",
        "village": "गाँव / स्थान",
        "register": "किसान पंजीकृत करें",
        "fill_fields": "कृपया सभी विवरण भरें।",
        "invalid_phone": "7–15 अंकों का सही फोन नंबर दर्ज करें।",
        "registered": "किसान सफलतापूर्वक पंजीकृत हुआ!",
        "duplicate_phone": "यह फोन नंबर पहले से पंजीकृत है।",
        "registered_farmers": "पंजीकृत किसान",
        "no_farmers": "अभी तक कोई किसान पंजीकृत नहीं है।",
        "total_farmers": "कुल पंजीकृत किसान",
        "add_produce": "अपनी कृषि उपज जोड़ें",
        "register_first": "फसल सूची जोड़ने से पहले किसान पंजीकृत करें।",
        "select_farmer": "किसान चुनें",
        "crop_name": "फसल का नाम",
        "other_crop": "फसल का नाम दर्ज करें",
        "quantity": "मात्रा",
        "unit": "मात्रा की इकाई",
        "expected_price": "अपेक्षित मूल्य (₹ प्रति इकाई)",
        "location": "बाजार / बिक्री स्थान",
        "add_listing": "फसल सूची जोड़ें 🌾",
        "complete_crop": "कृपया फसल का पूरा विवरण भरें।",
        "positive_values": "मात्रा और मूल्य शून्य से अधिक होने चाहिए।",
        "crop_added": "फसल सूची सफलतापूर्वक जोड़ दी गई!",
        "available_listings": "उपलब्ध फसल सूचियाँ",
        "no_listings": "अभी कोई फसल सूची उपलब्ध नहीं है।",
        "total_listings": "कुल फसल सूचियाँ",
        "notifications": "🔔 खरीद अनुरोध सूचनाएँ",
        "notification_help": "अपडेट देखने के लिए अपना पंजीकृत फोन नंबर दर्ज करें।",
        "notification_description": "अपने खाते के लिए खरीद अनुरोध अपडेट देखें।",
        "purchase_updates": "आपके खरीद अनुरोध अपडेट",
        "listing_id": "लिस्टिंग आईडी",
        "farmer": "किसान",
        "crop": "फसल",
        "check_updates": "🔔 मेरे अपडेट देखें",
        "enter_phone": "कृपया अपना पंजीकृत फोन नंबर दर्ज करें।",
        "farmer_not_found": "किसान नहीं मिला।",
        "no_updates": "अभी कोई खरीद अनुरोध अपडेट नहीं है।",
        "unread": "अपठित सूचनाएँ",
        "buyer": "खरीदार",
        "requested_quantity": "मात्रा",
        "date": "तारीख",
        "accepted": "✅ आपका अनुरोध स्वीकार कर लिया गया है!",
        "rejected": "❌ आपका अनुरोध अस्वीकार कर दिया गया है।",
        "completed": "🎉 आपका अनुरोध पूरा हो गया है!",
        "pending": "⏳ आपका अनुरोध लंबित है।",
        "new": "🆕 नई सूचना",
        "read": "✓ पहले ही पढ़ा जा चुका है",
        "mark_read": "✓ सभी को पढ़ा हुआ चिह्नित करें",
        "marked_read": "सभी सूचनाएँ पढ़ी हुई चिह्नित कर दी गई हैं!",
        "my_account": "👤 मेरा खाता",
        "my_crops": "🌱 मेरी फसलें",
        "my_farmer_account": "मेरा किसान खाता",
        "account_status": "खाते की स्थिति",
        "welcome": "स्वागत है"
    },
    
    
    }
BUYER_TRANSLATIONS = {
    "English": {
        "buyer_description": "Login or create an account to explore agricultural listings.",
        "login": "Login",
        "create_account": "Create Account",
        "phone_email": "Phone Number or Email",
        "password": "Password",
        "welcome": "Welcome",
    },
    "తెలుగు": {
        "buyer_description": "వ్యవసాయ ఉత్పత్తులను చూడటానికి లాగిన్ అవ్వండి లేదా ఖాతా సృష్టించండి.",
        "login": "లాగిన్",
        "create_account": "ఖాతా సృష్టించండి",
        "phone_email": "ఫోన్ నంబర్ లేదా ఇమెయిల్",
        "password": "పాస్‌వర్డ్",
        "welcome": "స్వాగతం",
    },
    "हिन्दी": {
        "buyer_description": "कृषि उत्पादों को देखने के लिए लॉगिन करें या खाता बनाएं।",
        "login": "लॉगिन",
        "create_account": "खाता बनाएं",
        "phone_email": "फोन नंबर या ईमेल",
        "password": "पासवर्ड",
        "welcome": "स्वागत है",
    }
}
def bt(key):
    language = st.session_state.get("selected_language", "English")

    translated = BUYER_TRANSLATIONS.get(
        language,
        BUYER_TRANSLATIONS["English"]
    ).get(
        key,
        BUYER_TRANSLATIONS["English"].get(key, key)
    )

    return auto_translate(translated, language) or str(translated)



def ft(key):
    language = st.session_state.get("selected_language", "English")
    return FARMER_TRANSLATIONS.get(
        language, FARMER_TRANSLATIONS["English"]
    ).get(key, FARMER_TRANSLATIONS["English"].get(key, key))

# ==========================================
# PORTAL TRANSLATIONS
# ==========================================

PORTAL_TEXT = {
    "English": {
        "buyer_title": "Buyer Portal",
        "buyer_sub": "Find fresh produce and send purchase requests directly to farmers.",
        "available": "Available Listings",
        "crop_types": "Crop Types",
        "farmer_locations": "Farmer Locations",
        "browse": "Browse Available Crops",
        "no_crops": "There are no crop listings yet. Ask a farmer to register and add produce through the Farmer Portal.",
        "search_crop": "Search crop",
        "filter_location": "Filter by location",
        "all_locations": "All Locations",
        "max_price": "Maximum price (₹ per unit; 0 = any)",
        "no_match": "No crops match those filters. Try changing your search.",
        "crop": "Crop",
        "quantity": "Available Quantity",
        "unit": "Unit",
        "selling_location": "Selling Location",
        "price_unit": "Price (₹ / unit)",
        "farmer": "Farmer",
        "village": "Farmer Village",
        "send_request": "Send a Purchase Request",
        "choose_listing": "Choose a crop listing",
        "your_name": "Your name",
        "contact": "Your contact number",
        "requested_quantity": "Quantity you want",
        "submit_request": "Send Purchase Request",
        "enter_details": "Please enter your name and contact number.",
        "valid_phone": "Enter a valid contact number containing 7–15 digits.",
        "positive_quantity": "Requested quantity must be greater than zero.",
        "insufficient_quantity": "Only {quantity} {unit} is currently listed.",
        "request_success": "Purchase request submitted successfully!",
        "how_works": "How It Works",
        "how_text": "1. Browse available produce. 2. Compare location and listed price. 3. Submit a purchase request. 4. The farmer can follow up using the contact details provided.",
        "market_title": "Market Intelligence",
        "market_sub": "Analyse crop listings, compare prices and explore agricultural opportunities.",
        "market_overview": "Market Overview",
        "sellers": "Registered Sellers",
        "varieties": "Crop Varieties",
        "market_locations": "Market Locations",
        "analyse_prices": "Analyse Crop Prices",
        "select_crop": "Select Crop",
        "all_crops": "All Crops",
        "select_unit": "Select Quantity Unit",
        "all_units": "All Units",
        "select_location": "Select Location",
        "price_stats": "Price Statistics",
        "average_price": "Average Listed Price",
        "highest_price": "Highest Listed Price",
        "lowest_price": "Lowest Listed Price",
        "listing_value": "Estimated Listing Value",
        "select_unit_value": "Select a unit",
        "price_note": "Prices are farmer-submitted listing prices, not live market rates. For meaningful price comparisons, select a specific quantity unit.",
        "comparison": "Crop-wise Price Comparison",
        "average": "Average Price (₹)",
        "minimum": "Minimum Price (₹)",
        "maximum": "Maximum Price (₹)",
        "listings": "Listings",
        "location_analysis": "Location-wise Analysis",
        "total_listings": "Total Listings",
        "average_listed": "Average Listed Price (₹)",
        "total_quantity": "Total Quantity",
        "highlights": "Price Highlights",
        "high_title": "Highest Listed Price",
        "low_title": "Lowest Listed Price",
        "download_report": "Download Market Report",
        "no_market": "No crop listings available for market analysis. Register farmers and add crop listings first.",
        "no_filters": "No listings match the selected filters.",
        "alerts_title": "Price Alerts",
        "alerts_sub": "Track crop prices and identify listings that match your target price.",
        "new_alert": "Create a New Price Alert",
        "no_available": "No available crop listings yet. Register a farmer and add a crop listing first.",
        "target_price": "Your Target Price (₹ per selected unit)",
        "condition": "Alert Condition",
        "below": "At or below target price",
        "above": "At or above target price",
        "save_alert": "Save Price Alert",
        "alert_saved": "Your price alert has been saved!",
        "saved_alerts": "Your Saved Price Alerts",
        "no_alerts": "You haven't created any price alerts yet.",
        "total_alerts": "Total Saved Alerts",
        "target": "Target Price",
        "reached": "Target reached! {count} listing(s) match your alert.",
        "not_reached": "Your target price has not been reached yet.",
        "closest": "Closest relevant listed price:",
        "no_active": "No active listings are currently available for this crop and unit.",
        "manage_alerts": "Manage Price Alerts",
        "delete_alert": "Select an alert to delete",
        "delete": "Delete Selected Alert",
        "deleted": "Price alert deleted successfully!",
        "alert_note": "Price alerts compare saved target prices against current available farmer listings. They do not send SMS or push notifications.",
        "no_chart": "No purchase requests available for chart.",
        "transport_title": "Transport Cost Calculator",
        "transport_sub": "Estimate transportation expenses and calculate the amount remaining after transport costs.",
        "transport_note": "Enter your own distance and transport rate. The default rate is only an example, not a market quotation.",
        "crop_details": "Crop Details",
        "crop_kg": "Crop quantity (kg)",
        "selling_price": "Expected selling price per kg (₹)",
        "transport_details": "Transport Details",
        "distance": "Distance (km)",
        "rate": "Transport cost per km (₹)",
        "journey": "Journey type",
        "one_way": "One-way",
        "round_trip": "Round trip",
        "summary": "Transportation Summary",
        "total_distance": "Total Travel Distance",
        "transport_cost": "Transport Cost",
        "cost_kg": "Transport Cost per kg",
        "financial_summary": "Estimated Financial Summary",
        "crop_value": "Expected Crop Value",
        "expense": "Transport Expense",
        "net": "Estimated Amount After Transport",
        "remaining": "After estimated transport expenses, ₹{amount} remains.",
        "loss": "Transport expenses are higher than the expected crop value. Consider checking your transport rate or selling price.",
        "break_even": "Your expected crop value equals your transport cost.",
        "estimate_note": "Note: This is an estimate. It excludes loading, unloading, packaging, taxes, and other additional expenses.",
        "pack_title": "Bags & Packaging",
        "pack_sub": "Choose suitable packaging and estimate your harvest packaging expenses.",
        "pack_options": "Available Packaging Options",
        "capacity": "Capacity",
        "bag_price": "Estimated Price",
        "calculator": "Packaging Cost Calculator",
        "pack_type": "Select Packaging Type",
        "crop_total": "Total Crop Quantity (kg)",
        "bag_capacity": "Capacity of Each Bag (kg)",
        "price_bag": "Price Per Bag (₹)",
        "estimate": "Your Packaging Estimate",
        "bags_needed": "Bags Required",
        "pack_cost": "Total Packaging Cost",
        "unused": "Unused Capacity",
        "need_bags": "You need {count} {bag} to package {quantity} kg of crops.",
        "pack_note": "Prices shown are illustrative estimates. Enter your local supplier's prices for a more accurate calculation.",
        "guide": "Packaging Guide",
        "back": "← Back to Home",
        "footer": "Smart Decisions. Fair Prices. Better Farmer Lives."
    },

    "తెలుగు": {
        "buyer_title": "కొనుగోలుదారుల పోర్టల్",
        "buyer_sub": "తాజా పంటలను కనుగొని రైతులకు కొనుగోలు అభ్యర్థనలు పంపండి.",
        "available": "అందుబాటులో ఉన్న జాబితాలు",
        "crop_types": "పంట రకాలు",
        "farmer_locations": "రైతుల ప్రాంతాలు",
        "browse": "అందుబాటులో ఉన్న పంటలు",
        "no_crops": "ప్రస్తుతం పంటల జాబితాలు లేవు. రైతు పోర్టల్ ద్వారా రైతులను నమోదు చేయండి.",
        "search_crop": "పంటను వెతకండి",
        "filter_location": "ప్రాంతం ద్వారా వడపోత",
        "all_locations": "అన్ని ప్రాంతాలు",
        "max_price": "గరిష్ట ధర (₹ / యూనిట్; 0 = ఏదైనా)",
        "no_match": "ఈ ఎంపికలకు సరిపోయే పంటలు లేవు.",
        "crop": "పంట",
        "quantity": "అందుబాటులో ఉన్న పరిమాణం",
        "unit": "యూనిట్",
        "selling_location": "అమ్మే ప్రాంతం",
        "price_unit": "ధర (₹ / యూనిట్)",
        "farmer": "రైతు",
        "village": "రైతు గ్రామం",
        "send_request": "కొనుగోలు అభ్యర్థన పంపండి",
        "choose_listing": "పంట జాబితాను ఎంచుకోండి",
        "your_name": "మీ పేరు",
        "contact": "మీ సంప్రదింపు నంబర్",
        "requested_quantity": "మీకు కావలసిన పరిమాణం",
        "submit_request": "కొనుగోలు అభ్యర్థన పంపండి",
        "enter_details": "దయచేసి మీ పేరు మరియు ఫోన్ నంబర్ నమోదు చేయండి.",
        "valid_phone": "7–15 అంకెల సరైన ఫోన్ నంబర్ నమోదు చేయండి.",
        "positive_quantity": "పరిమాణం సున్నా కంటే ఎక్కువగా ఉండాలి.",
        "insufficient_quantity": "ప్రస్తుతం {quantity} {unit} మాత్రమే అందుబాటులో ఉంది.",
        "request_success": "కొనుగోలు అభ్యర్థన విజయవంతంగా పంపబడింది!",
        "how_works": "ఇది ఎలా పనిచేస్తుంది",
        "how_text": "1. అందుబాటులో ఉన్న పంటలను చూడండి. 2. ధర మరియు ప్రాంతాన్ని పోల్చండి. 3. కొనుగోలు అభ్యర్థన పంపండి. 4. రైతు మిమ్మల్ని సంప్రదిస్తారు.",
        "market_title": "మార్కెట్ విశ్లేషణ",
        "market_sub": "పంటల జాబితాలను విశ్లేషించి ధరలను పోల్చండి.",
        "market_overview": "మార్కెట్ వివరాలు",
        "sellers": "నమోదైన విక్రేతలు",
        "varieties": "పంట రకాలు",
        "market_locations": "మార్కెట్ ప్రాంతాలు",
        "analyse_prices": "పంట ధరల విశ్లేషణ",
        "select_crop": "పంటను ఎంచుకోండి",
        "all_crops": "అన్ని పంటలు",
        "select_unit": "కొలత యూనిట్ ఎంచుకోండి",
        "all_units": "అన్ని యూనిట్లు",
        "select_location": "ప్రాంతాన్ని ఎంచుకోండి",
        "price_stats": "ధరల గణాంకాలు",
        "average_price": "సగటు జాబితా ధర",
        "highest_price": "అత్యధిక ధర",
        "lowest_price": "అత్యల్ప ధర",
        "listing_value": "అంచనా జాబితా విలువ",
        "select_unit_value": "యూనిట్ ఎంచుకోండి",
        "comparison": "పంటల వారీ ధరల పోలిక",
        "location_analysis": "ప్రాంతాల వారీ విశ్లేషణ",
        "highlights": "ధరల ముఖ్యాంశాలు",
        "high_title": "అత్యధిక జాబితా ధర",
        "low_title": "అత్యల్ప జాబితా ధర",
        "download_report": "మార్కెట్ నివేదిక డౌన్‌లోడ్",
        "alerts_title": "ధర హెచ్చరికలు",
        "alerts_sub": "పంట ధరలను పర్యవేక్షించి మీ లక్ష్య ధరకు సరిపడే జాబితాలను గుర్తించండి.",
        "new_alert": "కొత్త ధర హెచ్చరిక సృష్టించండి",
        "no_available": "ప్రస్తుతం పంటలు అందుబాటులో లేవు.",
        "target_price": "మీ లక్ష్య ధర (₹)",
        "condition": "హెచ్చరిక నియమం",
        "below": "లక్ష్య ధరకు సమానం లేదా తక్కువ",
        "above": "లక్ష్య ధరకు సమానం లేదా ఎక్కువ",
        "save_alert": "ధర హెచ్చరికను సేవ్ చేయండి",
        "alert_saved": "ధర హెచ్చరిక సేవ్ చేయబడింది!",
        "saved_alerts": "మీ సేవ్ చేసిన ధర హెచ్చరికలు",
        "no_alerts": "మీరు ఇంకా ధర హెచ్చరికలను సృష్టించలేదు.",
        "total_alerts": "మొత్తం హెచ్చరికలు",
        "target": "లక్ష్య ధర",
        "reached": "లక్ష్య ధర చేరింది! {count} జాబితాలు సరిపోతున్నాయి.",
        "not_reached": "మీ లక్ష్య ధర ఇంకా చేరలేదు.",
        "closest": "దగ్గరలో ఉన్న జాబితా ధర:",
        "no_active": "ఈ పంటకు ప్రస్తుతం జాబితాలు లేవు.",
        "manage_alerts": "ధర హెచ్చరికలను నిర్వహించండి",
        "delete_alert": "తొలగించాల్సిన హెచ్చరికను ఎంచుకోండి",
        "delete": "ఎంచుకున్న హెచ్చరికను తొలగించండి",
        "deleted": "ధర హెచ్చరిక తొలగించబడింది!",
        "alert_note": "ధర హెచ్చరికలు ప్రస్తుత రైతుల జాబితాలతో లక్ష్య ధరలను పోలుస్తాయి. SMS లేదా పుష్ నోటిఫికేషన్లు పంపవు.",
        "transport_title": "రవాణా ఖర్చు కాలిక్యులేటర్",
        "transport_sub": "రవాణా ఖర్చులను అంచనా వేయండి.",
        "transport_note": "మీ దూరం మరియు రవాణా రేటును నమోదు చేయండి.",
        "crop_details": "పంట వివరాలు",
        "crop_kg": "పంట పరిమాణం (కిలోలు)",
        "selling_price": "కిలోకు అమ్మకపు ధర (₹)",
        "transport_details": "రవాణా వివరాలు",
        "distance": "దూరం (కి.మీ.)",
        "rate": "కిలోమీటరుకు రవాణా ఖర్చు (₹)",
        "journey": "ప్రయాణ రకం",
        "one_way": "ఒకవైపు",
        "round_trip": "రెండువైపుల ప్రయాణం",
        "summary": "రవాణా సారాంశం",
        "total_distance": "మొత్తం ప్రయాణ దూరం",
        "transport_cost": "రవాణా ఖర్చు",
        "cost_kg": "కిలోకు రవాణా ఖర్చు",
        "financial_summary": "ఆర్థిక అంచనా",
        "crop_value": "పంట అంచనా విలువ",
        "expense": "రవాణా వ్యయం",
        "net": "రవాణా తర్వాత మిగిలే మొత్తం",
        "remaining": "రవాణా ఖర్చుల తర్వాత ₹{amount} మిగులుతుంది.",
        "loss": "రవాణా ఖర్చులు పంట విలువ కంటే ఎక్కువగా ఉన్నాయి.",
        "break_even": "పంట విలువ మరియు రవాణా ఖర్చు సమానంగా ఉన్నాయి.",
        "estimate_note": "ఇది ఒక అంచనా మాత్రమే. ఇతర ఖర్చులు ఇందులో లేవు.",
        "pack_title": "సంచులు మరియు ప్యాకేజింగ్",
        "pack_sub": "పంటకు తగిన ప్యాకేజింగ్ ఎంచుకుని ఖర్చును అంచనా వేయండి.",
        "pack_options": "అందుబాటులో ఉన్న ప్యాకేజింగ్ రకాలు",
        "capacity": "సామర్థ్యం",
        "bag_price": "అంచనా ధర",
        "calculator": "ప్యాకేజింగ్ ఖర్చు కాలిక్యులేటర్",
        "pack_type": "సంచి రకాన్ని ఎంచుకోండి",
        "crop_total": "మొత్తం పంట పరిమాణం (కిలోలు)",
        "bag_capacity": "ఒక్కో సంచి సామర్థ్యం (కిలోలు)",
        "price_bag": "ఒక్కో సంచి ధర (₹)",
        "estimate": "మీ ప్యాకేజింగ్ అంచనా",
        "bags_needed": "అవసరమైన సంచులు",
        "pack_cost": "మొత్తం ప్యాకేజింగ్ ఖర్చు",
        "unused": "ఉపయోగించని సామర్థ్యం",
        "need_bags": "{quantity} కిలోల పంటకు {count} {bag} అవసరం.",
        "pack_note": "చూపిన ధరలు అంచనాలు మాత్రమే.",
        "guide": "ప్యాకేజింగ్ మార్గదర్శిని",
        "back": "← హోమ్‌కు తిరిగి వెళ్లండి",
        "footer": "తెలివైన నిర్ణయాలు. న్యాయమైన ధరలు. రైతుల మెరుగైన జీవితం."
    },

    "हिन्दी": {
        "buyer_title": "खरीदार पोर्टल",
        "buyer_sub": "ताज़ी उपज खोजें और किसानों को खरीद अनुरोध भेजें।",
        "available": "उपलब्ध सूची",
        "crop_types": "फसल के प्रकार",
        "farmer_locations": "किसानों के स्थान",
        "browse": "उपलब्ध फसलें देखें",
        "no_crops": "अभी कोई फसल सूची उपलब्ध नहीं है।",
        "search_crop": "फसल खोजें",
        "filter_location": "स्थान के अनुसार फ़िल्टर करें",
        "all_locations": "सभी स्थान",
        "max_price": "अधिकतम कीमत (₹ प्रति इकाई; 0 = कोई भी)",
        "no_match": "इन फ़िल्टर से मेल खाने वाली फसलें नहीं मिलीं।",
        "crop": "फसल",
        "quantity": "उपलब्ध मात्रा",
        "unit": "इकाई",
        "selling_location": "बिक्री स्थान",
        "price_unit": "कीमत (₹ / इकाई)",
        "farmer": "किसान",
        "village": "किसान का गाँव",
        "send_request": "खरीद अनुरोध भेजें",
        "choose_listing": "फसल सूची चुनें",
        "your_name": "आपका नाम",
        "contact": "आपका संपर्क नंबर",
        "requested_quantity": "आपको कितनी मात्रा चाहिए",
        "submit_request": "खरीद अनुरोध भेजें",
        "enter_details": "कृपया अपना नाम और संपर्क नंबर दर्ज करें।",
        "valid_phone": "7–15 अंकों का सही नंबर दर्ज करें।",
        "positive_quantity": "मात्रा शून्य से अधिक होनी चाहिए।",
        "insufficient_quantity": "वर्तमान में केवल {quantity} {unit} उपलब्ध है।",
        "request_success": "खरीद अनुरोध सफलतापूर्वक भेजा गया!",
        "how_works": "यह कैसे काम करता है",
        "how_text": "1. उपलब्ध उपज देखें। 2. स्थान और कीमत की तुलना करें। 3. खरीद अनुरोध भेजें। 4. किसान आपसे संपर्क कर सकते हैं।",
        "market_title": "बाज़ार विश्लेषण",
        "market_sub": "फसल सूची का विश्लेषण करें और कीमतों की तुलना करें।",
        "market_overview": "बाज़ार का विवरण",
        "sellers": "पंजीकृत विक्रेता",
        "varieties": "फसल की किस्में",
        "market_locations": "बाज़ार स्थान",
        "analyse_prices": "फसल कीमतों का विश्लेषण",
        "select_crop": "फसल चुनें",
        "all_crops": "सभी फसलें",
        "select_unit": "मात्रा इकाई चुनें",
        "all_units": "सभी इकाइयाँ",
        "select_location": "स्थान चुनें",
        "price_stats": "कीमत के आँकड़े",
        "average_price": "औसत सूचीबद्ध कीमत",
        "highest_price": "सबसे अधिक कीमत",
        "lowest_price": "सबसे कम कीमत",
        "listing_value": "अनुमानित सूची मूल्य",
        "select_unit_value": "इकाई चुनें",
        "comparison": "फसल के अनुसार कीमत तुलना",
        "location_analysis": "स्थान के अनुसार विश्लेषण",
        "highlights": "कीमत की मुख्य बातें",
        "high_title": "सबसे अधिक सूचीबद्ध कीमत",
        "low_title": "सबसे कम सूचीबद्ध कीमत",
        "download_report": "बाज़ार रिपोर्ट डाउनलोड करें",
        "alerts_title": "कीमत अलर्ट",
        "alerts_sub": "फसल की कीमतों पर नज़र रखें और अपने लक्ष्य से मेल खाने वाली सूची खोजें।",
        "new_alert": "नया कीमत अलर्ट बनाएँ",
        "no_available": "अभी कोई उपलब्ध फसल सूची नहीं है।",
        "target_price": "आपकी लक्ष्य कीमत (₹)",
        "condition": "अलर्ट की शर्त",
        "below": "लक्ष्य कीमत के बराबर या कम",
        "above": "लक्ष्य कीमत के बराबर या अधिक",
        "save_alert": "कीमत अलर्ट सेव करें",
        "alert_saved": "आपका कीमत अलर्ट सेव हो गया!",
        "saved_alerts": "आपके सेव किए गए अलर्ट",
        "no_alerts": "आपने अभी तक कोई कीमत अलर्ट नहीं बनाया है।",
        "total_alerts": "कुल सेव अलर्ट",
        "target": "लक्ष्य कीमत",
        "reached": "लक्ष्य पूरा हुआ! {count} सूची आपके अलर्ट से मेल खाती हैं।",
        "not_reached": "आपकी लक्ष्य कीमत अभी तक नहीं पहुँची है।",
        "closest": "सबसे नज़दीकी सूचीबद्ध कीमत:",
        "no_active": "इस फसल और इकाई के लिए अभी कोई सक्रिय सूची नहीं है।",
        "manage_alerts": "कीमत अलर्ट प्रबंधित करें",
        "delete_alert": "हटाने के लिए अलर्ट चुनें",
        "delete": "चुना हुआ अलर्ट हटाएँ",
        "deleted": "कीमत अलर्ट सफलतापूर्वक हटा दिया गया!",
        "alert_note": "कीमत अलर्ट मौजूदा किसान सूचियों से लक्ष्य कीमत की तुलना करते हैं। SMS या पुश सूचना नहीं भेजते।",
        "transport_title": "परिवहन लागत कैलकुलेटर",
        "transport_sub": "परिवहन खर्च का अनुमान लगाएँ।",
        "transport_note": "अपनी दूरी और परिवहन दर दर्ज करें।",
        "crop_details": "फसल विवरण",
        "crop_kg": "फसल की मात्रा (किलो)",
        "selling_price": "प्रति किलो बिक्री कीमत (₹)",
        "transport_details": "परिवहन विवरण",
        "distance": "दूरी (किमी)",
        "rate": "प्रति किमी परिवहन लागत (₹)",
        "journey": "यात्रा का प्रकार",
        "one_way": "एक तरफ़",
        "round_trip": "आना-जाना",
        "summary": "परिवहन सारांश",
        "total_distance": "कुल यात्रा दूरी",
        "transport_cost": "परिवहन लागत",
        "cost_kg": "प्रति किलो परिवहन लागत",
        "financial_summary": "अनुमानित वित्तीय सारांश",
        "crop_value": "फसल का अनुमानित मूल्य",
        "expense": "परिवहन खर्च",
        "net": "परिवहन के बाद अनुमानित राशि",
        "remaining": "परिवहन खर्च के बाद ₹{amount} बचेंगे।",
        "loss": "परिवहन खर्च फसल के अनुमानित मूल्य से अधिक है।",
        "break_even": "फसल का मूल्य और परिवहन लागत बराबर हैं।",
        "estimate_note": "यह केवल एक अनुमान है। अतिरिक्त खर्च शामिल नहीं हैं।",
        "pack_title": "बैग और पैकेजिंग",
        "pack_sub": "उपयुक्त पैकेजिंग चुनें और खर्च का अनुमान लगाएँ।",
        "pack_options": "उपलब्ध पैकेजिंग विकल्प",
        "capacity": "क्षमता",
        "bag_price": "अनुमानित कीमत",
        "calculator": "पैकेजिंग लागत कैलकुलेटर",
        "pack_type": "पैकेजिंग का प्रकार चुनें",
        "crop_total": "कुल फसल मात्रा (किलो)",
        "bag_capacity": "प्रत्येक बैग की क्षमता (किलो)",
        "price_bag": "प्रति बैग कीमत (₹)",
        "estimate": "आपका पैकेजिंग अनुमान",
        "bags_needed": "आवश्यक बैग",
        "pack_cost": "कुल पैकेजिंग लागत",
        "unused": "अप्रयुक्त क्षमता",
        "need_bags": "{quantity} किलो फसल के लिए {count} {bag} चाहिए।",
        "pack_note": "दिखाई गई कीमतें केवल अनुमान हैं।",
        "guide": "पैकेजिंग मार्गदर्शिका",
        "back": "← होम पर वापस जाएँ",
        "footer": "स्मार्ट निर्णय। उचित कीमतें। किसानों का बेहतर जीवन।"
    },

    }



def pt(key):
    language = st.session_state.get("selected_language", "English")
    return PORTAL_TEXT.get(
        language,
        PORTAL_TEXT["English"]
    ).get(
        key,
        PORTAL_TEXT["English"].get(key, key)
    )

CROP_TRANSLATIONS = {
    "తెలుగు": {
        "Rice": "వరి",
        "Paddy": "వరి",
        "Tomato": "టమోటా",
        "Wheat": "గోధుమ",
        "Maize": "మొక్కజొన్న",
        "Cotton": "పత్తి",
        "Groundnut": "వేరుశెనగ",
        "Chilli": "మిరపకాయ",
        "Onion": "ఉల్లిపాయ",
        "Potato": "బంగాళాదుంప",
        "Banana": "అరటిపండు",
        "Mango": "మామిడి",
        "Turmeric": "పసుపు",
        "Sugarcane": "చెరకు"
    },

    "हिन्दी": {
        "Rice": "चावल",
        "Paddy": "धान",
        "Tomato": "टमाटर",
        "Wheat": "गेहूँ",
        "Maize": "मक्का",
        "Cotton": "कपास",
        "Groundnut": "मूंगफली",
        "Chilli": "मिर्च",
        "Onion": "प्याज",
        "Potato": "आलू",
        "Banana": "केला",
        "Mango": "आम",
        "Turmeric": "हल्दी",
        "Sugarcane": "गन्ना"
    },

}


def display_crop(crop_name):
    language = st.session_state.get(
        "selected_language", "English"
    )

    return CROP_TRANSLATIONS.get(
        language, {}
    ).get(crop_name, crop_name)


def display_location(location):
    """Display place names in the selected script without changing DB values."""
    if not isinstance(location, str) or not location.strip():
        return location
    language = st.session_state.get("selected_language", "English")
    if language == "English":
        return location

    # Reuse verified name spellings first, then transliterate new place names.
    place_overrides = {
        "తెలుగు": {
    "Anantapur": "అనంతపురం",
    "Tirupati": "తిరుపతి",
    "Chittoor": "చిత్తూరు",
    "Kadapa": "కడప",
    "Kurnool": "కర్నూలు",
    "Nellore": "నెల్లూరు",
    "Vijayawada": "విజయవాడ",
    "Guntur": "గుంటూరు",
    "Guntakal": "గుంతకల్",
    "Uravakonda": "ఉరవకొండ",
    "Rayadurg": "రాయదుర్గం",
    "Hindupur": "హిందూపురం",
    "Dharmavaram": "ధర్మవరం",
    "Penukonda": "పెనుకొండ",
    "Kadiri": "కదిరి",
    "Puttaparthi": "పుట్టపర్తి",
    "Gooty": "గుత్తి",
    "Singanamala": "సింగనమల",
    "Tadipatri": "తాడిపత్రి",
    "Kalyandurg": "కళ్యాణదుర్గం",
    "Renigunta": "రేణిగుంట"
      },
        
            "हिन्दी": {
    "Anantapur": "अनंतपुर",
    "Tirupati": "तिरुपति",
    "Chittoor": "चित्तूर",
    "Kadapa": "कडपा",
    "Kurnool": "कर्नूल",
    "Nellore": "नेल्लोर",
    "Vijayawada": "विजयवाड़ा",
    "Guntur": "गुंटूर",
    "Guntakal": "गुंतकल",
    "Uravakonda": "उरवकोंडा",
    "Rayadurg": "रायदुर्ग",
    "Hindupur": "हिंदूपुर",
    "Dharmavaram": "धर्मावरम",
    "Penukonda": "पेनुकोंडा",
    "Kadiri": "कादिरी",
    "Puttaparthi": "पुट्टपर्थी",
    "Gooty": "गूटी",
    "Singanamala": "सिंगनमाला",
    "Tadipatri": "ताड़ीपत्री",
    "Kalyandurg": "कल्याणदुर्ग",
    "Renigunta": "रेणिगुंटा"
      },
    }    
    
    overrides = {k.casefold(): v for k, v in place_overrides.get(language, {}).items()}
    if location.strip().casefold() in overrides:
        return overrides[location.strip().casefold()]
    return _automatic_name_transliteration(location.strip(), language)



# ==========================================
# 3B. DISPLAY TRANSLATIONS FOR ALL PORTALS
# ==========================================

# These translations affect only what is displayed in the interface.
# Database values and internal status values remain unchanged.
DISPLAY_TRANSLATIONS = {
    "తెలుగు": {
        'Farmer First': 'రైతే ప్రథమం',
        'Empowering farmers': 'రైతులకు సాధికారత',
        'Direct Trading': 'నేరుగా వ్యాపారం',
        'Connecting buyers': 'కొనుగోలుదారులను కలపడం',
        'Smart Markets': 'స్మార్ట్ మార్కెట్లు',
        'Better decisions': 'మెరుగైన నిర్ణయాలు',
        'Sustainable': 'సుస్థిర వ్యవసాయం',
        'Supporting agriculture': 'వ్యవసాయానికి మద్దతు',
        'Open Farmer Portal →': 'రైతు పోర్టల్ తెరవండి →',
        'Explore Market Insights →': 'మార్కెట్ వివరాలను చూడండి →',
        'Open Buyer Portal →': 'కొనుగోలుదారు పోర్టల్ తెరవండి →',
        'Calculate Transport Cost →': 'రవాణా ఖర్చు లెక్కించండి →',
        'Your Purchase Request Updates': 'మీ కొనుగోలు అభ్యర్థన నవీకరణలు',
        'Market Intelligence': 'మార్కెట్ సమాచారం',
        'Price alerts compare saved target prices against current available farmer listings. They do not send SMS or push notifications.': 'ధర హెచ్చరికలు మీరు సేవ్ చేసిన లక్ష్య ధరలను ప్రస్తుతం అందుబాటులో ఉన్న రైతుల జాబితాలతో పోలుస్తాయి. ఇవి SMS లేదా పుష్ నోటిఫికేషన్లు పంపవు.',
        'No crop listings available for market analysis. Register farmers and add crop listings first.': 'మార్కెట్ విశ్లేషణకు పంట జాబితాలు లేవు. ముందుగా రైతులను నమోదు చేసి పంటలను జోడించండి.',
        'Available Listings': 'అందుబాటులో ఉన్న జాబితాలు',
        'Registered Sellers': 'నమోదైన విక్రేతలు',
        'Crop Varieties': 'పంట రకాలు',
        'Market Locations': 'మార్కెట్ ప్రాంతాలు',
        'All Crops': 'అన్ని పంటలు',
        'All Units': 'అన్ని యూనిట్లు',
        'All Locations': 'అన్ని ప్రాంతాలు',
        'Select Crop': 'పంటను ఎంచుకోండి',
        'Select Quantity Unit': 'పరిమాణ యూనిట్\u200cను ఎంచుకోండి',
        'Select Location': 'ప్రాంతాన్ని ఎంచుకోండి',
        'No listings match the selected filters.': 'ఎంచుకున్న ఫిల్టర్\u200cలకు సరిపోయే జాబితాలు లేవు.',
        'Select a unit': 'ఒక యూనిట్\u200cను ఎంచుకోండి',
        'Average Listed Price': 'సగటు జాబితా ధర',
        'Highest Listed Price': 'అత్యధిక జాబితా ధర',
        'Lowest Listed Price': 'అత్యల్ప జాబితా ధర',
        'Estimated Listing Value': 'అంచనా జాబితా విలువ',
        'Prices are farmer-submitted listing prices, not live market rates. For meaningful price comparisons, select a specific quantity unit.': 'ఇవి రైతులు నమోదు చేసిన ధరలు మాత్రమే; ప్రత్యక్ష మార్కెట్ ధరలు కావు. సరైన పోలిక కోసం నిర్దిష్ట పరిమాణ యూనిట్\u200cను ఎంచుకోండి.',
        'Download Market Report': 'మార్కెట్ నివేదికను డౌన్\u200cలోడ్ చేయండి',
        'No available crop listings yet. Register a farmer and add a crop listing first.': 'ఇంకా పంట జాబితాలు లేవు. ముందుగా రైతును నమోదు చేసి పంట జాబితాను జోడించండి.',
        "You haven't created any price alerts yet.": 'మీరు ఇంకా ధర హెచ్చరికలను సృష్టించలేదు.',
        'Total Saved Alerts': 'మొత్తం సేవ్ చేసిన హెచ్చరికలు',
        'Manage Price Alerts': 'ధర హెచ్చరికలను నిర్వహించండి',
        'Select an alert to delete': 'తొలగించాల్సిన హెచ్చరికను ఎంచుకోండి',
        'Delete Selected Alert': 'ఎంచుకున్న హెచ్చరికను తొలగించండి',
        'Price alert deleted successfully!': 'ధర హెచ్చరిక విజయవంతంగా తొలగించబడింది!',
        'Enter your own distance and transport rate. The default rate is only an example, not a market quotation.': 'మీ దూరం మరియు రవాణా రేటును నమోదు చేయండి. డిఫాల్ట్ రేటు ఉదాహరణ మాత్రమే; ఇది మార్కెట్ కోట్ కాదు.',
        'Crop Details': 'పంట వివరాలు',
        'Crop quantity (kg)': 'పంట పరిమాణం (కిలోలు)',
        'Expected selling price per kg (₹)': 'కిలోకు ఆశించిన అమ్మకపు ధర (₹)',
        'Transport Details': 'రవాణా వివరాలు',
        'Distance (km)': 'దూరం (కి.మీ.)',
        'Transport cost per km (₹)': 'కిలోమీటరుకు రవాణా ఖర్చు (₹)',
        'Journey type': 'ప్రయాణ రకం',
        'One-way': 'ఒకవైపు',
        'Round trip': 'రెండు వైపుల ప్రయాణం',
        'Transportation Summary': 'రవాణా సారాంశం',
        'Total Travel Distance': 'మొత్తం ప్రయాణ దూరం',
        'Transport Cost': 'రవాణా ఖర్చు',
        'Transport Cost per kg': 'కిలోకు రవాణా ఖర్చు',
        'Estimated Financial Summary': 'అంచనా ఆర్థిక సారాంశం',
        'Expected Crop Value': 'పంట అంచనా విలువ',
        'Transport Expense': 'రవాణా వ్యయం',
        'Estimated Amount After Transport': 'రవాణా తర్వాత అంచనా మిగులు',
        'Note: This is an estimate. It excludes loading, unloading, packaging, taxes, and other additional expenses.': 'గమనిక: ఇది ఒక అంచనా మాత్రమే. లోడింగ్, అన్\u200cలోడింగ్, ప్యాకేజింగ్, పన్నులు మరియు ఇతర అదనపు ఖర్చులు ఇందులో లేవు.',
        'Available Packaging Options': 'అందుబాటులో ఉన్న ప్యాకేజింగ్ రకాలు',
        'Packaging Cost Calculator': 'ప్యాకేజింగ్ ఖర్చు కాలిక్యులేటర్',
        'Select Packaging Type': 'ప్యాకేజింగ్ రకాన్ని ఎంచుకోండి',
        'Total Crop Quantity (kg)': 'మొత్తం పంట పరిమాణం (కిలోలు)',
        'Capacity of Each Bag (kg)': 'ఒక్కో సంచి సామర్థ్యం (కిలోలు)',
        'Price Per Bag (₹)': 'ఒక్కో సంచి ధర (₹)',
        'Your Packaging Estimate': 'మీ ప్యాకేజింగ్ అంచనా',
        'Bags Required': 'అవసరమైన సంచులు',
        'Total Packaging Cost': 'మొత్తం ప్యాకేజింగ్ ఖర్చు',
        'Unused Capacity': 'ఉపయోగించని సామర్థ్యం',
        "Prices shown are illustrative estimates. Enter your local supplier's prices for a more accurate calculation.": 'చూపిన ధరలు ఉదాహరణ అంచనాలు మాత్రమే. ఖచ్చితమైన లెక్క కోసం మీ స్థానిక సరఫరాదారు ధరలను నమోదు చేయండి.',
        'Packaging Guide': 'ప్యాకేజింగ్ మార్గదర్శిని',
        'Jute Bags': 'జనపనార సంచులు',
        'Suitable for grains and pulses.': 'ధాన్యాలు మరియు పప్పుధాన్యాలకు అనుకూలం.',
        'Lightweight and moisture-resistant.': 'తేలికైనవి మరియు తేమను నిరోధిస్తాయి.',
        'Useful for bulk agricultural produce.': 'పెద్ద మొత్తంలో వ్యవసాయ ఉత్పత్తులకు ఉపయోగకరం.',
        'Ventilated packaging for onions and selected vegetables.': 'ఉల్లిపాయలు మరియు కొన్ని కూరగాయలకు గాలి ప్రసరణ కలిగిన ప్యాకేజింగ్.',
        'Smaller packaging for retail produce.': 'చిల్లర విక్రయాల ఉత్పత్తులకు చిన్న ప్యాకేజింగ్.',
        'Platform Overview': 'ప్లాట్\u200cఫారమ్ అవలోకనం',
        'Registered Farmers': 'నమోదైన రైతులు',
        'Total Crop Listings': 'మొత్తం పంట జాబితాలు',
        'Total Requests': 'మొత్తం అభ్యర్థనలు',
        'Price Alerts': 'ధర హెచ్చరికలు',
        'Pending Requests': 'పెండింగ్ అభ్యర్థనలు',
        'Purchase Request Status Overview': 'కొనుగోలు అభ్యర్థన స్థితి వివరాలు',
        'Farmers': 'రైతులు',
        'Crop Listings': 'పంట జాబితాలు',
        'Purchase Requests': 'కొనుగోలు అభ్యర్థనలు',
        'No farmers registered yet.': 'ఇంకా రైతులు నమోదు కాలేదు.',
        'Download Farmer Records': 'రైతుల వివరాలను డౌన్\u200cలోడ్ చేయండి',
        'All Crop Listings': 'అన్ని పంట జాబితాలు',
        'No crop listings available.': 'పంట జాబితాలు అందుబాటులో లేవు.',
        'Download Crop Records': 'పంట వివరాలను డౌన్\u200cలోడ్ చేయండి',
        'Update Listing Status': 'జాబితా స్థితిని నవీకరించండి',
        'Select Listing ID': 'జాబితా ID ఎంచుకోండి',
        'Choose New Status': 'కొత్త స్థితిని ఎంచుకోండి',
        'Update Crop Listing': 'పంట జాబితాను నవీకరించండి',
        'Crop listing status updated!': 'పంట జాబితా స్థితి నవీకరించబడింది!',
        'Buyer Purchase Requests': 'కొనుగోలుదారుల కొనుగోలు అభ్యర్థనలు',
        'No purchase requests received yet.': 'ఇంకా కొనుగోలు అభ్యర్థనలు రాలేదు.',
        'Manage Purchase Requests': 'కొనుగోలు అభ్యర్థనలను నిర్వహించండి',
        'Select Request ID': 'అభ్యర్థన ID ఎంచుకోండి',
        'Update Request Status': 'అభ్యర్థన స్థితిని నవీకరించండి',
        'Update Request': 'అభ్యర్థనను నవీకరించండి',
        'Purchase request not found.': 'కొనుగోలు అభ్యర్థన కనుగొనబడలేదు.',
        'This request already has that status.': 'ఈ అభ్యర్థనకు ఈ స్థితి ఇప్పటికే ఉంది.',
        'Purchase request updated! Farmer notification created.': 'కొనుగోలు అభ్యర్థన నవీకరించబడింది! రైతుకు నోటిఫికేషన్ పంపబడింది.',
        'Download Purchase Requests': 'కొనుగోలు అభ్యర్థనలను డౌన్\u200cలోడ్ చేయండి',
        'Saved Price Alerts': 'సేవ్ చేసిన ధర హెచ్చరికలు',
        'No price alerts have been created.': 'ధర హెచ్చరికలు ఇంకా సృష్టించబడలేదు.',
        'Total Price Alerts': 'మొత్తం ధర హెచ్చరికలు',
        'Purchase Request Status Distribution': 'కొనుగోలు అభ్యర్థన స్థితి పంపిణీ',
        'No purchase requests available for chart.': 'చార్ట్ కోసం కొనుగోలు అభ్యర్థనలు అందుబాటులో లేవు.',
        'Marketplace Summary': 'మార్కెట్\u200cప్లేస్ సారాంశం',
        'Marketplace statistics will appear after crop listings are added.': 'పంట జాబితాలు జోడించిన తర్వాత మార్కెట్ గణాంకాలు కనిపిస్తాయి.',
        'Page not found.': 'పేజీ కనుగొనబడలేదు.',
        'Capacity': 'సామర్థ్యం',
        'Estimated Price': 'అంచనా ధర',
        'Listing ID': 'జాబితా ID',
        'Crop': 'పంట',
        'Quantity': 'పరిమాణం',
        'Unit': 'యూనిట్',
        'Location': 'ప్రాంతం',
        'Expected Price (₹)': 'ఆశించిన ధర (₹)',
        'Farmer': 'రైతు',
        'Village': 'గ్రామం',
        'Status': 'స్థితి',
        'Buyer': 'కొనుగోలుదారు',
        'Buyer Contact': 'కొనుగోలుదారు సంప్రదింపు',
        'Requested Quantity': 'అభ్యర్థించిన పరిమాణం',
        'Date': 'తేదీ',
        'Count': 'సంఖ్య',
        'Available': 'అందుబాటులో ఉంది',
        'Sold': 'అమ్మబడింది',
        'Unavailable': 'అందుబాటులో లేదు',
        'Pending': 'పెండింగ్',
        'Accepted': 'ఆమోదించబడింది',
        'Rejected': 'తిరస్కరించబడింది',
        'Completed': 'పూర్తయింది',
        'Ravi': 'రవి',
        'Ramesh': 'రమేష్',
        'Suresh': 'సురేష్',
        'Prasad': 'ప్రసాద్',
        'Krishna': 'కృష్ణ',
        'Venkat': 'వెంకట్',
        'Venkatesh': 'వెంకటేశ్',
        'Lakshmi': 'లక్ష్మి',
        'Ramya': 'రమ్య',
        'Anil': 'అనిల్',
        'Sunitha': 'సునీత',
        'Mahesh': 'మహేష్',
    },
    "हिन्दी": {
        'Farmer First': 'किसान सर्वोपरि',
        'Empowering farmers': 'किसानों को सशक्त बनाना',
        'Direct Trading': 'सीधा व्यापार',
        'Connecting buyers': 'खरीदारों को जोड़ना',
        'Smart Markets': 'स्मार्ट बाज़ार',
        'Better decisions': 'बेहतर निर्णय',
        'Sustainable': 'सतत कृषि',
        'Supporting agriculture': 'कृषि को समर्थन',
        'Open Farmer Portal →': 'किसान पोर्टल खोलें →',
        'Explore Market Insights →': 'बाज़ार जानकारी देखें →',
        'Open Buyer Portal →': 'खरीदार पोर्टल खोलें →',
        'Calculate Transport Cost →': 'परिवहन लागत की गणना करें →',
        'Your Purchase Request Updates': 'आपके खरीद अनुरोध अपडेट',
        'Market Intelligence': 'बाज़ार जानकारी',
        'Price alerts compare saved target prices against current available farmer listings. They do not send SMS or push notifications.': 'मूल्य अलर्ट आपके सहेजे गए लक्ष्य मूल्य की तुलना किसानों की मौजूदा उपलब्ध सूचियों से करते हैं। ये SMS या पुश सूचनाएँ नहीं भेजते।',
        'No crop listings available for market analysis. Register farmers and add crop listings first.': 'बाज़ार विश्लेषण के लिए फसल सूची उपलब्ध नहीं है। पहले किसानों का पंजीकरण करें और फसलें जोड़ें।',
        'Available Listings': 'उपलब्ध सूचियाँ',
        'Registered Sellers': 'पंजीकृत विक्रेता',
        'Crop Varieties': 'फसल की किस्में',
        'Market Locations': 'बाज़ार स्थान',
        'All Crops': 'सभी फसलें',
        'All Units': 'सभी इकाइयाँ',
        'All Locations': 'सभी स्थान',
        'Select Crop': 'फसल चुनें',
        'Select Quantity Unit': 'मात्रा की इकाई चुनें',
        'Select Location': 'स्थान चुनें',
        'No listings match the selected filters.': 'चुने गए फ़िल्टर से मेल खाने वाली कोई सूची नहीं है।',
        'Select a unit': 'एक इकाई चुनें',
        'Average Listed Price': 'औसत सूचीबद्ध कीमत',
        'Highest Listed Price': 'सबसे अधिक सूचीबद्ध कीमत',
        'Lowest Listed Price': 'सबसे कम सूचीबद्ध कीमत',
        'Estimated Listing Value': 'अनुमानित सूची मूल्य',
        'Prices are farmer-submitted listing prices, not live market rates. For meaningful price comparisons, select a specific quantity unit.': 'ये किसानों द्वारा दर्ज की गई कीमतें हैं, लाइव बाज़ार दरें नहीं। सही तुलना के लिए मात्रा की एक विशिष्ट इकाई चुनें।',
        'Download Market Report': 'बाज़ार रिपोर्ट डाउनलोड करें',
        'No available crop listings yet. Register a farmer and add a crop listing first.': 'अभी कोई फसल सूची उपलब्ध नहीं है। पहले किसान का पंजीकरण करें और फसल सूची जोड़ें।',
        "You haven't created any price alerts yet.": 'आपने अभी तक कोई मूल्य अलर्ट नहीं बनाया है।',
        'Total Saved Alerts': 'कुल सहेजे गए अलर्ट',
        'Manage Price Alerts': 'मूल्य अलर्ट प्रबंधित करें',
        'Select an alert to delete': 'हटाने के लिए अलर्ट चुनें',
        'Delete Selected Alert': 'चुना हुआ अलर्ट हटाएँ',
        'Price alert deleted successfully!': 'मूल्य अलर्ट सफलतापूर्वक हटा दिया गया!',
        'Enter your own distance and transport rate. The default rate is only an example, not a market quotation.': 'अपनी दूरी और परिवहन दर दर्ज करें। डिफ़ॉल्ट दर केवल उदाहरण है, बाज़ार का कोटेशन नहीं।',
        'Crop Details': 'फसल का विवरण',
        'Crop quantity (kg)': 'फसल की मात्रा (किलो)',
        'Expected selling price per kg (₹)': 'प्रति किलो अपेक्षित बिक्री मूल्य (₹)',
        'Transport Details': 'परिवहन विवरण',
        'Distance (km)': 'दूरी (किमी)',
        'Transport cost per km (₹)': 'प्रति किमी परिवहन लागत (₹)',
        'Journey type': 'यात्रा का प्रकार',
        'One-way': 'एक तरफ़',
        'Round trip': 'आना-जाना',
        'Transportation Summary': 'परिवहन सारांश',
        'Total Travel Distance': 'कुल यात्रा दूरी',
        'Transport Cost': 'परिवहन लागत',
        'Transport Cost per kg': 'प्रति किलो परिवहन लागत',
        'Estimated Financial Summary': 'अनुमानित वित्तीय सारांश',
        'Expected Crop Value': 'फसल का अनुमानित मूल्य',
        'Transport Expense': 'परिवहन खर्च',
        'Estimated Amount After Transport': 'परिवहन के बाद अनुमानित राशि',
        'Note: This is an estimate. It excludes loading, unloading, packaging, taxes, and other additional expenses.': 'ध्यान दें: यह केवल अनुमान है। इसमें लोडिंग, अनलोडिंग, पैकेजिंग, कर और अन्य अतिरिक्त खर्च शामिल नहीं हैं।',
        'Available Packaging Options': 'उपलब्ध पैकेजिंग विकल्प',
        'Packaging Cost Calculator': 'पैकेजिंग लागत कैलकुलेटर',
        'Select Packaging Type': 'पैकेजिंग का प्रकार चुनें',
        'Total Crop Quantity (kg)': 'कुल फसल मात्रा (किलो)',
        'Capacity of Each Bag (kg)': 'प्रत्येक बैग की क्षमता (किलो)',
        'Price Per Bag (₹)': 'प्रति बैग कीमत (₹)',
        'Your Packaging Estimate': 'आपका पैकेजिंग अनुमान',
        'Bags Required': 'आवश्यक बैग',
        'Total Packaging Cost': 'कुल पैकेजिंग लागत',
        'Unused Capacity': 'अप्रयुक्त क्षमता',
        "Prices shown are illustrative estimates. Enter your local supplier's prices for a more accurate calculation.": 'दिखाई गई कीमतें केवल उदाहरण हैं। अधिक सटीक गणना के लिए अपने स्थानीय आपूर्तिकर्ता की कीमतें दर्ज करें।',
        'Packaging Guide': 'पैकेजिंग मार्गदर्शिका',
        'Jute Bags': 'जूट के बैग',
        'Suitable for grains and pulses.': 'अनाज और दालों के लिए उपयुक्त।',
        'Lightweight and moisture-resistant.': 'हल्के और नमी-रोधी।',
        'Useful for bulk agricultural produce.': 'थोक कृषि उपज के लिए उपयोगी।',
        'Ventilated packaging for onions and selected vegetables.': 'प्याज और चुनिंदा सब्जियों के लिए हवादार पैकेजिंग।',
        'Smaller packaging for retail produce.': 'खुदरा उपज के लिए छोटी पैकेजिंग।',
        'Platform Overview': 'प्लेटफ़ॉर्म अवलोकन',
        'Registered Farmers': 'पंजीकृत किसान',
        'Total Crop Listings': 'कुल फसल सूचियाँ',
        'Total Requests': 'कुल अनुरोध',
        'Price Alerts': 'मूल्य अलर्ट',
        'Pending Requests': 'लंबित अनुरोध',
        'Purchase Request Status Overview': 'खरीद अनुरोध स्थिति विवरण',
        'Farmers': 'किसान',
        'Crop Listings': 'फसल सूचियाँ',
        'Purchase Requests': 'खरीद अनुरोध',
        'No farmers registered yet.': 'अभी तक कोई किसान पंजीकृत नहीं है।',
        'Download Farmer Records': 'किसान रिकॉर्ड डाउनलोड करें',
        'All Crop Listings': 'सभी फसल सूचियाँ',
        'No crop listings available.': 'फसल सूची उपलब्ध नहीं है।',
        'Download Crop Records': 'फसल रिकॉर्ड डाउनलोड करें',
        'Update Listing Status': 'सूची की स्थिति अपडेट करें',
        'Select Listing ID': 'सूची ID चुनें',
        'Choose New Status': 'नई स्थिति चुनें',
        'Update Crop Listing': 'फसल सूची अपडेट करें',
        'Crop listing status updated!': 'फसल सूची की स्थिति अपडेट हो गई!',
        'Buyer Purchase Requests': 'खरीदार के खरीद अनुरोध',
        'No purchase requests received yet.': 'अभी तक कोई खरीद अनुरोध प्राप्त नहीं हुआ है।',
        'Manage Purchase Requests': 'खरीद अनुरोध प्रबंधित करें',
        'Select Request ID': 'अनुरोध ID चुनें',
        'Update Request Status': 'अनुरोध की स्थिति अपडेट करें',
        'Update Request': 'अनुरोध अपडेट करें',
        'Purchase request not found.': 'खरीद अनुरोध नहीं मिला।',
        'This request already has that status.': 'इस अनुरोध की स्थिति पहले से यही है।',
        'Purchase request updated! Farmer notification created.': 'खरीद अनुरोध अपडेट हुआ! किसान के लिए सूचना बनाई गई।',
        'Download Purchase Requests': 'खरीद अनुरोध डाउनलोड करें',
        'Saved Price Alerts': 'सहेजे गए मूल्य अलर्ट',
        'No price alerts have been created.': 'अभी तक कोई मूल्य अलर्ट नहीं बनाया गया है।',
        'Total Price Alerts': 'कुल मूल्य अलर्ट',
        'Purchase Request Status Distribution': 'खरीद अनुरोध स्थिति वितरण',
        'No purchase requests available for chart.': 'चार्ट के लिए खरीद अनुरोध उपलब्ध नहीं हैं।',
        'Marketplace Summary': 'मार्केटप्लेस सारांश',
        'Marketplace statistics will appear after crop listings are added.': 'फसल सूची जोड़ने के बाद बाज़ार के आँकड़े दिखाई देंगे।',
        'Page not found.': 'पृष्ठ नहीं मिला।',
        'Capacity': 'क्षमता',
        'Estimated Price': 'अनुमानित कीमत',
        'Listing ID': 'सूची ID',
        'Crop': 'फसल',
        'Quantity': 'मात्रा',
        'Unit': 'इकाई',
        'Location': 'स्थान',
        'Expected Price (₹)': 'अपेक्षित मूल्य (₹)',
        'Farmer': 'किसान',
        'Village': 'गाँव',
        'Status': 'स्थिति',
        'Buyer': 'खरीदार',
        'Buyer Contact': 'खरीदार का संपर्क',
        'Requested Quantity': 'अनुरोधित मात्रा',
        'Date': 'तारीख',
        'Count': 'संख्या',
        'Available': 'उपलब्ध',
        'Sold': 'बिक गया',
        'Unavailable': 'अनुपलब्ध',
        'Pending': 'लंबित',
        'Accepted': 'स्वीकृत',
        'Rejected': 'अस्वीकृत',
        'Completed': 'पूरा हुआ',
        'Ravi': 'रवि',
        'Ramesh': 'रमेश',
        'Suresh': 'सुरेश',
        'Prasad': 'प्रसाद',
        'Krishna': 'कृष्ण',
        'Venkat': 'वेंकट',
        'Venkatesh': 'वेंकटेश',
        'Lakshmi': 'लक्ष्मी',
        'Ramya': 'रम्या',
        'Anil': 'अनिल',
        'Sunitha': 'सुनीता',
        'Mahesh': 'महेश',
    }
}

DISPLAY_TRANSLATIONS['తెలుగు'].update({
    'Transport Cost Calculator': 'రవాణా ఖర్చు కాలిక్యులేటర్',
    'Estimate transportation expenses and calculate the amount remaining after transport costs.': 'రవాణా ఖర్చులను అంచనా వేసి, ఖర్చుల తర్వాత మిగిలే మొత్తాన్ని లెక్కించండి.',
    'Price Alerts': 'ధర హెచ్చరికలు',
    'Track crop prices and identify listings that match your target price.': 'పంట ధరలను గమనించి, మీ లక్ష్య ధరకు సరిపోయే జాబితాలను గుర్తించండి.',
    'Create a New Price Alert': 'కొత్త ధర హెచ్చరికను సృష్టించండి',
    'Your Target Price (₹ per selected unit)': 'మీ లక్ష్య ధర (ఎంచుకున్న యూనిట్\u200cకు ₹)',
    'Alert Condition': 'హెచ్చరిక నియమం',
    'At or below target price': 'లక్ష్య ధరకు సమానం లేదా తక్కువ',
    'At or above target price': 'లక్ష్య ధరకు సమానం లేదా ఎక్కువ',
    '🔔 Save Price Alert': '🔔 ధర హెచ్చరికను సేవ్ చేయండి',
    'Your price alert has been saved!': 'మీ ధర హెచ్చరిక సేవ్ చేయబడింది!',
    'Your Saved Price Alerts': 'మీ సేవ్ చేసిన ధర హెచ్చరికలు',
    'Target Price': 'లక్ష్య ధర',
    'Condition': 'నియమం',
    '🎯 Target reached!': '🎯 లక్ష్య ధర చేరుకుంది!',
    'listing(s) match your alert.': 'జాబితాలు మీ హెచ్చరికకు సరిపోతున్నాయి.',
    'Your target price has not been reached yet.': 'మీ లక్ష్య ధర ఇంకా చేరుకోలేదు.',
    'Closest relevant listed price:': 'దగ్గరలో ఉన్న జాబితా ధర:',
    'No active listings are currently available': 'ప్రస్తుతం క్రియాశీల జాబితాలు అందుబాటులో లేవు',
    'for this crop and unit.': 'ఈ పంట మరియు యూనిట్ కోసం.',
    '### 🗑️ Manage Price Alerts': '### 🗑️ ధర హెచ్చరికలను నిర్వహించండి',
    'After estimated transport expenses,': 'అంచనా రవాణా ఖర్చుల తర్వాత,',
    'remains.': 'మిగులుతుంది.',
    'Transport expenses are higher than the expected': 'రవాణా ఖర్చులు ఆశించిన',
    'crop value. Consider checking your transport rate': 'పంట విలువ కంటే ఎక్కువగా ఉన్నాయి. మీ రవాణా రేటును',
    'or selling price.': 'లేదా అమ్మకపు ధరను పరిశీలించండి.',
    'Your expected crop value equals your transport cost.': 'మీ పంట అంచనా విలువ మరియు రవాణా ఖర్చు సమానంగా ఉన్నాయి.',
    'Smart Decisions. Fair Prices. Better Farmer Lives.': 'తెలివైన నిర్ణయాలు. న్యాయమైన ధరలు. రైతుల మెరుగైన జీవితం.',
    'Location-wise Analysis': 'ప్రాంతాల వారీ విశ్లేషణ',
    'Price Highlights': 'ధరల ముఖ్యాంశాలు',
    'Highest Listed Price': 'అత్యధిక జాబితా ధర',
    'Lowest Listed Price': 'అత్యల్ప జాబితా ధర',
    'Detailed Market Listings': 'వివరమైన మార్కెట్ జాబితాలు',
    'Market Location': 'మార్కెట్ ప్రాంతం',
    'Total Listings': 'మొత్తం జాబితాలు',
    'Average Listed Price (₹)': 'సగటు జాబితా ధర (₹)',
    'Total Quantity': 'మొత్తం పరిమాణం',
    'Average Price (₹)': 'సగటు ధర (₹)',
    'Minimum Price (₹)': 'కనిష్ట ధర (₹)',
    'Maximum Price (₹)': 'గరిష్ట ధర (₹)',
    'Listings': 'జాబితాలు',
    'Crop-wise Price Comparison': 'పంటల వారీ ధరల పోలిక',
    'Average Listed Price (₹ per unit)': 'సగటు జాబితా ధర (₹ / యూనిట్)',
    '← Back to Home': '← హోమ్\u200cకు తిరిగి వెళ్లండి',
    'Smart Farm Market': 'స్మార్ట్ ఫార్మ్ మార్కెట్',
    'Admin Dashboard': 'నిర్వాహక డాష్\u200cబోర్డ్',
    'Monitor farmers, crop listings, purchase requests and marketplace activity.': 'రైతులు, పంట జాబితాలు, కొనుగోలు అభ్యర్థనలు మరియు మార్కెట్ కార్యకలాపాలను పర్యవేక్షించండి.',
    'Buyer Purchase Requests': 'కొనుగోలుదారుల కొనుగోలు అభ్యర్థనలు',
    'Saved Price Alerts': 'సేవ్ చేసిన ధర హెచ్చరికలు',
    'Purchase Request Status': 'కొనుగోలు అభ్యర్థన స్థితి',
    'Marketplace Summary': 'మార్కెట్\u200cప్లేస్ సారాంశం',
})
DISPLAY_TRANSLATIONS['हिन्दी'].update({
    'Transport Cost Calculator': 'परिवहन लागत कैलकुलेटर',
    'Estimate transportation expenses and calculate the amount remaining after transport costs.': 'परिवहन खर्च का अनुमान लगाएँ और खर्च के बाद बची राशि की गणना करें।',
    'Price Alerts': 'मूल्य अलर्ट',
    'Track crop prices and identify listings that match your target price.': 'फसल की कीमतों पर नज़र रखें और अपने लक्ष्य मूल्य से मेल खाने वाली सूचियाँ खोजें।',
    'Create a New Price Alert': 'नया मूल्य अलर्ट बनाएँ',
    'Your Target Price (₹ per selected unit)': 'आपका लक्ष्य मूल्य (चुनी गई इकाई के लिए ₹)',
    'Alert Condition': 'अलर्ट की शर्त',
    'At or below target price': 'लक्ष्य मूल्य के बराबर या कम',
    'At or above target price': 'लक्ष्य मूल्य के बराबर या अधिक',
    '🔔 Save Price Alert': '🔔 मूल्य अलर्ट सहेजें',
    'Your price alert has been saved!': 'आपका मूल्य अलर्ट सहेज लिया गया है!',
    'Your Saved Price Alerts': 'आपके सहेजे गए मूल्य अलर्ट',
    'Target Price': 'लक्ष्य मूल्य',
    'Condition': 'शर्त',
    '🎯 Target reached!': '🎯 लक्ष्य प्राप्त हुआ!',
    'listing(s) match your alert.': 'सूचियाँ आपके अलर्ट से मेल खाती हैं।',
    'Your target price has not been reached yet.': 'आपका लक्ष्य मूल्य अभी तक नहीं पहुँचा है।',
    'Closest relevant listed price:': 'सबसे नज़दीकी सूचीबद्ध कीमत:',
    'No active listings are currently available': 'वर्तमान में कोई सक्रिय सूची उपलब्ध नहीं है',
    'for this crop and unit.': 'इस फसल और इकाई के लिए।',
    '### 🗑️ Manage Price Alerts': '### 🗑️ मूल्य अलर्ट प्रबंधित करें',
    'After estimated transport expenses,': 'अनुमानित परिवहन खर्च के बाद,',
    'remains.': 'बचते हैं।',
    'Transport expenses are higher than the expected': 'परिवहन खर्च अपेक्षित',
    'crop value. Consider checking your transport rate': 'फसल मूल्य से अधिक हैं। अपनी परिवहन दर',
    'or selling price.': 'या बिक्री मूल्य की जाँच करें।',
    'Your expected crop value equals your transport cost.': 'आपकी फसल का अनुमानित मूल्य और परिवहन लागत बराबर हैं।',
    'Smart Decisions. Fair Prices. Better Farmer Lives.': 'स्मार्ट निर्णय। उचित कीमतें। किसानों का बेहतर जीवन।',
    'Location-wise Analysis': 'स्थान के अनुसार विश्लेषण',
    'Price Highlights': 'कीमत की मुख्य बातें',
    'Highest Listed Price': 'सबसे अधिक सूचीबद्ध कीमत',
    'Lowest Listed Price': 'सबसे कम सूचीबद्ध कीमत',
    'Detailed Market Listings': 'विस्तृत बाज़ार सूचियाँ',
    'Market Location': 'बाज़ार स्थान',
    'Total Listings': 'कुल सूचियाँ',
    'Average Listed Price (₹)': 'औसत सूचीबद्ध कीमत (₹)',
    'Total Quantity': 'कुल मात्रा',
    'Average Price (₹)': 'औसत कीमत (₹)',
    'Minimum Price (₹)': 'न्यूनतम कीमत (₹)',
    'Maximum Price (₹)': 'अधिकतम कीमत (₹)',
    'Listings': 'सूचियाँ',
    'Crop-wise Price Comparison': 'फसल के अनुसार कीमत तुलना',
    'Average Listed Price (₹ per unit)': 'औसत सूचीबद्ध कीमत (₹ प्रति इकाई)',
    '← Back to Home': '← होम पर वापस जाएँ',
    'Smart Farm Market': 'स्मार्ट फार्म मार्केट',
    'Admin Dashboard': 'एडमिन डैशबोर्ड',
    'Monitor farmers, crop listings, purchase requests and marketplace activity.': 'किसानों, फसल सूचियों, खरीद अनुरोधों और बाज़ार गतिविधियों की निगरानी करें।',
    'Buyer Purchase Requests': 'खरीदार के खरीद अनुरोध',
    'Saved Price Alerts': 'सहेजे गए मूल्य अलर्ट',
    'Purchase Request Status': 'खरीद अनुरोध स्थिति',
    'Marketplace Summary': 'मार्केटप्लेस सारांश',
})

DISPLAY_TRANSLATIONS['తెలుగు'].update({
    'name': 'రైతు పేరు',
    'phone': 'ఫోన్ నంబర్',
    'village': 'గ్రామం',
    'created_at': 'నమోదు తేదీ',
    'id': 'ID',
})
DISPLAY_TRANSLATIONS['हिन्दी'].update({
    'name': 'किसान का नाम',
    'phone': 'फोन नंबर',
    'village': 'गाँव',
    'created_at': 'पंजीकरण तिथि',
    'id': 'ID',
})

DISPLAY_TRANSLATIONS['తెలుగు'].update({
    'Intelligent Agricultural Marketplace': 'తెలివైన వ్యవసాయ మార్కెట్\u200cప్లేస్',
    'Grow Smarter. Earn Better. 🌱': 'తెలివిగా పండించండి. మెరుగ్గా సంపాదించండి. 🌱',
    'Connecting farmers directly with buyers': 'రైతులను నేరుగా కొనుగోలుదారులతో కలుపుతోంది',
    'through intelligent market recommendations,': 'తెలివైన మార్కెట్ సిఫార్సుల ద్వారా,',
    'transparent prices and digital agriculture.': 'పారదర్శక ధరలు మరియు డిజిటల్ వ్యవసాయంతో.',
    'Our Platform': 'మా వేదిక',
    'Explore Our Services': 'మా సేవలను అన్వేషించండి',
    'Farmer Portal': 'రైతు పోర్టల్',
    'List your agricultural produce, explore': 'మీ వ్యవసాయ ఉత్పత్తులను జాబితా చేయండి, పరిశీలించండి',
    'market prices and discover profitable': 'మార్కెట్ ధరలను మరియు లాభదాయకమైన',
    'selling opportunities.': 'అమ్మకపు అవకాశాలను కనుగొనండి.',
    'Compare agricultural markets and identify': 'వ్యవసాయ మార్కెట్లను పోల్చి గుర్తించండి',
    'the highest estimated net returns.': 'అత్యధిక అంచనా నికర ఆదాయాన్ని.',
    'Discover available crops, connect': 'అందుబాటులో ఉన్న పంటలను కనుగొని, కలవండి',
    'directly with farmers and submit': 'రైతులతో నేరుగా సంప్రదించి',
    'purchase requests.': 'కొనుగోలు అభ్యర్థనలు పంపండి.',
    'Estimate transportation expenses': 'రవాణా ఖర్చులను అంచనా వేయండి',
    'before choosing where to sell.': 'ఎక్కడ విక్రయించాలో నిర్ణయించే ముందు.',
    'Why Smart Farm Market?': 'స్మార్ట్ ఫార్మ్ మార్కెట్ ఎందుకు?',
    'Smart Farm Market helps farmers compare': 'స్మార్ట్ ఫార్మ్ మార్కెట్ రైతులకు పోల్చడంలో సహాయపడుతుంది',
    'estimated net returns after transportation': 'రవాణా తర్వాత అంచనా నికర ఆదాయాన్ని',
    'and other expenses.': 'మరియు ఇతర ఖర్చులను.',
    'Building a smarter': 'మరింత తెలివైన',
    'agricultural future.': 'వ్యవసాయ భవిష్యత్తును నిర్మిస్తోంది.',
    'Reusable and breathable packaging for grains and pulses.': 'ధాన్యాలు మరియు పప్పుధాన్యాల కోసం మళ్లీ ఉపయోగించగల, గాలి ప్రసరించే ప్యాకేజింగ్.',
    'Durable packaging for agricultural produce.': 'వ్యవసాయ ఉత్పత్తుల కోసం మన్నికైన ప్యాకేజింగ్.',
    'You need': 'మీకు అవసరం',
    'to package': 'ప్యాకేజింగ్ చేయడానికి',
    'kg of crops.': 'కిలోల పంట.',
    'Admin controls in this demonstration are not protected by authentication. Add administrator login and access controls before deploying with real user data.': 'ఈ ప్రదర్శనలో నిర్వాహక నియంత్రణలకు ధృవీకరణ లేదు. నిజమైన వినియోగదారుల డేటాతో అమలు చేయడానికి ముందు నిర్వాహక లాగిన్ మరియు యాక్సెస్ నియంత్రణలను జోడించండి.',
})
DISPLAY_TRANSLATIONS['हिन्दी'].update({
    'Intelligent Agricultural Marketplace': 'बुद्धिमान कृषि बाज़ार',
    'Grow Smarter. Earn Better. 🌱': 'समझदारी से उगाएँ। बेहतर कमाएँ। 🌱',
    'Connecting farmers directly with buyers': 'किसानों को सीधे खरीदारों से जोड़ना',
    'through intelligent market recommendations,': 'बुद्धिमान बाज़ार सुझावों के माध्यम से,',
    'transparent prices and digital agriculture.': 'पारदर्शी कीमतों और डिजिटल कृषि के साथ।',
    'Our Platform': 'हमारा मंच',
    'Explore Our Services': 'हमारी सेवाएँ देखें',
    'Farmer Portal': 'किसान पोर्टल',
    'List your agricultural produce, explore': 'अपनी कृषि उपज सूचीबद्ध करें, देखें',
    'market prices and discover profitable': 'बाज़ार कीमतें और लाभदायक',
    'selling opportunities.': 'बिक्री के अवसर खोजें।',
    'Compare agricultural markets and identify': 'कृषि बाज़ारों की तुलना करें और पहचानें',
    'the highest estimated net returns.': 'सबसे अधिक अनुमानित शुद्ध लाभ।',
    'Discover available crops, connect': 'उपलब्ध फसलें खोजें, जुड़ें',
    'directly with farmers and submit': 'किसानों से सीधे संपर्क करें और',
    'purchase requests.': 'खरीद अनुरोध भेजें।',
    'Estimate transportation expenses': 'परिवहन खर्च का अनुमान लगाएँ',
    'before choosing where to sell.': 'कहाँ बेचना है यह तय करने से पहले।',
    'Why Smart Farm Market?': 'स्मार्ट फार्म मार्केट क्यों?',
    'Smart Farm Market helps farmers compare': 'स्मार्ट फार्म मार्केट किसानों को तुलना करने में मदद करता है',
    'estimated net returns after transportation': 'परिवहन के बाद अनुमानित शुद्ध लाभ की',
    'and other expenses.': 'और अन्य खर्चों की।',
    'Building a smarter': 'एक अधिक स्मार्ट',
    'agricultural future.': 'कृषि भविष्य का निर्माण।',
    'Reusable and breathable packaging for grains and pulses.': 'अनाज और दालों के लिए पुन: उपयोग योग्य और हवादार पैकेजिंग।',
    'Durable packaging for agricultural produce.': 'कृषि उपज के लिए टिकाऊ पैकेजिंग।',
    'You need': 'आपको चाहिए',
    'to package': 'पैक करने के लिए',
    'kg of crops.': 'किलो फसल।',
    'Admin controls in this demonstration are not protected by authentication. Add administrator login and access controls before deploying with real user data.': 'इस डेमो में एडमिन नियंत्रण प्रमाणीकरण से सुरक्षित नहीं हैं। वास्तविक उपयोगकर्ता डेटा के साथ तैनात करने से पहले एडमिन लॉगिन और एक्सेस नियंत्रण जोड़ें।',
})

DISPLAY_TRANSLATIONS['తెలుగు'].update({
    'Buyer Portal': 'కొనుగోలుదారు పోర్టల్',
    'Bags & Packaging': 'సంచులు మరియు ప్యాకేజింగ్',
    'Market Overview': 'మార్కెట్ అవలోకనం',
    'Analyse Crop Prices': 'పంట ధరలను విశ్లేషించండి',
    'Price Statistics': 'ధరల గణాంకాలు',
    'Crop-wise Price Comparison': 'పంటల వారీ ధరల పోలిక',
    'Average Price (₹)': 'సగటు ధర (₹)',
    'Minimum Price (₹)': 'కనిష్ట ధర (₹)',
    'Maximum Price (₹)': 'గరిష్ట ధర (₹)',
    'Jute Bags': 'జనపనార సంచులు',
    'HDPE Bags': 'HDPE సంచులు',
    'PP Woven Bags': 'PP నేసిన సంచులు',
    'Mesh Bags': 'మెష్ సంచులు',
    'Small Produce Bags': 'చిన్న పంట సంచులు',
    'Reusable and breathable packaging for grains and pulses.': 'ధాన్యాలు మరియు పప్పుధాన్యాల కోసం మళ్లీ ఉపయోగించగల, గాలి ప్రసరించే ప్యాకేజింగ్.',
    'Lightweight packaging with moisture resistance.': 'తేలికైన మరియు తేమను నిరోధించే ప్యాకేజింగ్.',
    'Durable packaging for agricultural produce.': 'వ్యవసాయ ఉత్పత్తుల కోసం మన్నికైన ప్యాకేజింగ్.',
})
DISPLAY_TRANSLATIONS['हिन्दी'].update({
    'Buyer Portal': 'खरीदार पोर्टल',
    'Bags & Packaging': 'बैग और पैकेजिंग',
    'Market Overview': 'बाज़ार का अवलोकन',
    'Analyse Crop Prices': 'फसल कीमतों का विश्लेषण करें',
    'Price Statistics': 'कीमत के आँकड़े',
    'Crop-wise Price Comparison': 'फसल के अनुसार कीमत तुलना',
    'Average Price (₹)': 'औसत कीमत (₹)',
    'Minimum Price (₹)': 'न्यूनतम कीमत (₹)',
    'Maximum Price (₹)': 'अधिकतम कीमत (₹)',
    'Jute Bags': 'जूट के बैग',
    'HDPE Bags': 'HDPE बैग',
    'PP Woven Bags': 'PP बुने हुए बैग',
    'Mesh Bags': 'जालीदार बैग',
    'Small Produce Bags': 'छोटे उपज बैग',
    'Reusable and breathable packaging for grains and pulses.': 'अनाज और दालों के लिए पुन: उपयोग योग्य और हवादार पैकेजिंग।',
    'Lightweight packaging with moisture resistance.': 'हल्की और नमी-रोधी पैकेजिंग।',
    'Durable packaging for agricultural produce.': 'कृषि उपज के लिए टिकाऊ पैकेजिंग।',
})
FARMER_NAME_TRANSLATIONS = {
    "తెలుగు": {
        "Ravi": "రవి",
        "Ramesh": "రమేష్",
        "Suresh": "సురేష్",
        "Prasad": "ప్రసాద్",
        "Krishna": "కృష్ణ",
        "Krishnaiah": "కృష్ణయ్య",
        "Venkat": "వెంకట్",
        "Venkatesh": "వెంకటేశ్",
        "Lakshmi": "లక్ష్మి",
        "Ramya": "రమ్య",
        "Anil": "అనిల్",
        "Sunitha": "సునీత",
        "Mahesh": "మహేష్",
        "Mohan": "మోహన్",
        "Raju": "రాజు",
        "Rama": "రామ",
        "Srinivas": "శ్రీనివాస్",
        "Srinivasa": "శ్రీనివాస",
        "Narayana": "నారాయణ",
        "Nagaraju": "నాగరాజు",
        "Chandra": "చంద్ర",
        "Babu": "బాబు",
        "Prakash": "ప్రకాశ్",
        "Kumar": "కుమార్",
        "Reddy": "రెడ్డి",
        "Naidu": "నాయుడు",
        "Raghu": "రఘు",
        "Raghava": "రాఘవ",
        "Harish": "హరీష్",
        "Ganesh": "గణేష్",
        "Siva": "శివ",
        "Shiva": "శివ",
        "Sai": "సాయి",
        "Sai Kumar": "సాయి కుమార్",
        "Vijay": "విజయ్",
        "Ajay": "అజయ్",
        "Arun": "అరుణ్",
        "Ramesh Babu": "రమేష్ బాబు",
        "Rajesh": "రాజేష్",
        "Kiran": "కిరణ్",
        "Deepak": "దీపక్",
        "Manoj": "మనోజ్",
        "Pavan": "పవన్",
        "Praveen": "ప్రవీణ్",
        "Naveen": "నవీన్",
        "Divya": "దివ్య",
        "Sowmya": "సౌమ్య",
        "Priya": "ప్రియ",
        "Anitha": "అనిత",
        "Padma": "పద్మ",
        "Sujatha": "సుజాత",
        "Geetha": "గీత",
        "Kavitha": "కవిత",
        "Saritha": "సరిత",
        "Madhavi": "మాధవి",
        "Uma": "ఉమ",
        "Bhavani": "భవాని",
        "Ramaiah": "రామయ్య",
        "Sarala": "సరళ",
        "Shankar": "శంకర్",
    },

    "हिन्दी": {
        "Ravi": "रवि",
        "Ramesh": "रमेश",
        "Suresh": "सुरेश",
        "Prasad": "प्रसाद",
        "Krishna": "कृष्ण",
        "Krishnaiah": "कृष्णैया",
        "Venkat": "वेंकट",
        "Venkatesh": "वेंकटेश",
        "Lakshmi": "लक्ष्मी",
        "Ramya": "रम्या",
        "Anil": "अनिल",
        "Sunitha": "सुनीता",
        "Mahesh": "महेश",
        "Mohan": "मोहन",
        "Raju": "राजू",
        "Rama": "राम",
        "Srinivas": "श्रीनिवास",
        "Srinivasa": "श्रीनिवास",
        "Narayana": "नारायण",
        "Nagaraju": "नागराजू",
        "Chandra": "चंद्र",
        "Babu": "बाबू",
        "Prakash": "प्रकाश",
        "Kumar": "कुमार",
        "Reddy": "रेड्डी",
        "Naidu": "नायडू",
        "Raghu": "रघु",
        "Raghava": "राघव",
        "Harish": "हरीश",
        "Ganesh": "गणेश",
        "Siva": "शिव",
        "Shiva": "शिव",
        "Sai": "साई",
        "Sai Kumar": "साई कुमार",
        "Vijay": "विजय",
        "Ajay": "अजय",
        "Arun": "अरुण",
        "Ramesh Babu": "रमेश बाबू",
        "Rajesh": "राजेश",
        "Kiran": "किरण",
        "Deepak": "दीपक",
        "Manoj": "मनोज",
        "Pavan": "पवन",
        "Praveen": "प्रवीण",
        "Naveen": "नवीन",
        "Divya": "दिव्या",
        "Sowmya": "सौम्या",
        "Priya": "प्रिया",
        "Anitha": "अनिता",
        "Padma": "पद्मा",
        "Sujatha": "सुजाता",
        "Geetha": "गीता",
        "Kavitha": "कविता",
        "Saritha": "सरिता",
        "Madhavi": "माधवी",
        "Uma": "उमा",
        "Bhavani": "भवानी",
        "Sarala": "सरला",
        "Shankar": "शंकर"
    }
}
    

def translate_display(value):
    """Translate visible text while leaving embedded CSS untouched."""
    import re
    if not isinstance(value, str):
        return value

    language = st.session_state.get("selected_language", "English")
    if language == "English":
        return value

    # Temporarily protect complete style blocks. Translating CSS can change
    # class names, selectors, font declarations, colours, and dashboard layout.
    protected_styles = []
    style_pattern = re.compile(r"<style\b[^>]*>.*?</style\s*>", re.IGNORECASE | re.DOTALL)

    def _save_style(match):
        protected_styles.append(match.group(0))
        return f"__SMART_FARM_STYLE_BLOCK_{len(protected_styles) - 1}__"

    value = style_pattern.sub(_save_style, value)

    dictionary = DISPLAY_TRANSLATIONS.get(language, {})
    # Replace longer phrases first to avoid partial replacements.
    for english in sorted(dictionary, key=len, reverse=True):
        value = value.replace(english, dictionary[english])
    for english, localized in FARMER_NAME_TRANSLATIONS.get(language, {}).items():
        value = re.sub(r"\b" + re.escape(english) + r"\b", localized, value)

    # Restore original CSS byte-for-byte after translating visible text.
    for index, style_block in enumerate(protected_styles):
        value = value.replace(f"__SMART_FARM_STYLE_BLOCK_{index}__", style_block)
    return value
def _automatic_name_transliteration(value, language):

    if not isinstance(value, str) or not value.strip():
        return value

    if language == "English":
        return value

    target = {
        "తెలుగు": "Telugu",
        "हिन्दी": "Devanagari"
    }.get(language)

    if not target or _akshara_transliterate is None:
        return value

    try:
        result = _akshara_transliterate.process(
            "ISO", target, value.strip()
        )

        if not result:
            return value

        # Common verified Telugu spelling corrections
        if language == "తెలుగు":
            corrections = {
                "Ramesh": "రమేష్",
                "Harish": "హరీష్",
                "Lakshmi": "లక్ష్మి",
                "Anantapur": "అనంతపురం",
                "Krishnaiah": "కృష్ణయ్య",
                "Ramaiah": "రామయ్య",
                "Sadasivapuram": "సదాశివపురం",
                "Kandadu": "కందాడు",
            }

            return corrections.get(value.strip().casefold(),
                                   result) if False else corrections.get(
                                       value.strip(), result
                                   )

        return result

    except Exception as error:
        print("Transliteration error:", error)
        return value

def display_farmer_name(name):

    if name is None or pd.isna(name):
        return ""

    name = str(name).strip()

    if not name:
        return ""

    language = st.session_state.get(
        "selected_language", "English"
    )

    if language == "English":
        return name

    translations = FARMER_NAME_TRANSLATIONS.get(language, {})

    for original, translated in translations.items():
        if original.strip().casefold() == name.casefold():
            return translated

    # Automatically transliterate new farmer names
    return _automatic_name_transliteration(name, language)

def _translate_dataframe(data):
    if isinstance(data, pd.DataFrame):
        data = data.copy()

        # Translate column headings
        data.columns = [translate_display(str(c)) for c in data.columns]

        for col in list(data.columns):
            original_col = str(col).strip().lower()

            # Farmer names
            if original_col in (
                "farmer", "farmer name", "name", "farmer_name",
                "किसान", "రైతు", "किसान का नाम", "రైతు పేరు"
            ):
                data[col] = data[col].apply(display_farmer_name)

            # Crop names
            elif original_col in (
                "crop", "crop_name", "పంట", "फसल"
            ):
                data[col] = data[col].apply(display_crop)

            # Village and location names
            elif original_col in (
                "location", "market location", "స్థలం",
                "ప్రాంతం", "स्थान", "बाज़ार स्थान",
                "farmer_village", "village", "farmer village",
                "గ్రామం", "गाँव"
            ):
                data[col] = data[col].apply(display_location)

            # Status
            elif original_col in (
                "status", "स्थिति", "స్థితి"
            ):
                data[col] = data[col].apply(translate_display)

        return data

    return data


def _translate_markup_safely(value):
    """Translate visible text only; preserve HTML tags and CSS exactly."""
    if not isinstance(value, str):
        return value

    import re
    protected_parts = []

    # Protect complete CSS blocks first, including their contents.
    style_pattern = re.compile(r"<style\b[^>]*>.*?</style\s*>", re.IGNORECASE | re.DOTALL)

    def save_part(match):
        protected_parts.append(match.group(0))
        return f"__SFM_PROTECTED_PART_{len(protected_parts) - 1}__"

    value = style_pattern.sub(save_part, value)

    # Protect HTML tags and attributes (class names, IDs, inline styles, etc.).
    tag_pattern = re.compile(r"</?[^>]+?>", re.DOTALL)
    value = tag_pattern.sub(save_part, value)

    # Translate only the remaining visible text / Markdown content.
    value = translate_display(value)

    # Restore protected CSS and HTML byte-for-byte.
    for index, part in enumerate(protected_parts):
        value = value.replace(f"__SFM_PROTECTED_PART_{index}__", part)
    return value


def _wrap_text_method(method_name, translate_all=True):
    original = getattr(st, method_name, None)
    if original is None:
        return

    def wrapped(*args, **kwargs):
        args = list(args)
        if args and isinstance(args[0], str):
            if method_name in ("markdown", "html"):
                # Preserve CSS, HTML tags and attributes, but translate the
                # human-readable text between tags (including Home Portal cards).
                args[0] = _translate_markup_safely(args[0])
            else:
                args[0] = translate_display(args[0])
        if "label" in kwargs and isinstance(kwargs["label"], str):
            kwargs["label"] = translate_display(kwargs["label"])
        if "help" in kwargs and isinstance(kwargs["help"], str):
            kwargs["help"] = translate_display(kwargs["help"])
        return original(*args, **kwargs)

    setattr(st, method_name, wrapped)

for _method in (
    "title", "header", "subheader", "markdown", "html", "write", "info",
    "warning", "success", "error", "caption", "button",
    "text_input", "text_area", "number_input", "date_input",
    "selectbox", "radio", "checkbox", "multiselect",
    "download_button", "form_submit_button", "expander",
    "file_uploader"
):
    _wrap_text_method(_method)

# Translate metric labels but preserve numeric values and deltas.
_original_metric = st.metric
def _translated_metric(label, value, *args, **kwargs):
    return _original_metric(translate_display(label), value, *args, **kwargs)
st.metric = _translated_metric

# Translate tab names while leaving all database values and widget choices intact.
_original_tabs = st.tabs
def _translated_tabs(labels, *args, **kwargs):
    return _original_tabs([translate_display(x) for x in labels], *args, **kwargs)
st.tabs = _translated_tabs

_original_selectbox_translated = st.selectbox
def _localized_selectbox(label, options, *args, **kwargs):
    existing_format = kwargs.get("format_func", str)
    kwargs["format_func"] = lambda value: translate_display(existing_format(value))
    return _original_selectbox_translated(label, options, *args, **kwargs)
st.selectbox = _localized_selectbox

_original_radio_translated = st.radio
def _localized_radio(label, options, *args, **kwargs):
    existing_format = kwargs.get("format_func", str)
    kwargs["format_func"] = lambda value: translate_display(existing_format(value))
    return _original_radio_translated(label, options, *args, **kwargs)
st.radio = _localized_radio

_original_multiselect_translated = st.multiselect
def _localized_multiselect(label, options, *args, **kwargs):
    existing_format = kwargs.get("format_func", str)
    kwargs["format_func"] = lambda value: translate_display(existing_format(value))
    return _original_multiselect_translated(label, options, *args, **kwargs)
st.multiselect = _localized_multiselect

# Translate table headings and display-only status/name values.
_original_dataframe = st.dataframe
def _translated_dataframe(data=None, *args, **kwargs):
    return _original_dataframe(_translate_dataframe(data), *args, **kwargs)
st.dataframe = _translated_dataframe

_original_table = st.table
def _translated_table(data=None, *args, **kwargs):
    return _original_table(_translate_dataframe(data), *args, **kwargs)
st.table = _translated_table


# ==========================================
# 4. CUSTOM CSS
# ==========================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Poppins', sans-serif;
}

.stApp {
    background-color: #F7F8F1;
}

/* SIDEBAR */

[data-testid="stSidebar"] {
    background: #173F2A !important;
}

/* Default sidebar text */
[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label {
    color: #FFFFFF !important;
}

/* LANGUAGE DROPDOWN */
[data-testid="stSidebar"] [data-baseweb="select"] div,
[data-testid="stSidebar"] [data-baseweb="select"] span {
    color: #173F2A !important;
    -webkit-text-fill-color: #173F2A !important;
}

[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background-color: #FFFFFF !important;
    border: 1px solid #A5D6A7 !important;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label {
    background: #245638;
    border: 1px solid #3D7650;
    border-radius: 10px;
    padding: 11px 13px;
    margin-bottom: 9px;
    transition: all 0.25s ease;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label p {
    color: #FFFFFF !important;
    font-size: 15px;
    font-weight: 600;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:hover {
    background: #347B4A;
    border-color: #8BC99A;
    transform: translateX(4px);
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) {
    background: #A5D6A7;
    border: 2px solid #D5F0D6;
}

[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) p {
    color: #173F2A !important;
    font-weight: 800;
}

[data-testid="stSidebar"] hr {
    border-color: #52765D !important;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
    color: #E0EBDD !important;
}

/* HEADINGS */

.main-title {
    color: #173F2A;
    font-size: 38px;
    font-weight: 800;
}

.subtitle {
    color: #71816F;
    font-size: 15px;
}

.section-title {
    color: #204B31;
    font-size: 25px;
    font-weight: 800;
    margin-top: 32px;
    margin-bottom: 18px;
}

/* HERO */

.hero {
    background: linear-gradient(120deg, #174D31, #347B4A);
    padding: 42px;
    border-radius: 20px;
    color: white;
    margin-bottom: 25px;
}

.hero h1 {
    color: white;
    font-size: 34px;
    font-weight: 800;
}

.hero p {
    color: #E3F0E3;
    font-size: 16px;
}

/* SERVICE CARDS */

.info-card {
    background: linear-gradient(145deg, #FFFFFF, #F4F8F1);
    padding: 26px;
    border-radius: 18px;
    border: 1px solid #DDE9D9;
    min-height: 180px;
    box-shadow: 0 5px 15px rgba(32, 75, 49, 0.07);
    transition: all 0.3s ease;
}

.info-card:hover {
    transform: translateY(-5px);
    box-shadow: 0 12px 25px rgba(32, 75, 49, 0.13);
    border-color: #79A982;
}

.info-card h3 {
    color: #245638;
    font-size: 20px;
    font-weight: 700;
}

.info-card p {
    color: #657665;
    font-size: 14px;
    line-height: 1.8;
}

/* METRIC CARDS */

.metric-card {
    background: white;
    padding: 20px;
    border-radius: 14px;
    border-left: 5px solid #4B8B57;
}

.metric-label {
    color: #71816F;
    font-size: 13px;
}

.metric-value {
    color: #204B31;
    font-size: 25px;
    font-weight: 700;
}

/* BUTTONS */

.stButton > button {
    background: linear-gradient(135deg, #267344, #174D31) !important;
    color: #FFFFFF !important;
    border: 1px solid #267344 !important;
    border-radius: 12px !important;
    padding: 13px 20px !important;
    min-height: 52px !important;
    font-size: 15px !important;
    font-weight: 700 !important;
    width: 100% !important;
    box-shadow: 0 4px 10px rgba(23, 77, 49, 0.15);
    transition: all 0.25s ease;
}

.stButton > button:hover {
    background: linear-gradient(135deg, #398B55, #24633B) !important;
    transform: translateY(-2px);
    box-shadow: 0 7px 16px rgba(23, 77, 49, 0.25);
}

.stButton > button:focus {
    color: #FFFFFF !important;
    border-color: #4B8B57 !important;
    outline: 2px solid #A5D6A7 !important;
}

/* FOOTER */

.footer {
    text-align: center;
    color: #7C8979;
    padding: 30px;
    font-size: 13px;
}
/* FIX LANGUAGE DROPDOWN TEXT VISIBILITY */

/* Dropdown background */
section[data-testid="stSidebar"] div[data-testid="stSelectbox"]
div[data-baseweb="select"] > div {
    background-color: #ffffff !important;
    border: 1px solid #1b5e20 !important;
}

/* Selected language text */
section[data-testid="stSidebar"] div[data-testid="stSelectbox"]
div[data-baseweb="select"] * {
    color: #173b2a !important;
    -webkit-text-fill-color: #173b2a !important;
    font-weight: 600 !important;
}

/* Dropdown menu */
ul[role="listbox"] li {
    background-color: #ffffff !important;
    color: #173b2a !important;
}

ul[role="listbox"] li * {
    color: #173b2a !important;
    -webkit-text-fill-color: #173b2a !important;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# 5. SIDEBAR NAVIGATION
# ==========================================

with st.sidebar:

    st.markdown("# 🌾 " + tr("Smart Farm"))
    st.markdown("### MARKET")

    st.markdown("---")

    st.markdown(f"### {t('language')}")

    selected_language = st.selectbox(
        "Language",
        LANGUAGES,
        index=LANGUAGES.index(
            st.session_state["selected_language"]
        ),
        key="language_selector",
        label_visibility="collapsed"
    )
    st.write("Selected language:", selected_language)

   
    
    if selected_language != st.session_state["selected_language"]:
        st.session_state["selected_language"] = selected_language
        st.rerun()
        st.write("Translation test:", tr("Welcome to Smart Farm Market"))
        st.write("Selected language:", st.session_state["selected_language"])
        st.write("Language codes:", LANGUAGE_CODES)
    st.markdown("---")

    st.markdown(f"**{t('navigation')}**")

    page_options = {
        t("home"): "🏠 Home",
        t("farmer"): "👨‍🌾 Farmer Portal",
        t("buyer"): "🛒 Buyer Portal",
        t("market"): "📊 Market Intelligence",
        t("transport"): "🚚 Transport Calculator",
        t("alerts"): "🔔 Price Alerts",
        t("admin"): "⚙️ Admin Dashboard",
        t("packaging"): "🛍️ Bags & Packaging"
    }

    original_pages = list(page_options.values())
    translated_pages = list(page_options.keys())
   
    current_page = st.session_state["navigation"]

    if current_page not in original_pages:
        current_page = "🏠 Home"

    current_index = original_pages.index(current_page)

    selected_display_page = st.radio(
        "Navigate",
        translated_pages,
        index=current_index,
        key=f"translated_navigation_{st.session_state['selected_language']}",
        label_visibility="collapsed"
    )

    page = page_options[selected_display_page]

    st.session_state["navigation"] = page

    st.markdown("---")

    st.markdown(f"### {t('mission')}")

    st.caption(t("mission_text"))

    st.markdown("---")

    st.caption(t("tagline"))
    st.caption("Version 1.0 | Hackathon Edition")


# ==========================================
# 6. HOME PAGE
# ==========================================

if page == "🏠 Home":

    st.markdown(
        '<div class="main-title">Smart Farm Market 🌾</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Intelligent Agricultural Marketplace</div>',
        unsafe_allow_html=True
    )

    st.write("")

    st.html("""
    <div class="hero">
        <h1>Grow Smarter. Earn Better. 🌱</h1>
        <p>
            Connecting farmers directly with buyers
            through intelligent market recommendations,
            transparent prices and digital agriculture.
        </p>
        <p>
            <b>Smart Decisions. Fair Prices. Better Farmer Lives.</b>
        </p>
    </div>
    """)

    st.markdown(
        '<div class="section-title">Our Platform</div>',
        unsafe_allow_html=True
    )

    col1, col2, col3, col4 = st.columns(4)

    metrics = [
        ("🌾", "Farmer First", "Empowering farmers"),
        ("🤝", "Direct Trading", "Connecting buyers"),
        ("📈", "Smart Markets", "Better decisions"),
        ("🌍", "Sustainable", "Supporting agriculture")
    ]

    for col, metric in zip(
        [col1, col2, col3, col4], metrics
    ):
        with col:
            st.markdown(f"""
            <div class="metric-card">
                <div style="font-size:25px;">{metric[0]}</div>
                <div class="metric-value">{metric[1]}</div>
                <div class="metric-label">{metric[2]}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown(
        '<div class="section-title">Explore Our Services</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:

        st.markdown("""
        <div class="info-card">
            <h3>👨‍🌾 Farmer Portal</h3>
            <p>
                List your agricultural produce, explore
                market prices and discover profitable
                selling opportunities.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.button(
            "Open Farmer Portal →",
            key="farmer_btn",
            on_click=navigate_to,
            args=("👨‍🌾 Farmer Portal",)
        )

        st.write("")

        st.markdown("""
        <div class="info-card">
            <h3>📊 Market Intelligence</h3>
            <p>
                Compare agricultural markets and identify
                the highest estimated net returns.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.button(
            "Explore Market Insights →",
            key="market_btn",
            on_click=navigate_to,
            args=("📊 Market Intelligence",)
        )

    with col2:

        st.markdown("""
        <div class="info-card">
            <h3>🛒 Buyer Portal</h3>
            <p>
                Discover available crops, connect
                directly with farmers and submit
                purchase requests.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.button(
            "Open Buyer Portal →",
            key="buyer_btn",
            on_click=navigate_to,
            args=("🛒 Buyer Portal",)
        )

        st.write("")

        st.markdown("""
        <div class="info-card">
            <h3>🚚 Transport Calculator</h3>
            <p>
                Estimate transportation expenses
                before choosing where to sell.
            </p>
        </div>
        """, unsafe_allow_html=True)

        st.button(
            "Calculate Transport Cost →",
            key="transport_btn",
            on_click=navigate_to,
            args=("🚚 Transport Calculator",)
        )

    st.markdown(
        '<div class="section-title">Why Smart Farm Market?</div>',
        unsafe_allow_html=True
    )

    st.info(
        "Smart Farm Market helps farmers compare "
        "estimated net returns after transportation "
        "and other expenses."
    )

    st.html("""
    <div class="footer">
        🌾 Smart Farm Market | Building a smarter
        agricultural future.
        <br><br>
        Smart Decisions. Fair Prices. Better Farmer Lives.
    </div>
    """)


# ==========================================
# 7. FARMER PORTAL
# ==========================================

elif page == "👨‍🌾 Farmer Portal":

    st.markdown(
        f'<div class="main-title">{ft("title")} 👨‍🌾</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="subtitle">{ft("subtitle")}</div>',
        unsafe_allow_html=True
    )
        # --------------------------------------
    # FARMER LOGIN AND REGISTRATION
    # --------------------------------------

    if not st.session_state["farmer_logged_in"]:

        login_tab, register_tab = st.tabs([
            "🔐 Farmer Login",
            "📝 Create Farmer Account"
        ])

        with login_tab:

            st.subheader(bt("welcome"))

            with st.form("farmer_login_form"):

                login_phone = st.text_input(bt("phone_email"))
                login_password = st.text_input(
                    "Password",
                    type="password"
                )

                login_submit = st.form_submit_button(
                    "Login",
                    use_container_width=True
                )

                if login_submit:

                    if not login_phone.strip() or not login_password:

                        st.error("Please enter your phone number and password.")

                    else:

                        farmer, message = authenticate_farmer(
                            login_phone,
                            login_password
                        )

                        if farmer:

                            st.session_state["farmer_logged_in"] = True
                            st.session_state["farmer_details"] = farmer

                            st.success("Login successful!")
                            st.rerun()

                        else:

                            st.error(message)

        with register_tab:

            st.subheader("Create Your Farmer Account")

            with st.form("farmer_register_form", clear_on_submit=True):
                new_name = st.text_input(tr("Full Name"))
                new_phone = st.text_input(tr("Phone Number"))
                new_email = st.text_input(tr("Email Address"))
                new_village = st.text_input(tr("Village"))

                new_password = st.text_input(
                    "Create Password",
                    type="password"
                )

                confirm_password = st.text_input(
                    "Confirm Password",
                    type="password"
                )

                register_submit = st.form_submit_button(
                    "Register",
                    use_container_width=True
                )

                if register_submit:

                    if not all([
                        new_name.strip(),
                        new_phone.strip(),
                        new_village.strip(),
                        new_password,
                        confirm_password
                    ]):

                        st.error("Please fill in all fields.")

                    elif not new_phone.strip().isdigit() or not 7 <= len(new_phone.strip()) <= 15:

                        st.error("Please enter a valid phone number.")

                    elif len(new_password) < 8:

                        st.error("Password must contain at least 8 characters.")

                    elif new_password != confirm_password:

                        st.error("Passwords do not match.")

                    else:

                        success, message = register_farmer(
                            new_name,
                            new_phone,
                            new_village,
                            new_password
                        )

                        if success:

                            st.success(
                                "Registration submitted! Your account is awaiting admin approval."
                            )

                        else:

                            st.error(message)

        st.stop()

    # --------------------------------------
    # LOGGED-IN FARMER DETAILS
    # --------------------------------------

    logged_farmer = st.session_state["farmer_details"]

    st.success(
        f"{ft('welcome')}, {logged_farmer['name']}! 🌾"
    )

    st.write("")

    tab1, tab2 = st.tabs([
        ft("my_account"),
        ft("my_crops")
    ])

    # --------------------------------------
    # FARMER ACCOUNT
    # --------------------------------------

    with tab1:

        st.subheader(ft("my_farmer_account"))

        col1, col2 = st.columns(2)

        with col1:
            st.write(f"**{ft('name')}:** {logged_farmer['name']}")
            st.write(f"**{ft('phone')}:** {logged_farmer['phone']}")
        with col2:
            st.write(f"**{ft('village')}:** {logged_farmer['village']}")
            st.write(
                f"**{ft('account_status')}:**",
                logged_farmer["account_status"]
            )

        st.divider()

        if st.button(
            f"🚪 {ft('logout')}",
            use_container_width=True,
            key="farmer_logout"
        ):

            st.session_state["farmer_logged_in"] = False
            st.session_state["farmer_details"] = None

            st.rerun()

# --------------------------------------
    # --------------------------------------
    # CROP LISTING
    # --------------------------------------

    with tab2:

        st.subheader(ft("add_produce"))
        farmer_id = logged_farmer["id"]

        with st.form("crop_listing", clear_on_submit=True):

            crop_options = [
                "Rice",
                "Wheat",
                "Maize",
                "Groundnut",
                "Cotton",
                "Tomato",
                "Chilli",
                "Onion",
                "Other"
            ]

            crop_selection = st.selectbox(
                ft("crop_name"),
                crop_options
            )

            if crop_selection == "Other":

                crop_name = st.text_input(ft("other_crop"))

            else:

                crop_name = crop_selection

            col1, col2 = st.columns(2)

            with col1:

                quantity = st.number_input(
                    ft("quantity"),
                    min_value=0.0,
                    step=1.0
                )

                unit = st.selectbox(
                    ft("unit"),
                    ["Kg", "Quintal", "Tonne"]
                )

            with col2:

                expected_price = st.number_input(
                    ft("expected_price"),
                    min_value=0.0,
                    step=100.0
                )

                location = st.text_input(ft("location"))

            add_crop = st.form_submit_button(
                ft("add_listing"),
                use_container_width=True
            )

            if add_crop:

                if not crop_name.strip() or not location.strip():

                    st.error(ft("complete_crop"))

                elif quantity <= 0 or expected_price <= 0:

                    st.error(ft("positive_values"))

                else:

                    conn = get_connection()

                    conn.execute(
                        """
                        INSERT INTO crops
                        (
                            farmer_id,
                            crop_name,
                            quantity,
                            unit,
                            location,
                            expected_price
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            farmer_id,
                            crop_name.strip(),
                            quantity,
                            unit,
                            location.strip(),
                            expected_price
                        )
                    )

                    conn.commit()
                    conn.close()

                    st.success(ft("crop_added"))
                    

        # ----------------------------------
        # EXISTING CROP LISTINGS
        # ----------------------------------

        st.divider()

        st.subheader(ft("available_listings"))

        conn = get_connection()

        crop_data = pd.read_sql_query(
            """
            SELECT
                crops.id AS 'Listing ID',
                farmers.name AS 'Farmer',
                crops.crop_name AS 'Crop',
                crops.quantity AS 'Quantity',
                crops.unit AS 'Unit',
                crops.location AS 'Location',
                crops.expected_price AS 'Expected Price (₹)'
            FROM crops
            JOIN farmers
                ON crops.farmer_id = farmers.id
            WHERE crops.farmer_id = ?
            ORDER BY crops.id DESC
            """,
            conn,
            params=(farmer_id,)
        )

        conn.close()

        if not crop_data.empty:
            st.dataframe(
                crop_data.rename(columns={
                    "Listing ID": ft("listing_id"),
                    "Farmer": ft("farmer"),
                    "Crop": ft("crop"),
                    "Quantity": ft("quantity"),
                    "Unit": ft("unit"),
                    "Location": ft("location"),
                    "Expected Price (₹)": ft("expected_price")
                }),
                use_container_width=True,
                hide_index=True
            )

            st.metric(
                ft("total_listings"),
                len(crop_data)
            )

        else:

            st.info(ft("no_listings"))

    # --------------------------------------
    # PURCHASE REQUEST NOTIFICATIONS
    # --------------------------------------

    st.divider()

    st.subheader(ft("notifications"))

    farmer_id = logged_farmer["id"]

    st.caption(
        ft("notification_description")
    )

    # --------------------------------------
    # NOTIFICATION DIALOG
    # --------------------------------------

    @st.dialog(f"🔔 {ft('purchase_updates')}")
    def show_farmer_alerts(farmer_id):

        conn = get_connection()

        notifications = pd.read_sql_query(
            """
            SELECT
                farmer_notifications.id AS notification_id,
                crops.crop_name,
                crops.unit,
                purchase_requests.buyer_name,
                purchase_requests.requested_quantity,
                farmer_notifications.status,
                farmer_notifications.is_read,
                farmer_notifications.created_at
            FROM farmer_notifications
            JOIN purchase_requests
                ON farmer_notifications.purchase_request_id =
                   purchase_requests.id
            JOIN crops
                ON purchase_requests.crop_id = crops.id
            WHERE farmer_notifications.farmer_id = ?
            ORDER BY farmer_notifications.id DESC
            """,
            conn,
            params=(farmer_id,)
        )

        conn.close()

        if notifications.empty:

            st.info(ft("no_updates"))

        else:

            unread = notifications[
                notifications["is_read"] == 0
            ]

            st.write(
                f'🔔 {ft("unread")}: {len(unread)}'
            )

            for _, notification in notifications.iterrows():

                st.markdown(
                    f"### 🌾 {notification['crop_name']}"
                )

                st.write(
                    f"**{ft('buyer')}:** "
                    f"{notification['buyer_name']}"
                )

                st.write(
                    f"**{ft('requested_quantity')}:** "
                    f"{notification['requested_quantity']} "
                    f"{notification['unit']}"
                )

                st.write(
                    f"**{ft('date')}:** "
                    f"{notification['created_at']}"
                )

                status = str(
                    notification["status"]
                ).strip().lower()

                if status == "accepted":

                    st.success(ft("accepted"))

                elif status == "rejected":

                    st.error(ft("rejected"))

                elif status == "completed":

                    st.info(ft("completed"))

                else:

                    st.warning(ft("pending"))

                if notification["is_read"] == 0:

                    st.caption(ft("new"))

                else:

                    st.caption(ft("read"))

                st.divider()

            # MARK ALL NOTIFICATIONS AS READ

            if not unread.empty:

                if st.button(
                    ft("mark_read"),
                    key="mark_all_farmer_notifications",
                    use_container_width=True
                ):

                    conn = get_connection()

                    conn.execute(
                        """
                        UPDATE farmer_notifications
                        SET is_read = 1
                        WHERE farmer_id = ?
                        AND is_read = 0
                        """,
                        (farmer_id,)
                    )

                    conn.commit()
                    conn.close()

                    st.success(ft("marked_read"))
                    st.rerun()

    # --------------------------------------
    # CHECK NOTIFICATIONS BUTTON
    # --------------------------------------

    if st.button(
        ft("check_updates"),
        key="open_farmer_alert_popup",
        use_container_width=True
    ):

        show_farmer_alerts(farmer_id)

    # --------------------------------------
    # UNREAD NOTIFICATION COUNT
    # --------------------------------------

    conn = get_connection()

    unread_count = conn.execute(
        """
        SELECT COUNT(*)
        FROM farmer_notifications
        WHERE farmer_id = ?
        AND is_read = 0
        """,
        (farmer_id,)
    ).fetchone()[0]

    conn.close()

    st.markdown(
        f"### 🔔 {ft('unread')}: {unread_count}"
    )
    
# ==========================================
# 8. BUYER PORTAL
# ==========================================

elif page == "🛒 Buyer Portal":
    # ==========================================
    # BUYER LOGIN / REGISTRATION
    # ==========================================

    if not st.session_state["buyer_logged_in"]:

        st.markdown(
            f"<h1 style='text-align:center;'>🛒 {tr('Buyer Portal')}</h1>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<p style='text-align:center;'>" +
            tr("Login or create an account to explore agricultural listings.") +
            "</p>",
            unsafe_allow_html=True
        )

        login_tab, register_tab = st.tabs(
            [f"🔐 {tr('Login')}", f"📝 {tr('Create Account')}"]
        )

        # LOGIN
        with login_tab:

            with st.form("buyer_login_form"):

                identifier = st.text_input(
                    bt("phone_email")
                )

                password = st.text_input(
                    bt("password"),
                    type="password"
                )

                login_button = st.form_submit_button(
                    bt("login"),
                    use_container_width=True
                )

                if login_button:

                    if not identifier.strip() or not password:

                        st.error("Please enter your login details.")

                    else:

                        buyer = authenticate_buyer(
                            identifier,
                            password
                        )

                        if buyer:

                            st.session_state["buyer_logged_in"] = True
                            st.session_state["buyer_details"] = buyer

                            st.success("Login successful!")
                            st.rerun()

                        else:

                            st.error(
                                "Invalid phone number/email or password."
                            )

        # REGISTRATION
        with register_tab:

            with st.form("buyer_registration_form"):

                new_name = st.text_input("Full Name")
                new_phone = st.text_input("Phone Number")
                new_email = st.text_input("Email Address")

                new_password = st.text_input(
                    tr("Create Password"),
                    type="password"
                )

                confirm_password = st.text_input(
                    tr("Confirm Password"),
                    type="password"
                )

                register_button = st.form_submit_button(
                    bt("create_account"),
                    use_container_width=True
                )

                if register_button:

                    if not all([
                        new_name.strip(),
                        new_phone.strip(),
                        new_email.strip(),
                        new_password,
                        confirm_password
                    ]):

                        st.error(tr("Please enter your login details."))

                    elif (
                        not new_phone.strip().isdigit()
                        or not 7 <= len(new_phone.strip()) <= 15
                    ):

                        st.error(tr("Enter a valid phone number."))

                    elif not re.fullmatch(
                        r"[^@\s]+@[^@\s]+\.[^@\s]+",
                        new_email.strip()
                    ):

                        st.error(tr("Enter a valid email address."))

                    elif len(new_password) < 8:

                        st.error(tr(
                            "Password must contain at least 8 characters."
                        ))

                    elif new_password != confirm_password:

                        st.error(tr("Passwords do not match."))

                    else:

                        success, message = register_buyer(
                            new_name,
                            new_phone,
                            new_email,
                            new_password
                        )
                        if success:
                            st.success(
                                tr("Account created successfully! Please login.")
                            )

                        else:
                            st.error(message)
        st.stop()
    st.markdown(
        f'<div class="main-title">{pt("buyer_title")} 🛒</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="subtitle">{pt("buyer_sub")}</div>',
        unsafe_allow_html=True
    )

    st.write("")
    buyer = st.session_state["buyer_details"]

    col1, col2 = st.columns([4, 1])

    with col1:
       st.success(f"👋 {tr('Welcome back')}, {buyer['name']}!")

    with col2:
        if st.button(tr("Logout"), use_container_width=True):
           st.session_state["buyer_logged_in"] = False
           st.session_state["buyer_details"] = None
           st.rerun()
    buyer = st.session_state["buyer_details"]

    col1, col2 = st.columns([4, 1])

    with col1:
        st.success(f"{tr('Welcome')}, {buyer['name']}!")

    with col2:
        if st.button(
             tr("Logout"),
             use_container_width=True,
              key="buyer_logout_button"
                  ):

            st.session_state["buyer_logged_in"] = False
            st.session_state["buyer_details"] = None

            st.rerun()
    conn = get_connection()

    available_crops = pd.read_sql_query(
        """
        SELECT
            crops.id,
            crops.crop_name,
            crops.quantity,
            crops.unit,
            crops.location,
            crops.expected_price,
            farmers.name AS farmer_name,
            farmers.village
        FROM crops
        JOIN farmers
           ON crops.farmer_id = farmers.id
            WHERE crops.farmer_id = ?
            ORDER BY crops.id DESC
        """,
        conn,
        params=(buyer["id"],)
    )

    conn.close()

    total_listings = len(available_crops)

    col1, col2, col3 = st.columns(3)

    col1.metric(pt("available"), total_listings)

    col2.metric(
        pt("crop_types"),
        available_crops["crop_name"].nunique()
        if total_listings else 0
    )

    col3.metric(
        pt("farmer_locations"),
        available_crops["location"].nunique()
        if total_listings else 0
    )

    st.markdown(
        f'<div class="section-title">{pt("browse")}</div>',
        unsafe_allow_html=True
    )

    if available_crops.empty:

        st.info(pt("no_crops"))

    else:

        filter1, filter2, filter3 = st.columns(3)

        with filter1:

            crop_search = st.text_input(
                pt("search_crop"),
                placeholder="e.g. Rice, Tomato"
            )

        with filter2:

            location_options = (
                [pt("all_locations")]
                + sorted(
                    available_crops["location"].dropna().unique().tolist()
                )
            )

            selected_location = st.selectbox(
                pt("filter_location"),
                location_options
            )

        with filter3:

            max_price = st.number_input(
                pt("max_price"),
                min_value=0.0,
                value=0.0,
                step=100.0
            )

        filtered_crops = available_crops.copy()

        if crop_search.strip():

            filtered_crops = filtered_crops[
                filtered_crops["crop_name"].str.contains(
                    crop_search.strip(),
                    case=False,
                    na=False
                )
            ]

        if selected_location != pt("all_locations"):

            filtered_crops = filtered_crops[
                filtered_crops["location"] == selected_location
            ]

        if max_price > 0:

            filtered_crops = filtered_crops[
                filtered_crops["expected_price"] <= max_price
            ]

        if filtered_crops.empty:

            st.warning(pt("no_match"))
            
        else:
            display_crops = filtered_crops.copy()

            display_crops["crop_name"] = display_crops["crop_name"
            ].apply(display_crop)
            display_crops["location"] = display_crops[    "location"
            ].apply(display_location)
            display_crops = display_crops.rename(
                columns={
                    "crop_name": pt("crop"),
                    "quantity": pt("available") + " " + pt("quantity"),
                    "unit": pt("unit"),
                    "location": pt("selling_location"),
                    "expected_price": pt("price_unit"),
                    "farmer_name": pt("farmer"),
                    "farmer_village": pt("village")
                }
            )

            st.dataframe(
                display_crops[
                    [
                        pt("crop"),
                        pt("available") + " " + pt("quantity"),
                        pt("unit"),
                        pt("selling_location"),
                        pt("price_unit"),
                        pt("farmer"),
                        pt("village")
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

            st.markdown(
                f'<div class="section-title">{pt("send_request")}</div>',
                unsafe_allow_html=True
            )

            crop_choices = {
                (
                    f"{display_crop(row.crop_name)} | "
                    f"{row.quantity:g} {row.unit} available | "
                    f"₹{row.expected_price:g}/{row.unit} | "
                    f"{display_location(row.location)} | "
                    f"{pt('farmer')}: {display_farmer_name(row.farmer_name)} "
                    f"(Listing #{row.id})"
                ): int(row.id)
                for row in filtered_crops.itertuples(index=False)
            }

            with st.form(
                "buyer_purchase_request",
                clear_on_submit=True
            ):

                selected_listing = st.selectbox(
                    pt("choose_listing"),
                    list(crop_choices.keys())
                )

                st.info(
                  f"Buyer: {buyer['name']} | "
                  f"Phone: {buyer['phone']}"
)

                requested_quantity = st.number_input(
                    pt("requested_quantity"),
                    min_value=0.0,
                    step=1.0
                )

                send_request = st.form_submit_button(
                    pt("submit_request"),
                    use_container_width=True
                )

                if send_request:

                    chosen_crop_id = crop_choices[selected_listing]

                    selected_crop = filtered_crops[
                        filtered_crops["id"] == chosen_crop_id
                    ].iloc[0]

                    buyer_name = str(buyer['name']).strip()
                    clean_phone = str(buyer['phone']).strip()

                    if not buyer_name or not clean_phone:

                        st.error(pt("enter_details"))

                    elif (
                        not clean_phone.isdigit()
                        or not 7 <= len(clean_phone) <= 15
                    ):

                        st.error(pt("valid_phone"))

                    elif requested_quantity <= 0:

                        st.error(pt("positive_quantity"))

                    elif requested_quantity > float(selected_crop["quantity"]):

                        st.error(
                            f"{pt('insufficient_quantity')} "
                            f"{selected_crop['quantity']:g} "
                            f"{selected_crop['unit']}."
                        )

                    else:

                        conn = get_connection()

                        conn.execute(
                            """
                            INSERT INTO purchase_requests
                            (
                                crop_id,
                                buyer_name,
                                buyer_phone,
                                requested_quantity
                            )
                            VALUES (?, ?, ?, ?)
                            """,
                            (
                                chosen_crop_id,
                                buyer_name.strip(),
                                clean_phone,
                                requested_quantity
                            )
                        )

                        conn.commit()
                        conn.close()

                        st.success(pt("request_success"))

    st.markdown(
        f'<div class="section-title">{pt("how_works")}</div>',
        unsafe_allow_html=True
    )

    st.info(pt("how_text"))

    if st.button(
        pt("back"),
        key="buyer_back_home"
    ):
        navigate_to("🏠 Home")
        st.rerun()

    st.html(f"""
    <div class="footer">
        Smart Farm Market 🌾
        <br><br>
        {pt("footer")}
    </div>
    """)

# ==========================================
# 9. MARKET INTELLIGENCE
# ==========================================

elif page == "📊 Market Intelligence":

    st.markdown(
        '<div class="main-title">Market Intelligence 📊</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Analyse crop listings, compare prices and explore agricultural opportunities.</div>',
        unsafe_allow_html=True
    )

    st.write("")

    conn = get_connection()

    market_data = pd.read_sql_query(
        """
        SELECT
            crops.id AS listing_id,
            crops.crop_name,
            crops.quantity,
            crops.unit,
            crops.location,
            crops.expected_price,
            farmers.name AS farmer_name
            farmers.village
        FROM crops
        JOIN farmers
        ON crops.farmer_id = farmers.id
        WHERE crops.status = 'Available'
        ORDER BY crops.created_at DESC
        """,
        conn
    )

    conn.close()

    if market_data.empty:

        st.warning(
            "No crop listings available for market analysis. "
            "Register farmers and add crop listings first."
        )

    else:

        st.markdown(
            '<div class="section-title">Market Overview</div>',
            unsafe_allow_html=True
        )

        total_listings = len(market_data)
        total_farmers = market_data["farmer_name"].nunique()
        total_crop_types = market_data["crop_name"].nunique()
        total_locations = market_data["location"].nunique()

        col1, col2, col3, col4 = st.columns(4)

        col1.metric("Available Listings", total_listings)
        col2.metric("Registered Sellers", total_farmers)
        col3.metric("Crop Varieties", total_crop_types)
        col4.metric("Market Locations", total_locations)

        st.markdown(
            '<div class="section-title">Analyse Crop Prices</div>',
            unsafe_allow_html=True
        )

        filter1, filter2, filter3 = st.columns(3)

        with filter1:

            crop_options = (
                ["All Crops"]
                + sorted(market_data["crop_name"].unique().tolist())
            )

            selected_crop = st.selectbox(
                "Select Crop",
                crop_options,
                key="market_crop_filter"
            )

        with filter2:

            unit_options = (
                ["All Units"]
                + sorted(market_data["unit"].unique().tolist())
            )

            selected_unit = st.selectbox(
                "Select Quantity Unit",
                unit_options,
                key="market_unit_filter"
            )

        with filter3:

            location_options = (
                ["All Locations"]
                + sorted(market_data["location"].unique().tolist())
            )

            selected_market_location = st.selectbox(
                "Select Location",
                location_options,
                key="market_location_filter"
            )

        filtered_data = market_data.copy()

        if selected_crop != "All Crops":
            filtered_data = filtered_data[
                filtered_data["crop_name"] == selected_crop
            ]

        if selected_unit != "All Units":
            filtered_data = filtered_data[
                filtered_data["unit"] == selected_unit
            ]

        if selected_market_location != "All Locations":
            filtered_data = filtered_data[
                filtered_data["location"] == selected_market_location
            ]

        st.write("")

        if filtered_data.empty:

            st.warning("No listings match the selected filters.")

        else:

            st.markdown(
                '<div class="section-title">Price Statistics</div>',
                unsafe_allow_html=True
            )

            average_price = filtered_data["expected_price"].mean()
            highest_price = filtered_data["expected_price"].max()
            lowest_price = filtered_data["expected_price"].min()

            # Calculate listing value only when units are consistent.
            if selected_unit != "All Units":
                total_estimated_value = (
                    filtered_data["quantity"]
                    * filtered_data["expected_price"]
                ).sum()
                listing_value_text = f"₹{total_estimated_value:,.2f}"
            else:
                listing_value_text = "Select a unit"

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "Average Listed Price",
                f"₹{average_price:,.2f}"
            )

            col2.metric(
                "Highest Listed Price",
                f"₹{highest_price:,.2f}"
            )

            col3.metric(
                "Lowest Listed Price",
                f"₹{lowest_price:,.2f}"
            )

            col4.metric(
                "Estimated Listing Value",
                listing_value_text
            )

            st.caption(
                "Prices are farmer-submitted listing prices, not live market rates. "
                "For meaningful price comparisons, select a specific quantity unit."
            )

            st.markdown(
                '<div class="section-title">Crop-wise Price Comparison</div>',
                unsafe_allow_html=True
            )

            price_comparison = (
                filtered_data
                .groupby("crop_name")
                .agg(
                    Average_Price=("expected_price", "mean"),
                    Minimum_Price=("expected_price", "min"),
                    Maximum_Price=("expected_price", "max"),
                    Number_of_Listings=("listing_id", "count")
                )
                .reset_index()
            )

            price_comparison = price_comparison.rename(
                columns={
                    "crop_name": "Crop",
                    "Average_Price": "Average Price (₹)",
                    "Minimum_Price": "Minimum Price (₹)",
                    "Maximum_Price": "Maximum Price (₹)",
                    "Number_of_Listings": "Listings"
                }
            )

            if not price_comparison.empty:

                chart_data = price_comparison.set_index("Crop")[
                    "Average Price (₹)"
                ]

                st.bar_chart(
                    chart_data,
                    y_label="Average Listed Price (₹ per unit)"
                )

                st.dataframe(
                    price_comparison.round(2),
                    use_container_width=True,
                    hide_index=True
                )

            st.markdown(
                '<div class="section-title">Location-wise Analysis</div>',
                unsafe_allow_html=True
            )

            location_analysis = (
                filtered_data
                .groupby("location")
                .agg(
                    Total_Listings=("listing_id", "count"),
                    Average_Price=("expected_price", "mean"),
                    Total_Quantity=("quantity", "sum")
                )
                .reset_index()
            )

            location_analysis = location_analysis.rename(
                columns={
                    "location": "Market Location",
                    "Total_Listings": "Total Listings",
                    "Average_Price": "Average Listed Price (₹)",
                    "Total_Quantity": "Total Quantity"
                }
            )

            st.dataframe(
                location_analysis.round(2),
                use_container_width=True,
                hide_index=True
            )

            st.markdown(
                '<div class="section-title">Price Highlights</div>',
                unsafe_allow_html=True
            )

            highest_listing = filtered_data.loc[
                filtered_data["expected_price"].idxmax()
            ]

            lowest_listing = filtered_data.loc[
                filtered_data["expected_price"].idxmin()
            ]

            high_col, low_col = st.columns(2)

            with high_col:

                st.success("Highest Listed Price")

                st.markdown(
                    f"""
                    **Crop:** {highest_listing['crop_name']}

                    **Farmer:** {highest_listing['farmer_name']}

                    **Location:** {highest_listing['location']}

                    **Price:** ₹{highest_listing['expected_price']:,.2f}
                    """
                )

            with low_col:

                st.info("Lowest Listed Price")

                st.markdown(
                    f"""
                    **Crop:** {lowest_listing['crop_name']}

                    **Farmer:** {lowest_listing['farmer_name']}

                    **Location:** {lowest_listing['location']}

                    **Price:** ₹{lowest_listing['expected_price']:,.2f}
                    """
                )

            st.markdown(
                '<div class="section-title">Detailed Market Listings</div>',
                unsafe_allow_html=True
            )

            detailed_data = filtered_data.rename(
                columns={
                    "listing_id": "Listing ID",
                    "crop_name": "Crop",
                    "quantity": "Quantity",
                    "unit": "Unit",
                    "location": "Location",
                    "expected_price": "Expected Price (₹)",
                    "farmer_name": "Farmer",
                    "village": "Village"
                }
            )

            st.dataframe(
                detailed_data[
                    [
                        "Listing ID",
                        "Crop",
                        "Quantity",
                        "Unit",
                        "Expected Price (₹)",
                        "Location",
                        "Farmer",
                        "Village"
                    ]
                ],
                use_container_width=True,
                hide_index=True
            )

            csv_data = detailed_data.to_csv(
                index=False
            ).encode("utf-8")

            st.download_button(
                "⬇️ Download Market Report",
                data=csv_data,
                file_name="smart_farm_market_report.csv",
                mime="text/csv",
                use_container_width=True
            )

    st.write("")

    if st.button("← Back to Home", key="market_back_home"):
        navigate_to("🏠 Home")
        st.rerun()

    st.html("""
    <div class="footer">
        Smart Farm Market 🌾
        <br><br>
        Smart Decisions. Fair Prices. Better Farmer Lives.
    </div>
    """)


# ==========================================
# 10. PRICE ALERTS
# ==========================================

elif page == "🔔 Price Alerts":

    st.markdown(
        '<div class="main-title">Price Alerts 🔔</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Track crop prices and identify listings that match your target price.</div>',
        unsafe_allow_html=True
    )

    st.write("")

    conn = get_connection()

    crop_units = conn.execute("""
        SELECT DISTINCT crop_name, unit
        FROM crops
        WHERE status = 'Available'
        ORDER BY crop_name, unit
    """).fetchall()

    conn.close()

    st.markdown(
        '<div class="section-title">Create a New Price Alert</div>',
        unsafe_allow_html=True
    )

    if not crop_units:

        st.info(
            "No available crop listings yet. "
            "Register a farmer and add a crop listing first."
        )

    else:

        crop_choices = {
            f"{row['crop_name']} ({row['unit']})":
            (row['crop_name'], row['unit'])
            for row in crop_units
        }

        with st.form("create_price_alert", clear_on_submit=True):

            selected_crop = st.selectbox(
                "Select Crop",
                list(crop_choices.keys())
            )

            target_price = st.number_input(
                "Your Target Price (₹ per selected unit)",
                min_value=0.01,
                value=100.0,
                step=1.0
            )

            condition = st.selectbox(
                "Alert Condition",
                [
                    "At or below target price",
                    "At or above target price"
                ]
            )

            save_alert = st.form_submit_button(
                "🔔 Save Price Alert",
                use_container_width=True
            )

            if save_alert:

                crop_name, unit = crop_choices[selected_crop]

                conn = get_connection()

                conn.execute(
                    """
                    INSERT INTO price_alerts
                    (crop_name, unit, target_price, condition)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        crop_name,
                        unit,
                        target_price,
                        condition
                    )
                )

                conn.commit()
                conn.close()

                st.success("Your price alert has been saved!")
                st.rerun()

    st.divider()

    st.markdown(
        '<div class="section-title">Your Saved Price Alerts</div>',
        unsafe_allow_html=True
    )

    conn = get_connection()

    alerts = pd.read_sql_query(
        """
        SELECT
            id,
            crop_name,
            unit,
            target_price,
            condition,
            created_at
        FROM price_alerts
        ORDER BY id DESC
        """,
        conn
    )

    conn.close()

    if alerts.empty:

        st.info("You haven't created any price alerts yet.")

    else:

        st.metric("Total Saved Alerts", len(alerts))

        for _, alert in alerts.iterrows():

            with st.container(border=True):

                st.subheader(
                    f"🌾 {alert['crop_name']} ({alert['unit']})"
                )

                col1, col2 = st.columns(2)

                with col1:

                    st.metric(
                        "Target Price",
                        f"₹{alert['target_price']:,.2f} / {alert['unit']}"
                    )

                with col2:

                    st.write("**Condition**")
                    st.write(alert["condition"])

                conn = get_connection()

                matching_listings = pd.read_sql_query(
                    """
                    SELECT
                        crops.id AS 'Listing ID',
                        farmers.name AS 'Farmer',
                        crops.crop_name AS 'Crop',
                        crops.quantity AS 'Quantity',
                        crops.unit AS 'Unit',
                        crops.location AS 'Location',
                        crops.expected_price AS 'Price (₹)'
                    FROM crops
                    JOIN farmers
                    ON crops.farmer_id = farmers.id
                    WHERE LOWER(crops.crop_name) = LOWER(?)
                    AND crops.unit = ?
                    AND crops.status = 'Available'
                    ORDER BY crops.expected_price ASC
                    """,
                    conn,
                    params=(
                        alert["crop_name"],
                        alert["unit"]
                    )
                )

                conn.close()

                if alert["condition"] == "At or below target price":

                    reached = matching_listings[
                        matching_listings["Price (₹)"]
                        <= alert["target_price"]
                    ]

                else:

                    reached = matching_listings[
                        matching_listings["Price (₹)"]
                        >= alert["target_price"]
                    ]

                if not matching_listings.empty:

                    if not reached.empty:

                        st.success(
                            f"🎯 Target reached! "
                            f"{len(reached)} listing(s) match your alert."
                        )

                        st.dataframe(
                            reached,
                            use_container_width=True,
                            hide_index=True
                        )

                    else:

                        st.warning(
                            "Your target price has not been reached yet."
                        )

                        current_price = (
                            matching_listings["Price (₹)"].min()
                            if alert["condition"] == "At or below target price"
                            else matching_listings["Price (₹)"].max()
                        )

                        st.write(
                            f"Closest relevant listed price: "
                            f"₹{current_price:,.2f} / {alert['unit']}"
                        )

                else:

                    st.info(
                        "No active listings are currently available "
                        "for this crop and unit."
                    )

        st.divider()

        st.markdown("### 🗑️ Manage Price Alerts")

        alert_choices = {
            (
                f"{row['crop_name']} | "
                f"₹{row['target_price']:,.2f}/{row['unit']} | "
                f"{row['condition']} | "
                f"Alert #{row['id']}"
            ): int(row["id"])
            for _, row in alerts.iterrows()
        }

        selected_alert = st.selectbox(
            "Select an alert to delete",
            list(alert_choices.keys())
        )

        if st.button(
            "Delete Selected Alert",
            key="delete_price_alert"
        ):

            conn = get_connection()

            conn.execute(
                "DELETE FROM price_alerts WHERE id = ?",
                (alert_choices[selected_alert],)
            )

            conn.commit()
            conn.close()

            st.success("Price alert deleted successfully!")
            st.rerun()

    st.caption(
        "Price alerts compare saved target prices against current "
        "available farmer listings. They do not send SMS or push notifications."
    )

    if st.button(
        "← Back to Home",
        key="price_alert_back_home"
    ):
        navigate_to("🏠 Home")
        st.rerun()

    st.html("""
    <div class="footer">
        Smart Farm Market 🌾
        <br><br>
        Smart Decisions. Fair Prices. Better Farmer Lives.
    </div>
    """)

# ==========================================
# 11. TRANSPORT CALCULATOR
# ==========================================

elif page == "🚚 Transport Calculator":

    st.markdown(
        f'<div class="main-title">{tr("Transport Cost Calculator")} 🚚</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="subtitle">{tr("Estimate transportation expenses and calculate the amount remaining after transport costs.")}</div>',
        unsafe_allow_html=True
    )

    st.info(
        tr("Enter your own distance and transport rate. The default rate is only an example, not a market quotation.")
    )

    st.markdown(f"### 📦 {tr('Crop Details')}")

    col1, col2 = st.columns(2)
    with col1:

        crop_quantity = st.number_input(
            "Crop quantity (kg)",
            min_value=0.0,
            value=100.0,
            step=10.0
        )

    with col2:

        crop_price = st.number_input(
            "Expected selling price per kg (₹)",
            min_value=0.0,
            value=30.0,
            step=1.0
        )

    st.markdown("### 🚛 Transport Details")

    col3, col4 = st.columns(2)

    with col3:

        distance = st.number_input(
            "Distance (km)",
            min_value=0.0,
            value=20.0,
            step=1.0
        )

    with col4:

        transport_rate = st.number_input(
            "Transport cost per km (₹)",
            min_value=0.0,
            value=20.0,
            step=1.0
        )

    trip_type = st.radio(
        "Journey type",
        ["One-way", "Round trip"],
        horizontal=True
    )

    distance_multiplier = 2 if trip_type == "Round trip" else 1

    total_distance = distance * distance_multiplier
    transport_cost = total_distance * transport_rate
    gross_value = crop_quantity * crop_price
    net_amount = gross_value - transport_cost

    cost_per_kg = (
        transport_cost / crop_quantity
        if crop_quantity > 0
        else 0
    )

    st.divider()

    st.markdown("### 📊 Transportation Summary")

    col5, col6, col7 = st.columns(3)

    col5.metric(
        "Total Travel Distance",
        f"{total_distance:.1f} km"
    )

    col6.metric(
        "Transport Cost",
        f"₹{transport_cost:,.2f}"
    )

    col7.metric(
        "Transport Cost per kg",
        f"₹{cost_per_kg:,.2f}"
    )

    st.divider()

    st.markdown("### 💰 Estimated Financial Summary")

    col8, col9, col10 = st.columns(3)

    col8.metric(
        "Expected Crop Value",
        f"₹{gross_value:,.2f}"
    )

    col9.metric(
        "Transport Expense",
        f"₹{transport_cost:,.2f}"
    )

    col10.metric(
        "Estimated Amount After Transport",
        f"₹{net_amount:,.2f}"
    )

    if net_amount > 0:

        st.success(
            f"After estimated transport expenses, "
            f"₹{net_amount:,.2f} remains."
        )

    elif net_amount < 0:

        st.warning(
            "Transport expenses are higher than the expected "
            "crop value. Consider checking your transport rate "
            "or selling price."
        )

    else:

        st.info(
            "Your expected crop value equals your transport cost."
        )

    st.caption(
        "Note: This is an estimate. It excludes loading, unloading, "
        "packaging, taxes, and other additional expenses."
    )

    if st.button(
        "← Back to Home",
        key="transport_back_home"
    ):
        navigate_to("🏠 Home")
        st.rerun()

    st.html("""
    <div class="footer">
        Smart Farm Market 🌾
        <br><br>
        Smart Decisions. Fair Prices. Better Farmer Lives.
    </div>
    """)


# ==========================================
# 12. BAGS & PACKAGING
# ==========================================

elif page == "🛍️ Bags & Packaging":

    st.markdown(
        '<div class="main-title">Bags & Packaging 🛍️</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Choose suitable packaging and estimate your harvest packaging expenses.</div>',
        unsafe_allow_html=True
    )

    st.write("")

    bag_options = {
        "Jute Bags": {
            "capacity": 50,
            "price": 35,
            "description": "Reusable and breathable packaging for grains and pulses."
        },
        "HDPE Bags": {
            "capacity": 50,
            "price": 18,
            "description": "Lightweight packaging with moisture resistance."
        },
        "PP Woven Bags": {
            "capacity": 50,
            "price": 22,
            "description": "Durable packaging for agricultural produce."
        },
        "Mesh Bags": {
            "capacity": 25,
            "price": 15,
            "description": "Ventilated packaging for onions and selected vegetables."
        },
        "Small Produce Bags": {
            "capacity": 5,
            "price": 5,
            "description": "Smaller packaging for retail produce."
        }
    }

    st.markdown(
        '<div class="section-title">Available Packaging Options</div>',
        unsafe_allow_html=True
    )

    cols = st.columns(3)

    for index, (bag, details) in enumerate(bag_options.items()):

        with cols[index % 3]:

            with st.container(border=True):

                st.subheader(f"🛍️ {bag}")
                st.write(details["description"])

                st.metric(
                    "Capacity",
                    f'{details["capacity"]} kg'
                )

                st.metric(
                    "Estimated Price",
                    f'₹{details["price"]} / bag'
                )

    st.divider()

    st.markdown(
        '<div class="section-title">Packaging Cost Calculator</div>',
        unsafe_allow_html=True
    )

    col1, col2 = st.columns(2)

    with col1:

        selected_bag = st.selectbox(
            "Select Packaging Type",
            list(bag_options.keys()),
            key="selected_packaging"
        )

        crop_quantity = st.number_input(
            "Total Crop Quantity (kg)",
            min_value=1.0,
            value=100.0,
            step=10.0,
            key="pack_crop_quantity"
        )

    with col2:

        bag_capacity = st.number_input(
            "Capacity of Each Bag (kg)",
            min_value=1.0,
            value=float(bag_options[selected_bag]["capacity"]),
            step=1.0,
            key=f"capacity_{selected_bag}"
        )

        bag_price = st.number_input(
            "Price Per Bag (₹)",
            min_value=0.0,
            value=float(bag_options[selected_bag]["price"]),
            step=1.0,
            key=f"price_{selected_bag}"
        )

    bags_needed = math.ceil(crop_quantity / bag_capacity)

    total_packaging_cost = bags_needed * bag_price

    unused_capacity = (
        bags_needed * bag_capacity
    ) - crop_quantity

    st.divider()

    st.markdown(
        '<div class="section-title">Your Packaging Estimate</div>',
        unsafe_allow_html=True
    )

    metric1, metric2, metric3 = st.columns(3)

    metric1.metric("Bags Required", bags_needed)

    metric2.metric(
        "Total Packaging Cost",
        f"₹{total_packaging_cost:,.2f}"
    )

    metric3.metric(
        "Unused Capacity",
        f"{unused_capacity:,.2f} kg"
    )

    st.success(
        f"You need {bags_needed} {selected_bag} "
        f"to package {crop_quantity:,.2f} kg of crops."
    )

    st.caption(
        "Prices shown are illustrative estimates. "
        "Enter your local supplier's prices for a more accurate calculation."
    )

    st.divider()

    st.markdown(
        '<div class="section-title">Packaging Guide</div>',
        unsafe_allow_html=True
    )

    st.markdown("""
    - **Jute Bags:** Suitable for grains and pulses.
    - **HDPE Bags:** Lightweight and moisture-resistant.
    - **PP Woven Bags:** Useful for bulk agricultural produce.
    - **Mesh Bags:** Suitable for onions and selected vegetables.
    - **Small Produce Bags:** Useful for retail packaging.
    """)

    if st.button(
        "← Back to Home",
        key="packaging_back_home"
    ):
        navigate_to("🏠 Home")
        st.rerun()

    st.html("""
    <div class="footer">
        Smart Farm Market 🌾
        <br><br>
        Smart Decisions. Fair Prices. Better Farmer Lives.
    </div>
    """)


# ==========================================
# 13. ADMIN DASHBOARD
# ==========================================

elif page == "⚙️ Admin Dashboard":

    st.markdown(
        '<div class="main-title">Admin Dashboard ⚙️</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="subtitle">Monitor farmers, crop listings, purchase requests and marketplace activity.</div>',
        unsafe_allow_html=True
    )

    conn = get_connection()

    farmers = pd.read_sql_query(
        "SELECT * FROM farmers ORDER BY id DESC",
        conn
    )

    crops = pd.read_sql_query(
        """
        SELECT
            crops.id AS 'Listing ID',
            farmers.name AS 'Farmer',
            crops.crop_name AS 'Crop',
            crops.quantity AS 'Quantity',
            crops.unit AS 'Unit',
            crops.location AS 'Location',
            crops.expected_price AS 'Expected Price (₹)',
            crops.status AS 'Status'
        FROM crops
        JOIN farmers ON crops.farmer_id = farmers.id
        ORDER BY crops.id DESC
        """,
        conn
    )

    requests = pd.read_sql_query(
        """
        SELECT
            purchase_requests.id AS 'Request ID',
            purchase_requests.buyer_name AS 'Buyer',
            purchase_requests.buyer_phone AS 'Buyer Contact',
            crops.crop_name AS 'Crop',
            purchase_requests.requested_quantity AS 'Requested Quantity',
            crops.unit AS 'Unit',
            farmers.name AS 'Farmer',
            purchase_requests.status AS 'Status',
            purchase_requests.created_at AS 'Date'
        FROM purchase_requests
        JOIN crops
            ON purchase_requests.crop_id = crops.id
        JOIN farmers
            ON crops.farmer_id = farmers.id
        ORDER BY purchase_requests.id DESC
        """,
        conn
    )

    alerts = pd.read_sql_query(
        "SELECT * FROM price_alerts ORDER BY id DESC",
        conn
    )

    conn.close()

    st.markdown("### 📊 Platform Overview")

    total_farmers = len(farmers)
    total_crops = len(crops)

    available_crops = (
        len(crops[crops["Status"] == "Available"])
        if not crops.empty else 0
    )

    total_requests = len(requests)

       
    pending_requests = (
        len(requests[requests["Status"] == "Pending"])
        if not requests.empty else 0
    )

    accepted_requests = (
        len(requests[requests["Status"] == "Accepted"])
        if not requests.empty else 0
    )

    rejected_requests = (
        len(requests[requests["Status"] == "Rejected"])
        if not requests.empty else 0
    )

    completed_requests = (
        len(requests[requests["Status"] == "Completed"])
        if not requests.empty else 0
    )

    total_alerts = len(alerts)

    col1, col2, col3 = st.columns(3)

    col1.metric("👨‍🌾 Registered Farmers", total_farmers)
    col2.metric("🌾 Total Crop Listings", total_crops)
    col3.metric("🟢 Available Listings", available_crops)

    
    col4, col5, col6 = st.columns(3)

    col4.metric("🛒 Total Requests", total_requests)
    col5.metric("🔔 Price Alerts", total_alerts)
    col6.metric("⏳ Pending Requests", pending_requests)

    st.markdown("### 📋 Purchase Request Status Overview")

    status_col1, status_col2, status_col3, status_col4 = st.columns(4)

    status_col1.metric(
        "⏳ Pending",
        pending_requests
    )

    status_col2.metric(
        "✅ Accepted",
        accepted_requests
    )

    status_col3.metric(
        "❌ Rejected",
        rejected_requests
    )

    status_col4.metric(
        "🎉 Completed",
        completed_requests
    )

    st.divider()

    tab1, tab2, tab3, tab4 = st.tabs([
        "👨‍🌾 Farmers",
        "🌾 Crop Listings",
        "🛒 Purchase Requests",
        "🔔 Price Alerts"
    ])

    # --------------------------------------
    # FARMER MANAGEMENT
    # --------------------------------------
    with tab1:

        st.subheader("Registered Farmers")

        if farmers.empty:

            st.info("No farmers registered yet.")

        else:

            st.dataframe(
                farmers,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "⬇️ Download Farmer Records",
                farmers.to_csv(index=False).encode("utf-8"),
                file_name="farmer_records.csv",
                mime="text/csv",
                key="download_farmers"
            )

        # --------------------------------------
        # FARMER ACCOUNT APPROVAL
        # --------------------------------------

        st.divider()

        st.subheader("⏳ Farmer Account Approvals")

        conn = get_connection()

        pending_farmers = pd.read_sql_query(
            """
            SELECT id, name, phone, village, account_status
            FROM farmers
            WHERE account_status = 'Pending'
            ORDER BY id DESC
            """,
            conn
        )

        conn.close()

        if pending_farmers.empty:

            st.success("No pending farmer registrations.")

        else:

            st.write("The following farmers are waiting for approval:")

            st.dataframe(
                pending_farmers,
                use_container_width=True,
                hide_index=True
            )

            farmer_options = pending_farmers["id"].tolist()

            selected_farmer_id = st.selectbox(
                "Select a farmer to review",
                farmer_options,
                format_func=lambda farmer_id: (
                    f"{pending_farmers.loc[pending_farmers['id'] == farmer_id, 'name'].iloc[0]} "
                    f"(ID: {farmer_id})"
                ),
                key="pending_farmer_selection"
            )

            col1, col2 = st.columns(2)

            with col1:

                if st.button(
                    "✅ Approve Farmer",
                    use_container_width=True,
                    key="approve_farmer"
                ):

                    conn = get_connection()

                    conn.execute(
                        """
                        UPDATE farmers
                        SET account_status = 'Approved'
                        WHERE id = ?
                        AND account_status = 'Pending'
                        """,
                        (selected_farmer_id,)
                    )

                    conn.commit()
                    conn.close()

                    st.success("Farmer account approved!")
                    st.rerun()

            with col2:

                if st.button(
                    "❌ Reject Farmer",
                    use_container_width=True,
                    key="reject_farmer"
                ):

                    conn = get_connection()

                    conn.execute(
                        """
                        UPDATE farmers
                        SET account_status = 'Rejected'
                        WHERE id = ?
                        AND account_status = 'Pending'
                        """,
                        (selected_farmer_id,)
                    )

                    conn.commit()
                    conn.close()

                    st.warning("Farmer registration rejected.")
                    st.rerun()

    # --------------------------------------
    # CROP MANAGEMENT
    # --------------------------------------

    with tab2:

        st.subheader("All Crop Listings")

        if crops.empty:

            st.info("No crop listings available.")

        else:

            st.dataframe(
                crops,
                use_container_width=True,
                hide_index=True
            )

            st.download_button(
                "⬇️ Download Crop Records",
                crops.to_csv(index=False).encode("utf-8"),
                file_name="crop_records.csv",
                mime="text/csv",
                key="download_crops"
            )

            st.markdown("### Update Listing Status")

            listing_ids = crops["Listing ID"].tolist()

            selected_listing = st.selectbox(
                "Select Listing ID",
                listing_ids,
                key="admin_listing_id"
            )

            new_status = st.selectbox(
                "Choose New Status",
                ["Available", "Sold", "Unavailable"],
                key="admin_listing_status"
            )

            if st.button(
                "Update Crop Listing",
                key="update_admin_crop"
            ):

                conn = get_connection()

                conn.execute(
                    """
                    UPDATE crops
                    SET status = ?
                    WHERE id = ?
                    """,
                    (new_status, int(selected_listing))
                )

                conn.commit()
                conn.close()

                st.success("Crop listing status updated!")
                st.rerun()

    
    # --------------------------------------
    # PURCHASE REQUEST MANAGEMENT
    # --------------------------------------

    with tab3:

        st.subheader("Buyer Purchase Requests")

        if requests.empty:

            st.info("No purchase requests received yet.")

        else:

            st.dataframe(
                requests,
                use_container_width=True,
                hide_index=True
            )

            st.markdown("### Manage Purchase Requests")

            request_ids = requests["Request ID"].tolist()

            selected_request = st.selectbox(
                "Select Request ID",
                request_ids,
                key="admin_request_id"
            )

            request_status = st.selectbox(
                "Update Request Status",
                ["Pending", "Accepted", "Rejected", "Completed"],
                key="admin_request_status"
            )

            if st.button(
                "Update Request",
                key="update_admin_request"
            ):

                conn = get_connection()

                # Get current request status and farmer ID
                request_details = conn.execute(
                    """
                    SELECT
                        purchase_requests.status,
                        crops.farmer_id
                    FROM purchase_requests
                    JOIN crops
                        ON purchase_requests.crop_id = crops.id
                    WHERE purchase_requests.id = ?
                    """,
                    (int(selected_request),)
                ).fetchone()

                if request_details is None:

                    st.error("Purchase request not found.")

                else:

                    old_status = request_details[0]
                    farmer_id = request_details[1]

                    if old_status == request_status:

                        st.info("This request already has that status.")

                    else:

                        # Update purchase request status
                        conn.execute(
                            """
                            UPDATE purchase_requests
                            SET status = ?
                            WHERE id = ?
                            """,
                            (request_status, int(selected_request))
                        )

                        # Create notification for the farmer
                        conn.execute(
                            """
                            INSERT INTO farmer_notifications
                            (
                                farmer_id,
                                purchase_request_id,
                                status,
                                is_read
                            )
                            VALUES (?, ?, ?, 0)
                            """,
                            (
                                farmer_id,
                                int(selected_request),
                                request_status
                            )
                        )

                        conn.commit()

                        st.success(
                            "Purchase request updated! "
                            "Farmer notification created."
                        )

                conn.close()
                st.rerun()

            st.download_button(
                "⬇️ Download Purchase Requests",
                requests.to_csv(index=False).encode("utf-8"),
                file_name="purchase_requests.csv",
                mime="text/csv",
                key="download_requests"
            )


    # --------------------------------------
    # PRICE ALERT MANAGEMENT
    # --------------------------------------

    with tab4:

        st.subheader("Saved Price Alerts")

        if alerts.empty:

            st.info("No price alerts have been created.")

        else:

            st.dataframe(
                alerts,
                use_container_width=True,
                hide_index=True
            )

            st.metric("Total Price Alerts", len(alerts))

    st.divider()

    # --------------------------------------
    # PURCHASE REQUEST STATUS CHART
    # --------------------------------------

    st.markdown("### 📊 Purchase Request Status Distribution")

    if not requests.empty:

        import plotly.express as px

        status_summary = (
            requests["Status"]
            .value_counts()
            .reindex(
                ["Pending", "Accepted", "Rejected", "Completed"],
                fill_value=0
            )
            .reset_index()
        )

        status_summary.columns = ["Status", "Count"]

        fig = px.pie(
            status_summary,
            names="Status",
            values="Count",
            hole=0.4,
            title="Purchase Request Status"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    else:

        st.info("No purchase requests available for chart.")

    st.markdown("### 📈 Marketplace Summary")

    if not crops.empty:

        crop_summary = (
            crops.groupby("Crop")
            .agg(
                Total_Listings=("Listing ID", "count"),
                Average_Price=("Expected Price (₹)", "mean")
            )
            .reset_index()
        )

        crop_summary = crop_summary.rename(
            columns={
                "Total_Listings": "Total Listings",
                "Average_Price": "Average Price (₹)"
            }
        )

        st.bar_chart(
            crop_summary.set_index("Crop")["Total Listings"]
        )

        st.dataframe(
            crop_summary.round(2),
            use_container_width=True,
            hide_index=True
        )

    else:

        st.info(
            "Marketplace statistics will appear after crop listings are added."
        )

    st.caption(
        "Admin controls in this demonstration are not protected by "
        "authentication. Add administrator login and access controls "
        "before deploying with real user data."
    )

    if st.button(
        "← Back to Home",
        key="admin_back_home"
    ):
        navigate_to("🏠 Home")
        st.rerun()

    st.html("""
    <div class="footer">
        Smart Farm Market 🌾
        <br><br>
        Smart Decisions. Fair Prices. Better Farmer Lives.
    </div>
    """
            )