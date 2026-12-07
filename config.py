"""
AnkiBiotic - Configuration & State Management
Multiple themes, dynamic settings, and persistent options.
"""

import os
import json
import shutil
from typing import Any, Dict

# Day / Light Mode Themes (☀️ الوضع النهاري - متناسقة ومريحة للعين)
LIGHT_THEMES = {
    # ── الأنماط الطبية والسريرية ──
    "surgical_blue": "🏥 أزرق جراحي (Surgical Blue)",
    "stethoscope_teal": "⚕️ تركواز سريري (Clinical Teal)",
    "scrub_green": "🥼 أخضر السكرابز (Medical Scrubs)",
    "nordic_slate": "📋 ملف المريض (Clinical Slate)",
    # ── الأنماط الدافئة والمريحة للقراءة ──
    "latte_cream": "☕ لاتيه كريمي (Latte Cream)",
    "golden_parchment": "📜 ورق أندلسي (Parchment Paper)",
    "desert_sand": "🏜️ رمال صحراوية (Desert Sand)",
    "citrus_dawn": "🍊 إشراقة الصباح (Citrus Dawn)",
    # ── الأنماط الباردة والمنعشة ──
    "arctic_frost": "❄️ صقيع قطبي (Arctic Frost)",
    "ocean_breeze": "⛵ نسيم البحر (Ocean Breeze)",
    "light": "☀️ ناصع كلاسيكي (Pure Classic)",
    # ── الأنماط الطبيعية والزهرية ──
    "mint_meadow": "🌿 نعناع هادئ (Fresh Mint)",
    "matcha_tea": "🍵 ماتشا يابانية (Matcha Serenity)",
    "rose_petal": "🌸 بتلات الورد (Soft Rose)",
    "lavender_mist": "💜 رذاذ اللافندر (Lavender Mist)",
    "lilac_blossom": "🌺 زهر الليلك (Lilac Blossom)",
}

# Night / Dark Mode Themes (🌙 الوضع الليلي - هادئة ومانعة لإجهاد العين)
DARK_THEMES = {
    # ── الهوية الرسمية الجديدة لـ AnkiBiotic ──
    "sapphire_platinum": "💎 ياقوت وبلاتينيوم (Sapphire Platinum)",
    # ── الأنماط الطبية والمخبرية الليلية ──
    "ecg_pulse": "💓 نبضات القلب (ECG Monitor)",
    "cyber_emerald": "⚡ زمردي مخبري (Clinical Emerald)",
    "ocean_deep": "🌊 أعماق المحيط (Deep Ocean)",
    # ── الأنماط الدافئة والقهوة ──
    "coffee_mocha": "☕ قهوة موكا (Coffee Mocha)",
    "amber_glow": "🕯️ توهج العنبر (Warm Amber)",
    "sandstorm": "🏜️ عاصفة دافئة (Sahara Night)",
    "sunset_rose": "🌅 غروب مخملي (Sunset Rose)",
    # ── الأنماط الكلاسيكية والفلكية ──
    "oled_black": "🖤 سواد تام (OLED True Black)",
    "dark": "🌙 داكن كلاسيكي (Dark Classic)",
    "midnight_blue": "🌃 أزرق منتصف الليل (Midnight Navy)",
    "nebula_cosmic": "🌌 سديم كوني (Cosmic Nebula)",
    # ── الأنماط الفاخرة والطبيعية ──
    "forest_green": "🌲 غابة خضراء (Forest Green)",
    "royal_purple": "👑 أرجواني ملكي (Royal Purple)",
    "crimson_velvet": "🍷 مخمل ياقوتي (Crimson Velvet)",
    "cherry_blossom": "🌸 ساكورا ليلية (Night Sakura)",
    "dracula_vamp": "🧛 دراكولا المتناسق (Dracula Classic)",
    "synthwave_neon": "🌆 سينثويف نيون (Synthwave 80s)",
}

# Combined dictionary for backward compatibility
THEMES = {**LIGHT_THEMES, **DARK_THEMES}

