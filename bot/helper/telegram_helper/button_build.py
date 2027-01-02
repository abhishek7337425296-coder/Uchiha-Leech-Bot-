from pyrogram import enums
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

STYLE_MAP = {
    "primary": getattr(enums.ButtonStyle, "PRIMARY", enums.ButtonStyle.DEFAULT),
    "success": getattr(enums.ButtonStyle, "SUCCESS", enums.ButtonStyle.DEFAULT),
    "danger": getattr(enums.ButtonStyle, "DANGER", enums.ButtonStyle.DEFAULT),
    "default": enums.ButtonStyle.DEFAULT,
}

EMOJI_MAP = [
    ("thumbnail", ("🖼️", "primary")),
    ("split", ("✂️", "primary")),
    ("caption", ("📝", "primary")),
    ("prefix", ("⬅️", "primary")),
    ("suffix", ("➡️", "primary")),
    ("remname", ("✏️", "primary")),
    ("rename", ("✏️", "primary")),
    ("dump", ("📤", "primary")),
    ("attachment", ("📎", "primary")),
    ("metadata", ("🏷️", "primary")),
    ("send as media", ("🎬", "success")),
    ("send as document", ("📄", "primary")),
    ("media", ("🎬", "primary")),
    ("document", ("📄", "primary")),
    ("audio", ("🎵", "primary")),
    ("sub", ("💬", "primary")),
    ("quality", ("🎞️", "primary")),
    ("compress", ("🗜️", "primary")),
    ("extract", ("📦", "primary")),
    ("upload", ("☁️", "primary")),
    ("gdrive", ("📁", "primary")),
    ("rclone", ("🔄", "primary")),
    ("yt-dlp", ("▶️", "primary")),
    ("ytdlp", ("▶️", "primary")),
    ("rss", ("📡", "primary")),
    ("token", ("🔑", "primary")),
    ("bot pm", ("🤖", "primary")),
    ("view in bot pm", ("🤖", "success")),
    ("universal", ("🌐", "primary")),
    ("leech", ("📥", "primary")),
    ("mirror", ("🪞", "primary")),
    ("back", ("🔙", "primary")),
    ("next", ("⏭️", "primary")),
    ("prev", ("⏮️", "primary")),
    ("close", ("✖️", "danger")),
    ("cancel", ("🛑", "danger")),
    ("stop", ("🛑", "danger")),
    ("delete", ("🗑️", "danger")),
    ("remove", ("🗑️", "danger")),
    ("reset", ("♻️", "danger")),
    ("done", ("✅", "success")),
    ("save", ("💾", "success")),
    ("confirm", ("✅", "success")),
    ("start", ("🚀", "success")),
]

def _find_feature_emoji(lower_text: str):
    for keyword, (emoji, default_style) in EMOJI_MAP:
        if keyword in lower_text:
            return emoji, default_style
    return "⚙️", "primary"

def _style_button(text: str, style=None):
    t_str = str(text).strip()
    lower = t_str.lower()
    feature_emoji, feature_style = _find_feature_emoji(lower)

    # 1. Active / ON state (KPSML-X uses '✅️' or '✅' or 'Enabled'/'ON') -> Green + ✅ + Feature Emoji
    if t_str.startswith("✅") or any(k in lower for k in ["enable", ": on", "on ✅", "true", "selected", "active"]):
        clean = t_str.lstrip("✅️✅ ").strip()
        if not clean.startswith(feature_emoji):
            clean = f"{feature_emoji} {clean}"
        return f"✅ {clean}", style or "success"

    # 2. Inactive / OFF state -> Red + ❌ + Feature Emoji
    if t_str.startswith("❌") or any(k in lower for k in ["disable", ": off", "off ❌", "false"]):
        clean = t_str.lstrip("❌ ").strip()
        if not clean.startswith(feature_emoji):
            clean = f"{feature_emoji} {clean}"
        return f"❌ {clean}", style or "danger"

    # 3. Standard feature button -> Feature Emoji + Color
    if not t_str.startswith(feature_emoji):
        t_str = f"{feature_emoji} {t_str}"
    return t_str, style or feature_style

def _make_btn(text, url=None, callback_data=None, style=None):
    styled_text, resolved_style = _style_button(text, style)
    btn_style = STYLE_MAP.get(resolved_style, enums.ButtonStyle.DEFAULT)
    kwargs = {
        "text": styled_text,
        "style": btn_style,
    }
    if url is not None:
        kwargs["url"] = url
    if callback_data is not None:
        kwargs["callback_data"] = callback_data
    return InlineKeyboardButton(**kwargs)

class ButtonMaker:
    def __init__(self):
        self.__button = []
        self.__header_button = []
        self.__first_body_button = []
        self.__last_body_button = []
        self.__footer_button = []

    def ubutton(self, key, link, position=None, style=None):
        btn = _make_btn(key, url=link, style=style)
        if not position:
            self.__button.append(btn)
        elif position == 'header':
            self.__header_button.append(btn)
        elif position == 'f_body':
            self.__first_body_button.append(btn)
        elif position == 'l_body':
            self.__last_body_button.append(btn)
        elif position == 'footer':
            self.__footer_button.append(btn)

    def ibutton(self, key, data, position=None, style=None):
        btn = _make_btn(key, callback_data=data, style=style)
        if not position:
            self.__button.append(btn)
        elif position == 'header':
            self.__header_button.append(btn)
        elif position == 'f_body':
            self.__first_body_button.append(btn)
        elif position == 'l_body':
            self.__last_body_button.append(btn)
        elif position == 'footer':
            self.__footer_button.append(btn)

    def build_menu(self, b_cols=1, h_cols=8, fb_cols=2, lb_cols=2, f_cols=8):
        menu = [self.__button[i:i+b_cols]
                for i in range(0, len(self.__button), b_cols)]
        if self.__header_button:
            if len(self.__header_button) > h_cols:
                header_buttons = [self.__header_button[i:i+h_cols]
                                  for i in range(0, len(self.__header_button), h_cols)]
                menu = header_buttons + menu
            else:
                menu.insert(0, self.__header_button)
        if self.__first_body_button:
            if len(self.__first_body_button) > fb_cols:
                [menu.append(self.__first_body_button[i:i+fb_cols])
                 for i in range(0, len(self.__first_body_button), fb_cols)]
            else:
                menu.append(self.__first_body_button)
        if self.__last_body_button:
            if len(self.__last_body_button) > lb_cols:
                [menu.append(self.__last_body_button[i:i+lb_cols])
                 for i in range(0, len(self.__last_body_button), lb_cols)]
            else:
                menu.append(self.__last_body_button)
        if self.__footer_button:
            if len(self.__footer_button) > f_cols:
                [menu.append(self.__footer_button[i:i+f_cols])
                 for i in range(0, len(self.__footer_button), f_cols)]
            else:
                menu.append(self.__footer_button)
        return InlineKeyboardMarkup(menu)
