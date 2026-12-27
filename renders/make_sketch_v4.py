"""Sketch v5: compact adjustable temple-support accessory with a top thumbwheel.

Writes renders/temple_adjustable_accessory_sketch.png (+ .svg).
Schematic, not to scale; real dimensions are called out on the sheet.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (Circle, Ellipse, FancyArrowPatch, FancyBboxPatch,
                                Polygon, Rectangle, Wedge)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "renders"

INK = "#223140"; GREY = "#75879A"; LIGHT = "#D9E2EA"
ORANGE = "#D96A20"; ORANGE_D = "#A94C10"
SKIN = "#F4DCC8"; SKIN_D = "#D5A783"
BLUE = "#A9C7DE"; CARRIAGE = "#9FB2C5"
CLIP = "#3A4656"; PAD = "#E8C39A"; PAD_EC = "#B98A5E"
STEEL = "#66727E"; INSERT = "#C2A15A"
RED = "#C8402E"; TEAL = "#2E7D78"; PAPER = "#FBF8F1"

plt.rcParams["font.sans-serif"] = ["Heiti SC", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def box(ax, x, y, w, h, fc="white", ec=LIGHT, lw=1.2, r=1.0, z=0, alpha=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha))


def txt(ax, x, y, s, size=11, color=INK, ha="left", va="center", z=30,
        weight="normal", style="normal"):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, zorder=z,
            fontweight=weight, fontstyle=style, linespacing=1.3)


def arrow(ax, p1, p2, color=ORANGE, lw=2.0, ms=12, style="-|>"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=ms,
                                 color=color, lw=lw, zorder=25,
                                 shrinkA=0, shrinkB=0))


def badge(ax, x, y, n, color=ORANGE):
    ax.add_patch(Circle((x, y), 0.8, fc=color, ec="white", lw=1.1, zorder=40))
    txt(ax, x, y - 0.04, str(n), size=9.3, color="white", ha="center", z=41,
        weight="bold")


def main():
    fig, ax = plt.subplots(figsize=(20, 13.6), dpi=200)
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    ax.set_xlim(0, 100); ax.set_ylim(0, 68)
    ax.set_aspect("equal"); ax.axis("off")

    # ---------------- header ----------------
    txt(ax, 2, 65.6, "无鼻托 · 可调夹紧力颞侧支撑配件 — 设计草图（紧凑版 v5）",
        size=22, weight="bold")
    txt(ax, 2, 62.8,
        "普通眼镜后装：硅胶垫贴在耳前太阳穴侧面；镜腿顶部的滚花转轮带动 M3 自锁螺杆，"
        "把垫座向内推 0–2.5 mm（每圈 0.5 mm，共 5 圈），夹紧力与支撑力可调。",
        size=11.5, color="#44576B")
    box(ax, 73, 61.5, 25.0, 4.9, fc=INK, ec=INK, r=1.0, z=5)
    txt(ax, 74.1, 64.7, "紧凑版 v5 关键改动", size=10.5, color="#FFD9B8", weight="bold", z=20)
    txt(ax, 74.1, 62.9, "顶部转轮调预紧  ·  行程 2.5 mm  ·  0.5 mm/圈", size=9.3,
        color="white", z=20)
    txt(ax, 74.1, 61.85, "不用手弯镜腿；夹体 20.5 mm；转轮 Ø5.2 mm", size=9.0,
        color="#E4EDF4", z=20)

    # ---------------- 1 front view ----------------
    box(ax, 1, 41.5, 30.0, 19.0)
    txt(ax, 2.2, 59.0, "① 正面：两侧软垫对称夹紧", size=12, weight="bold", z=20)
    ax.add_patch(Ellipse((16, 49.8), 14.5, 15.8, fc=SKIN, ec=SKIN_D, lw=1.5, zorder=2))
    nose = Polygon([(15.3, 49.0), (16.7, 49.0), (16.3, 46.2), (16.0, 45.7), (15.7, 46.2)],
                   closed=True, fc="#EDCDB2", ec="#C99B7E", lw=1.0, zorder=3)
    ax.add_patch(nose)
    for cx in (11.9, 20.1):
        box(ax, cx - 3.0, 47.4, 6.0, 5.2, fc=BLUE, ec=INK, lw=2.0, r=1.4, z=6, alpha=0.65)
    ax.plot([14.9, 15.5, 16, 16.5, 17.1], [51.0, 51.7, 51.9, 51.7, 51.0],
            color=INK, lw=2.4, zorder=7, solid_capstyle="round")
    ax.plot([8.9, 7.7], [51.2, 51.3], color=INK, lw=3.0, zorder=7, solid_capstyle="round")
    ax.plot([23.1, 24.3], [51.2, 51.3], color=INK, lw=3.0, zorder=7, solid_capstyle="round")
    for x0 in (8.45, 23.1):
        box(ax, x0, 48.7, 1.2, 5.1, fc=PAD, ec=PAD_EC, lw=1.3, r=0.5, z=9)
        ax.add_patch(Circle((x0 + 0.6, 54.7), 0.82, fc=ORANGE, ec=ORANGE_D, lw=1.0, zorder=15))
    arrow(ax, (5.8, 51.1), (8.15, 51.1), lw=1.8)
    arrow(ax, (26.2, 51.1), (23.85, 51.1), lw=1.8)
    txt(ax, 16, 43.5, "转轮调紧 → 两侧软垫向内夹住太阳穴\n鼻梁悬空、不接触鼻子", size=9.2,
        color="#44576B", ha="center")
    txt(ax, 4.1, 55.9, "转轮", size=8.5, color=ORANGE, weight="bold")
    ax.plot([5.1, 7.8], [55.3, 54.75], color=ORANGE, lw=1.0, zorder=20)
    ax.add_patch(Circle((16, 48.7), 0.95, fc="none", ec=RED, lw=1.6, zorder=15))
    ax.plot([15.3, 16.7], [48.0, 49.4], color=RED, lw=1.6, zorder=15)
    txt(ax, 16, 45.7, "无鼻托", size=8.8, color=RED, ha="center", weight="bold")

    # ---------------- 2 top view ----------------
    box(ax, 32.5, 41.5, 31.0, 19.0)
    txt(ax, 33.7, 59.0, "② 俯视：转轮在镜腿上方，左右独立调节", size=12, weight="bold", z=20)
    ax.add_patch(Ellipse((48, 49.0), 14.0, 14.5, fc=SKIN, ec=SKIN_D, lw=1.5, zorder=2))
    ax.add_patch(Ellipse((48, 55.6), 2.5, 1.8, fc="#EDCDB2", ec="#C99B7E", lw=1.0, zorder=8))
    ax.plot([40.3, 42.5, 45.3, 48, 50.7, 53.5, 55.7],
            [55.0, 56.0, 56.4, 56.5, 56.4, 56.0, 55.0],
            color=INK, lw=2.8, zorder=7, solid_capstyle="round")
    ax.plot([40.3, 40.7, 41.8], [55.0, 49.4, 43.2], color=INK, lw=2.4, zorder=6, solid_capstyle="round")
    ax.plot([55.7, 55.3, 54.2], [55.0, 49.4, 43.2], color=INK, lw=2.4, zorder=6, solid_capstyle="round")
    for x0 in (40.2, 54.8):
        box(ax, x0, 48.2, 1.25, 4.6, fc=PAD, ec=PAD_EC, lw=1.2, r=0.5, z=9)
        ax.add_patch(FancyBboxPatch((x0 - 2.4, 47.3), 3.2, 2.4,
                                    boxstyle="round,pad=0,rounding_size=0.65",
                                    fc=ORANGE, ec=ORANGE_D, lw=1.0, zorder=13))
        for dx in (-1.7, -1.2, -0.7, -0.2):
            ax.plot([x0 + dx, x0 + dx], [47.8, 49.2], color="#FFE0C7", lw=0.8, zorder=14)
    arrow(ax, (38.0, 50.3), (39.9, 50.3), lw=1.7)
    arrow(ax, (58.2, 50.3), (56.3, 50.3), lw=1.7)
    txt(ax, 48, 45.5, "橙色滚花转轮位于镜腿顶部外侧，指腹可拨", size=9.2,
        color="#44576B", ha="center")
    txt(ax, 48, 43.7, "垫藏在前方耳前鬓角区，正面不增加镜片遮挡", size=8.8,
        color=GREY, ha="center", style="italic")
    txt(ax, 48, 42.3, "两边各调各的，可按左右头型不同分别设定", size=8.6,
        color=GREY, ha="center")

    # ---------------- 3 enlarged section ----------------
    box(ax, 65.0, 10.8, 34.0, 49.7)
    txt(ax, 66.2, 58.9, "③ 剖面放大 A–A：转轮怎样产生可调夹紧力", size=12, weight="bold", z=20)
    txt(ax, 66.2, 57.0, "横切镜腿看（放大）。左＝脸，右＝镜腿外侧；转轮在垫中心前 10 mm，剖面合并示意。", size=8.6,
        color="#44576B")

    # skin
    ax.add_patch(Rectangle((67.0, 33.0), 4.0, 14.5, fc=SKIN, ec=SKIN_D, lw=1.3, zorder=3))
    for yy in (35.0, 37.5, 40.0, 42.5):
        ax.plot([67.2, 70.8], [yy, yy], color="#DDB797", lw=0.9, zorder=4)
    txt(ax, 69.0, 49.0, "太阳穴皮肤", size=9.2, color="#8A5A33", ha="center", weight="bold")

    # silicone pad
    ax.add_patch(Polygon([(71.2, 35.2), (72.3, 35.4), (74.3, 36.2), (74.3, 44.2),
                          (72.2, 44.0), (71.2, 43.5)], closed=True,
                         fc=PAD, ec=PAD_EC, lw=1.6, zorder=9))
    for yy in (37.0, 38.7, 40.4, 42.1):
        ax.plot([71.7, 73.7], [yy, yy], color="#FFF2E1", lw=1.1, zorder=10)

    # pad carriage: backing plate + top rail + boss
    ax.add_patch(Rectangle((74.3, 35.0), 1.15, 9.5, fc=CARRIAGE, ec=INK, lw=1.0, zorder=10))
    ax.add_patch(Rectangle((74.3, 44.5), 12.9, 2.2, fc=CARRIAGE, ec=INK, lw=1.0, zorder=10))
    ax.add_patch(Rectangle((79.0, 44.0), 6.2, 6.6, fc=CARRIAGE, ec=INK, lw=1.1, zorder=11))
    ax.add_patch(Rectangle((79.6, 46.0), 5.0, 3.4, fc=INSERT, ec="#84682E", lw=0.9, zorder=12))
    ax.add_patch(Rectangle((82.0, 45.3), 0.9, 3.0, fc="#F8F5ED", ec=STEEL, lw=0.8, zorder=13))

    # temple
    ax.add_patch(Rectangle((77.0, 36.0), 5.0, 8.0, fc=CLIP, ec=INK, lw=1.2, zorder=8))
    txt(ax, 79.5, 40.0, "镜腿", size=8.8, color="white", ha="center", z=20, weight="bold")

    # fixed carrier: bottom arm, outer wall, bearing tower
    ax.add_patch(Rectangle((74.3, 33.3), 16.0, 2.0, fc=CLIP, ec=INK, lw=1.1, zorder=7))
    ax.add_patch(Rectangle((90.3, 33.3), 2.2, 13.2, fc=CLIP, ec=INK, lw=1.1, zorder=8))
    ax.add_patch(Rectangle((90.3, 45.3), 5.7, 9.2, fc=CLIP, ec=INK, lw=1.1, zorder=9))
    ax.add_patch(Rectangle((88.2, 44.4), 4.2, 2.9, fc=CLIP, ec=INK, lw=1.0, zorder=8))
    ax.add_patch(Rectangle((90.2, 47.0), 6.0, 2.0, fc="#F8F5ED", ec=INK, lw=0.8, zorder=10))

    # M3 screw shaft
    ax.add_patch(Rectangle((82.0, 47.2), 11.4, 1.6, fc=STEEL, ec=INK, lw=0.8, zorder=14))
    for xx in (84.0, 85.2, 86.4, 87.6, 88.8, 93.6, 94.8):
        ax.plot([xx, xx + 0.5], [47.2, 48.8], color="#DCE3E9", lw=0.7, zorder=15)
    ax.plot([77.2, 96.8], [48.0, 48.0], color=GREY, lw=0.7, ls=(0, (4, 2)), zorder=16)

    # thumbwheel
    ax.add_patch(FancyBboxPatch((96.0, 45.4), 2.6, 5.2,
                                boxstyle="round,pad=0,rounding_size=0.45",
                                fc=ORANGE, ec=ORANGE_D, lw=1.3, zorder=17))
    for yy in (46.0, 46.7, 47.4, 48.1, 48.8, 49.5, 50.2):
        ax.plot([95.9, 98.6], [yy, yy], color="#FFE0C7", lw=0.8, zorder=18)
    ax.add_patch(Wedge((96.6, 51.0), 1.7, 25, 250, width=0.22, fc=ORANGE, zorder=20))
    arrow(ax, (98.7, 51.0), (97.8, 52.5), color=ORANGE, lw=1.3, ms=9)

    # push / reaction arrows inside lower part of the drawing
    arrow(ax, (78.2, 38.2), (71.4, 38.2), color=ORANGE, lw=2.1)
    arrow(ax, (69.4, 35.2), (76.0, 35.2), color=TEAL, lw=1.9)
    txt(ax, 78.5, 32.2, "垫座向皮肤推；反作用力由夹体与镜腿承受", size=8.5,
        color="#44576B", ha="center")

    # numbered callouts
    badge(ax, 73.0, 34.2, 1)
    badge(ax, 75.7, 46.0, 2)
    badge(ax, 92.2, 52.5, 3)
    badge(ax, 96.0, 52.8, 4)
    badge(ax, 80.8, 51.3, 5)
    badge(ax, 79.7, 37.3, 6)

    legend = [
        "1 楔形硅胶垫 10×6 mm，厚 1.96–3.94 mm（沿镜腿 10°），三条纵向防滑筋",
        "2 滑移垫座：0.85 mm 背板只托住垫前 7.5 mm；后 2.5 mm 为自由软尾",
        "3 固定夹体：C 口包住镜腿，顶部轴承塔支撑螺杆",
        "4 滚花转轮 Ø5.2×1.6 + M3×8 手拧螺钉 + M3 轴用挡圈（外侧看逆时针内紧）",
        "5 垫座内 M3 黄铜热熔螺母（Ø4.2×4 mm），与 M3×0.5 小导程螺纹自锁",
        "6 名义镜腿 5×3 mm；夹体前缘距铰链 54 mm，垫中心在铰链后 68 mm",
    ]
    for i, s in enumerate(legend):
        txt(ax, 66.2, 28.5 - i * 1.68, s, size=9.0, color=INK)
    box(ax, 66.2, 11.0, 31.4, 8.0, fc="#FFF6EC", ec="#F2D3B3", r=1.0, z=4)
    txt(ax, 67.2, 17.8, "调节逻辑与数值", size=10.2, weight="bold", z=20)
    txt(ax, 67.2, 16.2, "每转 1 圈：垫向内 0.5 mm；全程 5 圈 = 2.5 mm", size=8.8, z=20)
    txt(ax, 67.2, 14.7, "垫面中心距镜腿内侧：3.8 mm（0 圈）→ 6.3 mm（5 圈）", size=8.8, z=20)
    txt(ax, 67.2, 13.2, "M3×0.5 小导程自锁：松手不回转；挡圈防螺杆向外脱出", size=8.7, z=20)
    txt(ax, 67.2, 11.7, "先退到底再逆时针逐步调紧；左右分别微调", size=8.8,
        color=ORANGE_D, weight="bold", z=20)

    # ---------------- 4 side position + steps ----------------
    box(ax, 1, 1.5, 38.0, 37.3)
    txt(ax, 2.2, 36.7, "④ 单侧镜腿侧面：位置与操作", size=12, weight="bold", z=20)
    txt(ax, 2.2, 34.2, "夹体长 20.5 mm，前缘距铰链 54 mm；垫中心在铰链后 68 mm", size=9.0, color="#44576B")

    ax.add_patch(FancyBboxPatch((4.0, 27.8), 1.7, 2.7, boxstyle="round,pad=0,rounding_size=0.45",
                                fc=GREY, ec=INK, lw=1.0, zorder=8))
    ax.plot([5.7, 29.5, 33.0, 34.2], [29.15, 29.15, 28.0, 25.0],
            color=INK, lw=3.0, zorder=7, solid_capstyle="round")
    ax.add_patch(Ellipse((34.0, 28.6), 1.9, 4.0, fc=SKIN, ec=SKIN_D, lw=1.1, zorder=3, alpha=0.9))
    txt(ax, 34.0, 23.0, "耳朵", size=8.3, color="#8A5A33", ha="center")
    ax.add_patch(FancyBboxPatch((15.0, 27.7), 11.5, 3.0, boxstyle="round,pad=0,rounding_size=0.6",
                                fc=CLIP, ec=INK, lw=1.1, zorder=10))
    ax.add_patch(FancyBboxPatch((18.6, 25.4), 5.4, 3.2, boxstyle="round,pad=0,rounding_size=1.0",
                                fc=PAD, ec=PAD_EC, lw=1.4, zorder=8))
    for yy in (26.2, 27.0, 27.8):
        ax.plot([19.1, 23.5], [yy, yy], color="#FFF2E1", lw=0.8, zorder=9)
    ax.add_patch(Ellipse((16.3, 31.8), 3.0, 2.0, fc=ORANGE, ec=ORANGE_D, lw=1.2, zorder=14))
    for xx in (15.2, 15.8, 16.4, 17.0, 17.6):
        ax.plot([xx, xx], [30.95, 32.65], color="#FFE0C7", lw=0.8, zorder=15)
    arrow(ax, (18.5, 33.2), (20.0, 32.2), color=ORANGE, lw=1.4, ms=10)
    txt(ax, 20.3, 33.3, "转轮在垫前 10 mm", size=8.5, color=ORANGE, weight="bold")
    txt(ax, 20.3, 32.0, "0.5 mm/圈", size=8.2, color="#44576B")
    txt(ax, 2.2, 32.4, "镜腿", size=8.2, color=GREY)
    txt(ax, 2.2, 31.3, "铰链", size=8.2, color=GREY)

    steps = [
        "1  硅胶垫背面槽对准垫座两条筋，压紧粘合。",
        "2  把垫座导轨从夹体后端的顶部槽插入，向前推到螺杆位置。",
        "3  垫座孔装 M3 螺母；从外侧穿入手拧螺钉旋紧，塔内侧把挡圈卡进螺杆槽。",
        "4  捏开上下臂，从镜腿内侧跨过镜腿套入（止推指中缝 0.4 mm）；前缘距铰链 54 mm。",
        "5  戴上后先把转轮退到底，再从外侧逆时针逐圈拧紧，直到低头摇头不下滑；",
        "    以轻压不胀痛为准，不要继续硬拧；左右两侧分别微调到舒适。",
    ]
    for i, s in enumerate(steps):
        txt(ax, 2.2, 21.6 - i * 2.25, s, size=9.1, color=INK)
    txt(ax, 2.2, 8.0, "注意：太阳穴反作用力经夹体 C 口传给镜腿；夹体须贴合，", size=8.7, color=RED)
    txt(ax, 2.2, 5.8, "细金属丝 / 过细镜腿不适用。", size=8.7, color=RED)

    # ---------------- 5 options comparison ----------------
    box(ax, 40.5, 1.5, 22.5, 37.3)
    txt(ax, 41.7, 36.7, "⑤ 为什么选顶部手拧轮", size=12, weight="bold", z=20)
    options = [
        ("A  顶部 M3 自锁手拧轮（推荐）", TEAL, [
            "可连续调 0–2.5 mm，自锁不松",
            "不用弯镜腿，单手可调",
            "代价：顶 +5.2 mm、外凸 +3.5 mm",
        ]),
        ("B  换 3 档厚垫（原 v3 方法）", GREY, [
            "最轻、最不显眼",
            "需拆下换垫，夹力不可连续控制",
            "依赖手弯镜腿预紧，易过头",
        ]),
        ("C  顶部偏心凸轮", GREY, [
            "可做得更扁",
            "凸轮无自锁，易被皮肤反推松",
            "行程小、夹紧力上限低",
        ]),
    ]
    yy = 33.3
    for title, col, lines in options:
        txt(ax, 41.7, yy, title, size=9.5, color=col, weight="bold")
        for j, line in enumerate(lines):
            txt(ax, 41.7, yy - 1.8 - j * 1.62, "· " + line, size=8.5, color=INK)
        yy -= 8.4
    txt(ax, 41.7, 6.0, "推荐 A：把夹紧力变成可重复设定的旋钮量，", size=8.7, color=TEAL, weight="bold")
    txt(ax, 41.7, 4.2, "用少量顶部/外侧空间换取可调、自锁与舒适。", size=8.7, color=TEAL, weight="bold")

    # ---------------- bottom strip ----------------
    box(ax, 65.0, 1.5, 34.0, 8.2, fc="#EFF4F8", ec=LIGHT, r=1.0)
    txt(ax, 66.0, 8.2, "设计数据与试戴边界", size=10.6, weight="bold", z=20)
    rows = [
        "夹体 20.5 mm · 垫 10×6 mm · 垫座板 0.85 mm · 导轨 3.9×1.35 mm",
        "转轮 Ø5.2×1.6 · M3×8 螺钉/挡圈 · Ø4.2×4 螺母 · 0.5 mm/圈",
        "干涉体积 = 0；参考头刚背板安全行程约 2.16–2.20 mm，勿追满 2.5 mm",
        "仍需试戴：压痕/胀痛、出汗防滑、塑料长期压缩与侧向扭转刚度",
    ]
    for i, s in enumerate(rows):
        txt(ax, 66.0, 6.55 - i * 1.45, "· " + s, size=8.0, color=INK)

    fig.subplots_adjust(left=0.004, right=0.996, top=0.995, bottom=0.004)
    png = OUT / "temple_adjustable_accessory_sketch.png"
    svg = OUT / "temple_adjustable_accessory_sketch.svg"
    fig.savefig(png, dpi=200, facecolor=PAPER)
    fig.savefig(svg, facecolor=PAPER)
    plt.close(fig)
    print(png); print(svg)


if __name__ == "__main__":
    main()