THEME_PALETTES: Dict[str, Dict[str, str]] = {
    # ── Day Modes (☀️ الوضع النهاري) ──
    "surgical_blue": {
        "bg": "#edf5fb", "card_bg": "#ffffff", "card_inset": "#e2eff8",
        "border": "#bdd8eb", "fg": "#102a3d", "fg_muted": "#4d6c82",
        "accent": "#0284c7", "accent_hover": "#0369a1", "gold": "#f59e0b"
    },
    "stethoscope_teal": {
        "bg": "#edf9f7", "card_bg": "#ffffff", "card_inset": "#dcf3ef",
        "border": "#b3e5dd", "fg": "#0c3630", "fg_muted": "#3d756d",
        "accent": "#0d9488", "accent_hover": "#0f766e", "gold": "#f59e0b"
    },
    "scrub_green": {
        "bg": "#edf6f3", "card_bg": "#ffffff", "card_inset": "#dff2eb",
        "border": "#b2dcce", "fg": "#113527", "fg_muted": "#43725f",
        "accent": "#10b981", "accent_hover": "#059669", "gold": "#f59e0b"
    },
    "nordic_slate": {
        "bg": "#f0f3f6", "card_bg": "#ffffff", "card_inset": "#e4eaef",
        "border": "#c4d1dc", "fg": "#1a2530", "fg_muted": "#54687a",
        "accent": "#3b82f6", "accent_hover": "#2563eb", "gold": "#f59e0b"
    },
    "latte_cream": {
        "bg": "#faf5ee", "card_bg": "#ffffff", "card_inset": "#f3ebdf",
        "border": "#dfd2c0", "fg": "#362618", "fg_muted": "#826b58",
        "accent": "#a06c3f", "accent_hover": "#885428", "gold": "#d97706"
    },
    "golden_parchment": {
        "bg": "#faf4e8", "card_bg": "#fffdf9", "card_inset": "#f2e8d3",
        "border": "#d8c59e", "fg": "#342814", "fg_muted": "#7d6844",
        "accent": "#b45309", "accent_hover": "#92400e", "gold": "#d97706"
    },
    "desert_sand": {
        "bg": "#f7f2ea", "card_bg": "#ffffff", "card_inset": "#ede4d4",
        "border": "#d6c3a6", "fg": "#342614", "fg_muted": "#806846",
        "accent": "#b87c32", "accent_hover": "#9c6320", "gold": "#d97706"
    },
    "citrus_dawn": {
        "bg": "#fdf6ed", "card_bg": "#ffffff", "card_inset": "#faebda",
        "border": "#f0ceaa", "fg": "#381e08", "fg_muted": "#8a5a2e",
        "accent": "#ea580c", "accent_hover": "#c2410c", "gold": "#f59e0b"
    },
    "arctic_frost": {
        "bg": "#f0f6fa", "card_bg": "#ffffff", "card_inset": "#e2edf6",
        "border": "#bdd3e6", "fg": "#13263b", "fg_muted": "#4f6d8c",
        "accent": "#0284c7", "accent_hover": "#0369a1", "gold": "#f59e0b"
    },
    "ocean_breeze": {
        "bg": "#edf7f9", "card_bg": "#ffffff", "card_inset": "#ddf0f4",
        "border": "#b2dde6", "fg": "#0d2c33", "fg_muted": "#46747e",
        "accent": "#0891b2", "accent_hover": "#0e7490", "gold": "#f59e0b"
    },
    "light": {
        "bg": "#f5ede4", "card_bg": "#ffffff", "card_inset": "#f0e6d6",
        "border": "#d8c4a8", "fg": "#2d1e12", "fg_muted": "#7a5c40",
        "accent": "#9b6b3a", "accent_hover": "#b8834c", "gold": "#c07828"
    },
    "mint_meadow": {
        "bg": "#eef6f1", "card_bg": "#ffffff", "card_inset": "#e2efe6",
        "border": "#bcd8c6", "fg": "#163324", "fg_muted": "#4e7760",
        "accent": "#16a34a", "accent_hover": "#15803d", "gold": "#f59e0b"
    },
    "matcha_tea": {
        "bg": "#f2f6ee", "card_bg": "#ffffff", "card_inset": "#e6eee0",
        "border": "#c6d8bc", "fg": "#1b3014", "fg_muted": "#526e48",
        "accent": "#65a30d", "accent_hover": "#4d7c0f", "gold": "#d97706"
    },
    "rose_petal": {
        "bg": "#faf0f2", "card_bg": "#ffffff", "card_inset": "#f4e2e6",
        "border": "#e4bfc8", "fg": "#3a1922", "fg_muted": "#885060",
        "accent": "#e11d48", "accent_hover": "#be123c", "gold": "#f59e0b"
    },
    "lavender_mist": {
        "bg": "#f4f1fa", "card_bg": "#ffffff", "card_inset": "#eae4f4",
        "border": "#cfc3e6", "fg": "#261b38", "fg_muted": "#6b5686",
        "accent": "#7c3aed", "accent_hover": "#6d28d9", "gold": "#f59e0b"
    },
    "lilac_blossom": {
        "bg": "#f8f4fb", "card_bg": "#ffffff", "card_inset": "#f0e6f6",
        "border": "#d9c0e6", "fg": "#2e1438", "fg_muted": "#70487d",
        "accent": "#9333ea", "accent_hover": "#7e22ce", "gold": "#f59e0b"
    },

    # ── Night Modes (🌙 الوضع الليلي) ──
    "sapphire_platinum": {
        "bg": "#050b1a", "card_bg": "#0b1324", "card_inset": "#131b2e",
        "border": "#253656", "fg": "#f5efe6", "fg_muted": "#98a7bc",
        "accent": "#3b6fd4", "accent_hover": "#6094f5", "gold": "#dce6f5"
    },
    "ecg_pulse": {
        "bg": "#060b0e", "card_bg": "#0c151c", "card_inset": "#131f29",
        "border": "#1d3242", "fg": "#e6f4f8", "fg_muted": "#6b94a8",
        "accent": "#10b981", "accent_hover": "#34d399", "gold": "#f59e0b"
    },
    "cyber_emerald": {
        "bg": "#0a120f", "card_bg": "#101c18", "card_inset": "#172922",
        "border": "#224036", "fg": "#e2f9ef", "fg_muted": "#74a896",
        "accent": "#059669", "accent_hover": "#10b981", "gold": "#fbbf24"
    },
    "ocean_deep": {
        "bg": "#08121c", "card_bg": "#0e1c2b", "card_inset": "#14273c",
        "border": "#1d3a58", "fg": "#dbeafe", "fg_muted": "#7898bf",
        "accent": "#0284c7", "accent_hover": "#38bdf8", "gold": "#fbbf24"
    },
    "coffee_mocha": {
        "bg": "#1a120e", "card_bg": "#241a13", "card_inset": "#2e2119",
        "border": "#4a3729", "fg": "#faecd0", "fg_muted": "#b89f8c",
        "accent": "#d4a373", "accent_hover": "#e6be94", "gold": "#f4c06b"
    },
    "amber_glow": {
        "bg": "#130e09", "card_bg": "#1c150e", "card_inset": "#271e14",
        "border": "#453320", "fg": "#fef3c7", "fg_muted": "#bda27a",
        "accent": "#f59e0b", "accent_hover": "#fbbf24", "gold": "#fbbf24"
    },
    "sandstorm": {
        "bg": "#18130d", "card_bg": "#221b12", "card_inset": "#2d2418",
        "border": "#4a3c28", "fg": "#f5ebd9", "fg_muted": "#aa957a",
        "accent": "#d97706", "accent_hover": "#f59e0b", "gold": "#fcd34d"
    },
    "sunset_rose": {
        "bg": "#190e0e", "card_bg": "#231415", "card_inset": "#2f1b1c",
        "border": "#4d2c2e", "fg": "#fae8e6", "fg_muted": "#b88a8d",
        "accent": "#f43f5e", "accent_hover": "#fb7185", "gold": "#fbbf24"
    },
    "oled_black": {
        "bg": "#000000", "card_bg": "#0b0b0d", "card_inset": "#141418",
        "border": "#272730", "fg": "#ffffff", "fg_muted": "#8c8c9e",
        "accent": "#06b6d4", "accent_hover": "#22d3ee", "gold": "#ffd600"
    },
    "dark": {
        "bg": "#0f1013", "card_bg": "#17181d", "card_inset": "#20222a",
        "border": "#333644", "fg": "#f1f3f7", "fg_muted": "#8c91a4",
        "accent": "#6366f1", "accent_hover": "#818cf8", "gold": "#fbbf24"
    },
    "midnight_blue": {
        "bg": "#080c16", "card_bg": "#0f1626", "card_inset": "#162037",
        "border": "#233252", "fg": "#e0ecfc", "fg_muted": "#7793b8",
        "accent": "#3b82f6", "accent_hover": "#60a5fa", "gold": "#fbbf24"
    },
    "nebula_cosmic": {
        "bg": "#0b0618", "card_bg": "#120c24", "card_inset": "#1a1233",
        "border": "#302052", "fg": "#f3e8ff", "fg_muted": "#9f8ac7",
        "accent": "#8b5cf6", "accent_hover": "#a78bfa", "gold": "#fcd34d"
    },
    "forest_green": {
        "bg": "#08130b", "card_bg": "#0f1d13", "card_inset": "#16281b",
        "border": "#223d2a", "fg": "#e2f6e7", "fg_muted": "#78a885",
        "accent": "#16a34a", "accent_hover": "#22c55e", "gold": "#fbbf24"
    },
    "royal_purple": {
        "bg": "#110d1c", "card_bg": "#191428", "card_inset": "#221c36",
        "border": "#3a3058", "fg": "#ede8f8", "fg_muted": "#9a8eb6",
        "accent": "#9333ea", "accent_hover": "#a855f7", "gold": "#fbbf24"
    },
    "crimson_velvet": {
        "bg": "#14080a", "card_bg": "#1c0d10", "card_inset": "#281418",
        "border": "#481e26", "fg": "#fae8ea", "fg_muted": "#ba848b",
        "accent": "#e11d48", "accent_hover": "#f43f5e", "gold": "#fbbf24"
    },
    "cherry_blossom": {
        "bg": "#170b13", "card_bg": "#21111c", "card_inset": "#2c1826",
        "border": "#46273d", "fg": "#fce7f3", "fg_muted": "#b588a4",
        "accent": "#ec4899", "accent_hover": "#f472b6", "gold": "#fbbf24"
    },
    "dracula_vamp": {
        "bg": "#1a1b24", "card_bg": "#222430", "card_inset": "#2a2d3c",
        "border": "#3e4258", "fg": "#f8f8f2", "fg_muted": "#9ca3af",
        "accent": "#ff79c6", "accent_hover": "#ff92d0", "gold": "#f1fa8c"
    },
    "synthwave_neon": {
        "bg": "#0d0818", "card_bg": "#160e28", "card_inset": "#22163b",
        "border": "#422068", "fg": "#fdf2f8", "fg_muted": "#b588c8",
        "accent": "#f43f5e", "accent_hover": "#fb7185", "gold": "#fcd34d"
    },
}

# Avatar categories and presets for profile personalization
AVATAR_CATEGORIES: Dict[str, str] = {
    "all": "🌟 الكل (29)",
    "academic": "🎓 أكاديمي وبحثي",
    "medical": "🩺 طبي وصحي",
    "tech": "💻 تقني وهندسي",
    "humanities": "🎨 أدبي وإبداعي",
}

def get_avatar_categories() -> Dict[str, str]:
    return dict(AVATAR_CATEGORIES)

