from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.enums import ButtonStyle

_MAP = {"danger": ButtonStyle.DANGER, "success": ButtonStyle.SUCCESS, "primary": ButtonStyle.PRIMARY}

def _auto_style(key, style):
    if isinstance(style, ButtonStyle): return style
    if style in _MAP: return _MAP[style]
    k = str(key).lower()
    if any(w in k for w in ("cancel", "close", "stop", "delete", "remove", "abort", "no", "reset", "ban")): return ButtonStyle.DANGER
    if any(w in k for w in ("done", "confirm", "yes", "start", "save", "ok", "accept", "leech", "mirror", "download")): return ButtonStyle.SUCCESS
    if any(w in k for w in ("stats", "refresh", "next", "prev", "back", "settings", "menu", "help", "status", "page")): return ButtonStyle.PRIMARY
    return ButtonStyle.DEFAULT

class ButtonMaker:
    def __init__(self):
        self.__button, self.__header_button, self.__first_body_button, self.__last_body_button, self.__footer_button = [], [], [], [], []
    def _add(self, btn, position):
        targets = {None: self.__button, "header": self.__header_button, "f_body": self.__first_body_button, "l_body": self.__last_body_button, "footer": self.__footer_button}
        if position in targets: targets[position].append(btn)
    def ubutton(self, key, link, position=None, style=None):
        self._add(InlineKeyboardButton(text=key, url=link, style=_auto_style(key, style)), position)
    def ibutton(self, key, data, position=None, style=None):
        self._add(InlineKeyboardButton(text=key, callback_data=data, style=_auto_style(key, style)), position)
    def build_menu(self, b_cols=1, h_cols=8, fb_cols=2, lb_cols=2, f_cols=8):
        menu = [self.__button[i:i+b_cols] for i in range(0, len(self.__button), b_cols)]
        if self.__header_button:
            menu = ([self.__header_button[i:i+h_cols] for i in range(0, len(self.__header_button), h_cols)] if len(self.__header_button) > h_cols else [self.__header_button]) + menu
        for btns, cols in [(self.__first_body_button, fb_cols), (self.__last_body_button, lb_cols), (self.__footer_button, f_cols)]:
            if btns: menu.extend([btns[i:i+cols] for i in range(0, len(btns), cols)] if len(btns) > cols else [btns])
        return InlineKeyboardMarkup(menu)
