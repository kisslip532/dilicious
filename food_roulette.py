#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""今天吃什么 · 美食轮盘

一个零第三方依赖的 Python/Tkinter 桌面小程序：
从 30 道美食里随机抽一道，支持分类筛选、抽选动画和本次会话历史。

运行：
    python food_roulette.py

环境：
    Python 3.10+，Windows/macOS/Linux 均可运行（需要 Tkinter）。
"""

from __future__ import annotations

import math
import random
import tkinter as tk
import tkinter.font as tkfont
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Sequence

# ---------------------------------------------------------------------------
# 数据
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Category:
    name: str
    glyph: str
    color: str


CATEGORIES: tuple[Category, ...] = (
    Category("中式经典", "中", "#FF7A45"),
    Category("亚洲风味", "亚", "#F2C66D"),
    Category("西式料理", "西", "#6CA8FF"),
    Category("街头小吃", "街", "#61D7A4"),
    Category("甜品烘焙", "甜", "#F391B5"),
)

CATEGORY_MAP = {category.name: category for category in CATEGORIES}
CATEGORY_NAMES = tuple(category.name for category in CATEGORIES)


@dataclass(frozen=True)
class Food:
    name: str
    category: str
    note: str


def _food(name: str, category: str, note: str) -> Food:
    return Food(name=name, category=category, note=note)


FOODS: tuple[Food, ...] = (
    # 中式经典
    _food("麻辣火锅", "中式经典", "热气翻滚，把烦恼一起涮掉。"),
    _food("兰州牛肉面", "中式经典", "一清二白三红四绿，暖胃又暖心。"),
    _food("小笼包", "中式经典", "轻轻提、慢慢移，先开窗、后喝汤。"),
    _food("北京烤鸭", "中式经典", "酥皮蘸糖，卷饼配葱，仪式感拉满。"),
    _food("麻婆豆腐", "中式经典", "麻辣鲜香烫，一口就能干掉两碗饭。"),
    _food("扬州炒饭", "中式经典", "粒粒分明，配菜丰富，平凡里的讲究。"),
    # 亚洲风味
    _food("日式豚骨拉面", "亚洲风味", "浓汤挂面，溏心蛋是灵魂。"),
    _food("韩式石锅拌饭", "亚洲风味", "锅巴微脆，拌开就是一整碗满足。"),
    _food("泰式冬阴功", "亚洲风味", "酸辣鲜香，一秒唤醒味蕾。"),
    _food("越南河粉", "亚洲风味", "清汤牛肉配香草，轻盈又熨帖。"),
    _food("印度黄油鸡", "亚洲风味", "浓郁咖喱裹着嫩鸡，蘸饼刚刚好。"),
    _food("新加坡海南鸡饭", "亚洲风味", "鸡油香饭配嫩滑鸡肉，简单却上瘾。"),
    # 西式料理
    _food("意大利肉酱面", "西式料理", "慢炖肉酱挂满面条，经典不会出错。"),
    _food("玛格丽特披萨", "西式料理", "番茄、罗勒与芝士，简单就是王道。"),
    _food("法式香煎牛排", "西式料理", "外壳焦香、内里粉嫩，今晚对自己好点。"),
    _food("西班牙海鲜饭", "西式料理", "藏红花饭吸饱海味，锅底还有焦香。"),
    _food("美式芝士汉堡", "西式料理", "厚肉饼加流心芝士，快乐直接叠满。"),
    _food("奶油蘑菇烩饭", "西式料理", "每一粒米都裹着奶油香，温柔又治愈。"),
    # 街头小吃
    _food("煎饼果子", "街头小吃", "薄脆咔嚓一声，早餐界的顶流。"),
    _food("长沙臭豆腐", "街头小吃", "闻着上头，吃着真香，外脆里嫩。"),
    _food("西安肉夹馍", "街头小吃", "酥到掉渣的馍，夹着软烂腊汁肉。"),
    _food("台式盐酥鸡", "街头小吃", "九层塔香气一飘，谁能忍住不买一份。"),
    _food("章鱼小丸子", "街头小吃", "外脆内软，木鱼花在热气里跳舞。"),
    _food("墨西哥鸡肉卷", "街头小吃", "饼皮卷住鸡肉和蔬菜，路上也能大口吃。"),
    # 甜品烘焙
    _food("提拉米苏", "甜品烘焙", "咖啡与可可交织，给今天一个柔软收尾。"),
    _food("杨枝甘露", "甜品烘焙", "芒果、西柚、椰奶，清爽得刚刚好。"),
    _food("抹茶千层", "甜品烘焙", "微苦抹茶配轻盈奶油，层层都不腻。"),
    _food("草莓可颂", "甜品烘焙", "酥皮簌簌掉落，草莓酸甜正好。"),
    _food("港式双皮奶", "甜品烘焙", "奶香细腻，一勺下去心都软了。"),
    _food("巴斯克芝士蛋糕", "甜品烘焙", "焦香外壳包着流心芝士，浓郁到犯规。"),
)

CATEGORY_TAGLINES = {
    "中式经典": "熟悉的味道，稳稳的幸福",
    "亚洲风味": "一筷子飞到邻国",
    "西式料理": "今晚来点仪式感",
    "街头小吃": "边走边吃才够味",
    "甜品烘焙": "给胃留一个甜点位",
}


def validate_menu(foods: Sequence[Food] = FOODS) -> None:
    """校验菜单：30 道、名称唯一、分类合法且每类 6 道。"""
    if len(foods) != 30:
        raise ValueError(f"菜单需要恰好 30 道美食，当前为 {len(foods)} 道。")

    names = [food.name for food in foods]
    if len(set(names)) != len(names):
        duplicates = sorted({name for name in names if names.count(name) > 1})
        raise ValueError(f"美食名称重复：{'、'.join(duplicates)}")

    if any(food.category not in CATEGORY_MAP for food in foods):
        raise ValueError("存在未登记的分类。")

    for category in CATEGORY_NAMES:
        count = sum(food.category == category for food in foods)
        if count != 6:
            raise ValueError(f"分类「{category}」需要 6 道美食，当前为 {count} 道。")


# ---------------------------------------------------------------------------
# 抽选逻辑（和界面分离，便于测试）
# ---------------------------------------------------------------------------


class FoodSelector:
    """维护候选美食，并以系统随机源抽取。"""

    def __init__(
        self,
        foods: Sequence[Food] = FOODS,
        rng: random.Random | None = None,
    ) -> None:
        if not foods:
            raise ValueError("候选美食不能为空。")
        self.foods: tuple[Food, ...] = tuple(foods)
        self._rng = rng if rng is not None else random.SystemRandom()
        self.last_drawn: Food | None = None

    @property
    def rng(self) -> random.Random:
        return self._rng

    def pool(self, category: str | None = None) -> list[Food]:
        if category is None:
            return list(self.foods)
        if category not in CATEGORY_MAP:
            raise ValueError(f"未知分类：{category}")
        return [food for food in self.foods if food.category == category]

    def draw(self, category: str | None = None, avoid_previous: bool = True) -> Food:
        """抽取一道美食；开启 avoid_previous 时不会连续抽到同一道。"""
        candidates = self.pool(category)
        if not candidates:
            raise ValueError("当前范围没有可选美食。")

        previous = self.last_drawn
        if avoid_previous and len(candidates) > 1 and previous is not None:
            candidates = [food for food in candidates if food.name != previous.name]

        picked = self._rng.choice(candidates)
        self.last_drawn = picked
        return picked

    def reset_last(self) -> None:
        self.last_drawn = None


# ---------------------------------------------------------------------------
# 视觉设置与通用绘制工具
# ---------------------------------------------------------------------------

BG = "#09111F"
SURFACE = "#101D31"
SIDEBAR_FILL = "#0E1A2C"
SURFACE_HOVER = "#172840"
CHIP_FILL = "#16243A"
BORDER = "#21334D"
TEXT = "#F5F7FB"
TEXT_SOFT = "#A6B4C8"
TEXT_MUTED = "#7F90A8"
TEXT_FAINT = "#5E708A"
ACCENT = "#FF7A45"
ACCENT_HOVER = "#FF946B"
ACCENT_INK = "#24150D"
GREEN = "#61D7A4"

UI_FONT = "Microsoft YaHei UI"
DISPLAY_FONT = "Bahnschrift"

WINDOW_TITLE = "今天吃什么 · 美食轮盘"
SPIN_FRAMES = 16


def blend(foreground: str, background: str, alpha: float) -> str:
    """把 foreground 以 alpha 比例混到 background 上，模拟半透明。"""
    alpha = max(0.0, min(1.0, alpha))
    fg = foreground.lstrip("#")
    bg = background.lstrip("#")
    r1, g1, b1 = (int(fg[i : i + 2], 16) for i in (0, 2, 4))
    r2, g2, b2 = (int(bg[i : i + 2], 16) for i in (0, 2, 4))
    return "#{:02X}{:02X}{:02X}".format(
        round(r1 * alpha + r2 * (1 - alpha)),
        round(g1 * alpha + g2 * (1 - alpha)),
        round(b1 * alpha + b2 * (1 - alpha)),
    )


def rounded_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    radius: float,
    **kwargs: object,
) -> int:
    """用平滑多边形画出圆角矩形。"""
    radius = max(0.0, min(radius, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [
        x1 + radius,
        y1,
        x1 + radius,
        y1,
        x2 - radius,
        y1,
        x2 - radius,
        y1,
        x2,
        y1,
        x2,
        y1 + radius,
        x2,
        y1 + radius,
        x2,
        y2 - radius,
        x2,
        y2 - radius,
        x2,
        y2,
        x2 - radius,
        y2,
        x2 - radius,
        y2,
        x1 + radius,
        y2,
        x1 + radius,
        y2,
        x1,
        y2,
        x1,
        y2 - radius,
        x1,
        y2 - radius,
        x1,
        y1 + radius,
        x1,
        y1 + radius,
        x1,
        y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=36, **kwargs)


# ---------------------------------------------------------------------------
# 基础控件
# ---------------------------------------------------------------------------


class CanvasButton(tk.Canvas):
    """支持悬停、禁用、选中状态的自绘按钮。"""

    def __init__(
        self,
        master: tk.Misc,
        *,
        text: str,
        command: Callable[[], None] | None = None,
        width: int = 180,
        height: int = 48,
        radius: int = 14,
        fill: str,
        hover_fill: str,
        text_color: str,
        font: tuple = (UI_FONT, 10, "bold"),
        bg: str = BG,
        outline: str = "",
        hover_outline: str | None = None,
        dot_color: str | None = None,
        selected_fill: str | None = None,
        selected_text: str | None = None,
        selected_outline: str | None = None,
        selected_dot: str | None = None,
        disabled_fill: str | None = None,
        disabled_text: str | None = None,
        disabled_outline: str | None = None,
        dim_disabled: bool = True,
    ) -> None:
        super().__init__(
            master,
            width=width,
            height=height,
            bg=bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=0,
        )
        self._text = text
        self._command = command
        self._radius = radius
        self._fill = fill
        self._hover_fill = hover_fill
        self._text_color = text_color
        self._font_spec = font
        self._font = tkfont.Font(font=font)
        self._outline = outline
        self._hover_outline = hover_outline
        self._dot_color = dot_color
        self._selected_fill = selected_fill
        self._selected_text = selected_text
        self._selected_outline = selected_outline
        self._selected_dot = selected_dot
        self._disabled_fill = disabled_fill or fill
        self._disabled_text = disabled_text or TEXT_FAINT
        self._disabled_outline = (
            disabled_outline if disabled_outline is not None else self._outline
        )
        self._dim_disabled = dim_disabled
        self._enabled = True
        self._selected = False
        self._hover = False
        self._pressed = False
        self._cw = width
        self._ch = height

        self.bind("<Configure>", self._on_configure)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self._redraw()

    # -- 对外接口 ---------------------------------------------------------
    def set_text(self, text: str) -> None:
        if text != self._text:
            self._text = text
            self._redraw()

    def set_enabled(self, enabled: bool) -> None:
        enabled = bool(enabled)
        if enabled == self._enabled:
            return
        self._enabled = enabled
        if not enabled:
            self._hover = False
            self._pressed = False
        self.configure(cursor="hand2" if enabled else "arrow")
        self._redraw()

    def set_selected(self, selected: bool) -> None:
        selected = bool(selected)
        if selected != self._selected:
            self._selected = selected
            self._redraw()

    def invoke(self) -> None:
        if self._enabled and self._command is not None:
            self._command()

    # -- 内部绘制 ---------------------------------------------------------
    def _on_configure(self, event: tk.Event) -> None:
        if event.width != self._cw or event.height != self._ch:
            self._cw = max(1, event.width)
            self._ch = max(1, event.height)
            self._redraw()

    def _on_enter(self, _event: tk.Event) -> None:
        self._hover = True
        if self._enabled:
            self._redraw()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hover = False
        self._pressed = False
        self._redraw()

    def _on_press(self, _event: tk.Event) -> None:
        if not self._enabled:
            return
        self._pressed = True
        self._redraw()

    def _on_release(self, _event: tk.Event) -> None:
        should_invoke = self._enabled and self._pressed and self._hover
        self._pressed = False
        if not self._enabled:
            return
        self._redraw()
        if should_invoke:
            self.invoke()

    def _redraw(self) -> None:
        self.delete("all")
        w = max(1, self._cw)
        h = max(1, self._ch)

        selected = self._selected and self._selected_fill is not None
        if not self._enabled and self._dim_disabled:
            fill = self._disabled_fill
            text_color = self._disabled_text
            outline = self._disabled_outline
            dot = self._disabled_text
        elif selected:
            fill = self._selected_fill or self._fill
            text_color = self._selected_text or self._text_color
            outline = (
                self._selected_outline
                if self._selected_outline is not None
                else self._outline
            )
            dot = self._selected_dot or self._dot_color or text_color
        else:
            fill = self._hover_fill if self._hover else self._fill
            text_color = self._text_color
            outline = (
                self._hover_outline
                if self._hover and self._hover_outline is not None
                else self._outline
            )
            dot = self._dot_color or text_color

        if not self._enabled and selected and not self._dim_disabled:
            # 不可点击但仍保持当前选中视觉。
            fill = self._selected_fill or self._fill
            text_color = self._selected_text or self._text_color
            outline = (
                self._selected_outline
                if self._selected_outline is not None
                else self._outline
            )
            dot = self._selected_dot or self._dot_color or text_color

        rounded_rect(
            self,
            1,
            1,
            w - 1,
            h - 1,
            min(self._radius, h / 2 - 1),
            fill=fill,
            outline=outline if outline else fill,
            width=1,
        )

        text_width = self._font.measure(self._text)
        dot_size = 6 if dot and self._dot_color else 0
        gap = 7 if dot_size else 0
        total_width = text_width + dot_size + gap
        start_x = (w - total_width) / 2
        center_y = h / 2 + (1 if self._pressed else 0)

        if dot_size:
            self.create_oval(
                start_x,
                center_y - dot_size / 2,
                start_x + dot_size,
                center_y + dot_size / 2,
                fill=dot,
                outline="",
            )
        self.create_text(
            start_x + dot_size + gap,
            center_y,
            text=self._text,
            anchor="w",
            fill=text_color,
            font=self._font,
        )


class ToggleSwitch(tk.Canvas):
    """轻量开关。"""

    def __init__(
        self,
        master: tk.Misc,
        *,
        on: bool = True,
        command: Callable[[bool], None] | None = None,
        bg: str = SIDEBAR_FILL,
    ) -> None:
        super().__init__(
            master,
            width=46,
            height=26,
            bg=bg,
            highlightthickness=0,
            bd=0,
            cursor="hand2",
            takefocus=0,
        )
        self._on = bool(on)
        self._command = command
        self._enabled = True
        self._hover = False
        self.bind("<Button-1>", self._toggle)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self._redraw()

    def _on_enter(self, _event: tk.Event) -> None:
        self._hover = True
        self._redraw()

    def _on_leave(self, _event: tk.Event) -> None:
        self._hover = False
        self._redraw()

    def _toggle(self, _event: tk.Event) -> None:
        self.toggle()

    def toggle(self) -> None:
        if not self._enabled:
            return
        self.set_on(not self._on, notify=True)

    def set_on(self, on: bool, *, notify: bool = False) -> None:
        on = bool(on)
        if on == self._on:
            return
        self._on = on
        self._redraw()
        if notify and self._command is not None:
            self._command(self._on)

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = bool(enabled)
        self.configure(cursor="hand2" if self._enabled else "arrow")
        self._redraw()

    def is_on(self) -> bool:
        return self._on

    def _redraw(self) -> None:
        self.delete("all")
        w = int(self.cget("width"))
        h = int(self.cget("height"))
        if self._enabled:
            track = ACCENT if self._on else blend("#6D7E96", SIDEBAR_FILL, 0.28)
        else:
            track = blend(ACCENT if self._on else "#6D7E96", SIDEBAR_FILL, 0.35)
        if self._hover and self._enabled:
            track = blend("#FFFFFF", track, 0.07)

        rounded_rect(self, 1, 3, w - 1, h - 3, (h - 6) / 2, fill=track, outline=track)
        diameter = h - 10
        if self._on:
            x = w - diameter - 4
        else:
            x = 4
        y = (h - diameter) / 2
        self.create_oval(
            x,
            y,
            x + diameter,
            y + diameter,
            fill="#FFFFFF" if self._enabled else "#C3CCD8",
            outline="",
        )


class RoundedPanel(tk.Canvas):
    """带圆角背景、可承载普通 Tk 控件的面板。"""

    def __init__(
        self,
        master: tk.Misc,
        *,
        fill: str = SIDEBAR_FILL,
        bg: str = BG,
        radius: int = 22,
        padding: int = 22,
        outline: str = BORDER,
    ) -> None:
        super().__init__(master, bg=bg, highlightthickness=0, bd=0)
        self._fill = fill
        self._radius = radius
        self._padding = padding
        self._outline = outline
        self.inner = tk.Frame(self, bg=fill)
        self._window = self.create_window(
            padding,
            padding,
            anchor="nw",
            window=self.inner,
        )
        self.bind("<Configure>", self._sync)
        self._cw = 1
        self._ch = 1

    @property
    def fill(self) -> str:
        return self._fill

    def _sync(self, event: tk.Event | None = None) -> None:
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1:
            return
        if event is None and (w, h) == (self._cw, self._ch):
            return
        self._cw, self._ch = w, h
        self.delete("panel_bg")
        rounded_rect(
            self,
            0.5,
            0.5,
            w - 0.5,
            h - 0.5,
            self._radius,
            fill=self._fill,
            outline=self._outline,
            width=1,
            tags="panel_bg",
        )
        self.tag_lower("panel_bg")
        self.coords(self._window, self._padding, self._padding)
        self.itemconfigure(
            self._window,
            width=max(1, w - self._padding * 2),
            height=max(1, h - self._padding * 2),
        )


# ---------------------------------------------------------------------------
# 结果卡片
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HistoryEntry:
    food: Food
    drawn_at: str
    number: int


class ResultCard(tk.Canvas):
    """左侧主卡片：待机、滚动、结果三种状态。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(
            master,
            bg=BG,
            highlightthickness=0,
            bd=0,
        )
        self.mode = "idle"
        self.food: Food | None = None
        self.draw_no = 0
        self.scope_label = "全部美食"
        self.range_count = 30
        self._spin_step = 0
        self._cw = 1
        self._ch = 1

        self._f_eyebrow = tkfont.Font(family=DISPLAY_FONT, size=8, weight="bold")
        self._f_scope = tkfont.Font(family=UI_FONT, size=8)
        self._f_category = tkfont.Font(
            family=UI_FONT, size=9, weight="bold"
        )
        self._f_note = tkfont.Font(family=UI_FONT, size=10)
        self._f_footer = tkfont.Font(family=UI_FONT, size=8)
        self._f_footer_en = tkfont.Font(family=DISPLAY_FONT, size=8, weight="bold")
        self._f_titles = [
            tkfont.Font(family=UI_FONT, size=size, weight="bold")
            for size in (28, 25, 22)
        ]
        self._f_idle_titles = [
            tkfont.Font(family=UI_FONT, size=size, weight="bold")
            for size in (24, 21, 18)
        ]

        self.bind("<Configure>", self._on_configure)

    # -- 状态接口 ---------------------------------------------------------
    def set_scope(self, label: str, count: int) -> None:
        self.scope_label = label
        self.range_count = count
        self._redraw()

    def show_idle(self) -> None:
        self.mode = "idle"
        self.food = None
        self.draw_no = 0
        self._spin_step = 0
        self._redraw()

    def show_spinning(self, food: Food, step: int) -> None:
        self.mode = "spinning"
        self.food = food
        self._spin_step = step
        self._redraw()

    def show_result(self, food: Food, draw_no: int) -> None:
        self.mode = "result"
        self.food = food
        self.draw_no = draw_no
        self._redraw()

    # -- 绘制 -------------------------------------------------------------
    def _on_configure(self, event: tk.Event) -> None:
        if event.width != self._cw or event.height != self._ch:
            self._cw = max(1, event.width)
            self._ch = max(1, event.height)
            self._redraw()

    def _fit_title(self, text: str, fonts: Sequence[tkfont.Font], max_width: float) -> tkfont.Font:
        for font in fonts:
            if font.measure(text) <= max_width:
                return font
        return fonts[-1]

    def _redraw(self) -> None:
        self.delete("all")
        w = max(200, self.winfo_width() if self.winfo_width() > 1 else self._cw)
        h = max(260, self.winfo_height() if self.winfo_height() > 1 else self._ch)
        if w <= 10 or h <= 10:
            return

        category = CATEGORY_MAP.get(self.food.category) if self.food else None
        accent = category.color if category else ACCENT
        is_result = self.mode == "result"
        is_spinning = self.mode == "spinning"

        rounded_rect(
            self,
            1,
            1,
            w - 1,
            h - 1,
            24,
            fill=SURFACE,
            outline=blend(accent, BORDER, 0.35) if is_result else BORDER,
            width=1,
        )
        # 顶部的一小段强调线
        self.create_line(
            30,
            4,
            w - 30,
            4,
            fill=blend(accent, SURFACE, 0.5),
            width=2,
        )

        # 隐约的转盘刻度
        wheel_cx = w / 2
        wheel_cy = h * 0.47
        wheel_r = max(105, min(w * 0.34, h * 0.35, 178))
        angle_offset = self._spin_step * 13 if is_spinning else 0
        for index in range(24):
            angle = math.radians(angle_offset + index * 15)
            if index % 6 == 0:
                inner, alpha, width = wheel_r - 9, 0.30, 2
            elif index % 3 == 0:
                inner, alpha, width = wheel_r - 6, 0.20, 1
            else:
                inner, alpha, width = wheel_r - 3, 0.12, 1
            self.create_line(
                wheel_cx + math.cos(angle) * inner,
                wheel_cy + math.sin(angle) * inner,
                wheel_cx + math.cos(angle) * (wheel_r + 7),
                wheel_cy + math.sin(angle) * (wheel_r + 7),
                fill=blend(accent, SURFACE, alpha),
                width=width,
            )
        self.create_oval(
            wheel_cx - wheel_r,
            wheel_cy - wheel_r,
            wheel_cx + wheel_r,
            wheel_cy + wheel_r,
            outline=blend(accent, SURFACE, 0.12),
            width=1,
        )
        self.create_oval(
            wheel_cx - wheel_r + 16,
            wheel_cy - wheel_r + 16,
            wheel_cx + wheel_r - 16,
            wheel_cy + wheel_r - 16,
            outline=blend(accent, SURFACE, 0.07),
            width=1,
        )

        # 顶栏
        dot_color = accent if not is_spinning else blend(
            accent, "#FFFFFF", 0.12 if self._spin_step % 2 else 0.0
        )
        self.create_oval(31, 29, 38, 36, fill=dot_color, outline="")
        if is_spinning:
            eyebrow = "CHOOSING FOR YOU"
        elif is_result:
            eyebrow = "TODAY'S PICK"
        else:
            eyebrow = "FOOD ROULETTE"
        self.create_text(
            46,
            32,
            text=eyebrow,
            anchor="w",
            fill=blend(accent, SURFACE, 0.92),
            font=self._f_eyebrow,
        )
        self.create_text(
            w - 31,
            32,
            text=f"{self.scope_label}  ·  {self.range_count} 道",
            anchor="e",
            fill=TEXT_MUTED,
            font=self._f_scope,
        )

        # 中间信息
        mid_y = h * 0.47
        if self.mode == "idle":
            pill_text = f"{self.range_count} 道候选"
            title = "把选择交给运气。"
            note = "不用纠结，点击下方按钮，随机挑一道今天的美食。"
            title_font = self._fit_title(title, self._f_idle_titles, w - 110)
            note_color = TEXT_SOFT
        elif self.mode == "spinning" and self.food is not None:
            pill_text = self.food.category
            title = self.food.name
            note = "先别急，答案马上揭晓…"
            title_font = self._fit_title(title, self._f_titles, w - 110)
            note_color = TEXT_MUTED
        elif self.food is not None:
            pill_text = self.food.category
            title = self.food.name
            note = self.food.note
            title_font = self._fit_title(title, self._f_titles, w - 110)
            note_color = TEXT_SOFT
        else:
            pill_text = f"{self.range_count} 道候选"
            title = "把选择交给运气。"
            note = "点击下方按钮，随机挑一道今天的美食。"
            title_font = self._fit_title(title, self._f_idle_titles, w - 110)
            note_color = TEXT_SOFT

        pill_text_width = self._f_category.measure(pill_text)
        pill_w = pill_text_width + 30
        pill_h = 26
        pill_y = mid_y - 94
        rounded_rect(
            self,
            w / 2 - pill_w / 2,
            pill_y,
            w / 2 + pill_w / 2,
            pill_y + pill_h,
            13,
            fill=blend(accent, SURFACE, 0.15),
            outline=blend(accent, SURFACE, 0.30),
            width=1,
        )
        self.create_text(
            w / 2,
            pill_y + pill_h / 2,
            text=pill_text,
            fill=blend(accent, "#FFFFFF", 0.25),
            font=self._f_category,
        )

        self.create_text(
            w / 2,
            mid_y - 10,
            text=title,
            fill=TEXT,
            font=title_font,
            width=w - 100,
            anchor="center",
            justify="center",
        )
        self.create_text(
            w / 2,
            mid_y + 58,
            text=note,
            fill=note_color,
            font=self._f_note,
            width=min(w - 130, 540),
            anchor="center",
            justify="center",
        )

        # 底栏
        self.create_line(
            30,
            h - 65,
            w - 30,
            h - 65,
            fill=blend(BORDER, SURFACE, 0.7),
            width=1,
        )
        if is_spinning:
            footer_left = "命运正在挑选…"
            footer_right = "GOOD THINGS TAKE A SECOND"
        elif is_result:
            footer_left = "结果已锁定 · 按空格键再抽一次"
            footer_right = f"DRAW {self.draw_no:02d}"
        else:
            footer_left = "按空格键也可以快速抽选"
            footer_right = "30 DISHES"

        status_dot = GREEN if is_result else blend(accent, SURFACE, 0.65)
        self.create_oval(32, h - 42, 38, h - 36, fill=status_dot, outline="")
        self.create_text(
            46,
            h - 40,
            text=footer_left,
            anchor="w",
            fill=TEXT_MUTED if not is_result else TEXT_SOFT,
            font=self._f_footer,
        )
        self.create_text(
            w - 31,
            h - 40,
            text=footer_right,
            anchor="e",
            fill=TEXT_FAINT,
            font=self._f_footer_en,
        )