AVATAR_PRESETS: Dict[str, Dict[str, str]] = {
    "ankibiotic_brand": {
        "title": "💎 كبسولة AnkiBiotic الرسمية",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="2.5" fill="var(--ab-bg)"/>
            <g transform="rotate(45 50 50)">
                <path d="M 34,51.5 L 66,51.5 L 66,65 A 16,16 0 0 1 34,65 Z" fill="var(--ab-card-inset)" stroke="var(--ab-border)" stroke-width="1.4"/>
                <path d="M 34,35 A 16,16 0 0 1 66,35 L 66,48.5 L 34,48.5 Z" fill="var(--ab-accent)" stroke="var(--ab-accent)" stroke-width="1.4"/>
                <rect x="36.2" y="21.2" width="27.6" height="57.6" rx="13.8" ry="13.8" stroke="var(--ab-gold)" stroke-width="1.1" opacity="0.75"/>
                <path d="M 34,46.8 L 39,46.8 M 61,46.8 L 66,46.8 M 34,53.2 L 39,53.2 M 61,53.2 L 66,53.2" stroke="var(--ab-gold)" stroke-width="1.2" stroke-linecap="round" opacity="0.88"/>
                <path d="M 32,50 L 39.5,50 L 41.8,47.2 L 43.8,50 L 45.8,50 L 47.6,55 L 50,39.5 L 52.6,58.5 L 55,46.5 L 57,50 L 59.2,48.4 L 61.2,50 L 68,50" stroke="var(--ab-gold)" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
            </g>
        </svg>"""
    },
    "default": {
        "title": "☕ موكا أنكي (افتراضي)",
        "category": "academic",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <circle cx="50" cy="38" r="16" fill="var(--ab-gold)"/>
            <path d="M26 78C26 64.7452 36.7452 54 50 54C63.2548 54 74 64.7452 74 78V84H26V78Z" fill="var(--ab-accent)"/>
        </svg>"""
    },
    "student": {
        "title": "🎓 طالب علم متفوق",
        "category": "academic",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M50 24L20 38L50 52L80 38L50 24Z" fill="var(--ab-gold)"/>
            <path d="M30 46V64C30 72 40 78 50 78C60 78 70 72 70 64V46" stroke="var(--ab-accent)" stroke-width="4" stroke-linecap="round" fill="none"/>
            <path d="M78 40V68" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round"/>
            <circle cx="78" cy="70" r="3" fill="var(--ab-gold)"/>
        </svg>"""
    },
    "doctor": {
        "title": "🩺 طبيب وممارس صحي",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <circle cx="50" cy="34" r="14" fill="var(--ab-gold)"/>
            <path d="M28 80C28 66 38 56 50 56C62 56 72 66 72 80" fill="var(--ab-accent)"/>
            <path d="M40 58C40 68 46 72 50 72C54 72 60 68 60 58" stroke="var(--ab-gold)" stroke-width="3" fill="none" stroke-linecap="round"/>
            <circle cx="50" cy="74" r="4" fill="var(--ab-gold)"/>
        </svg>"""
    },
    "med_student": {
        "title": "🩺 طالب طب وجراحة",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M50 16L24 28L50 40L76 28L50 16Z" fill="var(--ab-gold)"/>
            <path d="M34 34V48C34 53 41 57 50 57C59 57 66 53 66 48V34" stroke="var(--ab-gold)" stroke-width="2.5" fill="none"/>
            <path d="M74 30V52" stroke="var(--ab-accent)" stroke-width="2.5" stroke-linecap="round"/>
            <circle cx="74" cy="54" r="3" fill="var(--ab-accent)"/>
            <circle cx="50" cy="42" r="11" fill="var(--ab-accent)"/>
            <path d="M26 82C26 66 36 57 50 57C64 57 74 66 74 82V84H26V82Z" fill="var(--ab-card-inset)" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <path d="M38 58L50 72L62 58" stroke="var(--ab-gold)" stroke-width="2.5" fill="none"/>
            <path d="M37 60C37 72 44 76 50 76C56 72 63 60 63 60" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round" fill="none"/>
            <path d="M50 76V80" stroke="var(--ab-gold)" stroke-width="2.5" stroke-linecap="round"/>
            <circle cx="50" cy="82" r="4" fill="var(--ab-accent)" stroke="var(--ab-gold)" stroke-width="2"/>
            <path d="M30 68H36M33 65V71" stroke="var(--ab-gold)" stroke-width="2" stroke-linecap="round"/>
        </svg>"""
    },
    "caduceus_student": {
        "title": "⚕️ رمز الطب والمعرفة",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M24 64C34 60 44 62 50 66C56 62 66 60 76 64V80C66 76 56 78 50 82C44 78 34 76 24 80V64Z" fill="var(--ab-accent)" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <path d="M50 66V82" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <path d="M50 20V66" stroke="var(--ab-gold)" stroke-width="4" stroke-linecap="round"/>
            <circle cx="50" cy="20" r="4" fill="var(--ab-gold)"/>
            <path d="M42 54C42 48 58 48 58 42C58 36 42 36 42 30C42 24 54 22 56 26" stroke="var(--ab-accent)" stroke-width="3.5" fill="none" stroke-linecap="round"/>
            <circle cx="57" cy="26" r="2.5" fill="var(--ab-gold)"/>
            <path d="M28 44C28 32 36 24 46 22M72 44C72 32 64 24 54 22" stroke="var(--ab-gold)" stroke-width="2" stroke-dasharray="3 3" fill="none"/>
        </svg>"""
    },
    "researcher": {
        "title": "🔬 باحث ومفكر علمي",
        "category": "academic",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M44 24H56V38L68 64C72 72 66 80 56 80H44C34 80 28 72 32 64L44 38V24Z" stroke="var(--ab-gold)" stroke-width="4" fill="var(--ab-card-inset)"/>
            <path d="M38 58H62" stroke="var(--ab-accent)" stroke-width="3"/>
            <circle cx="50" cy="68" r="4" fill="var(--ab-accent)"/>
            <circle cx="44" cy="64" r="2.5" fill="var(--ab-gold)"/>
        </svg>"""
    },
    "book": {
        "title": "📚 قارئ وباحث معرفة",
        "category": "academic",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M26 36C34 32 44 34 50 38C56 34 66 32 74 36V70C66 66 56 68 50 72C44 68 34 66 26 70V36Z" fill="var(--ab-accent)"/>
            <path d="M50 38V72" stroke="var(--ab-gold)" stroke-width="3"/>
            <path d="M30 42C36 39 44 40 48 43" stroke="var(--ab-card-inset)" stroke-width="2" stroke-linecap="round"/>
            <path d="M30 50C36 47 44 48 48 51" stroke="var(--ab-card-inset)" stroke-width="2" stroke-linecap="round"/>
            <path d="M70 42C64 39 56 40 52 43" stroke="var(--ab-card-inset)" stroke-width="2" stroke-linecap="round"/>
        </svg>"""
    },
    "engineer": {
        "title": "⚙️ مهندس ومبتكر تقني",
        "category": "tech",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <circle cx="50" cy="50" r="14" stroke="var(--ab-gold)" stroke-width="4" fill="none"/>
            <path d="M46 22H54V28H46V22ZM46 72H54V78H46V72ZM22 46H28V54H22V46ZM72 46H78V54H72V46ZM30 30L36 36L30 42L24 36L30 30ZM64 64L70 70L64 76L58 70L64 64ZM70 30L64 36L70 42L76 36L70 30ZM30 70L36 64L42 70L36 76L30 70Z" fill="var(--ab-accent)"/>
            <circle cx="50" cy="50" r="6" fill="var(--ab-gold)"/>
        </svg>"""
    },
    "coder": {
        "title": "💻 مبرمج ومطور أنظمة",
        "category": "tech",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <rect x="22" y="28" width="56" height="40" rx="6" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M34 44L28 48L34 52" stroke="var(--ab-accent)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M66 44L72 48L66 52" stroke="var(--ab-accent)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M53 42L47 54" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round"/>
            <path d="M36 74H64" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round"/>
        </svg>"""
    },
    "pharmacist": {
        "title": "💊 صيدلي وخبير دواء",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <rect x="44" y="24" width="12" height="26" rx="6" fill="var(--ab-accent)"/>
            <rect x="44" y="50" width="12" height="26" rx="6" fill="var(--ab-gold)"/>
            <circle cx="50" cy="50" r="28" stroke="var(--ab-gold)" stroke-width="2.5" stroke-dasharray="4 4" fill="none"/>
            <path d="M34 50H66M50 34V66" stroke="var(--ab-card-inset)" stroke-width="3.5" stroke-linecap="round"/>
        </svg>"""
    },
    "dentist": {
        "title": "🦷 طبيب وجراح أسنان",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M32 34C32 26 40 24 50 28C60 24 68 26 68 34C68 46 64 56 62 76C60 78 56 78 54 70L50 56L46 70C44 78 40 78 38 76C36 56 32 46 32 34Z" fill="var(--ab-accent)" stroke="var(--ab-gold)" stroke-width="3"/>
            <path d="M68 28L72 32M72 28L68 32" stroke="var(--ab-gold)" stroke-width="2.5" stroke-linecap="round"/>
            <circle cx="70" cy="30" r="2" fill="var(--ab-gold)"/>
        </svg>"""
    },
    "lawyer": {
        "title": "⚖️ حقوقي ومستشار قانوني",
        "category": "humanities",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M50 22V76M36 76H64" stroke="var(--ab-gold)" stroke-width="3.5" stroke-linecap="round"/>
            <path d="M26 34H74" stroke="var(--ab-gold)" stroke-width="3.5" stroke-linecap="round"/>
            <path d="M26 34L20 54H40L34 34" stroke="var(--ab-accent)" stroke-width="2.5" fill="none"/>
            <path d="M20 54C20 60 40 60 40 54Z" fill="var(--ab-accent)"/>
            <path d="M66 34L60 54H80L74 34" stroke="var(--ab-accent)" stroke-width="2.5" fill="none"/>
            <path d="M60 54C60 60 80 60 80 54Z" fill="var(--ab-accent)"/>
        </svg>"""
    },
    "mathematician": {
        "title": "📐 عالم رياضيات وفيزياء",
        "category": "tech",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M30 30H70L50 50L70 70H30" stroke="var(--ab-gold)" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" fill="none"/>
            <circle cx="50" cy="50" r="6" fill="var(--ab-accent)"/>
            <path d="M24 74L76 26" stroke="var(--ab-accent)" stroke-width="2" stroke-dasharray="3 3"/>
        </svg>"""
    },
    "linguist": {
        "title": "🗣️ خبير لغات ومترجم",
        "category": "humanities",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <circle cx="50" cy="50" r="26" stroke="var(--ab-gold)" stroke-width="3" fill="none"/>
            <path d="M24 50H76M50 24C42 34 42 66 50 76M50 24C58 34 58 66 50 76" stroke="var(--ab-accent)" stroke-width="2.5"/>
            <path d="M32 33C40 37 60 37 68 33M32 67C40 63 60 63 68 67" stroke="var(--ab-gold)" stroke-width="2"/>
        </svg>"""
    },
    "artist": {
        "title": "🎨 فنان ومصمم مبدع",
        "category": "humanities",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M26 48C26 34 38 24 54 24C68 24 78 34 78 46C78 58 70 64 64 64C60 64 58 60 54 60C50 60 48 64 46 68C44 72 38 76 32 72C28 68 26 58 26 48Z" fill="var(--ab-accent)" stroke="var(--ab-gold)" stroke-width="3"/>
            <circle cx="40" cy="36" r="4" fill="var(--ab-gold)"/>
            <circle cx="54" cy="34" r="4" fill="var(--ab-card-inset)"/>
            <circle cx="66" cy="42" r="4" fill="var(--ab-gold)"/>
            <circle cx="36" cy="52" r="5" fill="var(--ab-card-inset)"/>
        </svg>"""
    },
    "writer": {
        "title": "✒️ أديب وكاتب مبدع",
        "category": "humanities",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M50 22L66 38L42 72L26 74L28 58L50 22Z" fill="var(--ab-accent)" stroke="var(--ab-gold)" stroke-width="3" stroke-linejoin="round"/>
            <path d="M44 28L60 44" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <circle cx="36" cy="64" r="3" fill="var(--ab-gold)"/>
            <path d="M26 74L74 74" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round"/>
        </svg>"""
    },
    "astronomer": {
        "title": "🔭 فلكي ومستكشف فضاء",
        "category": "tech",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <circle cx="50" cy="50" r="16" fill="var(--ab-gold)"/>
            <ellipse cx="50" cy="50" rx="32" ry="10" stroke="var(--ab-accent)" stroke-width="3.5" transform="rotate(-25 50 50)" fill="none"/>
            <circle cx="28" cy="30" r="2.5" fill="var(--ab-gold)"/>
            <circle cx="72" cy="26" r="2" fill="var(--ab-gold)"/>
            <circle cx="68" cy="70" r="3" fill="var(--ab-accent)"/>
        </svg>"""
    },
    "neuro": {
        "title": "🧠 باحث في علوم الدماغ",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M50 26C42 26 34 30 32 38C28 42 28 50 32 56C30 62 34 70 42 72C46 73 50 70 50 68C50 70 54 73 58 72C66 70 70 62 68 56C72 50 72 42 68 38C66 30 58 26 50 26Z" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-accent)"/>
            <path d="M50 28V68M40 38C44 42 46 48 44 54M60 38C56 42 54 48 56 54" stroke="var(--ab-card-inset)" stroke-width="2.5" stroke-linecap="round"/>
        </svg>"""
    },
    "champion": {
        "title": "🏆 بطل ومثابر متألق",
        "category": "humanities",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M34 26H66V46C66 56 58 64 50 64C42 64 34 56 34 46V26Z" fill="var(--ab-gold)" stroke="var(--ab-accent)" stroke-width="2.5"/>
            <path d="M34 32H24C24 44 32 48 34 48" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round" fill="none"/>
            <path d="M66 32H76C76 44 68 48 66 48" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round" fill="none"/>
            <path d="M50 64V72M38 74H62" stroke="var(--ab-accent)" stroke-width="4" stroke-linecap="round"/>
            <circle cx="50" cy="42" r="5" fill="var(--ab-card-inset)"/>
        </svg>"""
    },
    "nature": {
        "title": "🌿 باحث بيئي وعلوم حيوية",
        "category": "academic",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M50 74C50 74 48 54 34 44C26 38 26 26 38 26C52 26 50 48 50 48" fill="var(--ab-accent)" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <path d="M50 66C50 66 54 50 66 42C74 36 74 26 62 26C48 26 50 50 50 50" fill="var(--ab-gold)" stroke="var(--ab-accent)" stroke-width="2.5"/>
            <path d="M50 76V48" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round"/>
        </svg>"""
    },
    "historian": {
        "title": "🏛️ مؤرخ وباحث آثار",
        "category": "academic",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M24 38L50 24L76 38V42H24V38Z" fill="var(--ab-gold)"/>
            <path d="M28 42V68M42 42V68M58 42V68M72 42V68" stroke="var(--ab-accent)" stroke-width="3.5" stroke-linecap="round"/>
            <path d="M22 68H78V76H22V68Z" fill="var(--ab-gold)"/>
        </svg>"""
    },
    "pilot": {
        "title": "✈️ طيار وملاح جوي",
        "category": "tech",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M50 20L56 42L82 54L82 60L56 52L56 70L64 76L64 80L50 77L36 80L36 76L44 70L44 52L18 60L18 54L44 42L50 20Z" fill="var(--ab-accent)" stroke="var(--ab-gold)" stroke-width="2.5" stroke-linejoin="round"/>
        </svg>"""
    },
    "morning_sun": {
        "title": "☀️ شمس الصباح الباكر (طاقة ونشاط)",
        "category": "humanities",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <circle cx="50" cy="50" r="18" fill="var(--ab-gold)"/>
            <path d="M50 18V26M50 74V82M18 50H26M74 50H82M27 27L33 33M67 67L73 73M27 73L33 67M67 33L73 27" stroke="var(--ab-accent)" stroke-width="4" stroke-linecap="round"/>
        </svg>"""
    },
    "night_owl": {
        "title": "🦉 بومة المذاكرة الليلية (سهر وتركيز)",
        "category": "academic",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M32 30C32 24 38 22 42 28C46 26 54 26 58 28C62 22 68 24 68 30C72 38 72 64 64 74H36C28 64 28 38 32 30Z" fill="var(--ab-card-inset)" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <circle cx="42" cy="44" r="8" fill="var(--ab-gold)"/>
            <circle cx="58" cy="44" r="8" fill="var(--ab-gold)"/>
            <circle cx="42" cy="44" r="4" fill="var(--ab-accent)"/>
            <circle cx="58" cy="44" r="4" fill="var(--ab-accent)"/>
            <path d="M47 50L50 56L53 50Z" fill="var(--ab-accent)"/>
            <path d="M26 76H74" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round"/>
        </svg>"""
    },
    "pharmacist": {
        "title": "💊 صيدلي وخبير دواء",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <rect x="28" y="44" width="44" height="24" rx="12" transform="rotate(-35 50 56)" fill="var(--ab-accent)" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <path d="M38 38L62 74" stroke="var(--ab-card-inset)" stroke-width="2.5"/>
            <circle cx="68" cy="32" r="3.5" fill="var(--ab-gold)"/>
            <circle cx="32" cy="68" r="2.5" fill="var(--ab-gold)"/>
        </svg>"""
    },
    "surgeon": {
        "title": "🔪 جراح ومشرط دقيق",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <circle cx="50" cy="42" r="16" fill="var(--ab-gold)"/>
            <rect x="34" y="42" width="32" height="14" rx="4" fill="var(--ab-card-inset)" stroke="var(--ab-accent)" stroke-width="2"/>
            <path d="M28 78C28 66 38 60 50 60C62 60 72 66 72 78" fill="var(--ab-accent)"/>
            <path d="M68 28L78 38L48 68L40 68L40 60L68 28Z" fill="var(--ab-gold)" stroke="var(--ab-card-inset)" stroke-width="1.5"/>
        </svg>"""
    },
    "dentist": {
        "title": "🦷 طبيب أسنان",
        "category": "medical",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M36 28C28 32 28 44 32 54C34 60 38 74 44 76C48 78 48 64 50 64C52 64 52 78 56 76C62 74 66 60 68 54C72 44 72 32 64 28C58 24 54 30 50 30C46 30 42 24 36 28Z" fill="var(--ab-card-inset)" stroke="var(--ab-gold)" stroke-width="3"/>
            <path d="M38 38C44 42 56 42 62 38" stroke="var(--ab-accent)" stroke-width="2.5" stroke-linecap="round"/>
        </svg>"""
    },
    "psychologist": {
        "title": "🧘 باحث في علم النفس",
        "category": "humanities",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M50 26C40 26 34 32 34 42C34 50 40 56 44 60V74H56V60C60 56 66 50 66 42C66 32 60 26 50 26Z" fill="var(--ab-accent)" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <circle cx="50" cy="42" r="6" fill="var(--ab-gold)"/>
            <path d="M30 76H70" stroke="var(--ab-gold)" stroke-width="3" stroke-linecap="round"/>
        </svg>"""
    },
    "software_eng": {
        "title": "💻 مهندس برمجيات وذكاء اصطناعي",
        "category": "tech",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <rect x="24" y="28" width="52" height="38" rx="5" fill="var(--ab-card-inset)" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <path d="M34 44L40 50L34 56M46 56H54" stroke="var(--ab-accent)" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M38 66L32 74H68L62 66" stroke="var(--ab-gold)" stroke-width="2.5"/>
        </svg>"""
    },
    "bookworm": {
        "title": "📖 باحث نهِم وخبير مراجع",
        "category": "academic",
        "svg": """<svg viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">
            <circle cx="50" cy="50" r="46" stroke="var(--ab-gold)" stroke-width="3" fill="var(--ab-card-inset)"/>
            <path d="M26 68V36C34 34 42 36 50 40C58 36 66 34 74 36V68C66 66 58 68 50 72C42 68 34 66 26 68Z" fill="var(--ab-card-inset)" stroke="var(--ab-gold)" stroke-width="3"/>
            <path d="M50 40V72" stroke="var(--ab-gold)" stroke-width="2.5"/>
            <path d="M32 46H44M32 54H42M58 46H70M58 54H68" stroke="var(--ab-accent)" stroke-width="2" stroke-linecap="round"/>
        </svg>"""
    }
}



