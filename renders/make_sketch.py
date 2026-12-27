"""Design sketch sheet: retrofittable temple-friction support accessory.

Renders renders/temple_friction_accessory_sketch.png (+ .svg).
Schematic, not to scale except where dimensions are stated.
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (FancyBboxPatch, Ellipse, Polygon, Circle,
                                FancyArrowPatch, Rectangle, PathPatch)
from matplotlib.path import Path as MplPath
import matplotlib.patheffects as pe

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "renders"

INK = "#223140"
GREY = "#75879A"
LIGHT = "#D9E2EA"
ORANGE = "#E86A1E"
ORANGE_L = "#FBE3D0"
SKIN = "#F4DCC8"
SKIN_D = "#E4BFA3"
BLUE = "#9FC3DC"
TEAL = "#2E7D78"
RED = "#C8402E"
PAPER = "#FBF8F1"

plt.rcParams["font.sans-serif"] = ["Heiti SC", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def box(ax, x, y, w, h, fc="white", ec=LIGHT, lw=1.2, r=1.2, z=0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, zorder=z))


def txt(ax, x, y, s, size=11, color=INK, ha="left", va="center", z=30, weight="normal", style="normal", **kw):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, zorder=z,
            fontweight=weight, fontstyle=style, linespacing=1.25, **kw)


def leader(ax, p1, p2, color=GREY, lw=1.0):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, lw=lw, zorder=12,
            solid_capstyle="round")


def dim_h(ax, x1, x2, y, label, off=0.9, color=INK, size=9):
    ax.annotate("", xy=(x1, y), xytext=(x2, y),
                arrowprops=dict(arrowstyle="<->", color=color, lw=1.1), zorder=20)
    txt(ax, (x1 + x2) / 2, y - off, label, size=size, ha="center", color=color, z=21)


def dim_v(ax, y1, y2, x, label, off=0.9, color=INK, size=9, ha="center"):
    ax.annotate("", xy=(x, y1), xytext=(x, y2),
                arrowprops=dict(arrowstyle="<->", color=color, lw=1.1), zorder=20)
    txt(ax, x + off, (y1 + y2) / 2, label, size=size, ha=ha, color=color, z=21)


def arrow(ax, p1, p2, color=ORANGE, lw=2.4, style="-|>", ms=13, ls="-"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=ms,
                                 color=color, lw=lw, linestyle=ls, zorder=22,
                                 shrinkA=0, shrinkB=0))


def num_badge(ax, x, y, n, color=ORANGE):
    ax.add_patch(Circle((x, y), 0.85, fc=color, ec="white", lw=1.2, zorder=35))
    txt(ax, x, y - 0.08, str(n), size=10, color="white", ha="center", z=36, weight="bold")


def main():
    fig, ax = plt.subplots(figsize=(20, 12.8), dpi=200)
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    ax.set_xlim(0, 100); ax.set_ylim(0, 64); ax.set_aspect("equal"); ax.axis("off")

    # ---------------- title ----------------
    txt(ax, 2, 61.6, "无鼻托 · 颞侧摩擦支撑配件 — 设计草图（第一版）", size=21, weight="bold")
    txt(ax, 2, 58.9, "普通眼镜后装套件：一对夹在镜腿内侧的硅胶垫，靠两侧太阳穴的夹紧与摩擦托住整副眼镜，鼻梁完全悬空、不再承重。",
        size=11.5, color="#44576B")
    # key-numbers pill, top right
    box(ax, 71, 57.2, 27, 4.6, fc=INK, ec=INK, r=1.0, z=5)
    txt(ax, 72.2, 60.4, "第一版关键尺寸", size=10.5, color="#FFD9B8", weight="bold", z=20)
    txt(ax, 72.2, 58.7, "垫  32 × 15 mm    ·    向内凸出 2.5 / 4 / 5.5 mm 三档", size=9.5, color="white", z=20)
    txt(ax, 72.2, 57.9 - 0.0, "套体长 36 mm · 位置在铰链后约 30–66 mm", size=9.5, color="white", z=20)

    # ============================================================
    # PANEL 1 — front view
    # ============================================================
    box(ax, 1, 13.5, 30, 42.5)
    txt(ax, 2.2, 54.2, "① 正面：支撑点从鼻梁搬到两侧太阳穴", size=12, weight="bold", z=20)
    # head
    ax.add_patch(Ellipse((16, 33), 16.4, 21.5, fc=SKIN, ec=SKIN_D, lw=1.6, zorder=2))
    ax.add_patch(Ellipse((7.6, 34), 2.4, 4.8, fc=SKIN, ec=SKIN_D, lw=1.2, zorder=2))
    ax.add_patch(Ellipse((24.4, 34), 2.4, 4.8, fc=SKIN, ec=SKIN_D, lw=1.2, zorder=2))
    # faint facial hints
    ax.plot([11.5, 20.5], [38.6, 38.6], color="#C99B7E", lw=1.0, zorder=3)  # brow line under frame top
    # nose (small, below bridge)
    nose = Polygon([(15.05, 32.2), (16.95, 32.2), (16.5, 29.2), (16.0, 28.7), (15.5, 29.2)],
                   closed=True, fc="#EDCDB2", ec="#C99B7E", lw=1.1, zorder=3)
    ax.add_patch(nose)
    # glasses front
    for cx in (11.7, 20.3):
        ax.add_patch(FancyBboxPatch((cx - 3.2, 30.0), 6.4, 6.4,
                                    boxstyle="round,pad=0,rounding_size=1.6",
                                    fc=BLUE, ec=INK, lw=2.4, alpha=0.55, zorder=6))
        ax.add_patch(FancyBboxPatch((cx - 3.2, 30.0), 6.4, 6.4,
                                    boxstyle="round,pad=0,rounding_size=1.6",
                                    fc="none", ec=INK, lw=2.4, zorder=7))
    # high bridge (arch only, well above nose)
    ax.plot([14.9, 15.4, 16, 16.6, 17.1], [35.2, 36.0, 36.3, 36.0, 35.2], color=INK, lw=2.6, zorder=7, solid_capstyle="round")
    # temples going back (short stubs outward)
    ax.plot([8.5, 7.0], [35.6, 36.0], color=INK, lw=3.2, zorder=6, solid_capstyle="round")
    ax.plot([23.5, 25.0], [35.6, 36.0], color=INK, lw=3.2, zorder=6, solid_capstyle="round")
    # accessory pads (orange, taller than temple, on head sides)
    for x0 in (6.9, 23.1):
        ax.add_patch(FancyBboxPatch((x0, 30.2), 2.0, 8.2,
                                    boxstyle="round,pad=0,rounding_size=0.9",
                                    fc=ORANGE, ec="#B84E0E", lw=1.4, zorder=9))
        for yy in (32.0, 33.6, 35.2, 36.8):
            ax.plot([x0 + 0.35, x0 + 1.65], [yy, yy], color="#FFD9B8", lw=1.1, zorder=10)
    # squeeze arrows (head pushes pad / pad pushes head) + friction up arrows
    arrow(ax, (5.2, 34.3), (6.7, 34.3)); txt(ax, 5.0, 36.6, "夹紧", size=9.5, color=ORANGE, ha="left", weight="bold")
    arrow(ax, (26.8, 34.3), (25.3, 34.3))
    arrow(ax, (7.9, 28.1), (7.9, 29.9)); arrow(ax, (24.1, 28.1), (24.1, 29.9))
    txt(ax, 25.9, 28.9, "摩擦力↑\n托住下滑", size=9, color=ORANGE, weight="bold", va="center")
    # no-nose-pad callout
    ax.add_patch(Circle((16, 31.4), 1.05, fc="none", ec=RED, lw=1.7, zorder=15))
    ax.plot([15.25, 16.75], [30.65, 32.15], color=RED, lw=1.7, zorder=15)
    txt(ax, 16, 24.6, "无鼻托 · 鼻梁悬空\n间隙约 3–5 mm", size=10, color=RED, ha="center", weight="bold")
    leader(ax, (16.4, 30.3), (16.2, 26.2), color=RED)
    txt(ax, 16, 16.4, "镜框前片重量 → 经镜腿传到两侧垫，\n不再压到鼻梁 / 鼻翼", size=9.5, color="#44576B", ha="center")
    txt(ax, 16, 14.6, "（图中镜腿向后折去，配件位置见图②③）", size=8.5, color=GREY, ha="center", style="italic")

    # ============================================================
    # PANEL 2 — top view
    # ============================================================
    box(ax, 32.5, 33.5, 31, 22.5)
    txt(ax, 33.5, 54.2, "② 俯视：两边夹紧、中间留空", size=12, weight="bold", z=20)
    # head top view: front up
    ax.add_patch(Ellipse((48, 43.5), 14.5, 15.5, fc=SKIN, ec=SKIN_D, lw=1.6, zorder=2))
    ax.add_patch(Ellipse((48, 50.9), 2.6, 1.9, fc="#EDCDB2", ec="#C99B7E", lw=1.1, zorder=8))  # nose tip, just inside frame line
    # front frame arc
    ax.plot([40.2, 42.5, 45.5, 48, 50.5, 53.5, 55.8], [50.2, 51.3, 52.0, 52.1, 52.0, 51.3, 50.2],
            color=INK, lw=3.0, zorder=7, solid_capstyle="round")
    # temples (two vertical lines hugging head sides)
    ax.plot([40.2, 40.4, 41.4], [50.2, 44, 37.5], color=INK, lw=2.6, zorder=6, solid_capstyle="round")
    ax.plot([55.8, 55.6, 54.6], [50.2, 44, 37.5], color=INK, lw=2.6, zorder=6, solid_capstyle="round")
    # accessory pads
    for x0 in (39.5, 54.6):
        ax.add_patch(FancyBboxPatch((x0, 41.2), 1.9, 6.4,
                                    boxstyle="round,pad=0,rounding_size=0.8",
                                    fc=ORANGE, ec="#B84E0E", lw=1.3, zorder=9))
    arrow(ax, (37.6, 44.4), (39.3, 44.4)); arrow(ax, (58.4, 44.4), (56.7, 44.4))
    txt(ax, 48, 39.0, "两侧太阳穴被轻轻夹住 → 摩擦托住眼镜", size=9.5, ha="center", color=ORANGE, weight="bold",
        path_effects=[pe.withStroke(linewidth=3, foreground=SKIN)])
    txt(ax, 48, 37.3, "鼻子在正前方，与镜框保持距离、完全不接触", size=9.5, ha="center", color="#44576B")
    dim_v(ax, 41.2, 47.6, 59.6, "垫长 32", size=9)
    txt(ax, 48, 35.0, "橙色段 = 装在镜腿内侧的配件（长度沿镜腿方向）", size=8.5, color=GREY, ha="center", style="italic")

    # ============================================================
    # PANEL 3 — side view of one temple
    # ============================================================
    box(ax, 32.5, 13.5, 31, 18.5)
    txt(ax, 33.5, 30.2, "③ 单侧镜腿侧面：配件装在耳朵前方", size=12, weight="bold", z=20)
    # temple bar (hinge left -> ear bend right-down)
    ax.plot([34.5, 51, 57.5, 59.5, 59.8], [25.2, 25.2, 25.4, 22.5, 19.8],
            color=INK, lw=3.4, zorder=8, solid_capstyle="round")
    # hinge block
    ax.add_patch(FancyBboxPatch((34.2, 23.6), 2.0, 3.6, boxstyle="round,pad=0,rounding_size=0.5",
                                fc=GREY, ec=INK, lw=1.2, zorder=9))
    txt(ax, 35.2, 28.6, "铰链", size=9, ha="center", color="#44576B")
    # ear hint (schematic)
    ax.add_patch(Ellipse((59.3, 23.4), 2.2, 4.6, fc=SKIN, ec=SKIN_D, lw=1.1, zorder=3, alpha=0.85))
    txt(ax, 59.3, 17.4, "耳朵", size=9, ha="center", color="#9A7256")
    # pad (taller than temple, drawn behind temple) + sleeve outline (outer face)
    ax.add_patch(FancyBboxPatch((41.5, 21.9), 9.5, 6.6, boxstyle="round,pad=0,rounding_size=1.6",
                                fc=ORANGE_L, ec=ORANGE, lw=2.2, zorder=6))
    for yy in (23.3, 24.6, 25.9, 27.2):
        ax.plot([42.2, 50.3], [yy, yy], color=ORANGE, lw=1.0, alpha=0.55, zorder=7)
    # sleeve shell band over temple (outer side, hatched grey band on temple)
    ax.add_patch(FancyBboxPatch((41.2, 24.4), 10.1, 1.9, boxstyle="round,pad=0,rounding_size=0.8",
                                fc="#46586C", ec=INK, lw=1.2, zorder=10))
    txt(ax, 46.4, 25.35, "套体", size=8.5, color="white", ha="center", z=21, weight="bold")
    txt(ax, 46.4, 20.2, "硅胶摩擦垫\n（高出镜腿上下两边）", size=9, ha="center", color="#B84E0E", weight="bold")
    # dimensions
    dim_h(ax, 41.2, 51.3, 15.6, "套体长约 36 mm", size=9)
    dim_h(ax, 36.2, 41.2, 27.8, "约 30 mm", size=8.5)
    ax.annotate("", xy=(53.2, 21.9), xytext=(53.2, 28.5),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=1.1), zorder=20)
    txt(ax, 53.2, 29.4, "垫高 15 mm", size=9, ha="center")
    txt(ax, 54.2, 27.4, "垫中心在铰链后\n约 48 mm、耳前方", size=9, color="#44576B")
    txt(ax, 35.2, 21.2, "镜框前片", size=8.5, color=GREY)

    # ============================================================
    # PANEL 4 — cross-section A-A (enlarged)
    # ============================================================
    box(ax, 65, 13.5, 33, 42.5)
    txt(ax, 66.2, 54.2, "④ 剖面放大 A–A：配件怎么包住镜腿", size=12, weight="bold", z=20)
    txt(ax, 66.2, 52.4, "横切镜腿看（已放大）。左 = 脸，右 = 镜腿外侧", size=9, color="#44576B")
    # skin (left)
    skin = Polygon([(67, 36), (71.5, 36), (71.5, 50), (67, 50)], closed=True,
                   fc=SKIN, ec=SKIN_D, lw=1.4, zorder=3)
    ax.add_patch(skin)
    for yy in (38, 41, 44, 47):
        ax.plot([67.3, 71.2], [yy, yy], color="#DDB797", lw=1.0, zorder=4)
    txt(ax, 69.2, 50.9, "太阳穴\n皮肤", size=9.5, ha="center", color="#9A7256", weight="bold")
    # silicone pad: convex pillow pressing skin
    pad_pts = [(71.5, 37.5), (73.0, 37.2), (74.6, 38.2), (74.9, 41), (74.9, 45),
               (74.6, 47.8), (73.0, 48.8), (71.5, 48.5)]
    ax.add_patch(Polygon(pad_pts, closed=True, fc=ORANGE, ec="#B84E0E", lw=1.6, zorder=8))
    for yy in (40.5, 43.0, 45.5):
        ax.plot([71.9, 74.3], [yy, yy], color="#FFD9B8", lw=1.2, zorder=9)
    # carrier top/bottom jaws wrapping around temple
    # carrier back tray behind pad, connecting jaws to temple liner
    ax.add_patch(Rectangle((74.7, 37.6), 4.9, 10.8, fc="#8FA6BC", ec=INK, lw=1.2, zorder=6))
    ax.add_patch(Rectangle((74.6, 48.3), 10.5, 1.5, fc="#46586C", ec=INK, lw=1.3, zorder=7))
    ax.add_patch(Rectangle((74.6, 36.2), 10.5, 1.5, fc="#46586C", ec=INK, lw=1.3, zorder=7))
    # outer shell (right vertical plate)
    ax.add_patch(FancyBboxPatch((84.2, 35.8), 2.2, 14.4, boxstyle="round,pad=0,rounding_size=0.7",
                                fc="#46586C", ec=INK, lw=1.3, zorder=7))
    # temple (dark bar, vertical extent = temple width)
    ax.add_patch(FancyBboxPatch((79.6, 40.6), 3.0, 4.8, boxstyle="round,pad=0,rounding_size=0.6",
                                fc=INK, ec=INK, lw=1.2, zorder=8))
    txt(ax, 81.1, 43.0, "镜腿", size=8.5, color="white", ha="center", z=20, weight="bold")
    # thin liner between temple inner face and pad back
    ax.add_patch(Rectangle((78.3, 40.8), 1.3, 4.4, fc=TEAL, ec=TEAL, zorder=8))
    # spring leaf (wavy steel strip between temple and shell)
    xs = [83.0 + 0.7 * ((i % 2) * 2 - 1) for i in range(9)]
    ys = [40.8 + i * 0.55 for i in range(9)]
    ax.plot(xs, ys, color="#8FA6BC", lw=2.2, zorder=8, solid_capstyle="round")
    # clasp at top of shell
    ax.add_patch(FancyBboxPatch((83.4, 48.9), 3.2, 1.5, boxstyle="round,pad=0,rounding_size=0.5",
                                fc=ORANGE, ec="#B84E0E", lw=1.2, zorder=10))
    # squeeze arrow skin<->pad
    arrow(ax, (70.2, 43.0), (71.4, 43.0), lw=2.0)
    # badges + legend
    num_badge(ax, 73.2, 49.8, 1); num_badge(ax, 76.5, 50.9, 2)
    num_badge(ax, 78.9, 43.0, 3); num_badge(ax, 85.8, 51.2, 4); num_badge(ax, 83.9, 46.2, 5)
    legend = [
        "1  硅胶摩擦垫：凸面贴皮肤，横纹防下滑、可换",
        "2  上下夹爪：绕过镜腿上下边，把垫固定住",
        "3  内衬：咬住镜腿本身，防套体沿镜腿滑动",
        "4  卡扣：从侧面打开套入，不用拆铰链",
        "5  弹性片：被太阳穴压弯，提供持续夹力",
    ]
    for i, s in enumerate(legend):
        txt(ax, 66.2, 33.8 - i * 1.7, s, size=10, color=INK)
    # adjustable protrusion note
    arrow(ax, (89.5, 43.0), (87.5, 43.0), color=TEAL, lw=2.0)
    txt(ax, 90.2, 44.6, "换不同厚度垫\n调夹紧程度", size=9.5, color=TEAL, weight="bold")
    txt(ax, 90.2, 41.2, "凸出量\n2.5 / 4 / 5.5", size=9, color=TEAL)

    # installation steps filling the lower part of panel 4
    box(ax, 66.2, 14.8, 30.6, 9.2, fc="#EFF4F8", ec=LIGHT, r=1.0, z=4)
    txt(ax, 67.4, 22.6, "安装（不用拆眼镜）", size=11.5, weight="bold", z=20)
    for i, s in enumerate([
        "1  掰开顶部卡扣，套体张开；",
        "2  从内侧套住镜腿，对准内衬推到位；",
        "3  合上卡扣，换三档垫试戴到不滑、不胀痛。",
    ]):
        txt(ax, 67.4, 20.8 - i * 1.85, s, size=10.5, color=INK, z=20)

    # ============================================================
    # BOTTOM STRIP — principle / fitting / risks
    # ============================================================
    box(ax, 1, 1.2, 63, 10.8, fc="#EFF4F8", ec=LIGHT)
    txt(ax, 2.2, 10.9, "支撑原理", size=12, weight="bold", z=20)
    txt(ax, 2.2, 8.9,
        "戴上时两侧太阳穴把硅胶垫往外推，垫再把镜腿往外顶、自己被夹住；\n"
        "夹得越紧，垫和皮肤之间的摩擦越大，越能抵抗镜片往下坠、往前滑。\n"
        "耳弯仍在耳后收尾，只作防脱保险；鼻梁处没有任何零件，重量不再经鼻托传到鼻子。",
        size=10.5, color=INK, va="top")
    txt(ax, 2.2, 3.1, "每侧接触面积约 480 mm²（32×15），把压力摊开，避免只压一条线、压出深印。",
        size=10, color="#44576B")

    box(ax, 65, 1.2, 33, 10.8, fc="#FFF6EC", ec="#F2D3B3")
    txt(ax, 66.2, 10.9, "待验证的风险（第一版先承认）", size=12, weight="bold", z=20)
    risks = [
        "出汗、油脂会让摩擦变小 → 横纹＋汗槽，第一步先实测湿摩擦",
        "夹太紧会胀痛/留印，太松会滑 → 靠弹性片＋三档垫在试戴时调",
        "头发、帽子会垫在垫子与皮肤之间 → 垫位避开鬓角发际线",
        "细金属镜腿太细夹不住 → 只适配腿宽 3.5–7 mm、腿厚 2–4 mm",
    ]
    for i, s in enumerate(risks):
        txt(ax, 66.2, 8.9 - i * 1.75, "·  " + s, size=9.8, color=INK, va="top")

    fig.subplots_adjust(left=0.005, right=0.995, top=0.99, bottom=0.005)
    png = OUT / "temple_friction_accessory_sketch.png"
    svg = OUT / "temple_friction_accessory_sketch.svg"
    fig.savefig(png, dpi=200, facecolor=PAPER)
    fig.savefig(svg, facecolor=PAPER)
    plt.close(fig)
    print(png); print(svg)


if __name__ == "__main__":
    main()
