"""Round-temple adaptation concept sketches for the v5s adjustable accessory.

Outputs:
  renders/round_temple_concepts.png
  renders/round_temple_concepts.svg

Four concepts are compared on one review sheet:
  A  arc saddle + silicone liner + 3 O-rings (keeps existing adjuster)
  B  round-to-flat silicone/TPU sleeve + existing flat saddle and O-rings
  C  split collar clamp with binder screw (mechanical anti-rotation)
  D  micro ratchet straps + silicone C-cradle (quick/low-cost validation)

Schematic only, not to scale.  All concepts keep the 0-2.5 mm top thumbscrew
preload mechanism of the adjustable version.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (Circle, FancyArrowPatch, FancyBboxPatch,
                                Polygon, Rectangle, Wedge)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "renders"

INK = "#1E1E20"
GREY = "#6F7176"
LIGHT = "#D9DAD6"
PAPER = "#F7F6F2"
CARD = "#FDFCFA"
SKIN = "#F1D8C3"
SKIN_D = "#C99C7C"
TEMPLE = "#8F959B"
TEMPLE_D = "#4F555C"
SADDLE = "#1C1C1E"
PAD = "#F8F5EF"
PAD_EC = "#B9B6AF"
SILICONE = "#E4D4B6"
SILICONE_D = "#AA8E5C"
BAND = "#3A3A3C"
STEEL = "#6E747B"
ACCENT = "#D9730D"
RED = "#B83A2A"
TEAL = "#2F6F6B"

plt.rcParams["font.sans-serif"] = ["Heiti SC", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def rbox(ax, x, y, w, h, fc="white", ec=LIGHT, lw=1.0, r=0.5, z=2, alpha=1.0, ls="-"):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
        fc=fc, ec=ec, lw=lw, zorder=z, alpha=alpha, linestyle=ls))


def txt(ax, x, y, s, size=9, color=INK, ha="left", va="center", z=30,
        weight="normal", style="normal", rotation=0, linespacing=1.35):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, zorder=z,
            fontweight=weight, fontstyle=style, rotation=rotation,
            linespacing=linespacing)


def arrow(ax, p1, p2, color=ACCENT, lw=1.8, ms=11, style="-|>", ls="-", z=25):
    ax.add_patch(FancyArrowPatch(
        p1, p2, arrowstyle=style, mutation_scale=ms, color=color, lw=lw,
        linestyle=ls, zorder=z, shrinkA=0, shrinkB=0))


def badge(ax, x, y, text, color=ACCENT, r=0.95, size=9.5):
    ax.add_patch(Circle((x, y), r, fc=color, ec="white", lw=1.0, zorder=45))
    txt(ax, x, y - 0.04, text, size=size, color="white", ha="center", z=46, weight="bold")


def leader(ax, p, q, color=GREY):
    ax.plot([p[0], q[0]], [p[1], q[1]], color=color, lw=0.8, zorder=35)


def card_frame(ax, x0, y0, w, h, letter, title, subtitle, color=ACCENT):
    # soft shadow + card
    ax.add_patch(FancyBboxPatch(
        (x0 + 0.25, y0 - 0.3), w, h, boxstyle="round,pad=0,rounding_size=1.2",
        fc="#3B3026", ec="none", alpha=0.10, zorder=0))
    ax.add_patch(FancyBboxPatch(
        (x0, y0), w, h, boxstyle="round,pad=0,rounding_size=1.2",
        fc=CARD, ec="#DEDDD8", lw=1.0, zorder=1))
    badge(ax, x0 + 2.3, y0 + h - 2.5, letter, color=color, r=1.05, size=11)
    txt(ax, x0 + 4.2, y0 + h - 2.45, title, size=12.2, weight="bold", z=20)
    txt(ax, x0 + 4.25, y0 + h - 4.55, subtitle, size=7.4, color=GREY, z=20)
    # diagram / notes divider
    ax.plot([x0 + 25.3, x0 + 25.3], [y0 + 2.2, y0 + h - 5.4],
            color="#E5E3DE", lw=0.8, zorder=2)


def skin_band(ax, x, cy, h=10.5):
    rbox(ax, x, cy - h / 2, 1.35, h, fc=SKIN, ec=SKIN_D, lw=0.9, r=0.35, z=4)
    for yy in (cy - h / 2 + 1.6, cy - h / 2 + 4.3, cy - h / 2 + 7.0, cy - h / 2 + 9.2):
        ax.plot([x + 0.15, x + 1.2], [yy, yy], color="#DCB79B", lw=0.6, zorder=5)


def temple_circle(ax, cx, cy, r, label=True, label_size=7.2):
    ax.add_patch(Circle((cx, cy), r, fc=TEMPLE, ec=INK, lw=1.15, zorder=6))
    # small highlight
    ax.add_patch(Circle((cx - 0.25 * r, cy + 0.25 * r), 0.32 * r,
                        fc="#B6BCC2", ec="none", alpha=0.7, zorder=7))
    if label:
        txt(ax, cx, cy, "圆\n镜\n腿", size=label_size, color="white", ha="center",
            weight="bold", z=9, linespacing=1.05)


def ring_loop(ax, cx, cy, half_w, half_h, r, color=BAND, lw=1.2, z=14, ls="-"):
    ax.add_patch(FancyBboxPatch(
        (cx - half_w, cy - half_h), 2 * half_w, 2 * half_h,
        boxstyle=f"round,pad=0,rounding_size={r}", fc="none", ec=color,
        lw=lw, zorder=z, linestyle=ls))


def notes(ax, x, y_top, blocks, size=7.35, gap=0.30):
    """Draw heading/body paragraphs in a narrow column (data units: 1 u = 14.4 pt)."""
    y = y_top
    line_step = 0.735
    heading_step = 1.0
    for heading, body_lines in blocks:
        color = INK if heading in ("优点", "结构", "适用") else RED
        txt(ax, x, y, heading, size=size + 0.35, color=color, weight="bold")
        y -= heading_step
        for line in body_lines:
            txt(ax, x, y, line, size=size, color="#3A3B3E")
            y -= line_step
        y -= gap
    return y


def main():
    fig, ax = plt.subplots(figsize=(20, 13.6), dpi=200)
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 68)
    ax.set_aspect("equal")
    ax.axis("off")

    # ---------------- header ----------------
    txt(ax, 2.0, 66.2, "圆镜腿怎么夹住？ — 可调预紧支撑配件 4 种适配方案草图", size=21.5, weight="bold")
    txt(ax, 2.0, 63.4,
        "问题：现版鞍座内侧面是平面，圆腿只有一条切线接触；垫座反力经抬高轴承塔产生绕镜腿轴线的扭矩，双 O 圈抱紧但抗转力臂短。"
        "以下方案均保留顶部手拧轮 0–2.5 mm 连续预紧与硅胶垫，只改“夹到镜腿上”的部分。",
        size=9.5, color="#494A4D")
    # legend chips
    chips = [(SADDLE, "硬质夹体/鞍座"), (SILICONE, "硅胶软衬/软套"), (BAND, "O 圈/抱带"), (TEMPLE, "圆镜腿")]
    lx = 72.5
    for col, name in chips:
        ax.add_patch(Rectangle((lx, 65.2), 1.6, 1.6, fc=col, ec=INK, lw=0.5, zorder=8))
        txt(ax, lx + 2.1, 66.0, name, size=7.6, color="#3A3B3E")
        lx += 6.6

    # =====================================================================
    # A — arc saddle + silicone liner + 3 O-rings
    # =====================================================================
    x0, y0, W, H = 2.0, 32.5, 47.0, 27.0
    card_frame(ax, x0, y0, W, H, "A", "仿形弧鞍座 + 硅胶软衬 + 三 O 圈",
               "保留现有螺杆/垫座/手拧轮，只换夹体鞍座并加一道 O 圈（首选）")
    cy = y0 + 12.2
    cx = x0 + 14.2
    skin_band(ax, x0 + 1.5, cy, 10.0)
    txt(ax, x0 + 2.15, cy + 5.75, "皮肤侧", size=6.7, color="#9A6A45", ha="center")
    # arc saddle wraps round temple
    temple_circle(ax, cx, cy, 2.75)
    ax.add_patch(Wedge((cx, cy), 3.22, 68, 292, width=0.42,
                       fc=SILICONE, ec=SILICONE_D, lw=0.8, zorder=8))
    ax.add_patch(Wedge((cx, cy), 4.95, 68, 292, width=4.95 - 3.22,
                       fc=SADDLE, ec=INK, lw=1.0, zorder=8))
    # three O-rings (shown slightly expanded so all three read as stacked bands)
    for k in range(3):
        e = 0.28 * k
        ring_loop(ax, cx - 1.1 + 0.14 * k, cy, 5.1 + e, 5.45 + e, 2.3, lw=1.05, z=15 - k)
    # anti-rotation arc indicator
    arrow(ax, (cx + 1.9, cy + 5.9), (cx - 0.7, cy + 6.2), color=ACCENT, lw=1.3, ms=9)
    txt(ax, cx - 0.3, cy + 7.0, "包角 ≥180° 止转", size=7.4, color=ACCENT, weight="bold")
    # leaders
    leader(ax, (cx - 2.4, cy - 3.3), (x0 + 7.6, cy - 4.0))
    txt(ax, x0 + 4.4, cy - 4.8, "硅胶软衬\n（可换）", size=6.9, color=GREY)
    leader(ax, (cx + 3.8, cy + 2.0), (x0 + 19.4, cy + 2.8))
    txt(ax, x0 + 19.5, cy + 2.4, "弧形鞍座\n按直径分档", size=6.9, color=GREY, ha="left")
    txt(ax, x0 + 19.5, cy - 4.4, "O 圈 ×3\n间距 5–6.5", size=6.9, color=GREY, ha="left")
    # mini side view
    sx, sy = x0 + 15.8, y0 + 4.15
    rbox(ax, sx - 5.8, sy - 1.15, 11.2, 2.3, fc=TEMPLE, ec=TEMPLE_D, lw=0.9, r=1.1, z=7)
    for dx in (-3.6, 0.0, 3.6):
        ax.add_patch(FancyBboxPatch((sx + dx - 0.55, sy - 1.45), 1.1, 2.9,
                                    boxstyle="round,pad=0,rounding_size=0.35",
                                    fc="none", ec=BAND, lw=1.25, zorder=10))
    rbox(ax, sx - 5.4, sy - 1.4, 3.6, 2.8, fc=SADDLE, ec=INK, lw=0.8, r=0.45, z=6, alpha=0.0)
    txt(ax, sx - 5.8, sy - 2.2, "沿镜腿：3 道 O 圈", size=6.8, color=GREY)
    notes(ax, x0 + 26.6, y0 + H - 6.6, [
        ("结构", [
            "• 鞍座贴腿面改凹弧，包角 ≥180°；",
            "  按圆腿直径分 2–3 档（R1.25–2.5）或加",
            "  0.3–0.5 mm 可换硅胶软衬。",
            "• 隧道由 2 道改 3 道，间距 3.3 → 5–6.5 mm；",
            "  顶桥/轴承塔/滑块/手拧轮不动。",
        ]),
        ("优点", [
            "• 保留现有全部可调机构；",
            "• 弧面+软衬包角接触，防转明显优于平面；",
            "• 只改一个夹体+1 圈 O 圈，成本增加最小。",
        ]),
        ("缺点", [
            "• 硬弧面要按直径分档，或靠软衬变形吸收 2 档；",
            "• 包角增大，上下各多占约 0.5–1 mm；",
            "• 极细金属丝仍需 4 圈/更大包角，慎用。",
        ]),
        ("适用", ["• Ø2.5–5 mm 圆/椭圆镜腿；现有方案首选升级。"]),
    ])

    # =====================================================================
    # B — round-to-flat silicone/TPU sleeve
    # =====================================================================
    x0, y0, W, H = 51.0, 32.5, 47.0, 27.0
    card_frame(ax, x0, y0, W, H, "B", "圆转方软套 + 沿用现有平鞍座",
               "不改可调总成；先给圆腿套一个外表面带平面的薄套", color=TEAL)
    cy = y0 + 12.4
    # before
    c1x = x0 + 5.2
    temple_circle(ax, c1x, cy, 2.05, label=False)
    txt(ax, c1x, cy - 3.5, "圆腿 Ød", size=7.2, color=GREY, ha="center")
    arrow(ax, (c1x + 2.7, cy), (c1x + 5.1, cy), color=TEAL, lw=1.8, ms=11)
    txt(ax, c1x + 3.9, cy + 1.3, "套入", size=7.4, color=TEAL, ha="center", weight="bold")
    # after: sleeve + existing saddle + O-rings
    c2x = x0 + 15.9
    rbox(ax, c2x - 3.35, cy - 3.35, 6.7, 6.7, fc=SILICONE, ec=SILICONE_D, lw=1.15, r=1.0, z=5)
    temple_circle(ax, c2x, cy, 2.35, label=False)
    # inner grip ribs
    for ang in range(15, 360, 30):
        import math
        a = math.radians(ang)
        x1, y1 = c2x + 2.48 * math.cos(a), cy + 2.48 * math.sin(a)
        x2, y2 = c2x + 2.85 * math.cos(a), cy + 2.85 * math.sin(a)
        ax.plot([x1, x2], [y1, y2], color="#FFF7E8", lw=0.75, zorder=7)
    # slit
    ax.plot([c2x + 2.45, c2x + 3.35], [cy - 1.0, cy - 1.35], color=CARD, lw=1.35, zorder=9)
    # existing flat saddle on left
    rbox(ax, c2x - 5.25, cy - 3.15, 1.75, 6.3, fc=SADDLE, ec=INK, lw=1.0, r=0.5, z=9)
    # two O-rings around sleeve + saddle
    ring_loop(ax, c2x - 0.8, cy, 5.15, 3.85, 1.55, lw=1.35, z=14)
    ring_loop(ax, c2x - 0.8, cy, 5.15, 3.85, 1.55, lw=0.9, z=13, ls=(0, (2.2, 1.2)))
    leader(ax, (c2x - 4.4, cy - 2.3), (c2x - 5.9, cy - 4.2))
    txt(ax, c2x - 6.2, cy - 4.55, "现有平鞍座", size=6.9, color=INK, ha="left")
    txt(ax, c2x + 2.7, cy - 4.45, "原双 O 圈", size=6.9, color=BAND, ha="center")
    txt(ax, c2x, cy + 4.75, "外表面磨平 + 内筋", size=6.9, color=TEAL, ha="center", weight="bold")
    txt(ax, c2x - 0.8, cy - 5.95, "套壁 0.5–0.8 mm；开口套可撑开套入", size=6.7, color=GREY, ha="center")
    # small callout points
    leader(ax, (c2x - 1.8, cy - 2.2), (x0 + 5.0, y0 + 4.0))
    txt(ax, x0 + 2.2, y0 + 3.4, "内壁细筋\n压紧镜腿", size=6.8, color=GREY)
    notes(ax, x0 + 26.6, y0 + H - 6.6, [
        ("结构", [
            "• 圆腿上先套开口 TPU/硅胶套：内壁防滑筋，",
            "  外表面四面磨平（或上下两面磨平）；",
            "  壁厚 0.5–0.8 mm，可按 Ø 分 3 档。",
            "• 现有 v5s 平鞍座、双 O 圈、桥/塔全部照用。",
        ]),
        ("优点", [
            "• 零改动现有可调机构与模具；",
            "• 分档只增加便宜软套 SKU，可拆换清洗；",
            "• 软套保护镜腿、增加摩擦，外观圆润。",
        ]),
        ("缺点", [
            "• 套与圆腿仍靠内筋摩擦+O 圈压紧，",
            "  极光滑/细金属丝长期可能微转；",
            "• 每侧增厚 0.5–0.8 mm，略鼓；",
            "• 硅胶/TPU 会老化，需备件更换。",
        ]),
        ("适用", ["• Ø2.5–5 mm 圆/椭圆腿；不想动夹体时首选。"]),
    ])

    # =====================================================================
    # C — split collar clamp with binder screw
    # =====================================================================
    x0, y0, W, H = 2.0, 4.5, 47.0, 27.0
    card_frame(ax, x0, y0, W, H, "C", "分体抱箍锁紧鞍座（机械夹紧）",
               "开口抱箍+夹紧螺钉直接抱死圆腿；取消 O 圈或留作防丢", color=SADDLE)
    cy = y0 + 12.0
    cx = x0 + 14.2
    skin_band(ax, x0 + 1.5, cy, 9.6)
    txt(ax, x0 + 2.15, cy + 5.45, "皮肤侧", size=6.7, color="#9A6A45", ha="center")
    temple_circle(ax, cx, cy, 2.45, label_size=7.0)
    # soft inner liner
    ax.add_patch(Wedge((cx, cy), 2.92, 0, 360, width=0.47,
                       fc=SILICONE, ec=SILICONE_D, lw=0.75, zorder=7))
    # collar ring (full annulus; slit will be drawn on top)
    ax.add_patch(Wedge((cx, cy), 3.55, 0, 360, width=0.63,
                       fc=SADDLE, ec=INK, lw=0.9, zorder=8))
    # slit at bottom + clamping ears
    ax.add_patch(Rectangle((cx - 0.27, cy - 4.7), 0.54, 2.3,
                           fc=CARD, ec="none", zorder=11))
    rbox(ax, cx - 2.05, cy - 4.75, 1.75, 1.95, fc=SADDLE, ec=INK, lw=0.95, r=0.35, z=9)
    rbox(ax, cx + 0.30, cy - 4.75, 1.75, 1.95, fc=SADDLE, ec=INK, lw=0.95, r=0.35, z=9)
    # binder screw
    ax.add_patch(FancyBboxPatch((cx - 2.45, cy - 4.08), 4.9, 0.58,
                                boxstyle="round,pad=0,rounding_size=0.22",
                                fc=STEEL, ec=INK, lw=0.75, zorder=13))
    ax.add_patch(Circle((cx - 2.55, cy - 3.79), 0.58, fc=STEEL, ec=INK, lw=0.85, zorder=14))
    ax.plot([cx - 2.55], [cy - 3.79], marker="o", ms=2.5, color=INK, zorder=15)
    ax.add_patch(Circle((cx + 2.55, cy - 3.79), 0.42, fc="#9DA4AA", ec=INK, lw=0.8, zorder=14))
    txt(ax, cx, cy - 5.65, "M2–M2.5 夹紧螺钉", size=6.9, color=GREY, ha="center")
    # integrated left interface to existing pad carriage / bridge
    rbox(ax, cx - 5.95, cy - 2.75, 2.55, 5.5, fc=SADDLE, ec=INK, lw=0.95, r=0.55, z=9)
    txt(ax, cx - 4.75, cy, "接原\n鞍座/顶桥", size=6.3, color="white", ha="center", z=12)
    leader(ax, (cx - 3.0, cy + 1.6), (cx - 1.5, cy + 3.9))
    txt(ax, cx + 1.1, cy + 4.5, "内衬 0.3 mm 硅胶\n防滑/防压痕", size=6.7, color=GREY)
    txt(ax, cx + 4.4, cy - 3.2, "抱箍内圆\n按直径分档", size=6.7, color=GREY)
    notes(ax, x0 + 26.6, y0 + H - 6.6, [
        ("结构", [
            "• 开口抱箍包住圆腿，底部双耳用 M2–M2.5",
            "  螺钉（内六角或手拧头）收口锁紧；",
            "  抱箍内衬 0.3 mm 硅胶防滑并防压痕。",
            "• 抱箍左侧做平面/燕尾面，直接接原垫座、",
            "  顶桥与轴承塔；取消双 O 圈或仅留防丢。",
        ]),
        ("优点", [
            "• 机械夹紧，防转/防滑最可靠，不看摩擦；",
            "• 不受 O 圈老化/出汗影响；",
            "• 细金属丝、重框、运动场景也稳。",
        ]),
        ("缺点", [
            "• 多抱箍件+1 颗螺钉，要工具或加手拧头；",
            "• 体积/外观最显眼，可能压出印痕；",
            "• 拆装慢、成本最高；内径按档或靠衬套。",
        ]),
        ("适用", ["• Ø1.5–5 mm 圆/椭圆腿；要求“绝对不转”时。" ]),
    ])

    # =====================================================================
    # D — micro ratchet strap + silicone C-cradle
    # =====================================================================
    x0, y0, W, H = 51.0, 4.5, 47.0, 27.0
    card_frame(ax, x0, y0, W, H, "D", "微型棘齿扎带 + 硅胶 C 形软鞍",
               "用棘齿带替代 O 圈，夹紧力更大、直径范围更宽；适合打样", color=ACCENT)
    cy = y0 + 12.3
    cx = x0 + 14.2
    skin_band(ax, x0 + 1.5, cy, 9.6)
    txt(ax, x0 + 2.15, cy + 5.45, "皮肤侧", size=6.7, color="#9A6A45", ha="center")
    temple_circle(ax, cx, cy, 2.55, label_size=7.0)
    # soft C cradle (left side, large wrap angle)
    ax.add_patch(Wedge((cx, cy), 3.18, 62, 298, width=0.63,
                       fc=SILICONE, ec=SILICONE_D, lw=0.8, zorder=7))
    # shallow arc saddle on outside of cradle
    ax.add_patch(Wedge((cx, cy), 4.45, 96, 264, width=4.45 - 3.18,
                       fc=SADDLE, ec=INK, lw=0.95, zorder=8))
    # ratchet strap loop around temple + saddle
    ring_loop(ax, cx - 1.15, cy, 4.95, 4.85, 2.15, color="#2F3032", lw=2.3, z=13)
    ring_loop(ax, cx - 1.15, cy, 4.95, 4.85, 2.15, color="#6C6F73", lw=0.55, z=14, ls=(0, (1.5, 1.4)))
    # ratchet head + tail
    hx, hy = cx + 2.7, cy + 4.0
    rbox(ax, hx - 1.15, hy - 0.85, 2.5, 1.7, fc="#2F3032", ec=INK, lw=0.9, r=0.4, z=18)
    for i in range(4):
        ax.plot([hx - 0.65 + i * 0.42, hx - 0.5 + i * 0.42],
                [hy - 0.55, hy + 0.55], color="#9A9EA2", lw=0.8, zorder=19)
    ax.plot([hx + 1.15, hx + 3.4], [hy + 0.25, hy + 1.35], color="#2F3032", lw=1.4, zorder=17)
    ax.plot([hx + 1.15, hx + 3.4], [hy - 0.05, hy + 1.05], color="#2F3032", lw=1.4, zorder=17)
    txt(ax, hx + 1.6, hy + 1.8, "单向棘齿锁扣", size=6.8, color=INK, ha="center")
    txt(ax, cx + 0.2, cy - 5.75, "软衬包角 ≥160° + 浅弧鞍座", size=6.8, color=GREY, ha="center")
    txt(ax, x0 + 4.2, y0 + H - 7.2, "保留原顶桥/轴承塔\n（垫座照常可调）", size=6.8, color=GREY)
    leader(ax, (cx - 3.4, cy + 2.8), (x0 + 8.0, y0 + H - 8.6))
    notes(ax, x0 + 26.6, y0 + H - 6.6, [
        ("结构", [
            "• 贴腿侧加 1.5–2 mm 硅胶 C 形衬垫（内壁",
            "  细筋，包角 ≥160°）+ 浅弧鞍座；",
            "• 用 2 条 2.5–3.6 mm 微型棘齿扎带（或",
            "  1 条 6 mm 宽带）替代 O 圈，单向锁紧。",
        ]),
        ("优点", [
            "• 夹紧力比 O 圈大且不回弹，直径宽容；",
            "• 标准扎带便宜、无需开模，装配快；",
            "• 软衬增加摩擦、保护镜腿，适合快速试戴。",
        ]),
        ("缺点", [
            "• 扎带一次性/需剪断，重复拆装差；",
            "• 带头和齿有勾挂感，外观偏“临时”；",
            "• 长期蠕变需定期换；光靠平鞍仍会转，",
            "  必须配 C 形软衬/弧面止转。",
        ]),
        ("适用", ["• Ø2–5 mm 圆/椭圆腿；打样/低量/预算极低。"]),
    ])

    # ---------------- footer ----------------
    txt(ax, 2.0, 2.05,
        "推荐顺序：A 最接近现方案、只换鞍座+加圈 → B 不想改总成就用软套 → C 要绝对稳固/细金属丝用抱箍锁紧 → D 最快验证/最低成本用棘齿带。"
        "所有尺寸为概念示意，需按实物镜腿直径、材质与表面状态打印样件试装确认。",
        size=8.2, color="#4A4B4E")
    out = OUT / "round_temple_concepts.png"
    fig.savefig(out, dpi=200, facecolor=PAPER, bbox_inches="tight", pad_inches=0.12)
    fig.savefig(OUT / "round_temple_concepts.svg", facecolor=PAPER, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)
    print(out)


if __name__ == "__main__":
    main()