def get_theme_palette(theme_id: str) -> Dict[str, str]:
    """Returns color dictionary for the given theme."""
    return THEME_PALETTES.get(theme_id, THEME_PALETTES["sapphire_platinum"])


_BRAND_ICON_B64_CACHE = None

def get_brand_icon_data_uri(addon_dir: str = None) -> str:
    """Loads cached data URI for web/ankibiotic_icon.png."""
    global _BRAND_ICON_B64_CACHE
    if _BRAND_ICON_B64_CACHE is None:
        import base64
        root = addon_dir or get_addon_root()
        icon_path = os.path.join(root, "web", "ankibiotic_icon.png")
        if os.path.exists(icon_path):
            try:
                with open(icon_path, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("utf-8")
                _BRAND_ICON_B64_CACHE = f"data:image/png;base64,{b64}"
            except Exception:
                _BRAND_ICON_B64_CACHE = ""
        else:
            _BRAND_ICON_B64_CACHE = ""
    return _BRAND_ICON_B64_CACHE


def get_brand_badge_html(cfg: Dict[str, Any], addon_dir: str = None) -> str:
    """Returns HTML for the dashboard header brand badge according to user's logo_style preference."""
    style = (cfg or {}).get("logo_style", "official")
    if style == "hidden":
        return ""
    if style == "adaptive":
        return (
            '<span class="ab-brand-badge ab-brand-adaptive" aria-hidden="true">'
            '<svg class="ab-brand-svg" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg">'
            '<g transform="rotate(45 50 50)">'
            '<path d="M 33,51.5 L 67,51.5 L 67,67 A 17,17 0 0 1 33,67 Z" fill="var(--ab-card-inset)" stroke="var(--ab-border)" stroke-width="1.6"/>'
            '<path d="M 33,33 A 17,17 0 0 1 67,33 L 67,48.5 L 33,48.5 Z" fill="var(--ab-accent)" stroke="var(--ab-accent)" stroke-width="1.6"/>'
            '<rect x="35.5" y="18.5" width="29" height="63" rx="14.5" ry="14.5" stroke="var(--ab-gold)" stroke-width="1.2" opacity="0.72"/>'
            '<path d="M 33,46.5 L 38.5,46.5 M 61.5,46.5 L 67,46.5 M 33,53.5 L 38.5,53.5 M 61.5,53.5 L 67,53.5" stroke="var(--ab-gold)" stroke-width="1.4" stroke-linecap="round" opacity="0.9"/>'
            '<path d="M 31,50 L 39,50 L 41.5,47 L 43.5,50 L 45.5,50 L 47.5,55.5 L 50,38.5 L 52.8,59.5 L 55.2,46.2 L 57.2,50 L 59.5,48.2 L 61.5,50 L 69,50" stroke="var(--ab-gold)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
            '</g></svg></span>'
        )
    data_uri = get_brand_icon_data_uri(addon_dir)
    if data_uri:
        return f'<span class="ab-brand-badge ab-brand-official" aria-hidden="true"><img src="{data_uri}" alt="AnkiBiotic" /></span>'
    return '<span class="coffee-badge">💎</span>'

def get_user_avatar_html(cfg: Dict[str, Any]) -> str:
    """Returns HTML for the user's avatar (custom image, custom emoji, or preset SVG)."""
    custom_path = resolve_custom_avatar_path(cfg.get("custom_avatar_path", ""))
    if custom_path and os.path.exists(custom_path):
        import base64
        try:
            with open(custom_path, "rb") as img_f:
                b64 = base64.b64encode(img_f.read()).decode("utf-8")
                ext = os.path.splitext(custom_path)[1].lower().replace(".", "")
                if ext == "svg":
                    mime = "image/svg+xml"
                elif ext in ("jpg", "jpeg"):
                    mime = "image/jpeg"
                elif ext == "webp":
                    mime = "image/webp"
                else:
                    mime = "image/png"
                return f'<img src="data:{mime};base64,{b64}" class="user-custom-avatar" style="width:100%; height:100%; object-fit:cover; border-radius:50%; border:2px solid var(--ab-gold);" />'
        except Exception as e:
            print(f"[AnkiBiotic] Error loading custom avatar: {e}")

    av_type = cfg.get("avatar_type", "default")
    if av_type == "custom_emoji" or (av_type not in AVATAR_PRESETS and cfg.get("custom_avatar_emoji")):
        emoji = cfg.get("custom_avatar_emoji", "☕")
        return f'<div class="user-emoji-avatar" style="width:100%; height:100%; display:flex; align-items:center; justify-content:center; font-size:24px; line-height:1; user-select:none;">{emoji}</div>'

    if av_type in AVATAR_PRESETS:
        return AVATAR_PRESETS[av_type]["svg"]
    return AVATAR_PRESETS["default"]["svg"]


# Font presets for typography customization
FONTS: Dict[str, Dict[str, Any]] = {
    "cairo": {
        "name": "Cairo (الافتراضي - محلي)",
        "css": "'Cairo', 'Segoe UI', Tahoma, sans-serif",
        "google": None
    },
    "tajawal": {
        "name": "Tajawal (تجوال)",
        "css": "'Tajawal', 'Segoe UI', sans-serif",
        "google": "Tajawal:wght@400;700"
    },
    "almarai": {
        "name": "Almarai (المراعي)",
        "css": "'Almarai', 'Segoe UI', sans-serif",
        "google": "Almarai:wght@400;700"
    },
    "alexandria": {
        "name": "Alexandria (الإسكندرية)",
        "css": "'Alexandria', 'Segoe UI', sans-serif",
        "google": "Alexandria:wght@400;700"
    },
    "system": {
        "name": "System UI (خط النظام)",
        "css": "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif",
        "google": None
    },
}

def get_font_face_css(font_key: str, addon_pkg: str = "ankibitk") -> str:
    """Returns local @font-face CSS for bundled fonts (e.g. Cairo) for 100% offline usage."""
    if font_key == "cairo":
        return f"""
        @font-face {{
            font-family: 'Cairo';
            font-style: normal;
            font-weight: 400 800;
            font-display: swap;
            src: local('Cairo'),
                 url('/_addons/{addon_pkg}/web/fonts/cairo-arabic.woff2') format('woff2');
            unicode-range: U+0600-06FF, U+0750-077F, U+0870-0891, U+0897-08E1, U+08E3-08FF, U+FB50-FDFF, U+FE70-FEFC;
        }}
        @font-face {{
            font-family: 'Cairo';
            font-style: normal;
            font-weight: 400 800;
            font-display: swap;
            src: local('Cairo'),
                 url('/_addons/{addon_pkg}/web/fonts/cairo-latin.woff2') format('woff2');
            unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+2000-206F;
        }}
        """
    return ""

# Default configuration values for AnkiBiotic
DEFAULTS: Dict[str, Any] = {
    "enabled": True,
    "lite_mode": False,
    "theme": "sapphire_platinum",
    "logo_style": "official",
    "last_light_theme": "latte_cream",
    "last_dark_theme": "sapphire_platinum",
    "language": "auto",
    "daily_goal_enabled": True,
    "daily_goal_cards": 100,
    "show_eta": True,
    "font_family_preset": "cairo",
    "ui_scale": 100,
    "custom_colors": {
        "bg": "#1c1410",
        "card_bg": "#2a1e17",
        "card_inset": "#36271e",
        "accent": "#d4a373",
        "accent_hover": "#e6be94",
        "gold": "#e9b872",
        "fg": "#faedcd",
        "fg_subtle": "#b09785",
        "border": "#433024",
        "heatmap_color": "#d4a373",
        "heatmap_color_zero": "#2e2119",
        "heatmap_streak": "#e9b872",
        "new_color": "#6aa84f",
        "learn_color": "#e69138",
        "due_color": "#45818e"
    },
    "sidebar_width": 320,
    "sidebar_position": "right",
    "heatmap_weeks": 52,
    "card_radius": 16,
    "card_blur": 12,
    "card_opacity": 0.94,
    "font_family": "'Cairo', 'Segoe UI', Tahoma, sans-serif",
    "user_name": "المستخدم",
    "profile_subtitle": "طالب علم ومراجع متميز",
    "avatar_type": "default",
    "custom_avatar_path": "",
    "custom_avatar_emoji": "☕",
    "custom_avatar_title": "",
    "profile_pic_svg": "",
    "default_heatmap_view": "year",
    "start_of_week": "sunday",
    "show_streak": True,
    "show_quick_nav": True,
    "decks_default_collapsed": False,
    "show_stat_studied": True,
    "show_stat_retention": True,
    "show_stat_pace": True,
    "show_stat_time": True,
    "show_badges": True,
    "badges_default_collapsed": True,
    "show_forecast": True,
    "show_important_dates": True,
    "enable_shortcuts": True,
    "onboarding_completed": False,
    "calendar_events_settings": {
        "show_border": True,
        "show_emoji": True,
        "pulse_border": True
    },
    "event_categories": [
        {"id": "exam", "name": "اختبار نهائي", "name_en": "Final Exam", "color": "#ef4444", "emoji": "📝"},
        {"id": "midterm", "name": "امتحان نصفي", "name_en": "Midterm Exam", "color": "#f97316", "emoji": "📑"},
        {"id": "quiz", "name": "كويز", "name_en": "Quiz", "color": "#eab308", "emoji": "✍️"},
        {"id": "reminder", "name": "تذكير دراسي", "name_en": "Study Reminder", "color": "#3b82f6", "emoji": "💡"},
        {"id": "deadline", "name": "موعد تسليم / مشروع", "name_en": "Deadline", "color": "#a855f7", "emoji": "⏰"},
        {"id": "revision", "name": "جلسة مراجعة", "name_en": "Review Session", "color": "#10b981", "emoji": "🎯"},
        {"id": "note", "name": "ملاحظة خاصة", "name_en": "Personal Note", "color": "#06b6d4", "emoji": "📌"}
    ],
    "calendar_events": []
}

_CONFIG_CACHE = None

def get_addon_root() -> str:
    return os.path.dirname(os.path.abspath(__file__))

def get_user_files_dir() -> str:
    """Protected Anki directory (`user_files/`) preserved automatically across add-on updates."""
    return os.path.join(get_addon_root(), "user_files")

def get_default_config_path() -> str:
    """Read-only package defaults shipped with the add-on."""
    return os.path.join(get_addon_root(), "config.json")

def get_user_config_path() -> str:
    """Persistent user configuration stored inside Anki's protected user_files directory."""
    return os.path.join(get_user_files_dir(), "user_config.json")

def get_config_path() -> str:
    """Active user configuration path (preserved across AnkiWeb updates)."""
    return get_user_config_path()

def get_events_storage_path() -> str:
    """Dedicated events file inside user_files/ so calendar events survive updates and resets."""
    return os.path.join(get_user_files_dir(), "events.json")

def get_legacy_events_storage_path() -> str:
    """Legacy root events.json path from versions prior to user_files/ persistence."""
    return os.path.join(get_addon_root(), "events.json")

def get_meta_path() -> str:
    """Anki's native add-on meta.json file (also preserved across AnkiWeb updates)."""
    return os.path.join(get_addon_root(), "meta.json")

def resolve_custom_avatar_path(custom_path: str) -> str:
    """Resolve stored avatar path (relative to add-on root, basename inside user_files/, or absolute)."""
    if not custom_path or not isinstance(custom_path, str):
        return ""
    if os.path.isabs(custom_path):
        if os.path.exists(custom_path):
            return custom_path
        fallback = os.path.join(get_user_files_dir(), os.path.basename(custom_path))
        if os.path.exists(fallback):
            return fallback
        return ""
    candidate = os.path.join(get_addon_root(), custom_path.replace("/", os.sep))
    if os.path.exists(candidate):
        return candidate
    fallback = os.path.join(get_user_files_dir(), os.path.basename(custom_path))
    if os.path.exists(fallback):
        return fallback
    return ""

def persist_custom_avatar_file(src_path: str) -> str:
    """Copy a user-selected avatar image into user_files/ so it survives Anki updates."""
    if not src_path or not os.path.exists(src_path):
        return src_path or ""
    try:
        user_dir = get_user_files_dir()
        os.makedirs(user_dir, exist_ok=True)
        src_abs = os.path.abspath(src_path)
        user_dir_abs = os.path.abspath(user_dir)
        ext = os.path.splitext(src_path)[1].lower() or ".png"
        if os.path.dirname(src_abs) == user_dir_abs and os.path.basename(src_abs).startswith("custom_avatar."):
            return f"user_files/{os.path.basename(src_abs)}"
        for fn in os.listdir(user_dir):
            if fn.startswith("custom_avatar."):
                try:
                    os.remove(os.path.join(user_dir, fn))
                except Exception:
                    pass
        dest_name = f"custom_avatar{ext}"
        dest_abs = os.path.join(user_dir, dest_name)
        shutil.copy2(src_abs, dest_abs)
        return f"user_files/{dest_name}"
    except Exception as e:
        print(f"[AnkiBiotic] Error persisting custom avatar: {e}")
        return src_path

def detect_anki_night_mode() -> bool:
    """Detect whether Anki is currently in Night/Dark mode."""
    try:
        from aqt import mw
        if mw and hasattr(mw, "pm") and mw.pm:
            if hasattr(mw.pm, "night_mode"):
                return bool(mw.pm.night_mode())
            elif hasattr(mw.pm, "get_night_mode"):
                return bool(mw.pm.get_night_mode())
            elif hasattr(mw.pm, "meta") and isinstance(mw.pm.meta, dict):
                return bool(mw.pm.meta.get("nightMode", False))
    except Exception:
        pass
    return True

def detect_anki_lang() -> str:
    """Detect Anki's active UI language and map it to one of the 11 supported AnkiBiotic locales."""
    try:
        from .i18n import normalize_lang_code
    except (ImportError, ValueError):
        from i18n import normalize_lang_code

    raw = ""
    try:
        import anki.lang
        raw = getattr(anki.lang, "current_lang", "") or ""
    except Exception:
        pass

    if not raw:
        try:
            from aqt import mw
            if mw and hasattr(mw, "pm") and mw.pm and hasattr(mw.pm, "meta") and isinstance(mw.pm.meta, dict):
                raw = str(mw.pm.meta.get("defLang") or mw.pm.meta.get("lang") or "")
            if not raw and mw and hasattr(mw, "col") and mw.col and hasattr(mw.col, "get_config"):
                raw = str(mw.col.get_config("lang", "") or "")
        except Exception:
            pass

    if not raw:
        return "en"
    return normalize_lang_code(raw)

def _read_json_dict(path: str) -> Any:
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except Exception as e:
            print(f"[AnkiBiotic] Error reading {os.path.basename(path)}: {e}")
    return None

def _merge_cfg_dict(cfg: Dict[str, Any], saved: Dict[str, Any]) -> None:
    for k, v in saved.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k].update(v)
        else:
            cfg[k] = v

