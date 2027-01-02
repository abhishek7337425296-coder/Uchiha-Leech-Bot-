import inspect
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton

SUPPORTS_STYLE = "style" in inspect.signature(InlineKeyboardButton.__init__).parameters


def _style_button(text: str, style=None):
    t_str = str(text)
    lower = t_str.lower()

    if any(k in lower for k in ["enable", ": on", "on ✅", "true"]):
        if not t_str.startswith("✅"):
            t_str = f"✅ {t_str}"
        style = style or "success"
    elif any(k in lower for k in ["disable", ": off", "off ❌", "false"]):
        if not t_str.startswith("❌"):
            t_str = f"❌ {t_str}"
        style = style or "danger"
    elif any(k in lower for k in ["cancel", "stop", "close", "delete", "remove"]):
        if not any(t_str.startswith(e) for e in ["❌", "🛑", "🗑", "✖"]):
            t_str = f"🛑 {t_str}"
        style = style or "danger"
    elif any(k in lower for k in ["done", "save", "confirm", "start", "leech", "mirror"]):
        if not any(t_str.startswith(e) for e in ["✅", "🚀", "📥"]):
            t_str = f"🚀 {t_str}"
        style = style or "success"
    elif any(k in lower for k in ["setting", "back", "next", "prev", "menu", "audio", "sub", "quality", "pm"]):
        if not any(t_str.startswith(e) for e in ["⚙️", "◀️", "▶️", "🎬", "🤖"]):
            t_str = f"⚙️ {t_str}"
        style = style or "primary"

    return t_str, style


def _make_btn(text, url=None, callback_data=None, style=None):
    styled_text, resolved_style = _style_button(text, style)
    kwargs = {"text": styled_text}
    if url is not None:
        kwargs["url"] = url
    if callback_data is not None:
        kwargs["callback_data"] = callback_data
    if SUPPORTS_STYLE and resolved_style:
        kwargs["style"] = resolved_style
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
