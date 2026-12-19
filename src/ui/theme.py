"""视觉规范：配色、字体、通用控件样式。

主色是护眼绿：低饱和的灰绿底、纯白卡片、深墨绿文字，长时间盯着不刺眼。
红行＝已超时，黄行＝即将到期，这两个状态色在灰绿底上依然分得清。
"""
import customtkinter as ctk

# ---------------------------------------------------------------- 配色
BG = "#C3DDC8"          # 窗口底色（护眼灰绿）
CARD = "#FFFFFF"        # 卡片底色
LINE = "#D2E4D6"        # 分割线 / 描边
BORDER_STRONG = "#B2CCB8"   # 浮层等需要更明显一点的描边
FIELD = "#F0F6F1"       # 输入框底色

ACCENT = "#4C7F55"      # 主色：苔绿
ACCENT_HOVER = "#3D6B46"
ACCENT_SOFT = "#E5EFE8"
ACCENT_TEXT = "#3A6B45"

DANGER = "#C9342A"      # 超时（红）

# 整行状态底色
ROW_OVERDUE = "#F9D6CE"        # 已超时整行
ROW_OVERDUE_BORDER = "#EDB2A7"
ROW_SOON = "#FBF0C2"           # 即将到期整行
ROW_SOON_BORDER = "#E7D286"

TEXT = "#1F2D23"        # 主文字（近黑的墨绿）
SUB = "#566357"         # 次要文字
MUTED = "#8E9C91"       # 已完成 / 弱化文字

# 铺在窗口底色上的文字（浅绿底就用深绿字，不用反白）
ON_DARK = "#1B2C20"
ON_DARK_SOFT = "#32503B"
ON_DARK_DIM = "#57705E"

FONT_FAMILY = "Microsoft YaHei UI"

# ---------------------------------------------------------------- 字体
def font(size: int = 14, weight: str = "normal", overstrike: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight, overstrike=overstrike)


def apply_globals() -> None:
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("green")


# ---------------------------------------------------------------- 通用控件
def entry(parent, placeholder: str = "", height: int = 38, width: int = 140):
    return ctk.CTkEntry(
        parent, placeholder_text=placeholder, height=height, width=width,
        corner_radius=8, fg_color=FIELD, border_width=0,
        text_color=TEXT, placeholder_text_color=MUTED,
        font=font(13),
    )


def text_width(text: str, cjk: float = 11, ascii_: float = 6.5) -> float:
    """按中英文估算一行文字宽度，给胶囊类控件定宽用。"""
    return sum(cjk if ord(ch) > 127 else ascii_ for ch in text)


def tag(parent, text: str, fg: str, bg: str, font_size: int = 11, height: int = 20):
    return ctk.CTkLabel(
        parent, text=text, fg_color=bg, text_color=fg, corner_radius=6,
        font=font(font_size, "bold"), height=height,
        width=int(text_width(text, cjk=font_size, ascii_=font_size * 0.6)) + 16,
    )