def _deep_copy_defaults() -> Dict[str, Any]:
    cfg = dict(DEFAULTS)
    cfg["custom_colors"] = dict(DEFAULTS["custom_colors"])
    cfg["calendar_events_settings"] = dict(DEFAULTS["calendar_events_settings"])
    cfg["event_categories"] = [dict(c) for c in DEFAULTS["event_categories"]]
    cfg["calendar_events"] = [dict(e) for e in DEFAULTS["calendar_events"]]
    return cfg

def _has_legacy_user_edits(saved: Dict[str, Any]) -> bool:
    """Detect whether an older pre-user_files config.json holds customized user data."""
    if not saved:
        return False
    if saved.get("onboarding_completed"):
        return True
    uname = saved.get("user_name")
    if uname and uname != DEFAULTS["user_name"]:
        return True
    if saved.get("calendar_events"):
        return True
    if (saved.get("custom_avatar_path") or "").strip():
        return True
    return False

def _sync_events_file(events: list, categories: list) -> None:
    """Safely persist events and categories to protected user_files/events.json file."""
    try:
        os.makedirs(get_user_files_dir(), exist_ok=True)
        p = get_events_storage_path()
        data = {
            "calendar_events": events,
            "event_categories": categories
        }
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"[AnkiBiotic] Events backup error: {e}")