# ---------------------------------------------------------------------------
# 全部菜单窗口
# ---------------------------------------------------------------------------


class MenuWindow(tk.Toplevel):
    """以五列展示全部 30 道美食。"""

    def __init__(
        self,
        owner: tk.Misc,
        *,
        on_close: Callable[[], None],
    ) -> None:
        super().__init__(owner)
        self._owner = owner
        self._on_close_callback = on_close
        self._closed = False
        self.title("全部菜单 · 今天吃什么")
        self.configure(bg=BG)
        self.resizable(False, False)
        self.transient(owner)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.bind("<Escape>", lambda _event: self.close())

        screen_w = self.winfo_screenwidth()
        width = min(990, max(900, screen_w - 100))
        height = 520
        self.geometry(f"{width}x{height}")
        self._build(width)
        self._place_over_owner(width, height)
        self._activate_after: str | None = self.after(60, self._activate)

    def _activate(self) -> None:
        self._activate_after = None
        if self._closed or not self.winfo_exists():
            return
        try:
            self.grab_set()
            self.focus_force()
        except tk.TclError:
            pass

    def _place_over_owner(self, width: int, height: int) -> None:
        self.update_idletasks()
        owner_x = self._owner.winfo_rootx()
        owner_y = self._owner.winfo_rooty()
        owner_w = self._owner.winfo_width()
        owner_h = self._owner.winfo_height()
        x = max(20, owner_x + (owner_w - width) // 2)
        y = max(20, owner_y + (owner_h - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _build(self, width: int) -> None:
        header = tk.Frame(self, bg=BG)
        header.pack(fill="x", padx=30, pady=(24, 18))

        title_box = tk.Frame(header, bg=BG)
        title_box.pack(side="left")
        tk.Label(
            title_box,
            text="全部菜单",
            bg=BG,
            fg=TEXT,
            font=(UI_FONT, 19, "bold"),
            anchor="w",
        ).pack(anchor="w")
        tk.Label(
            title_box,
            text="5 个类别 · 30 道美食 · 每次等概率抽取",
            bg=BG,
            fg=TEXT_MUTED,
            font=(UI_FONT, 9),
            anchor="w",
        ).pack(anchor="w", pady=(5, 0))

        close_button = CanvasButton(
            header,
            text="关闭  Esc",
            command=self.close,
            width=108,
            height=38,
            radius=11,
            fill=SURFACE,
            hover_fill=SURFACE_HOVER,
            text_color=TEXT_SOFT,
            font=(UI_FONT, 9),
            bg=BG,
            outline=BORDER,
            hover_outline=blend(ACCENT, BORDER, 0.35),
        )
        close_button.pack(side="right", pady=(6, 0))

        content = tk.Frame(self, bg=BG)
        content.pack(fill="both", expand=True, padx=30, pady=(0, 26))
        for column in range(5):
            content.grid_columnconfigure(column, weight=1, uniform="menu-columns")
        content.grid_rowconfigure(0, weight=1)

        food_index = 0
        for column, category in enumerate(CATEGORIES):
            panel = RoundedPanel(
                content,
                fill=blend(category.color, SURFACE, 0.055),
                bg=BG,
                radius=16,
                padding=14,
                outline=blend(category.color, SURFACE, 0.18),
            )
            panel.grid(
                row=0,
                column=column,
                sticky="nsew",
                padx=(0 if column == 0 else 5, 0 if column == 4 else 5),
            )
            box = panel.inner

            cat_header = tk.Frame(box, bg=panel.fill)
            cat_header.pack(fill="x")
            badge = tk.Canvas(
                cat_header,
                width=22,
                height=22,
                bg=panel.fill,
                highlightthickness=0,
                bd=0,
            )
            badge.pack(side="left", padx=(0, 7))
            rounded_rect(
                badge,
                1,
                1,
                21,
                21,
                6,
                fill=blend(category.color, panel.fill, 0.16),
                outline=blend(category.color, panel.fill, 0.28),
            )
            badge.create_text(
                11,
                11,
                text=category.glyph,
                fill=category.color,
                font=(UI_FONT, 8, "bold"),
            )
            tk.Label(
                cat_header,
                text=category.name,
                bg=panel.fill,
                fg=TEXT,
                font=(UI_FONT, 10, "bold"),
                anchor="w",
            ).pack(side="left")
            tk.Label(
                cat_header,
                text="6 道",
                bg=panel.fill,
                fg=TEXT_MUTED,
                font=(DISPLAY_FONT, 8),
            ).pack(side="right")

            separator = tk.Frame(box, height=1, bg=blend(category.color, panel.fill, 0.18))
            separator.pack(fill="x", pady=(10, 8))

            tk.Label(
                box,
                text=CATEGORY_TAGLINES[category.name],
                bg=panel.fill,
                fg=blend(category.color, TEXT_SOFT, 0.55),
                font=(UI_FONT, 8),
                anchor="w",
            ).pack(side="bottom", pady=(10, 0))

            for _local_index in range(6):
                food = FOODS[food_index]
                food_index += 1
                row = tk.Frame(box, bg=panel.fill)
                row.pack(fill="x", pady=4)
                tk.Label(
                    row,
                    text=f"{food_index:02d}",
                    bg=panel.fill,
                    fg=category.color,
                    font=(DISPLAY_FONT, 8, "bold"),
                    width=3,
                    anchor="w",
                ).pack(side="left")
                tk.Label(
                    row,
                    text=food.name,
                    bg=panel.fill,
                    fg=TEXT_SOFT,
                    font=(UI_FONT, 10),
                    anchor="w",
                    justify="left",
                ).pack(side="left", fill="x", expand=True)

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._activate_after is not None:
            try:
                self.after_cancel(self._activate_after)
            except tk.TclError:
                pass
            self._activate_after = None
        try:
            self.grab_release()
        except tk.TclError:
            pass
        try:
            self.destroy()
        finally:
            self._on_close_callback()


# ---------------------------------------------------------------------------
# 主应用
# ---------------------------------------------------------------------------


class FoodRouletteApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title(WINDOW_TITLE)
        self.configure(bg=BG)
        self.minsize(960, 640)
        self.option_add("*tearOff", False)
        self._window_icon: tk.PhotoImage | None = None
        self._apply_window_icon()

        self.selector = FoodSelector()
        self._category: str | None = None
        self._avoid_repeat = True
        self._spinning = False
        self._pending_food: Food | None = None
        self._pending_number = 0
        self._spin_step = 0
        self._after_id: str | None = None
        self._draw_count = 0
        self._history: list[HistoryEntry] = []
        self._chips: dict[str | None, CanvasButton] = {}
        self._menu_window: MenuWindow | None = None

        self._build_ui()
        self._apply_geometry()
        self.bind("<space>", self._on_space)
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._update_history()
        self._focus_after: str | None = self.after(120, self._focus_self)

    def _focus_self(self) -> None:
        self._focus_after = None
        if self.winfo_exists():
            self.focus_set()

    # -- 窗口 -------------------------------------------------------------
    def _apply_window_icon(self) -> None:
        icon_path = Path(__file__).resolve().with_name("icon.png")
        if not icon_path.exists():
            return
        try:
            self._window_icon = tk.PhotoImage(file=str(icon_path))
            self.iconphoto(True, self._window_icon)
        except tk.TclError:
            self._window_icon = None

    def _apply_geometry(self) -> None:
        self.update_idletasks()
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        width = max(960, min(1100, screen_w - 120))
        height = max(640, min(700, screen_h - 120))
        x = max(0, (screen_w - width) // 2)
        y = max(0, (screen_h - height) // 2 - 16)
        self.geometry(f"{width}x{height}+{x}+{y}")

    # -- 界面构建 ---------------------------------------------------------
    def _build_ui(self) -> None:
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        outer = tk.Frame(self, bg=BG)
        outer.grid(row=0, column=0, sticky="nsew", padx=32, pady=(20, 16))
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(1, weight=1)

        self._build_header(outer)

        content = tk.Frame(outer, bg=BG)
        content.grid(row=1, column=0, sticky="nsew", pady=(18, 0))
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=3, minsize=520)
        content.grid_columnconfigure(1, weight=2, minsize=330)

        self._build_left(content)
        self._build_sidebar(content)
        self._build_footer(outer)

    def _build_header(self, parent: tk.Frame) -> None:
        header = tk.Frame(parent, bg=BG)
        header.grid(row=0, column=0, sticky="ew")

        logo = tk.Canvas(
            header,
            width=48,
            height=48,
            bg=BG,
            highlightthickness=0,
            bd=0,
        )
        logo.pack(side="left")
        rounded_rect(logo, 2, 2, 46, 46, 14, fill=ACCENT, outline=ACCENT)
        logo.create_text(
            24,
            24,
            text="食",
            fill=ACCENT_INK,
            font=(UI_FONT, 19, "bold"),
        )
        logo.create_oval(35, 7, 41, 13, fill="#FFD0BC", outline="")

        title_box = tk.Frame(header, bg=BG)
        title_box.pack(side="left", padx=(13, 0))
        tk.Label(
            title_box,
            text="FOOD ROULETTE  ·  30 DISHES",
            bg=BG,
            fg=blend(ACCENT, TEXT, 0.15),
            font=(DISPLAY_FONT, 8, "bold"),
            anchor="w",
        ).pack(anchor="w", pady=(2, 1))
        tk.Label(
            title_box,
            text="今天，吃点好的。",
            bg=BG,
            fg=TEXT,
            font=(UI_FONT, 18, "bold"),
            anchor="w",
        ).pack(anchor="w")

        self.menu_button = CanvasButton(
            header,
            text="全部菜单",
            command=self._open_menu,
            width=118,
            height=40,
            radius=12,
            fill=SURFACE,
            hover_fill=SURFACE_HOVER,
            text_color=TEXT_SOFT,
            font=(UI_FONT, 9),
            bg=BG,
            outline=BORDER,
            hover_outline=blend(ACCENT, BORDER, 0.35),
        )
        self.menu_button.pack(side="right", pady=(4, 0))

    def _build_left(self, parent: tk.Frame) -> None:
        left = tk.Frame(parent, bg=BG)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 18))
        left.grid_rowconfigure(0, weight=1)
        left.grid_columnconfigure(0, weight=1)

        self.card = ResultCard(left)
        self.card.grid(row=0, column=0, sticky="nsew")

        actions = tk.Frame(left, bg=BG)
        actions.grid(row=1, column=0, sticky="ew", pady=(16, 0))

        self.primary_button = CanvasButton(
            actions,
            text="开始抽选",
            command=self._begin_draw,
            width=208,
            height=52,
            radius=16,
            fill=ACCENT,
            hover_fill=ACCENT_HOVER,
            text_color=ACCENT_INK,
            font=(UI_FONT, 11, "bold"),
            bg=BG,
            disabled_fill=blend(ACCENT, BG, 0.30),
            disabled_text=blend(TEXT_FAINT, BG, 0.25),
            disabled_outline=blend(ACCENT, BG, 0.30),
        )
        self.primary_button.pack(side="left")

        self.clear_button = CanvasButton(
            actions,
            text="清空记录",
            command=self._clear_history,
            width=112,
            height=52,
            radius=16,
            fill=BG,
            hover_fill=SURFACE,
            text_color=TEXT_SOFT,
            font=(UI_FONT, 10),
            bg=BG,
            outline=BORDER,
            hover_outline=blend(TEXT_MUTED, BORDER, 0.5),
            disabled_fill=BG,
            disabled_text=blend(TEXT_FAINT, BG, 0.4),
            disabled_outline=blend(BORDER, BG, 0.45),
        )
        self.clear_button.pack(side="left", padx=(12, 0))
        self.clear_button.set_enabled(False)

        tk.Label(
            actions,
            text="空格键 / SPACE",
            bg=BG,
            fg=TEXT_FAINT,
            font=(DISPLAY_FONT, 8),
        ).pack(side="right", pady=(4, 0))

    def _section_header(
        self,
        parent: tk.Misc,
        title: str,
        meta: str,
    ) -> tuple[tk.Label, tk.Label]:
        row = tk.Frame(parent, bg=SIDEBAR_FILL)
        row.pack(fill="x")
        title_label = tk.Label(
            row,
            text=title,
            bg=SIDEBAR_FILL,
            fg=TEXT,
            font=(UI_FONT, 11, "bold"),
            anchor="w",
        )
        title_label.pack(side="left")
        meta_label = tk.Label(
            row,
            text=meta,
            bg=SIDEBAR_FILL,
            fg=TEXT_MUTED,
            font=(DISPLAY_FONT, 8),
            anchor="e",
        )
        meta_label.pack(side="right")
        return title_label, meta_label

    def _separator(self, parent: tk.Misc) -> None:
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", pady=15)

    def _build_sidebar(self, parent: tk.Frame) -> None:
        panel = RoundedPanel(
            parent,
            fill=SIDEBAR_FILL,
            bg=BG,
            radius=22,
            padding=22,
            outline=BORDER,
        )
        panel.grid(row=0, column=1, sticky="nsew")
        box = panel.inner

        # 筛选范围
        _, self.range_count_label = self._section_header(
            box, "选择范围", "30 道"
        )
        chips = tk.Frame(box, bg=SIDEBAR_FILL)
        chips.pack(fill="x", pady=(12, 0))
        for column in range(3):
            chips.grid_columnconfigure(column, weight=1, uniform="chips")

        chip_specs: list[tuple[str | None, str, str]] = [
            (None, "全部", ACCENT),
            (CATEGORIES[0].name, CATEGORIES[0].name, CATEGORIES[0].color),
            (CATEGORIES[1].name, CATEGORIES[1].name, CATEGORIES[1].color),
            (CATEGORIES[2].name, CATEGORIES[2].name, CATEGORIES[2].color),
            (CATEGORIES[3].name, CATEGORIES[3].name, CATEGORIES[3].color),
            (CATEGORIES[4].name, CATEGORIES[4].name, CATEGORIES[4].color),
        ]
        for index, (key, label, color) in enumerate(chip_specs):
            row, column = divmod(index, 3)
            chip = CanvasButton(
                chips,
                text=label,
                command=lambda value=key: self._select_category(value),
                width=90,
                height=34,
                radius=10,
                fill=CHIP_FILL,
                hover_fill=SURFACE_HOVER,
                text_color=TEXT_SOFT,
                font=(UI_FONT, 9),
                bg=SIDEBAR_FILL,
                outline=BORDER,
                hover_outline=blend(color, BORDER, 0.45),
                dot_color=color,
                selected_fill=color,
                selected_text=ACCENT_INK,
                selected_outline=color,
                selected_dot=ACCENT_INK,
                dim_disabled=False,
            )
            chip.grid(
                row=row,
                column=column,
                sticky="ew",
                padx=(0 if column == 0 else 4, 0 if column == 2 else 4),
                pady=(0, 6) if row == 0 else (0, 0),
            )
            self._chips[key] = chip
            if key is None:
                chip.set_selected(True)

        self._separator(box)

        # 设置
        self._section_header(box, "抽选设置", "SMART")
        setting_row = tk.Frame(box, bg=SIDEBAR_FILL)
        setting_row.pack(fill="x", pady=(10, 0))
        setting_text = tk.Frame(setting_row, bg=SIDEBAR_FILL)
        setting_text.pack(side="left", fill="x", expand=True)
        setting_title = tk.Label(
            setting_text,
            text="避开上一次",
            bg=SIDEBAR_FILL,
            fg=TEXT,
            font=(UI_FONT, 10),
            anchor="w",
        )
        setting_title.pack(anchor="w")
        setting_desc = tk.Label(
            setting_text,
            text="不会连续抽到同一道菜",
            bg=SIDEBAR_FILL,
            fg=TEXT_MUTED,
            font=(UI_FONT, 8),
            anchor="w",
        )
        setting_desc.pack(anchor="w", pady=(3, 0))
        self.avoid_switch = ToggleSwitch(
            setting_row,
            on=True,
            command=self._set_avoid_repeat,
            bg=SIDEBAR_FILL,
        )
        self.avoid_switch.pack(side="right", padx=(10, 0))
        for widget in (setting_text, setting_title, setting_desc):
            widget.configure(cursor="hand2")
            widget.bind("<Button-1>", lambda _event: self.avoid_switch.toggle())

        self._separator(box)

        # 历史
        _, self.history_count_label = self._section_header(
            box, "最近抽到", "共 0 次"
        )
        history_hint = tk.Frame(box, bg=SIDEBAR_FILL)
        history_hint.pack(side="bottom", fill="x", pady=(12, 0))
        tk.Frame(history_hint, bg=blend(BORDER, SIDEBAR_FILL, 0.5), height=1).pack(
            fill="x", pady=(0, 8)
        )
        tk.Label(
            history_hint,
            text="每次抽取独立、等概率",
            bg=SIDEBAR_FILL,
            fg=TEXT_FAINT,
            font=(UI_FONT, 8),
            anchor="w",
        ).pack(side="left")
        tk.Label(
            history_hint,
            text="LOCAL / RANDOM",
            bg=SIDEBAR_FILL,
            fg=blend(TEXT_FAINT, SIDEBAR_FILL, 0.55),
            font=(DISPLAY_FONT, 7, "bold"),
            anchor="e",
        ).pack(side="right")
        self.history_body = tk.Frame(box, bg=SIDEBAR_FILL)
        self.history_body.pack(fill="both", expand=True, pady=(10, 0))

    def _build_footer(self, parent: tk.Frame) -> None:
        footer = tk.Frame(parent, bg=BG)
        footer.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        tk.Frame(footer, bg=blend(BORDER, BG, 0.6), height=1).pack(fill="x")
        row = tk.Frame(footer, bg=BG)
        row.pack(fill="x", pady=(8, 0))
        tk.Label(
            row,
            text="随机美食 · 本次会话本地运行",
            bg=BG,
            fg=TEXT_FAINT,
            font=(UI_FONT, 8),
        ).pack(side="left")
        tk.Label(
            row,
            text="PYTHON / TKINTER",
            bg=BG,
            fg=blend(TEXT_FAINT, BG, 0.55),
            font=(DISPLAY_FONT, 7, "bold"),
        ).pack(side="right")

    # -- 业务 -------------------------------------------------------------
    def _scope_label(self) -> str:
        return self._category if self._category is not None else "全部美食"

    def _pool(self) -> list[Food]:
        return self.selector.pool(self._category)

    def _select_category(self, category: str | None) -> None:
        if self._spinning or category == self._category:
            return
        self._category = category
        for key, chip in self._chips.items():
            chip.set_selected(key == category)
        pool = self._pool()
        self.range_count_label.configure(text=f"{len(pool)} 道")
        self.card.set_scope(self._scope_label(), len(pool))
        self.card.show_idle()
        self.primary_button.set_text("开始抽选")

    def _set_avoid_repeat(self, value: bool) -> None:
        self._avoid_repeat = bool(value)

    def _begin_draw(self) -> None:
        if self._spinning:
            return
        if not self._pool():
            return
        self._spinning = True
        self._pending_food = self.selector.draw(
            category=self._category,
            avoid_previous=self._avoid_repeat,
        )
        self._pending_number = self._draw_count + 1
        self._spin_step = 0
        self._set_controls_enabled(False)
        self.primary_button.set_text("正在挑选…")
        self._spin_tick(0)

    def _spin_tick(self, step: int) -> None:
        if not self._spinning:
            return
        if step >= SPIN_FRAMES:
            self._after_id = self.after(210, self._finish_draw)
            return

        pool = self._pool()
        preview = self.selector.rng.choice(pool)
        self._spin_step = step
        self.card.show_spinning(preview, step)
        progress = step / max(1, SPIN_FRAMES - 1)
        delay = int(38 + 145 * (progress**2))
        self._after_id = self.after(delay, lambda: self._spin_tick(step + 1))

    def _finish_draw(self) -> None:
        if not self._spinning:
            return
        food = self._pending_food
        if food is None:
            self._reset_after_spin()
            return
        self._after_id = None
        self._spinning = False
        self._draw_count = self._pending_number
        self.card.show_result(food, self._draw_count)
        entry = HistoryEntry(
            food=food,
            drawn_at=datetime.now().strftime("%H:%M"),
            number=self._draw_count,
        )
        self._history.insert(0, entry)
        self._history = self._history[:5]
        self.primary_button.set_text("再抽一次")
        self._set_controls_enabled(True)
        self._update_history()

    def _reset_after_spin(self) -> None:
        self._after_id = None
        self._spinning = False
        self.primary_button.set_text("开始抽选")
        self._set_controls_enabled(True)

    def _set_controls_enabled(self, enabled: bool) -> None:
        self.primary_button.set_enabled(enabled)
        self.menu_button.set_enabled(enabled)
        for chip in self._chips.values():
            chip.set_enabled(enabled)
        self.avoid_switch.set_enabled(enabled)
        self.clear_button.set_enabled(enabled and bool(self._history))

    def _clear_history(self) -> None:
        if self._spinning:
            return
        self._history.clear()
        self._draw_count = 0
        self.selector.reset_last()
        self.card.show_idle()
        self.primary_button.set_text("开始抽选")
        self.clear_button.set_enabled(False)
        self._update_history()

    def _update_history(self) -> None:
        for child in self.history_body.winfo_children():
            child.destroy()

        self.history_count_label.configure(text=f"共 {self._draw_count} 次")

        if not self._history:
            empty = tk.Frame(self.history_body, bg=SIDEBAR_FILL)
            empty.pack(fill="both", expand=True)
            inner = tk.Frame(empty, bg=SIDEBAR_FILL)
            inner.place(relx=0.5, rely=0.46, anchor="center")
            ring = tk.Canvas(
                inner,
                width=42,
                height=42,
                bg=SIDEBAR_FILL,
                highlightthickness=0,
                bd=0,
            )
            ring.pack()
            ring.create_oval(
                4,
                4,
                38,
                38,
                outline=blend(TEXT_FAINT, SIDEBAR_FILL, 0.55),
                width=1,
            )
            ring.create_text(
                21,
                21,
                text="?",
                fill=blend(ACCENT, TEXT_MUTED, 0.35),
                font=(DISPLAY_FONT, 14, "bold"),
            )
            tk.Label(
                inner,
                text="还没有抽选记录",
                bg=SIDEBAR_FILL,
                fg=TEXT_SOFT,
                font=(UI_FONT, 9),
            ).pack(pady=(7, 2))
            tk.Label(
                inner,
                text="第一道美食，交给运气决定",
                bg=SIDEBAR_FILL,
                fg=TEXT_FAINT,
                font=(UI_FONT, 8),
            ).pack()
            return

        for index, entry in enumerate(self._history):
            category = CATEGORY_MAP[entry.food.category]
            row = tk.Frame(self.history_body, bg=SIDEBAR_FILL, height=31)
            row.pack(fill="x")
            row.pack_propagate(False)

            tk.Label(
                row,
                text=f"{entry.number:02d}",
                bg=SIDEBAR_FILL,
                fg=category.color if index == 0 else TEXT_FAINT,
                font=(DISPLAY_FONT, 8, "bold"),
                width=3,
                anchor="w",
            ).pack(side="left")

            dot = tk.Canvas(
                row,
                width=12,
                height=31,
                bg=SIDEBAR_FILL,
                highlightthickness=0,
                bd=0,
            )
            dot.pack(side="left")
            dot.create_oval(2, 13, 8, 19, fill=category.color, outline="")

            tk.Label(
                row,
                text=entry.drawn_at,
                bg=SIDEBAR_FILL,
                fg=TEXT_FAINT,
                font=(DISPLAY_FONT, 8),
                anchor="e",
            ).pack(side="right")

            tk.Label(
                row,
                text=entry.food.name,
                bg=SIDEBAR_FILL,
                fg=TEXT if index == 0 else TEXT_SOFT,
                font=(UI_FONT, 9),
                anchor="w",
            ).pack(side="left", fill="x", expand=True)

            if index < len(self._history) - 1:
                line = tk.Frame(row, height=1, bg=blend(BORDER, SIDEBAR_FILL, 0.55))
                line.place(x=18, rely=1.0, relwidth=0.95, height=1, anchor="sw")

    # -- 菜单 / 快捷键 ----------------------------------------------------
    def _open_menu(self) -> None:
        if self._spinning:
            return
        if self._menu_window is not None and self._menu_window.winfo_exists():
            self._menu_window.lift()
            self._menu_window.focus_force()
            return
        self._menu_window = MenuWindow(self, on_close=self._menu_closed)

    def _menu_closed(self) -> None:
        self._menu_window = None
        if self.winfo_exists():
            self.focus_set()

    def _on_space(self, _event: tk.Event | None = None) -> str:
        if self._menu_window is not None and self._menu_window.winfo_exists():
            return "break"
        if not self._spinning:
            self._begin_draw()
        return "break"

    def _on_close(self) -> None:
        if self._focus_after is not None:
            try:
                self.after_cancel(self._focus_after)
            except tk.TclError:
                pass
            self._focus_after = None
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None
        if self._menu_window is not None and self._menu_window.winfo_exists():
            self._menu_window.close()
        self.destroy()


def main() -> None:
    validate_menu(FOODS)
    app = FoodRouletteApp()
    app.mainloop()


if __name__ == "__main__":
    main()
