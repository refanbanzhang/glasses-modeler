"""Sketch v2: mini / discreet temple-friction accessory.
Renders renders/temple_friction_mini_sketch.png (+ .svg).
Schematic; cross-section enlarged, real thicknesses labelled.
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (FancyBboxPatch, Ellipse, Polygon, Circle,
                                FancyArrowPatch, Rectangle)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "renders"

INK = "#223140"; GREY = "#75879A"; LIGHT = "#D9E2EA"
ORANGE = "#D96A20"; SKIN = "#F4DCC8"; SKIN_D = "#E0B99C"
BLUE = "#9FC3DC"; TEAL = "#2E7D78"; RED = "#C8402E"; PAPER = "#FBF8F1"
PAD = "#E8C39A"      # skin-tone pad: blends with face from the front
PAD_EC = "#B98A5E"
CLIP = "#3A4656"     # temple-coloured clip (shown for black temples)

plt.rcParams["font.sans-serif"] = ["Heiti SC", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def box(ax, x, y, w, h, fc="white", ec=LIGHT, lw=1.2, r=1.2, z=0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                fc=fc, ec=ec, lw=lw, zorder=z))


def txt(ax, x, y, s, size=11, color=INK, ha="left", va="center", z=30, weight="normal", style="normal"):
    ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, zorder=z,
            fontweight=weight, fontstyle=style, linespacing=1.3)


def leader(ax, p1, p2, color=GREY, lw=1.0):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, lw=lw, zorder=12, solid_capstyle="round")


def arrow(ax, p1, p2, color=ORANGE, lw=2.2, ms=12):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=ms,
                                 color=color, lw=lw, zorder=22, shrinkA=0, shrinkB=0))


def badge(ax, x, y, n, color=ORANGE):
    ax.add_patch(Circle((x, y), 0.85, fc=color, ec="white", lw=1.2, zorder=35))
    txt(ax, x, y - 0.08, str(n), size=10, color="white", ha="center", z=36, weight="bold")


def dim_h(ax, x1, x2, y, label):
    ax.annotate("", xy=(x1, y), xytext=(x2, y),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=1.1), zorder=20)
    txt(ax, (x1 + x2) / 2, y - 1.0, label, size=9.5, ha="center")


def main():
    fig, ax = plt.subplots(figsize=(20, 12.8), dpi=200)
    fig.patch.set_facecolor(PAPER); ax.set_facecolor(PAPER)
    ax.set_xlim(0, 100); ax.set_ylim(0, 64); ax.set_aspect("equal"); ax.axis("off")

    txt(ax, 2, 61.6, "无鼻托 · 颞侧摩擦支撑配件 — 小型隐形版草图（第二版）", size=21, weight="bold")
    txt(ax, 2, 58.9, "普通眼镜后装：一对小硅胶垫藏在镜腿内侧，靠两侧太阳穴的夹紧与摩擦托住眼镜，鼻梁悬空。尽量小、尽量不显眼。",
        size=11.5, color="#44576B")
    box(ax, 71, 57.2, 27, 4.6, fc=INK, ec=INK, r=1.0, z=5)
    txt(ax, 72.2, 60.4, "第二版关键尺寸（已缩小）", size=10.5, color="#FFD9B8", weight="bold", z=20)
    txt(ax, 72.2, 58.8, "垫  20 × 8 mm    ·    向内凸出约 2 mm", size=9.5, color="white", z=20)
    txt(ax, 72.2, 57.9 - 0.05, "套体长 22 mm · 外侧加厚 ≤ 1 mm · 与镜腿同色", size=9.5, color="white", z=20)

    # ---------- 1 front view: discreet ----------
    box(ax, 1, 13.5, 30, 42.5)
    txt(ax, 2.2, 54.2, "① 正面：几乎看不见", size=12, weight="bold", z=20)
    ax.add_patch(Ellipse((16, 33), 16.4, 21.5, fc=SKIN, ec=SKIN_D, lw=1.6, zorder=2))
    ax.add_patch(Ellipse((7.6, 34), 2.4, 4.8, fc=SKIN, ec=SKIN_D, lw=1.2, zorder=2))
    ax.add_patch(Ellipse((24.4, 34), 2.4, 4.8, fc=SKIN, ec=SKIN_D, lw=1.2, zorder=2))
    nose = Polygon([(15.05, 32.2), (16.95, 32.2), (16.5, 29.2), (16.0, 28.7), (15.5, 29.2)],
                   closed=True, fc="#EDCDB2", ec="#C99B7E", lw=1.1, zorder=3)
    ax.add_patch(nose)
    for cx in (11.7, 20.3):
        ax.add_patch(FancyBboxPatch((cx - 3.2, 30.0), 6.4, 6.4,
                                    boxstyle="round,pad=0,rounding_size=1.6",
                                    fc=BLUE, ec=INK, lw=2.4, alpha=0.45, zorder=6))
    ax.plot([14.9, 15.4, 16, 16.6, 17.1], [35.2, 36.0, 36.3, 36.0, 35.2], color=INK, lw=2.6, zorder=7, solid_capstyle="round")
    ax.plot([8.5, 7.1], [35.6, 35.9], color=INK, lw=3.2, zorder=6, solid_capstyle="round")
    ax.plot([23.5, 24.9], [35.6, 35.9], color=INK, lw=3.2, zorder=6, solid_capstyle="round")
    # mini pads: thin skin-tone slivers hugging head sides at temple height, barely 1.5mm above/below temple
    for x0 in (7.75, 23.65):
        ax.add_patch(FancyBboxPatch((x0, 32.6), 0.6, 4.6,
                                    boxstyle="round,pad=0,rounding_size=0.3",
                                    fc=PAD, ec=PAD_EC, lw=1.2, zorder=9))
    # magnifier callout at right pad
    ax.add_patch(Circle((24.4, 35.0), 1.9, fc="none", ec=ORANGE, lw=1.6, zorder=15))
    leader(ax, (25.6, 36.2), (28.2, 40.5), color=ORANGE)
    box(ax, 24.6, 39.8, 5.8, 6.2, fc="white", ec=ORANGE, lw=1.4, r=0.9, z=14)
    txt(ax, 27.5, 45.0, "放大", size=9, color=ORANGE, ha="center", weight="bold", z=20)
    # enlarged pad inside callout: temple dark bar + skin-tone pad behind (left)
    ax.add_patch(FancyBboxPatch((25.3, 40.6), 0.9, 4.0, boxstyle="round,pad=0,rounding_size=0.4",
                                fc=PAD, ec=PAD_EC, lw=1.3, zorder=16))
    ax.add_patch(FancyBboxPatch((26.3, 41.5), 1.1, 2.4, boxstyle="round,pad=0,rounding_size=0.4",
                                fc=CLIP, ec=INK, lw=1.1, zorder=16))
    for yy in (41.6, 42.4, 43.2):
        ax.plot([25.55, 26.0], [yy, yy], color="#FFF3E2", lw=0.9, zorder=17)
    txt(ax, 24.4, 28.2, "正面只露一条贴着脸边的\n细边，肤色垫几乎融进皮肤", size=9.5, ha="center", color="#44576B")
    arrow(ax, (6.5, 35.0), (7.6, 35.0), lw=1.8); arrow(ax, (25.5, 35.0), (24.4, 35.0), lw=1.8)
    ax.add_patch(Circle((16, 31.4), 1.05, fc="none", ec=RED, lw=1.7, zorder=15))
    ax.plot([15.25, 16.75], [30.65, 32.15], color=RED, lw=1.7, zorder=15)
    txt(ax, 16, 24.9, "无鼻托 · 鼻梁悬空\n间隙约 3–5 mm", size=10, color=RED, ha="center", weight="bold")
    leader(ax, (16.4, 30.3), (16.2, 26.6), color=RED)
    txt(ax, 16, 20.2, "从正面看，太阳穴处只有镜腿本身的厚度，\n看不出多装了一个配件", size=9.5, color="#44576B", ha="center")
    txt(ax, 16, 16.6, "侧面和俯视时的露头情况见图②③", size=8.5, color=GREY, ha="center", style="italic")
    txt(ax, 16, 14.8, "外壳颜色与镜腿同色（黑 / 透灰 / 玳瑁可选）", size=9, color=GREY, ha="center")

    # ---------- 2 top view ----------
    box(ax, 32.5, 33.5, 31, 22.5)
    txt(ax, 33.5, 54.2, "② 俯视：薄薄一层，藏在镜腿内侧", size=12, weight="bold", z=20)
    ax.add_patch(Ellipse((48, 43.5), 14.5, 15.5, fc=SKIN, ec=SKIN_D, lw=1.6, zorder=2))
    ax.add_patch(Ellipse((48, 50.9), 2.6, 1.9, fc="#EDCDB2", ec="#C99B7E", lw=1.1, zorder=8))
    ax.plot([40.2, 42.5, 45.5, 48, 50.5, 53.5, 55.8], [50.2, 51.3, 52.0, 52.1, 52.0, 51.3, 50.2],
            color=INK, lw=3.0, zorder=7, solid_capstyle="round")
    ax.plot([40.2, 40.4, 41.4], [50.2, 44, 37.5], color=INK, lw=2.6, zorder=6, solid_capstyle="round")
    ax.plot([55.8, 55.6, 54.6], [50.2, 44, 37.5], color=INK, lw=2.6, zorder=6, solid_capstyle="round")
    # thin pads between temple and head
    for x0 in (40.0, 54.6):
        ax.add_patch(FancyBboxPatch((x0, 42.2), 1.15, 4.4,
                                    boxstyle="round,pad=0,rounding_size=0.5",
                                    fc=PAD, ec=PAD_EC, lw=1.2, zorder=9))
    arrow(ax, (38.3, 44.4), (39.9, 44.4), lw=1.8); arrow(ax, (57.7, 44.4), (56.1, 44.4), lw=1.8)
    # position window along temple
    ax.annotate("", xy=(58.8, 42.2), xytext=(58.8, 46.6),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=1.1), zorder=20)
    txt(ax, 59.4, 44.4, "垫长 20", size=9)
    txt(ax, 48, 39.0, "垫只有约 2 mm 厚，藏在镜腿和皮肤之间", size=9.5, ha="center", color="#44576B")
    txt(ax, 48, 37.2, "鼻子在正前方，与镜框保持距离、完全不接触", size=9.5, ha="center", color="#44576B")
    txt(ax, 48, 35.0, "从上方看也只多出镜腿一点点宽度", size=8.5, color=GREY, ha="center", style="italic")

    # ---------- 3 side view: mini sleeve vs temple ----------
    box(ax, 32.5, 13.5, 31, 18.5)
    txt(ax, 33.5, 30.2, "③ 单侧镜腿侧面：只比镜腿多一点点", size=12, weight="bold", z=20)
    ax.plot([34.5, 51, 57.5, 59.5, 59.8], [25.2, 25.2, 25.4, 22.5, 19.8],
            color=INK, lw=3.4, zorder=8, solid_capstyle="round")
    ax.add_patch(FancyBboxPatch((34.2, 23.6), 2.0, 3.6, boxstyle="round,pad=0,rounding_size=0.5",
                                fc=GREY, ec=INK, lw=1.2, zorder=9))
    txt(ax, 35.2, 28.5, "铰链", size=9, ha="center", color="#44576B")
    ax.add_patch(Ellipse((59.3, 23.4), 2.2, 4.6, fc=SKIN, ec=SKIN_D, lw=1.1, zorder=3, alpha=0.85))
    txt(ax, 59.3, 17.4, "耳朵", size=9, ha="center", color="#9A7256")
    # pad: only ~1.5mm above/below temple width (temple 5mm tall in drawing scale ~1.9 units)
    ax.add_patch(FancyBboxPatch((42.0, 23.55), 7.2, 3.3, boxstyle="round,pad=0,rounding_size=1.4",
                                fc=PAD, ec=PAD_EC, lw=1.8, zorder=6))
    for yy in (24.5, 25.3, 26.1):
        ax.plot([42.6, 48.6], [yy, yy], color="#FFF3E2", lw=1.0, alpha=0.9, zorder=7)
    # thin clip band over temple outer face, same colour family as temple, length 22
    ax.add_patch(FancyBboxPatch((41.8, 24.45), 7.6, 1.5, boxstyle="round,pad=0,rounding_size=0.7",
                                fc=CLIP, ec=INK, lw=1.1, zorder=10))
    txt(ax, 45.6, 25.2, "薄套", size=8.5, color="white", ha="center", z=21, weight="bold")
    txt(ax, 45.6, 21.3, "肤色硅胶垫\n只高出镜腿约 1.5 mm", size=9, ha="center", color="#8A5A33", weight="bold")
    dim_h(ax, 41.8, 49.4, 15.8, "套体长约 22 mm")
    dim_h(ax, 36.2, 41.8, 27.9, "约 28 mm")
    ax.annotate("", xy=(50.6, 23.55), xytext=(50.6, 26.85),
                arrowprops=dict(arrowstyle="<->", color=INK, lw=1.1), zorder=20)
    txt(ax, 50.6, 28.0, "垫高 8 mm", size=9, ha="center")
    txt(ax, 54.0, 27.2, "中心在铰链后\n约 39 mm、耳前方", size=9, color="#44576B")
    txt(ax, 35.2, 21.4, "镜框前片", size=8.5, color=GREY)

    # ---------- 4 cross-section enlarged, thin clip ----------
    box(ax, 65, 13.5, 33, 42.5)
    txt(ax, 66.2, 54.2, "④ 剖面放大 A–A：薄到贴着镜腿", size=12, weight="bold", z=20)
    txt(ax, 66.2, 52.4, "横切镜腿看（已放大）。左 = 脸，右 = 镜腿外侧", size=9, color="#44576B")
    ax.add_patch(Rectangle((67, 36), 4.5, 14, fc=SKIN, ec=SKIN_D, lw=1.4, zorder=3))
    for yy in (38, 41, 44, 47):
        ax.plot([67.3, 71.2], [yy, yy], color="#DDB797", lw=1.0, zorder=4)
    txt(ax, 69.2, 50.9, "太阳穴\n皮肤", size=9.5, ha="center", color="#9A7256", weight="bold")
    # pad ~2mm real, drawn thicker for legibility
    ax.add_patch(Polygon([(71.5, 39.5), (73.2, 39.8), (73.7, 43), (73.2, 46.2), (71.5, 46.5)],
                         closed=True, fc=PAD, ec=PAD_EC, lw=1.6, zorder=8))
    for yy in (42.0, 43.4, 44.8):
        ax.plot([71.9, 73.2], [yy, yy], color="#FFF3E2", lw=1.2, zorder=9)
    # temple
    ax.add_patch(FancyBboxPatch((78.6, 40.8), 3.0, 4.4, boxstyle="round,pad=0,rounding_size=0.6",
                                fc=INK, ec=INK, lw=1.2, zorder=8))
    txt(ax, 80.1, 43.0, "镜腿", size=8.5, color="white", ha="center", z=20, weight="bold")
    # thin clip: top/bottom lips + outer plate hugging temple (<=1mm outside temple face)
    ax.add_patch(Rectangle((73.4, 46.2), 9.6, 1.0, fc=CLIP, ec=INK, lw=1.2, zorder=7))
    ax.add_patch(Rectangle((73.4, 39.8), 9.6, 1.0, fc=CLIP, ec=INK, lw=1.2, zorder=7))
    ax.add_patch(Rectangle((81.6, 39.5), 1.4, 8.0, fc=CLIP, ec=INK, lw=1.2, zorder=7))
    # carrier back strip between pad and temple (thin, connects lips)
    ax.add_patch(Rectangle((73.4, 40.8), 5.0, 4.4, fc="#8FA6BC", ec=INK, lw=1.1, zorder=6))
    # liner cushions filling the 1.5mm above/below temple inside the clip
    ax.add_patch(Rectangle((78.4, 45.2), 3.2, 1.0, fc=TEAL, ec=TEAL, zorder=6))
    ax.add_patch(Rectangle((78.4, 39.8), 3.2, 1.0, fc=TEAL, ec=TEAL, zorder=6))
    # clasp joining top lip to outer plate
    ax.add_patch(FancyBboxPatch((81.2, 46.6), 2.4, 1.1, boxstyle="round,pad=0,rounding_size=0.4",
                                fc=ORANGE, ec="#B84E0E", lw=1.1, zorder=10))
    arrow(ax, (70.2, 43.0), (71.4, 43.0), lw=2.0)
    badge(ax, 72.6, 47.8, 1); badge(ax, 76.0, 48.6, 2)
    badge(ax, 75.9, 44.6, 3); badge(ax, 82.3, 48.4, 4)
    legend = [
        "1  硅胶垫：肤色、凸面贴皮肤，细横纹防下滑，可换薄垫",
        "2  上下薄唇：只包住镜腿上下边，高出约 1.5 mm",
        "3  薄套背板：贴着镜腿内侧，不占额外厚度",
        "4  外侧薄壳＋卡扣：加厚 ≤ 1 mm，与镜腿同色",
    ]
    for i, s in enumerate(legend):
        txt(ax, 66.2, 35.6 - i * 1.7, s, size=10, color=INK)
    txt(ax, 66.2, 27.9, "夹紧力主要来自镜腿本身往里弯的预紧，薄壳只需轻轻跟着弯，不再加大弹簧。", size=9.5, color="#44576B")
    box(ax, 66.2, 14.8, 30.6, 11.2, fc="#EFF4F8", ec=LIGHT, r=1.0, z=4)
    txt(ax, 67.4, 24.6, "安装（不用拆眼镜）", size=11.5, weight="bold", z=20)
    for i, s in enumerate([
        "1  掰开顶部卡扣，薄套张开；",
        "2  从内侧套住镜腿，推到内衬挡住的位置；",
        "3  合上卡扣，换不同厚度的薄垫试戴。",
    ]):
        txt(ax, 67.4, 22.8 - i * 1.9, s, size=10.5, color=INK, z=20)
    txt(ax, 67.4, 16.2, "凸出量约 2 mm：1.6 / 2.2 / 2.8 mm 三档薄垫", size=9.5, color=TEAL, z=20)

    # ---------- bottom strip ----------
    box(ax, 1, 1.2, 63, 10.8, fc="#EFF4F8", ec=LIGHT)
    txt(ax, 2.2, 10.9, "缩小后靠什么保持摩擦（与第一版对比）", size=12, weight="bold", z=20)
    rows = [
        "垫的长 × 高：32 × 15 mm → 20 × 8 mm     接触面积：约 480 → 约 160 mm²（每侧）",
        "向内凸出：2.5–5.5 mm → 约 2 mm（1.6 / 2.2 / 2.8 三档）     套体外侧加厚：约 3 mm → ≤ 1 mm",
        "不显眼做法：垫做肤色藏在镜腿内侧；外壳与镜腿同色哑光；高度只比镜腿多约 1.5 mm。",
        "保摩擦做法：垫面顺着太阳穴曲面做弧面贴满（不留空边）＋细横纹；位置选颞骨较平处，中心约在铰链后 39 mm。",
    ]
    for i, s in enumerate(rows):
        txt(ax, 2.2, 8.9 - i * 1.75, s, size=10.5 if i < 2 else 10, color=INK, va="top")

    box(ax, 65, 1.2, 33, 10.8, fc="#FFF6EC", ec="#F2D3B3")
    txt(ax, 66.2, 10.9, "缩小带来的代价（先说清）", size=12, weight="bold", z=20)
    for i, s in enumerate([
        "面积变小，夹力一样时压强变大，容易留印 → 只靠紧贴弧面摊开压力",
        "摩擦余量变小，出汗/油脂时最先打滑 → 建议试戴时测湿态防滑",
        "再小就可能托不住，建议先做三档尺寸找下限：16×7、20×8、24×10",
        "本版推荐先试 20×8：明显不显眼，又不至于小到失效",
    ]):
        txt(ax, 66.2, 8.9 - i * 1.75, "·  " + s, size=9.8, color=INK, va="top")

    fig.subplots_adjust(left=0.005, right=0.995, top=0.99, bottom=0.005)
    png = OUT / "temple_friction_mini_sketch.png"
    svg = OUT / "temple_friction_mini_sketch.svg"
    fig.savefig(png, dpi=200, facecolor=PAPER)
    fig.savefig(svg, facecolor=PAPER)
    plt.close(fig)
    print(png); print(svg)


if __name__ == "__main__":
    main()