def _load_events_from_backup() -> tuple:
    """Load events and categories from user_files/events.json, falling back to legacy events.json."""
    for p, is_legacy in (
        (get_events_storage_path(), False),
        (get_legacy_events_storage_path(), True),
    ):
        d = _read_json_dict(p)
        if isinstance(d, dict):
            evs = d.get("calendar_events")
            cats = d.get("event_categories")
            if is_legacy and (evs or cats):
                _sync_events_file(
                    evs if isinstance(evs, list) else [],
                    cats if isinstance(cats, list) else [dict(c) for c in DEFAULTS["event_categories"]],
                )
            return (evs, cats)
    return (None, None)

def load_config() -> Dict[str, Any]:
    global _CONFIG_CACHE
    if _CONFIG_CACHE is not None:
        return _CONFIG_CACHE

    cfg = _deep_copy_defaults()
    default_saved = _read_json_dict(get_default_config_path())
    if default_saved:
        _merge_cfg_dict(cfg, default_saved)

    meta_raw = _read_json_dict(get_meta_path())
    meta_cfg = (
        meta_raw.get("config")
        if isinstance(meta_raw, dict) and isinstance(meta_raw.get("config"), dict)
        else None
    )
    if meta_cfg:
        _merge_cfg_dict(cfg, meta_cfg)

    user_path = get_user_config_path()
    user_saved = _read_json_dict(user_path)
    if user_saved:
        _merge_cfg_dict(cfg, user_saved)

    legacy_edited = bool(default_saved and _has_legacy_user_edits(default_saved))
    has_saved_profile = bool(user_saved or meta_cfg or legacy_edited)

    if not has_saved_profile:
        # First-run smart detection: respect Anki's day/night mode & language
        is_night = detect_anki_night_mode()
        cfg["theme"] = "sapphire_platinum" if is_night else "latte_cream"
        cfg["language"] = "auto"

    # Fallback to independent events.json if config has empty events
    b_events, b_cats = _load_events_from_backup()
    events_migrated = False
    if b_events and not cfg.get("calendar_events"):
        cfg["calendar_events"] = b_events
        events_migrated = True
    if b_cats and (not cfg.get("event_categories") or cfg.get("event_categories") == DEFAULTS["event_categories"]):
        cfg["event_categories"] = b_cats
        events_migrated = True

    # Auto-migrate existing user settings from legacy config.json / meta.json / events.json into user_files/
    if user_saved is None and (meta_cfg or legacy_edited or events_migrated):
        raw_avatar = cfg.get("custom_avatar_path", "")
        if raw_avatar and os.path.isabs(raw_avatar) and os.path.exists(raw_avatar):
            cfg["custom_avatar_path"] = persist_custom_avatar_file(raw_avatar)
        try:
            os.makedirs(get_user_files_dir(), exist_ok=True)
            with open(user_path, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=4, ensure_ascii=False)
            _sync_events_file(
                cfg.get("calendar_events", []),
                cfg.get("event_categories", DEFAULTS["event_categories"]),
            )
        except Exception as e:
            print(f"[AnkiBiotic] Error migrating user config to user_files: {e}")

    _CONFIG_CACHE = cfg
    return cfg

