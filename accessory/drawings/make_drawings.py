"""Generate reviewable A4 engineering drawings for the v5 temple accessory.

Outputs:
  accessory/drawings/ACC-V5_engineering_drawings.pdf
  accessory/drawings/sheets/*.png
  accessory/drawings/ACC-V5_overview.png
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyArrowPatch, Rectangle, Circle, Polygon
from PIL import Image

from OCP.BRepLib import BRepLib
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
from cadquery import Shape

import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from accessory.generate import (  # noqa: E402
    load_params,
    build_carrier,
    build_carriage,
    build_pad,
    build_retaining_clip,
    build_thumb_screw,
    styling_palette,
)


def rgb_hex(rgb) -> str:
    return "#%02x%02x%02x" % tuple(int(round(max(0.0, min(1.0, c)) * 255)) for c in rgb)

OUT = ROOT / "accessory" / "drawings"
SHEETS = OUT / "sheets"
SHEETS.mkdir(parents=True, exist_ok=True)
PREVIEW = ROOT / "renders" / "accessory_v5_preview.png"

# ---------------- visual system ----------------
INK = "#17212b"
MUTED = "#5c6875"
LINE = "#14202b"
HIDDEN = "#9aa5af"
DIM = "#155c8c"
CENTRE = "#6b84a1"
ACCENT = "#d9730d"
PALE = "#f2f5f8"
GRID = "#b8c2cc"
FONT = "Heiti SC"
FONT_BODY = "Arial Unicode MS"

W, H = 297.0, 210.0
PROJ_TOL = 1e-6
SAMPLE_TOL = 0.012
_cache: dict[tuple[int, tuple, tuple], tuple[list, list]] = {}


def _edges_of(comp):
    out = []
    if comp is None or comp.IsNull():
        return out
    try:
        BRepLib.BuildCurves3d_s(comp, PROJ_TOL)
    except Exception:
        return out
    sh = Shape(comp)
    for e in sh.Edges():
        try:
            curve = e._geomAdaptor()
            a, b = curve.FirstParameter(), curve.LastParameter()
            pts = GCPnts_QuasiUniformDeflection(curve, SAMPLE_TOL, a, b)
            if not pts.IsDone():
                continue
            arr = [(pts.Value(i + 1).X(), pts.Value(i + 1).Y()) for i in range(pts.NbPoints())]
            if len(arr) >= 2:
                out.append(arr)
        except Exception:
            continue
    return out


def project(shape, normal, vx):
    key = (id(shape), tuple(normal), tuple(vx))
    if key in _cache:
        return _cache[key]
    hlr = HLRBRep_Algo()
    hlr.Add(shape.wrapped)
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*normal), gp_Dir(*vx))
    hlr.Projector(HLRAlgo_Projector(ax))
    hlr.Update()
    hlr.Hide()
    res = HLRBRep_HLRToShape(hlr)
    vis = []
    hid = []
    for comp in (res.VCompound(), res.Rg1LineVCompound(), res.OutLineVCompound()):
        vis += _edges_of(comp)
    for comp in (res.HCompound(), res.OutLineHCompound()):
        hid += _edges_of(comp)
    _cache[key] = (vis, hid)
    return vis, hid


class View2D:
    def __init__(self, shape, normal, vx, box, scale=None, label="", show_hidden=False,
                 target_scale=None):
        self.vis, self.hid = project(shape, normal, vx)
        self.label = label
        self.show_hidden = show_hidden
        self.box = box  # x0,y0,x1,y1 on sheet (mm)
        pts = [p for poly in (self.vis + (self.hid if show_hidden else [])) for p in poly]
        self.xmin = min(p[0] for p in pts)
        self.xmax = max(p[0] for p in pts)
        self.ymin = min(p[1] for p in pts)
        self.ymax = max(p[1] for p in pts)
        x0, y0, x1, y1 = box
        self.w = self.xmax - self.xmin
        self.h = self.ymax - self.ymin
        if scale is None:
            sx = (x1 - x0 - 6.0) / max(self.w, 1e-6)
            sy = (y1 - y0 - 8.0) / max(self.h, 1e-6)
            scale = min(sx, sy)
            if target_scale:
                scale = min(scale, target_scale)
        self.scale = scale
        self.ox = (x0 + x1) / 2.0 - (self.xmin + self.xmax) / 2.0 * scale
        self.oy = (y0 + y1) / 2.0 - (self.ymin + self.ymax) / 2.0 * scale
        self.label_y = y0 + 1.8

    def s(self, px, py):
        return self.ox + px * self.scale, self.oy + py * self.scale

    def draw(self, ax, lw=0.72):
        for poly in self.vis:
            pts = [self.s(*p) for p in poly]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color=LINE, lw=lw,
                    solid_capstyle="round", solid_joinstyle="round", zorder=4)
        if self.show_hidden:
            for poly in self.hid:
                pts = [self.s(*p) for p in poly]
                ax.plot([p[0] for p in pts], [p[1] for p in pts], color=HIDDEN, lw=0.38,
                        ls=(0, (2.2, 1.7)), zorder=3)
        if self.label:
            x0, y0, x1, y1 = self.box
            ax.text((x0 + x1) / 2, self.label_y, self.label, ha="center", va="bottom",
                    fontsize=6.5, color=MUTED, fontfamily=FONT_BODY, zorder=10)

    def bbox_sheet(self):
        return (self.ox + self.xmin * self.scale, self.oy + self.ymin * self.scale,
                self.ox + self.xmax * self.scale, self.oy + self.ymax * self.scale)


def _line(ax, p1, p2, color=INK, lw=0.65, ls="-", z=6, alpha=1.0):
    ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=color, lw=lw, ls=ls,
            solid_capstyle="round", zorder=z, alpha=alpha)


def centerline_h(ax, x1, x2, y):
    ax.plot([x1, x2], [y, y], color=CENTRE, lw=0.42, ls=(0, (8, 2, 1.5, 2)), zorder=5)


def centerline_v(ax, x, y1, y2):
    ax.plot([x, x], [y1, y2], color=CENTRE, lw=0.42, ls=(0, (8, 2, 1.5, 2)), zorder=5)


def arrow(ax, p1, p2, style="<|-|>", ms=6.2, color=DIM, lw=0.55, z=10):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=ms,
                                 linewidth=lw, color=color, shrinkA=0, shrinkB=0,
                                 zorder=z, joinstyle="miter"))


def dim_h(ax, p1, p2, ydim, text, text_above=True, fs=6.1, color=DIM, lw=0.55,
          text_dx=0.0, text_dy=None, arrow_ms=6.2, z=11):
    """Horizontal dimension between x of p1,p2 at sheet height ydim."""
    x1, y1 = p1
    x2, y2 = p2
    if x1 > x2:
        x1, x2, y1, y2 = x2, x1, y2, y1
    sign = 1 if ydim >= max(y1, y2) else -1
    for x, y in ((x1, y1), (x2, y2)):
        _line(ax, (x, y + sign * 0.6), (x, ydim + sign * 1.5), color=color, lw=0.38, z=8)
    arrow(ax, (x1, ydim), (x2, ydim), ms=arrow_ms, color=color, lw=lw, z=z)
    ty = ydim + (1.45 if text_above else -2.35) if text_dy is None else ydim + text_dy
    ax.text((x1 + x2) / 2 + text_dx, ty, text, ha="center", va="bottom" if text_above else "top",
            fontsize=fs, color=color, fontfamily=FONT_BODY, zorder=z + 1)


def dim_v(ax, p1, p2, xdim, text, text_right=True, fs=6.1, color=DIM, lw=0.55,
          text_dx=None, text_dy=0.0, arrow_ms=6.2, z=11, rotation=90):
    """Vertical dimension between y of p1,p2 at sheet xdim."""
    x1, y1 = p1
    x2, y2 = p2
    if y1 > y2:
        y1, y2, x1, x2 = y2, y1, x2, x1
    sign = 1 if xdim >= max(x1, x2) else -1
    for x, y in ((x1, y1), (x2, y2)):
        _line(ax, (x + sign * 0.6, y), (xdim + sign * 1.5, y), color=color, lw=0.38, z=8)
    arrow(ax, (xdim, y1), (xdim, y2), ms=arrow_ms, color=color, lw=lw, z=z)
    tx = xdim + (1.45 if text_right else -1.45) if text_dx is None else xdim + text_dx
    ax.text(tx, (y1 + y2) / 2 + text_dy, text, ha="left" if text_right else "right",
            va="center", fontsize=fs, color=color, fontfamily=FONT_BODY,
            rotation=rotation, zorder=z + 1)


def leader(ax, xy, xytext, text, ha="left", va="center", fs=6.0, color=DIM, bullet=True,
           lw=0.52, z=13, bbox=False):
    ax.annotate(text, xy=xy, xytext=xytext, ha=ha, va=va, fontsize=fs,
                color=color, fontfamily=FONT_BODY, zorder=z,
                arrowprops=dict(arrowstyle="-|>" if bullet else "-", color=color,
                                lw=lw, shrinkA=0, shrinkB=0, mutation_scale=6.8),
                bbox=dict(boxstyle="square,pad=0.18", fc="white", ec="none", alpha=0.92)
                if bbox else None)


def raw_callout(ax, xy, xytext, text, ha="left", va="center", fs=6.0, color=INK,
                lw=0.48, dot=True, z=14, bbox=True):
    ax.annotate(text, xy=xy, xytext=xytext, ha=ha, va=va, fontsize=fs,
                color=color, fontfamily=FONT_BODY, zorder=z,
                arrowprops=dict(arrowstyle="-", color=color, lw=lw, shrinkA=0, shrinkB=0),
                bbox=dict(boxstyle="square,pad=0.2", fc="white", ec="none", alpha=0.96)
                if bbox else None)
    if dot:
        ax.add_patch(Circle(xy, 0.42, fc=color, ec="none", zorder=z + 1))


def angle_note(ax, vertex, p1, p2, radius, text, fs=5.8, color=DIM):
    """Simple arc between directions vertex->p1 and vertex->p2."""
    a1 = math.atan2(p1[1] - vertex[1], p1[0] - vertex[0])
    a2 = math.atan2(p2[1] - vertex[1], p2[0] - vertex[0])
    # choose shorter arc
    delta = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    ts = [a1 + delta * i / 24 for i in range(25)]
    pts = [(vertex[0] + radius * math.cos(t), vertex[1] + radius * math.sin(t)) for t in ts]
    ax.plot([p[0] for p in pts], [p[1] for p in pts], color=color, lw=0.45, zorder=10)
    a = a1 + delta * 0.5
    ax.text(vertex[0] + (radius + 2.8) * math.cos(a), vertex[1] + (radius + 2.8) * math.sin(a),
            text, ha="center", va="center", fontsize=fs, color=color,
            fontfamily=FONT_BODY, zorder=12,
            bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))


def table(ax, x0, y0, x1, y1, cols, rows, header=True, fs=5.7, row_h=None, pad=1.15,
          header_fs=5.8):
    """Simple bordered table. cols list of widths; rows list of list of strings."""
    total_w = sum(cols)
    scale_w = (x1 - x0) / total_w
    xs = [x0]
    for c in cols:
        xs.append(xs[-1] + c * scale_w)
    n = len(rows)
    rh = row_h if row_h else (y1 - y0) / n
    ax.add_patch(Rectangle((x0, y1 - rh * n), x1 - x0, rh * n, fill=False, ec=GRID, lw=0.55, zorder=8))
    y = y1
    for ri, row in enumerate(rows):
        top = y1 - ri * rh
        bot = top - rh
        if ri == 0 and header:
            ax.add_patch(Rectangle((x0, bot), x1 - x0, rh, fc=PALE, ec="none", zorder=7))
            ax.plot([x0, x1], [bot, bot], color=INK, lw=0.6, zorder=9)
        elif ri > 0:
            ax.plot([x0, x1], [top, top], color=GRID, lw=0.38, zorder=8)
        for ci, val in enumerate(row):
            if ci > 0:
                ax.plot([xs[ci], xs[ci]], [bot, top], color=GRID, lw=0.36, zorder=8)
            ax.text(xs[ci] + pad, (top + bot) / 2, str(val), ha="left", va="center",
                    fontsize=header_fs if (ri == 0 and header) else fs,
                    color=INK, fontfamily=FONT if (ri == 0 and header) else FONT_BODY,
                    zorder=10)
    # strong outside border
    ax.add_patch(Rectangle((x0, y1 - rh * n), x1 - x0, rh * n, fill=False, ec=INK, lw=0.62, zorder=11))


def notes_box(ax, x0, y0, x1, y1, title, bullets, fs=6.05, line_h=None, title_fs=7.4):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=GRID, lw=0.6, zorder=8))
    ax.add_patch(Rectangle((x0, y1 - 5.2), x1 - x0, 5.2, fc=PALE, ec="none", zorder=7))
    ax.plot([x0, x1], [y1 - 5.2, y1 - 5.2], color=GRID, lw=0.45, zorder=9)
    ax.text(x0 + 2.2, y1 - 2.6, title, ha="left", va="center", fontsize=title_fs,
            color=INK, fontfamily=FONT, zorder=10)
    n = len(bullets)
    usable_h = (y1 - y0) - 5.2
    lh = line_h if line_h else min(3.8, usable_h / max(n, 1))
    for i, b in enumerate(bullets):
        y = y1 - 7.7 - i * lh
        ax.text(x0 + 2.2, y, b, ha="left", va="top", fontsize=fs, color=INK,
                fontfamily=FONT_BODY, zorder=10, linespacing=1.05)
    return


def title_block(ax, code, name, material, process, scale, sheet_no, total, notes_line=None):
    x0, x1 = 170.0, 291.0
    y0, y1 = 6.0, 34.0
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="white", ec=INK, lw=0.85, zorder=12))
    # rows, bottom to top
    ys = [6, 13.2, 20.4, 27.6, 34.0]
    for yy in ys[1:-1]:
        ax.plot([x0, x1], [yy, yy], color=INK, lw=0.45, zorder=13)
    # bottom row: drawing no | scale | page
    xa, xb = 236.0, 267.0
    ax.plot([xa, xa], [6, 13.2], color=INK, lw=0.45, zorder=13)
    ax.plot([xb, xb], [6, 13.2], color=INK, lw=0.45, zorder=13)
    ax.text(x0 + 2, 11.6, "图号", fontsize=5.2, color=MUTED, fontfamily=FONT_BODY, zorder=14)
    ax.text(x0 + 2.5, 8.4, code, fontsize=8.2, color=INK, fontfamily=FONT_BODY, zorder=14)
    ax.text(xa + 2, 11.6, "比例", fontsize=5.2, color=MUTED, fontfamily=FONT_BODY, zorder=14)
    ax.text(xa + 2.5, 8.4, scale, fontsize=7.2, color=INK, fontfamily=FONT_BODY, zorder=14)
    ax.text(xb + 2, 11.6, "页码", fontsize=5.2, color=MUTED, fontfamily=FONT_BODY, zorder=14)
    ax.text(xb + 2.5, 8.4, f"{sheet_no:02d} / {total:02d}", fontsize=7.2, color=INK,
            fontfamily=FONT_BODY, zorder=14)
    # 材料
    ax.text(x0 + 2, 18.9, "材料 / 工艺", fontsize=5.2, color=MUTED, fontfamily=FONT_BODY, zorder=14)
    ax.text(x0 + 2.5, 15.5, material, fontsize=6.35, color=INK, fontfamily=FONT_BODY, zorder=14)
    if process:
        ax.text(x0 + 55, 15.5, process, fontsize=5.85, color=INK, fontfamily=FONT_BODY, zorder=14)
    # 名称
    ax.text(x0 + 2, 26.1, "零件名称", fontsize=5.2, color=MUTED, fontfamily=FONT_BODY, zorder=14)
    ax.text(x0 + 2.5, 22.4, name, fontsize=7.8, color=INK, fontfamily=FONT, zorder=14)
    # project / rev
    ax.text(x0 + 2, 32.2, "项目", fontsize=5.2, color=MUTED, fontfamily=FONT_BODY, zorder=14)
    ax.text(x0 + 12, 30.3, "颞侧可调自适支撑配件 v5s（双 O 圈自适版）", fontsize=6.9, color=INK,
            fontfamily=FONT, zorder=14)
    ax.text(x1 - 2, 32.2, "REV v5s", ha="right", fontsize=6.8, color=INK,
            fontfamily=FONT_BODY, zorder=14)
    ax.text(x1 - 2, 28.5, "2026-12-28", ha="right", fontsize=5.9, color=MUTED,
            fontfamily=FONT_BODY, zorder=14)
    if notes_line:
        ax.text(x1 - 2, 22.3, notes_line, ha="right", fontsize=5.4, color=MUTED,
                fontfamily=FONT_BODY, zorder=14)


def new_sheet(sheet_no, total, title, subtitle, code, material, process, scale,
              bullets, title_note=None, part_name=None):
    fig = plt.figure(figsize=(W / 25.4, H / 25.4), dpi=180)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.axis("off")
    # borders
    ax.add_patch(Rectangle((4, 4), W - 8, H - 8, fill=False, ec=INK, lw=1.15, zorder=1))
    ax.add_patch(Rectangle((6, 6), W - 12, H - 12, fill=False, ec=INK, lw=0.38, zorder=1))
    # header
    ax.add_patch(Rectangle((6, 190), W - 12, 14, fc=PALE, ec="none", zorder=0))
    ax.plot([6, W - 6], [190, 190], color=INK, lw=0.7, zorder=2)
    ax.text(11, 198.5, title, ha="left", va="center", fontsize=13.5, color=INK,
            fontfamily=FONT)
    ax.text(11, 193.2, subtitle, ha="left", va="center", fontsize=6.7, color=MUTED,
            fontfamily=FONT_BODY)
    ax.text(W - 10, 198.5, "ACCESSORY V5 · ENGINEERING DRAWING", ha="right", va="center",
            fontsize=6.6, color=INK, fontfamily=FONT_BODY)
    ax.text(W - 10, 193.2, f"A4 · mm · REV v5s · {sheet_no:02d}/{total:02d}", ha="right",
            va="center", fontsize=6.3, color=MUTED, fontfamily=FONT_BODY)
    # bottom boxes
    title_block(ax, code, part_name or (title.split(" ", 1)[1] if " " in title else title),
                material, process, scale, sheet_no, total, title_note)
    notes_box(ax, 8, 6, 166, 34, "技术要求 / NOTES", bullets)
    return fig, ax


def save_page(pdf, fig, name):
    png = SHEETS / f"{name}.png"
    fig.savefig(png, dpi=180, facecolor="white")
    pdf.savefig(fig)
    plt.close(fig)
    return png


# ---------------- shared callout table ----------------
def key_feature_box(ax, x0, y0, x1, y1, title, rows):
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=GRID, lw=0.6, zorder=8))
    ax.add_patch(Rectangle((x0, y1 - 5.6), x1 - x0, 5.6, fc="#edf3f7", ec="none", zorder=7))
    ax.plot([x0, x1], [y1 - 5.6, y1 - 5.6], color=GRID, lw=0.45, zorder=9)
    ax.text(x0 + 2.2, y1 - 2.8, title, ha="left", va="center", fontsize=7.2,
            color=INK, fontfamily=FONT, zorder=10)
    n = len(rows)
    top = y1 - 5.6
    lh = (top - y0 - 2.0) / max(n, 1)
    for i, (k, v) in enumerate(rows):
        yy = top - 1.7 - i * lh
        ax.text(x0 + 2.2, yy, k, ha="left", va="top", fontsize=5.65, color=DIM,
                fontfamily=FONT, zorder=10)
        ax.text(x0 + 2.2, yy - 3.1, v, ha="left", va="top", fontsize=5.75, color=INK,
                fontfamily=FONT_BODY, zorder=10, linespacing=1.05)


# =====================================================================
# SHEET 00 — ASSEMBLY + BOM
# =====================================================================
def sheet_assembly(pdf, p):
    fig, ax = new_sheet(
        1, 6,
        "01 总装图、爆炸图与物料清单  Assembly & BOM",
        "颞侧可调自适支撑配件 · 双 O 形圈抱紧 + 顶部手拧轮 0–2.5 mm 预紧 · 每副左右各一套 · 图示 1.0 mm（2 圈）",
        "ACC-V5-00", "见 BOM 表", "", "见视图",
        [
            "1. 总装关系：硅胶垫粘在滑移垫座；垫座贴合夹体；M3×4 螺母装入垫座；手拧螺钉穿过抬高轴承塔并旋入螺母；保持夹卡入螺杆槽并贴塔内侧；每侧两条 O 形圈穿过鞍座隧道绕镜腿抱紧。",
            "2. 调节与镜腿适配：0–2.5 mm 行程，0.5 mm/圈（推荐 0.8–1.2 mm）；双 O 形圈弹性适配厚 1.5–4.5、高 3.5–6.5 mm（默认 ID4.0×CS1.0，极细/粗换 ID3.5/4.5）。左右均为右旋 M3×0.5。",
            "3. 未注尺寸以 STEP 为准，线性公差 ±0.10 mm；滑动、夹持、轴承、螺母底孔与保持夹槽为关键检验尺寸。",
            "4. L/R 为镜像件，每副左右各 1 套；硅胶为皮肤接触级 35 Shore A；硬质外棱倒圆，胶不得溢到接触面。",
        ],
        title_note="每副成品 2 套（L + R）",
        part_name="总装图 / Assembly & BOM"
    )
    # Crop the studio preview to its paper margin and use the full sheet
    img = Image.open(PREVIEW).convert("RGB")
    cw, ch = img.size
    crop = img.crop((int(cw * 0.008), int(ch * 0.008), int(cw * 0.992), int(ch * 0.992)))
    ia = fig.add_axes([10 / W, 105 / H, 169 / W, 80 / H], zorder=2)
    ia.imshow(crop)
    ia.axis("off")
    ax.add_patch(Rectangle((10, 103), 169, 83, fill=False, ec=GRID, lw=0.55, zorder=3))
    ax.text(12, 106, "装配与爆炸示意（哑黑 / 柔白配色；双 O 形圈、顶桥与抬高轴承塔；端面环槽仅为外观细节）", ha="left", va="bottom",
            fontsize=5.8, color=MUTED, fontfamily=FONT_BODY, zorder=4)
    # color key: 3 columns x 2 rows so it stays clear of the BOM/key box
    pal = styling_palette(p)
    chips = [
        ("①", rgb_hex(pal["carrier"]), "夹体 Carrier"),
        ("②", rgb_hex(pal["carriage"]), "滑移垫座 PadCarriage"),
        ("③", rgb_hex(pal["pad"]), "硅胶垫 SiliconePad"),
        ("④", rgb_hex(pal["clip"]), "保持夹 RetainingClip"),
        ("⑤", rgb_hex(pal["screw"]), "手拧转轮 ThumbScrew"),
        ("⑥", rgb_hex(pal["insert"]), "M3×4 热熔螺母（未建模）"),
        ("⑦", rgb_hex(pal["band"]), "硅胶 O 形圈 ×4（标准件）"),
    ]
    for i, (num, col, name) in enumerate(chips):
        col_i, row_i = i % 3, i // 3
        xx = 12.0 + col_i * 55.5
        yy = 99.0 - row_i * 5.0
        ax.add_patch(Rectangle((xx, yy - 1.5), 2.8, 2.8, fc=col, ec=INK, lw=0.35, zorder=5))
        ax.text(xx + 4.0, yy, f"{num} {name}", ha="left", va="center", fontsize=5.55,
                color=INK, fontfamily=FONT_BODY, zorder=5)
    # assembly sequence box under the render
    ax.add_patch(Rectangle((10, 42), 168, 43, fill=False, ec=GRID, lw=0.55, zorder=8))
    ax.add_patch(Rectangle((10, 79.2), 168, 5.8, fc=PALE, ec="none", zorder=7))
    ax.plot([10, 178], [79.2, 79.2], color=GRID, lw=0.45, zorder=9)
    ax.text(12.2, 82.1, "装配顺序 / ASSEMBLY SEQUENCE", ha="left", va="center", fontsize=7.1,
            color=INK, fontfamily=FONT, zorder=10)
    steps = [
        "1  硅胶垫背面两条定位槽对正垫座凸筋，压紧粘接；胶水不得溢到接触面。",
        "2  两条标准 O 形圈分别穿过鞍座前后两个竖向隧道，形成前后两道抱箍。",
        "3  将 M3×4 黄铜热熔螺母装入垫座螺母座的 Ø4.1 底孔，垫座贴到内侧面。",
        "4  从外侧把 M3×8 右旋手拧螺钉穿过抬高轴承塔并旋入热熔螺母；O 形圈绕过镜腿上下边与外侧套住镜腿。",
        "5  保持夹卡入螺杆环槽并贴住轴承塔内侧；检查 O 形圈不压垫面，0–2.5 mm 全程滑动无卡滞。",
    ]
    for i, line in enumerate(steps):
        ax.text(12.2, 75.4 - i * 6.7, line, ha="left", va="top", fontsize=5.9,
                color=INK, fontfamily=FONT_BODY, zorder=10)
    # BOM table
    bom_rows = [
        ["#", "零件名称 / DRAWING", "数量", "材料 / 工艺"],
        ["①", "夹体 Carrier_L/R\nACC-V5-01", "2", "量产：PC 注塑\n打样：PA12-CF SLS"],
        ["②", "滑移垫座 PadCarriage_L/R\nACC-V5-02", "2", "量产：PC 注塑\n打样：PA12-CF SLS"],
        ["③", "硅胶垫 SiliconePad_L/R\nACC-V5-03", "2", "35 Shore A 皮肤接触级\n液态硅胶模压"],
        ["④", "保持夹 RetainingClip_L/R\nACC-V5-04", "2", "PA / PC 注塑\n或有同等弹性标准件"],
        ["⑤", "手拧转轮 ThumbScrew_L/R\nACC-V5-05", "2", "PC 圆润浅波浪轮 +\nM3×8 不锈钢手拧螺钉"],
        ["⑥", "M3×4 黄铜热熔螺母\n标准件", "2", "黄铜，外径 Ø4.2 mm\n每侧 1 件"],
        ["⑦", "硅胶 O 形圈\n标准件 ID4.0×CS1.0", "4", "30–60 Shore A 皮肤接触级\n每侧 2 件（细/粗可换 ID3.5/4.5）"],
    ]
    table(ax, 182, 124, 290, 187, [7.0, 49.0, 11.0, 55.0], bom_rows, fs=5.25, header_fs=5.8,
          row_h=7.7, pad=1.05)
    ax.text(183, 121.0, "数量按每副成品（左右各一套）计；色块仅作件号识别。", ha="left", va="top",
            fontsize=5.5, color=MUTED, fontfamily=FONT_BODY)
    # key / acceptance box
    key_feature_box(ax, 182, 42, 290, 117,
                    "关键接口、调整与验收 / KEY REQUIREMENTS",
                    [
                        ("镜腿接口", "双 O 形圈抱箍（每侧 2 条 ID4.0×CS1.0）：适配厚 1.5–4.5、高 3.5–6.5 mm，极细/粗换 ID3.5/4.5。"),
                        ("滑动副", "垫座沿 X 滑移 0–2.5 mm；鞍座内侧面直接承受垫座反力并传给镜腿内侧面，全程无卡滞/干涉。"),
                        ("螺纹 / 轴向限位", "M3×0.5 右旋，M3×8 不锈钢螺钉 + Ø4.2 M3×4 黄铜热熔螺母；保持夹卡入槽内，轴向不脱出。"),
                        ("硅胶接触", "35 Shore A，10×6 mm，楔角 10°（沿镜腿）+ 2°（沿高度）；R2.6 枕形轮廓、R1.05 皮肤侧圆边、三条圆头低筋；不得溢胶。"),
                        ("检验文件", "首件全尺寸报告（FAI）、材料证明、RoHS/REACH；皮肤接触硅胶按 ISO 10993-5/-10 或同等报告。"),
                        ("装配工艺", "热熔螺母压入按供应商参数；粘接后做剥离/剪切抽检；轮体与螺杆不得打滑；O 形圈不得扭转/压垫面/被划伤。"),
                    ])
    return save_page(pdf, fig, "01_assembly_bom")


# =====================================================================
# SHEET 01 — CARRIER
# =====================================================================
def sheet_carrier(pdf, p, shape):
    fig, ax = new_sheet(
        2, 6,
        "02 夹体 Carrier（L / R 镜像件）",
        "内侧鞍座（双竖向 O 圈隧道）+ 顶桥 + 抬高轴承塔 · 每副成品 2 件（左各 1、右各 1）",
        "ACC-V5-01", "量产：PC 注塑 / 打样：PA12-CF SLS", "", "主视图 4.15 : 1",
        [
            "1. 尺寸以 STEP（Carrier_L/R.step）为形状基准，关键尺寸按本图；未注线性公差 ±0.10 mm。",
            "2. 鞍座 5.6×5.0×2.3（Y×Z×X），两个竖向隧道 1.15×1.3（X×Y），中心 Y=1.0/4.3、X=-1.225，竖向内角 R0.15（口部去毛刺）；x=0 平面贴镜腿并承受反力。",
            "3. 顶桥 Y=1.75–3.55、厚 0.85（截面约 1.49 mm²）、底 Z=5.95，避让最高 6.5 镜腿（顶 5.75）留 0.2；轴承塔底 Z=6.95 高于最大 O 圈顶 6.75 留 0.2。",
            "4. 轴承孔 Ø3.3，轴心 Y=4.0、Z=9.75，塔顶 Z=12.25（上壁 0.85）；圆角 R0.16–0.60。适配镜腿厚 1.5–4.5、高 3.5–6.5（双 O 圈，默认 ID4.0×CS1.0）。L 镜像。",
        ],
        title_note="L/R 镜像 · 左右各 1 件",
        part_name="夹体 Carrier_L/R"
    )
    side = View2D(shape, (1, 0, 0), (0, 1, 0), (14, 96, 108, 180), scale=4.15,
                  label="主视图（从外侧 +X 看）· Y–Z", show_hidden=False)
    top = View2D(shape, (0, 0, 1), (0, 1, 0), (14, 39, 108, 93), scale=4.15,
                 label="俯视图（从 +Z 看）· Y–X", show_hidden=False)
    end = View2D(shape, (0, -1, 0), (1, 0, 0), (116, 99, 154, 180), scale=4.15,
                 label="端视图（从 -Y 看）· X–Z", show_hidden=False)
    iso = View2D(shape, (1.0, 1.0, 0.75), (0, 0, 1), (159, 96, 287, 181), scale=None,
                 label="轴测图（参考）", show_hidden=False, target_scale=3.8)
    for v in (side, top, end, iso):
        v.draw(ax)
    # datums / centerlines
    x0, y0 = side.s(-0.1, 0)
    x1, _ = side.s(7.0, 0)
    _line(ax, (x0 - 3, y0), (x1 + 3, y0), color=CENTRE, lw=0.42, ls=(0, (8, 2, 1.5, 2)), z=5)
    ax.text(x0 - 3.8, y0, "Z=0", ha="right", va="center", fontsize=5.2, color=CENTRE, fontfamily=FONT_BODY)
    # bearing axis cross
    bx, by = side.s(4.0, 9.75)
    centerline_h(ax, side.s(1.0, 0)[0] - 2, side.s(7.0, 0)[0] + 2, by)
    centerline_v(ax, bx, side.s(0, 6.95)[1] - 2, side.s(0, 12.25)[1] + 2)
    # side dims: overall carrier footprint y -0.1..7.0 = 7.1
    s0 = side.s(-0.1, -0.1)
    s1 = side.s(7.0, -0.1)
    dim_h(ax, s0, s1, side.bbox_sheet()[1] - 5.2, "7.1", text_above=False)
    # tower width 6.0 above side
    tw_y = side.bbox_sheet()[3] + 4.6
    dim_h(ax, side.s(1.0, 12.25), side.s(7.0, 12.25), tw_y, "6.0", text_above=True)
    # total height from bottom to tower top shown on end view
    eb = end.bbox_sheet()
    dim_v(ax, end.s(0, 0.0), end.s(0, 12.25), eb[0] - 5.2, "12.25", text_right=False, fs=5.6)
    # depth width end view x -2.3..4.85
    dim_h(ax, end.s(-2.3, 0.0), end.s(4.85, 0.0), eb[1] - 5.0, "7.15", text_above=False)
    # top view dims: overall depth 7.15
    tb = top.bbox_sheet()
    dim_v(ax, top.s(0, 2.3), top.s(0, -4.85), tb[0] - 5.2, "7.15", text_right=False)
    # callouts
    leader(ax, (bx + 2.5, by + 1.5), (side.bbox_sheet()[0] + 70, side.bbox_sheet()[3] + 15.5),
           "轴承孔 Ø3.3 通孔\n轴心：Y=4.0，Z=9.75", fs=5.75, ha="left")
    leader(ax, end.s(-1.225, 2.5), (eb[0] + 8, eb[3] + 6.0),
           "内侧鞍座\n双竖向 O 圈隧道", fs=5.75, ha="left")

    leader(ax, side.s(13.0, 0), (side.s(7.0, 0)[0] + 4, side.bbox_sheet()[1] - 8.5),
           "轴承塔底 Z=6.95 高于最大 O 圈顶面 6.75", fs=5.45, ha="left")
    # key box
    key_feature_box(ax, 161, 40, 289, 93,
                    "关键尺寸与检验 / KEY FEATURES",
                    [
                        ("镜腿适配", "双 O 形圈弹性抱箍（每侧 2 条 ID4.0×CS1.0）：适用厚 1.5–4.5、高 3.5–6.5 mm。"),
                        ("鞍座/隧道", "鞍座 5.6×5.0×2.3；隧道 1.15×1.3，中心 Y=1.0/4.3、X=-1.225；竖向内角 R0.15。"),
                        ("顶桥/塔", "顶桥 1.80×0.85、底 Z=5.95；塔底 Z=6.95、顶 Z=12.25；轴承孔 Ø3.3，轴心 Y=4.0、Z=9.75。"),
                        ("反力路径", "垫座反力由 x=0 鞍座平面直接传给镜腿内侧面；O 形圈负责夹紧/防滑/防转。"),
                        ("材料", "建议 PC；隧道壁 0.50–0.65 mm、顶桥 0.85 mm、立座/塔座加厚嵌合消除细颈。颜色按双方确认色板。"),
                    ])
    return save_page(pdf, fig, "02_carrier")

# =====================================================================
# SHEET 02 — PAD CARRIAGE
# =====================================================================
def sheet_carriage(pdf, p, shape):
    fig, ax = new_sheet(
        3, 6,
        "03 滑移垫座 PadCarriage（L / R 镜像件）",
        "背板 + 顶部导轨 + 热熔螺母座 + 前伸鼻臂 · 每副成品 2 件（左各 1、右各 1）",
        "ACC-V5-02", "量产：PC 注塑 / 打样：PA12-CF SLS", "", "主视图 4.2 : 1",
        [
            "1. 尺寸以 STEP（PadCarriage_L/R.step）为形状基准，关键尺寸按本图；未注线性公差 ±0.10 mm。",
            "2. 背板 7.5×7.1×0.85（z=-1.05..6.05），只托硅胶前 7.5，后 2.5 为自由尾；导轨/鼻臂底 Z=5.95。",
            "3. 热熔螺母座：轴心 Y=4.0、Z=9.75（与抬高轴承塔同轴），外圆 Ø5.5（壁厚 0.70）；底孔配 M3×4 黄铜热熔螺母，暂按 Ø4.1。",
            "4. 行程 0–2.5 mm（沿 X 压紧）；全程无干涉。背板四角 R2.25、周圈 R0.30、鼻臂 R0.55、导轨 R0.38；L 为 R 沿 X 镜像。",
        ],
        title_note="滑块行程 0–2.5 mm",
        part_name="滑移垫座 PadCarriage_L/R"
    )
    side = View2D(shape, (1, 0, 0), (0, 1, 0), (14, 94, 102, 181), scale=4.2,
                  label="主视图（从外侧 +X 看）· Y–Z", show_hidden=False)
    top = View2D(shape, (0, 0, 1), (0, 1, 0), (14, 39, 103, 93), scale=4.2,
                 label="俯视图（从 +Z 看）· Y–X", show_hidden=False)
    end = View2D(shape, (0, -1, 0), (1, 0, 0), (106, 97, 153, 181), scale=4.2,
                 label="端视图（从 -Y 看）· X–Z", show_hidden=False)
    iso = View2D(shape, (1.0, 1.0, 0.75), (0, 0, 1), (159, 97, 287, 181), scale=None,
                 label="轴测图（参考）", show_hidden=False, target_scale=3.8)
    for v in (side, top, end, iso):
        v.draw(ax)
    # axis cross in side
    bx, by = side.s(4.0, 9.75)
    centerline_h(ax, side.s(1.25, 0)[0] - 2, side.s(6.75, 0)[0] + 2, by)
    centerline_v(ax, bx, side.s(0, 6.0)[1] - 2, side.s(0, 12.5)[1] + 2)
    # Z=0 datum line
    zx0, zy0 = side.s(9.0, 0)
    zx1, _ = side.s(16.5, 0)
    _line(ax, (zx0 - 2, zy0), (zx1 + 2, zy0), color=CENTRE, lw=0.42, ls=(0, (8, 2, 1.5, 2)), z=5)
    ax.text(zx0 - 2.8, zy0, "Z=0", ha="right", va="center", fontsize=5.2, color=CENTRE, fontfamily=FONT_BODY)
    # side dims
    sb = side.bbox_sheet()
    dim_h(ax, side.s(1.25, -0.201), side.s(16.501, -0.201), sb[1] - 5.0, "15.25", text_above=False)
    dim_h(ax, side.s(9.0, 7.3), side.s(16.5, 7.3), sb[3] + 4.7, "7.5 背板 / 导轨长", text_above=True, fs=5.55)
    # plate height 7.1 at right
    dim_v(ax, side.s(16.5, -1.05), side.s(16.5, 6.05), sb[2] + 4.5, "7.1", text_right=True, fs=5.8)
    # top view dims
    tb = top.bbox_sheet()
    dim_v(ax, top.s(12.5, 0.85), top.s(12.5, -3.05), tb[0] - 5.2, "导轨宽 3.9", text_right=False, fs=5.65)
    dim_v(ax, top.s(13.0, 1.1), top.s(13.0, -3.152), tb[2] + 4.8, "总深 4.25", text_right=True, fs=5.55)
    # end dims
    eb = end.bbox_sheet()
    dim_v(ax, end.s(-0.85, -1.05), end.s(-0.85, 12.5), eb[0] - 5.0, "13.55", text_right=False, fs=5.6)
    dim_h(ax, end.s(-1.1, -1.05), end.s(3.152, -1.05), eb[1] - 5.0, "4.25", text_above=False, fs=5.7)
    # plate thickness leader on top view
    leader(ax, top.s(10.0, 0.0), (tb[2] + 12, tb[1] - 5.0),
           "背板厚 0.85（×7.1 高 ×7.5 长）", fs=5.55, ha="left")
    # boss callouts
    leader(ax, (bx + 7.5, by), (sb[0] + 56, sb[3] + 10.5),
           "Ø5.5 热熔螺母座\n轴心 Y=4.0，Z=9.75", fs=5.7, ha="left")
    leader(ax, side.s(4.0, 7.9), (sb[0] + 2, sb[3] + 12.0),
           "Ø4.1 底孔（配 Ø4.2×4 热熔螺母）", fs=5.65, ha="left")
    # rail callout
    leader(ax, side.s(14.5, 6.6), (sb[2] + 2.5, sb[3] + 1.0),
           "导轨 3.9 宽 × 1.35 高\n底 Z=5.95", fs=5.55, ha="left")
    # key feature box
    key_feature_box(ax, 155, 40, 289, 93,
                    "关键尺寸与检验 / KEY FEATURES",
                    [
                        ("承托", "背板 7.5×7.1×0.85；只托硅胶前 7.5，后 2.5 为自由尾；导轨/鼻臂底 Z=5.95。"),
                        ("滑动", "顶部导轨 3.9×1.35；装配夹体后在 0–2.5 mm 行程内滑动顺畅。"),
                        ("螺母座", "外圆 Ø5.5（单边壁厚 0.70）；底孔按 Ø4.2×4 黄铜热熔螺母供应商规范；轴心 Y=4、Z=9.75。"),
                        ("行程", "0–2.5 mm（向 -X 压紧）；与螺杆、保持夹及硅胶垫不得互相干涉。"),
                        ("材料", "建议 PC；0.85 mm 背板和导轨根部不得脆断。"),
                    ])
    return save_page(pdf, fig, "03_pad_carriage")


# =====================================================================
# SHEET 03 — SILICONE PAD
# =====================================================================
def sheet_pad(pdf, p, shape):
    fig, ax = new_sheet(
        4, 6,
        "04 硅胶垫 SiliconePad（L / R 镜像件）",
        "枕形楔面垫 10×6 mm · 三条圆头软筋 · 背面两条定位槽 · 每副成品 2 件",
        "ACC-V5-03", "35 Shore A 皮肤接触级硅胶", "液态硅胶模压 / 肤色", "主视图 6.0 : 1",
        [
            "1. 外形 10.0×6.0 mm；楔形：沿镜腿方向 10°，沿高度方向 2°；名义厚度 1.96–3.94 mm；外轮廓四角 R2.6，皮肤侧整圈 R1.05，背面周圈 R0.4。",
            "2. 皮肤面 3 条圆头纵向防滑筋：宽 0.72 mm、凸起 0.22 mm、自身圆角 R0.31，两端各留 2.4 mm；背面 2 条定位槽：深 0.35 mm、宽 0.9 mm、长 6.2 mm，与垫座 0.8 mm 凸筋配合。",
            "3. 量产用 35 Shore A 皮肤接触级液态硅胶模压；颜色按肤色样片确认。打样可用 TPU 95A 仅验证尺寸，不代替手感/摩擦确认。",
            "4. 与垫座粘接时胶水不得溢到接触面；须做剥离/剪切抽检。未注公差 ±0.10 mm（硬模需加收缩补偿）；所有皮肤可触及边缘不得有飞边、合模线或尖角。",
        ],
        title_note="皮肤接触级 · 35 Shore A",
        part_name="硅胶垫 SiliconePad_L/R"
    )
    front = View2D(shape, (-1, 0, 0), (0, -1, 0), (15, 91, 109, 180), scale=6.0,
                   label="主视图（接触面 -X）· Y–Z", show_hidden=False)
    top = View2D(shape, (0, 0, 1), (0, 1, 0), (15, 39, 110, 92), scale=5.7,
                 label="俯视图（+Z）· 楔形厚度 / 10°", show_hidden=False)
    end = View2D(shape, (0, -1, 0), (1, 0, 0), (115, 96, 155, 181), scale=6.0,
                 label="端视图（-Y）· 2° 高度倾斜", show_hidden=False)
    iso = View2D(shape, (-1.0, 1.0, 0.75), (0, 0, 1), (159, 96, 287, 181), scale=None,
                 label="轴测图（接触面可见）", show_hidden=False, target_scale=6.5)
    for v in (front, top, end, iso):
        v.draw(ax)
    fb = front.bbox_sheet()
    # front view is seen from -X, so projected x = -Y, y = Z
    def fpt(y, z):
        return front.s(-y, z)
    # front dims: length 10, height 6
    dim_h(ax, fpt(9.0, -0.58), fpt(19.0, -0.58), fb[1] - 5.0, "10.0", text_above=False)
    dim_v(ax, fpt(9.0, -0.58), fpt(9.0, 5.58), fb[0] - 5.0, "6.0", text_right=False)
    # rib width / spacing leaders
    leader(ax, fpt(14.0, 4.2), (fb[2] + 5.0, fb[3] - 2.5),
           "3 条圆头防滑筋\n宽 0.72 × 凸起 0.22\nR0.31，两端各留 2.4", fs=5.65, ha="left")
    # top view dims & 10 deg note
    tb = top.bbox_sheet()
    # thickness dimension across vertical (front x at y=19 vs rear x at y=9) via bbox
    dim_v(ax, top.s(9.0, -shape.BoundingBox().xmin), top.s(9.0, -shape.BoundingBox().xmax),
          tb[0] - 6.0, "名义 1.96–3.94", text_right=False, fs=5.5)
    # wedge guide: horizontal baseline from (9, -?); easier annotate via leader
    p_slope_a = top.s(9.0, -shape.BoundingBox().xmin)
    p_slope_b = top.s(19.0, -shape.BoundingBox().xmax)
    _line(ax, (p_slope_a[0], p_slope_b[1]), p_slope_b, color=CENTRE, lw=0.4, ls=(0, (3, 1.5)), z=5)
    leader(ax, ((p_slope_a[0] + p_slope_b[0]) / 2, (p_slope_a[1] + p_slope_b[1]) / 2),
           (tb[2] + 8.0, tb[3] + 4.0), "楔角 10°（沿镜腿 Y）\n名义厚度 1.96 → 3.94", fs=5.7, ha="left")
    # end view 2° note
    eb = end.bbox_sheet()
    leader(ax, end.s(-3.8, 2.5), (eb[2] + 2.0, eb[3] - 5.0),
           "高度方向 2°\n上薄下厚", fs=5.55, ha="left")
    # key
    key_feature_box(ax, 155, 40, 289, 93,
                    "关键尺寸与检验 / KEY FEATURES",
                    [
                        ("外形", "10.0×6.0 mm；四角 R2.6、皮肤面 R1.05、背面 R0.4；投影面积 60 mm²。"),
                        ("楔形", "沿 Y 10°，沿 Z 2°；中心名义厚度约 2.96；尖角已倒圆。"),
                        ("防滑筋", "3 条，宽 0.72、凸起 0.22、自身圆角 R0.31，端距 2.4。"),
                        ("背面槽", "2 条，深 0.35、宽 0.9、长 6.2；与垫座 0.8 凸筋定位并粘接。"),
                        ("材料", "35 Shore A 皮肤接触级硅胶；需 ISO 10993-5/-10 或同等报告；不得有异味/溢胶。"),
                    ])
    return save_page(pdf, fig, "04_silicone_pad")


# =====================================================================
# SHEET 04 — RETAINING CLIP
# =====================================================================
def sheet_clip(pdf, p, shape):
    fig, ax = new_sheet(
        5, 6,
        "05 保持夹 RetainingClip（L / R 对称件）",
        "C 形开口挡圈 · 卡入螺杆环槽并贴住轴承塔内侧 · 每副成品 2 件",
        "ACC-V5-04", "PA / PC 注塑（或同等弹性标准件）", "", "正视图 11.5 : 1",
        [
            "1. 尺寸以 STEP（RetainingClip_L/R.step）为形状基准，关键尺寸按本图；未注线性公差 ±0.08 mm。",
            "2. 装入 Ø2.56×0.4 mm 螺杆环槽；开口宽 0.7 mm，卡入后保持轴向限位，拆装不得产生永久变形或断裂。",
            "3. 厚度 0.4 mm、外径 Ø4.0、内径 Ø2.64（与螺杆槽径 Ø2.56 过盈 0.08）。材料需有足够回弹与疲劳性能。",
            "4. L/R 几何相同；每件去披锋并倒圆 R0.12，不得有锐边。可用压缩成型/注塑；也可评审等效标准轴用挡圈，但须匹配槽径与安装空间。",
        ],
        title_note="厚 0.4 · 开口 0.7",
        part_name="保持夹 RetainingClip_L/R"
    )
    front = View2D(shape, (1, 0, 0), (0, 1, 0), (16, 86, 113, 182), scale=11.0,
                   label="正视图（沿 -X 看）· 开口朝上", show_hidden=False)
    side = View2D(shape, (0, -1, 0), (1, 0, 0), (119, 91, 153, 181), scale=11.0,
                  label="侧视图（-Y）", show_hidden=False)
    iso = View2D(shape, (1.0, 1.0, 0.75), (0, 0, 1), (159, 94, 287, 181), scale=None,
                 label="轴测图（参考）", show_hidden=False, target_scale=10.5)
    for v in (front, side, iso):
        v.draw(ax)
    fb = front.bbox_sheet()
    cx = (fb[0] + fb[2]) / 2
    cy = (fb[1] + fb[3]) / 2
    centerline_h(ax, fb[0] - 2, fb[2] + 2, cy)
    centerline_v(ax, cx, fb[1] - 2, fb[3] + 2)
    # outer diameter
    dim_h(ax, (cx - 2.0 * 11.0, fb[1]), (cx + 2.0 * 11.0, fb[1]), fb[1] - 6.5,
          "Ø4.0", text_above=False, fs=6.2)
    # gap width 0.7 is a Z-direction dimension (opening spans Z = 9.75 ± 0.35)
    dim_v(ax, front.s(4.0, 9.40), front.s(4.0, 10.10), fb[2] + 6.2, "0.7",
          text_right=True, fs=5.9)
    # inner dia leader
    leader(ax, front.s(4.0 + 1.32, 9.75), (fb[2] + 5.0, cy + 8),
           "内径 Ø2.64\n配螺杆槽 Ø2.56 × 宽 0.4", fs=5.75, ha="left")
    # outer leader
    leader(ax, front.s(4.0 - 1.5, 9.75), (fb[0] - 1.0, cy - 18.0),
           "外径 Ø4.0\n带宽 0.4", fs=5.75, ha="left")
    # side thickness
    sb = side.bbox_sheet()
    # thickness X span 0.403: map edges at z mid
    dim_h(ax, side.s(3.249, 9.75), side.s(3.651, 9.75), sb[1] - 5.5, "0.4", text_above=False, fs=6.0)
    leader(ax, side.s(3.45, 11.75), (sb[2] - 1.0, sb[3] + 4.5), "矩形带宽 0.4", fs=5.7, ha="left")
    # key
    key_feature_box(ax, 155, 40, 289, 93,
                    "关键尺寸与检验 / KEY FEATURES",
                    [
                        ("尺寸", "外径 Ø4.0；内径 Ø2.64；厚度 0.4；开口 0.7。"),
                        ("配合", "卡入螺杆槽 Ø2.56×0.4；装配后轴向不脱出、不刮伤轴承塔。"),
                        ("弹性", "装拆 3 次后仍能保持卡紧，无裂纹、无明显永久张开。"),
                        ("材料", "PA / PC 注塑；避免脆性树脂。"),
                        ("标准件替代", "如改用标准轴用挡圈，须核对槽径、外径 4.0 及轴向间隙 0.15 总叠配。"),
                    ])
    return save_page(pdf, fig, "05_retaining_clip")


# =====================================================================
# SHEET 05 — THUMB SCREW
# =====================================================================
def sheet_screw(pdf, p, shape):
    fig, ax = new_sheet(
        6, 6,
        "06 圆润波浪手拧转轮 ThumbScrew（L / R 镜像件）",
        "Ø5.2×1.6 十二瓣浅波浪光滑轮 + M3×8 右旋不锈钢低轮廓手拧螺钉 + 挡圈槽 · 每副成品 2 件",
        "ACC-V5-05", "PC/PA 圆润浅波浪轮 + A2/A4 不锈钢螺杆", "压装/嵌件一体", "主视图 7.5 : 1",
        [
            "1. 手拧轮 Ø5.2×1.6 mm，12 瓣浅波浪握面；轮肩 R0.24、外端面圆角 R0.52；外端面浅环槽 R1.25 与柔凹心仅作装饰，不改变包络。螺杆 M3×0.5 右旋，头下长 8.0 mm，轮体与螺杆不得打滑。",
            "2. 螺杆环槽：槽底 Ø2.56 × 宽 0.4 mm，位置距轮体内端面 1.25 mm（见尺寸）；配保持夹 ACC-V5-04 形成轴向限位。",
            "3. STEP 中螺杆为无螺纹光杆简化；实际按标准 M3×8 不锈钢手拧螺钉制造/采购。L 件仅轮体外形与出轴方向镜像，螺纹仍为右旋。",
            "4. 外露握面须去除合模线与毛刺，不得出现尖角或刮手感；圆滑波浪仍须提供基本防滑握感。轮肩、槽口与轴承塔接触面去披锋。未注线性公差 ±0.10 mm。",
        ],
        title_note="M3×0.5 右旋 · 12 瓣浅波浪",
        part_name="圆润波浪手拧转轮 ThumbScrew_L/R"
    )
    side = View2D(shape, (0, 0, 1), (1, 0, 0), (13, 88, 112, 181), scale=7.4,
                  label="主视图（沿 +Y 看，轴向水平）· X–Y", show_hidden=False)
    end = View2D(shape, (1, 0, 0), (0, 1, 0), (117, 90, 156, 181), scale=7.4,
                 label="端视图（从外侧 +X 看）", show_hidden=False)
    iso = View2D(shape, (1.0, 1.0, 0.75), (0, 0, 1), (159, 95, 287, 181), scale=None,
                 label="轴测图（参考）", show_hidden=False, target_scale=7.0)
    for v in (side, end, iso):
        v.draw(ax)
    sb = side.bbox_sheet()
    # centerline along axis (Y=4 in projected coordinates)
    cy = side.s(0, 4.0)[1]
    centerline_h(ax, sb[0] - 2, sb[2] + 2, cy)
    # end view centerlines
    eb = end.bbox_sheet()
    ex_c, ey_c = (eb[0] + eb[2]) / 2, (eb[1] + eb[3]) / 2
    centerline_h(ax, eb[0] - 2, eb[2] + 2, ey_c)
    centerline_v(ax, ex_c, eb[1] - 2, eb[3] + 2)
    # side dims: knob length 1.6 along X
    dim_h(ax, side.s(4.9, 4.0 + 2.6), side.s(6.5, 4.0 + 2.6), sb[3] + 5.2, "1.6", text_above=True, fs=6.1)
    # underhead length 8.0 (from -3.1 to 4.9) bottom
    dim_h(ax, side.s(-3.1, 4.0 - 1.5), side.s(4.9, 4.0 - 1.5), sb[1] - 5.0, "8.0（头下）", text_above=False, fs=5.8)
    # overall length 9.6 bottom further? put above
    dim_h(ax, side.s(-3.1, 4.0 + 2.8), side.s(6.5, 4.0 + 2.8), sb[3] + 10.0, "9.6 总长", text_above=True, fs=5.75)
    # groove width 0.4 at x3.25..3.65 top maybe
    dim_h(ax, side.s(3.25, 4.0 + 1.5), side.s(3.65, 4.0 + 1.5), sb[3] + 15.0, "槽宽 0.4", text_above=True, fs=5.4)
    # groove from knob shoulder: x4.9-3.65=1.25
    dim_h(ax, side.s(3.65, 4.0 - 1.45), side.s(4.9, 4.0 - 1.45), sb[1] - 10.0, "1.25", text_above=False, fs=5.5)
    # knob diameter in end view
    dim_v(ax, (ex_c - 2.6 * 7.4, eb[1]), (ex_c - 2.6 * 7.4, eb[3]), eb[0] - 5.0, "Ø5.2", text_right=False, fs=5.9)
    # shaft dia leader & groove dia
    leader(ax, side.s(-1.0, 4.0 + 1.5), (sb[0] + 4.0, sb[3] + 13.0),
           "M3×0.5 右旋螺纹\nØ3.0 光杆简化（STEP）", fs=5.55, ha="left")
    leader(ax, side.s(3.45, 4.0 - 1.28), (sb[0] + 54.0, sb[1] - 4.5),
           "环槽 Ø2.56 × 宽 0.4\n配保持夹 ACC-V5-04", fs=5.55, ha="left")
    leader(ax, side.s(5.7, 4.0 + 2.4), (sb[2] + 4.0, sb[3] - 2.5),
           "12 瓣浅波浪\nØ5.2 × 1.6\n轮肩 R0.24\n外端 R0.52", fs=5.35, ha="left")
    leader(ax, (ex_c + 2.2, ey_c + 2.2), (eb[2] + 5.0, eb[3] - 6.0),
           "光滑波浪轮廓\n无尖形滚花点", fs=5.55, ha="left")
    # key
    key_feature_box(ax, 155, 40, 289, 93,
                    "关键尺寸与检验 / KEY FEATURES",
                    [
                        ("手拧轮", "Ø5.2×1.6；12 瓣浅波浪连续圆滑；轮肩/外端 R0.24/R0.52；端面环槽 R1.25 + 柔凹心；无尖点、无毛刺。"),
                        ("螺纹", "M3×0.5 右旋，不锈钢 A2/A4；装配后 0 圈处啮合 4.0，满行程仍啮合 ≥3.75。"),
                        ("槽位", "环槽 Ø2.56×0.4，距轮体内肩 1.25；与保持夹及轴承塔总轴向间隙约 0.15。"),
                        ("固定", "轮体与螺杆压装/嵌件一体；施加调整扭矩不得打滑（样件确认）。"),
                        ("清洁", "螺纹副可少量涂硅脂；不得使用会腐蚀 PC/PA 的溶剂。"),
                    ])
    return save_page(pdf, fig, "06_thumb_screw")


def make_overview(paths):
    """Create a 3x2 overview contact sheet for quick viewing."""
    imgs = [Image.open(p).convert("RGB") for p in paths]
    iw, ih = imgs[0].size
    scale = 0.43
    tw, th = int(iw * scale), int(ih * scale)
    gap = 26
    cols, rows = 2, 3
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * gap, rows * th + (rows + 1) * gap + 70), "#e8edf2")
    # title bar via PIL default? draw text with matplotlib later easier: just images for overview
    for i, im in enumerate(imgs):
        im = im.resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(i, cols)
        x = gap + c * (tw + gap)
        y = 70 + gap + r * (th + gap)
        sheet.paste(im, (x, y))
    sheet.save(OUT / "ACC-V5_overview.png")


def main():
    p = load_params()
    shapes = {
        "carrier": build_carrier(p),
        "carriage": build_carriage(p),
        "pad": build_pad(p),
        "clip": build_retaining_clip(p),
        "screw": build_thumb_screw(p),
    }
    pdf_path = OUT / "ACC-V5_engineering_drawings.pdf"
    paths = []
    with PdfPages(pdf_path) as pdf:
        paths.append(sheet_assembly(pdf, p))
        paths.append(sheet_carrier(pdf, p, shapes["carrier"]))
        paths.append(sheet_carriage(pdf, p, shapes["carriage"]))
        paths.append(sheet_pad(pdf, p, shapes["pad"]))
        paths.append(sheet_clip(pdf, p, shapes["clip"]))
        paths.append(sheet_screw(pdf, p, shapes["screw"]))
        info = pdf.infodict()
        info["Title"] = "Temple support accessory v5s (O-ring self-adapting saddle + adjustable preload) - engineering drawings"
        info["Author"] = "glasses-modeler"
        info["Subject"] = "Assembly, BOM, part drawings and inspection requirements"
    print(f"PDF: {pdf_path} ({pdf_path.stat().st_size/1024:.0f} KB)")
    for path in paths:
        print("PNG:", path)
    make_overview(paths)
    print("OVERVIEW:", OUT / "ACC-V5_overview.png")


if __name__ == "__main__":
    main()