def _sync_anki_addon_meta(new_cfg: Dict[str, Any]) -> None:
    """Best-effort mirror to Anki's meta.json via addonManager for dual persistence."""
    try:
        from aqt import mw
        am = getattr(mw, "addonManager", None) if mw else None
        if am and hasattr(am, "writeConfig"):
            addon_pkg = __package__ or os.path.basename(get_addon_root())
            am.writeConfig(addon_pkg, new_cfg)
    except Exception:
        pass

def save_config(new_cfg: Dict[str, Any]) -> None:
    global _CONFIG_CACHE
    _CONFIG_CACHE = new_cfg
    try:
        os.makedirs(get_user_files_dir(), exist_ok=True)
        path = get_user_config_path()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(new_cfg, f, indent=4, ensure_ascii=False)
    except Exception as e:
        print(f"[AnkiBiotic] Error saving config: {e}")

    # Mirror events and categories to protected user_files/events.json
    evs = new_cfg.get("calendar_events", [])
    cats = new_cfg.get("event_categories", DEFAULTS["event_categories"])
    _sync_events_file(evs, cats)
    _sync_anki_addon_meta(new_cfg)

def invalidate_cache() -> None:
    global _CONFIG_CACHE
    _CONFIG_CACHE = None

def reset_config(keep_user_data: bool = True) -> None:
    """
    Safely resets appearance and layout to defaults while strictly preserving
    user exams, reminders, and custom categories.
    """
    global _CONFIG_CACHE
    cur_cfg = load_config()
    events = list(get_calendar_events(cur_cfg))
    categories = list(get_event_categories(cur_cfg))
    user_name = cur_cfg.get("user_name")
    profile_sub = cur_cfg.get("profile_subtitle")
    onboarded = bool(cur_cfg.get("onboarding_completed", False))

    _CONFIG_CACHE = None
    new_cfg = _deep_copy_defaults()

    # Adapt default theme according to current mode
    is_night = detect_anki_night_mode()
    new_cfg["theme"] = "sapphire_platinum" if is_night else "latte_cream"
    new_cfg["language"] = "auto"

    if keep_user_data:
        new_cfg["calendar_events"] = events
        new_cfg["event_categories"] = categories
        if user_name:
            new_cfg["user_name"] = user_name
        if profile_sub:
            new_cfg["profile_subtitle"] = profile_sub
        if onboarded:
            new_cfg["onboarding_completed"] = True

    save_config(new_cfg)

def get_available_themes() -> Dict[str, str]:
    """Returns dict of theme_id -> display name."""
    return dict(THEMES)

def get_day_themes() -> Dict[str, str]:
    """Returns dict of Day/Light mode themes."""
    return dict(LIGHT_THEMES)

def get_night_themes() -> Dict[str, str]:
    """Returns dict of Night/Dark mode themes."""
    return dict(DARK_THEMES)

def get_theme_display_name(theme_id: str, lang: str = "ar") -> str:
    """Format theme label cleanly for the active UI language."""
    raw = THEMES.get(theme_id, theme_id)
    if lang == "ar":
        return raw
    if "(" in raw and raw.endswith(")"):
        emoji_part = raw.split(" ", 1)[0]
        en_name = raw.rsplit("(", 1)[1][:-1].strip()
        return f"{emoji_part} {en_name}"
    return raw

def is_theme_light(theme_id: str) -> bool:
    """Check if the theme is a Day/Light mode theme."""
    return theme_id in LIGHT_THEMES

def get_available_fonts() -> Dict[str, Dict[str, Any]]:
    """Returns all available font presets."""
    return dict(FONTS)

def get_font_info(font_key: str) -> Dict[str, Any]:
    """Returns font info dictionary for given font key."""
    return FONTS.get(font_key, FONTS["cairo"])

# ── Calendar Events & Categories Helpers ──
import uuid
import time

def get_calendar_events(cfg: Dict[str, Any] = None) -> list:
    if cfg is None:
        cfg = load_config()
    return cfg.get("calendar_events", [])

def get_event_categories(cfg: Dict[str, Any] = None) -> list:
    if cfg is None:
        cfg = load_config()
    return cfg.get("event_categories", DEFAULTS["event_categories"])

def get_calendar_events_settings(cfg: Dict[str, Any] = None) -> dict:
    if cfg is None:
        cfg = load_config()
    return cfg.get("calendar_events_settings", DEFAULTS["calendar_events_settings"])

def add_calendar_event(date_str: str, title: str, category_id: str, notes: str = "") -> dict:
    cfg = load_config()
    events = list(cfg.get("calendar_events", []))
    event_id = f"evt_{int(time.time())}_{uuid.uuid4().hex[:6]}"
    new_event = {
        "id": event_id,
        "date": date_str,
        "title": title.strip(),
        "category_id": category_id,
        "notes": notes.strip()
    }
    events.append(new_event)
    cfg["calendar_events"] = events
    save_config(cfg)
    return new_event

def update_calendar_event(event_id: str, date_str: str, title: str, category_id: str, notes: str = "") -> bool:
    cfg = load_config()
    events = list(cfg.get("calendar_events", []))
    for ev in events:
        if ev.get("id") == event_id:
            ev["date"] = date_str
            ev["title"] = title.strip()
            ev["category_id"] = category_id
            ev["notes"] = notes.strip()
            cfg["calendar_events"] = events
            save_config(cfg)
            return True
    return False

def delete_calendar_event(event_id: str) -> bool:
    cfg = load_config()
    events = list(cfg.get("calendar_events", []))
    initial_len = len(events)
    events = [ev for ev in events if ev.get("id") != event_id]
    if len(events) != initial_len:
        cfg["calendar_events"] = events
        save_config(cfg)
        return True
    return False

def add_event_category(name: str, color: str, emoji: str, name_en: str = "") -> dict:
    cfg = load_config()
    cats = list(cfg.get("event_categories", DEFAULTS["event_categories"]))
    cat_id = f"cat_{int(time.time())}_{uuid.uuid4().hex[:4]}"
    new_cat = {
        "id": cat_id,
        "name": name.strip(),
        "name_en": name_en.strip() or name.strip(),
        "color": color,
        "emoji": emoji.strip() or "📌"
    }
    cats.append(new_cat)
    cfg["event_categories"] = cats
    save_config(cfg)
    return new_cat

def update_event_category(cat_id: str, name: str, color: str, emoji: str, name_en: str = "") -> bool:
    cfg = load_config()
    cats = list(cfg.get("event_categories", DEFAULTS["event_categories"]))
    for c in cats:
        if c.get("id") == cat_id:
            c["name"] = name.strip()
            c["name_en"] = name_en.strip() or name.strip()
            c["color"] = color
            c["emoji"] = emoji.strip() or "📌"
            cfg["event_categories"] = cats
            save_config(cfg)
            return True
    return False

def delete_event_category(cat_id: str) -> bool:
    cfg = load_config()
    cats = list(cfg.get("event_categories", DEFAULTS["event_categories"]))
    initial_len = len(cats)
    cats = [c for c in cats if c.get("id") != cat_id]
    if len(cats) != initial_len:
        cfg["event_categories"] = cats
        save_config(cfg)
        return True
    return False


