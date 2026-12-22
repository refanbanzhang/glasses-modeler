"""Render preview sheets (PNG) for the NOSEFREE temple-pad support scheme (E).

Panels per scheme (2x2):
  1. front three-quarter view with the generic head ghost (context / fit)
  2. side view with the head ghost (temple pad + ear hook)
  3. front view, glasses parts only, coloured by material
  4. close-up of the nose region: head ghost + NO_CONTACT envelope (red) + rim/lens

Plus a two-panel close-up: temple contact pad (left) and the clear nose side (right).

Usage:
    python -m nosefree.render
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from .params import MODEL_NAMES, ROOT, SCHEME_TITLES

RENDERS = ROOT / "renders"
LIGHT = np.array([-0.35, -0.75, 0.62])
LIGHT = LIGHT / np.linalg.norm(LIGHT)

plt.rcParams["font.sans-serif"] = ["Heiti SC", "Arial Unicode MS", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def _hex_rgb(h: str) -> tuple[float, float, float]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


def _load(path: Path):
    m = trimesh.load(str(path), force="mesh")
    return np.asarray(m.vertices, dtype=float), np.asarray(m.faces, dtype=int), np.asarray(m.face_normals, dtype=float)


def _shade(normals, rgb, alpha):
    lam = np.abs(normals @ LIGHT)
    lam = 0.40 + 0.60 * lam
    col = np.empty((len(normals), 4))
    col[:, 0] = np.clip(np.asarray(rgb)[0] * lam, 0, 1)
    col[:, 1] = np.clip(np.asarray(rgb)[1] * lam, 0, 1)
    col[:, 2] = np.clip(np.asarray(rgb)[2] * lam, 0, 1)
    col[:, 3] = alpha
    return col


def _collect(items):
    """items: list of dict(verts, faces, normals, rgb, alpha, ghost=bool)."""
    verts, faces, cols = [], [], []
    off = 0
    for it in items:
        n = len(it["verts"])
        verts.append(it["verts"])
        faces.append(it["faces"] + off)
        if it.get("ghost"):
            rgb = (0.80, 0.78, 0.74)
            a = it.get("alpha", 0.16)
        else:
            rgb = it["rgb"]
            a = it.get("alpha", 1.0)
        c = _shade(it["normals"], rgb, a)
        if it.get("ghost"):
            c[:, 3] = a
        cols.append(c)
        off += n
    return np.vstack(verts), np.vstack(faces), np.vstack(cols)


def _panel(ax, items, elev, azim, lims, title, fig=None):
    v, f, c = _collect(items)
    poly = Poly3DCollection(v[f], facecolors=c, edgecolors="none", linewidths=0.0)
    poly.set_zsort("average")
    ax.add_collection3d(poly)
    (x0, x1), (y0, y1), (z0, z1) = lims
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_zlim(z0, z1)
    ax.set_box_aspect((x1 - x0, y1 - y0, z1 - z0))
    ax.set_proj_type("ortho")
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()
    ax.set_facecolor("white")
    ax.set_title(title, fontsize=13, pad=2)


def render_preview(manifest: dict) -> Path:
    scheme = "E"
    info = manifest["schemes"][scheme]
    name = info["model_name"]
    items_glasses = []
    for p in info["parts"]:
        stl = ROOT / p["files"]["stl"]
        v, f, n = _load(stl)
        items_glasses.append({"verts": v, "faces": f, "normals": n, "rgb": _hex_rgb(p["color"]),
                              "alpha": p.get("alpha", 1.0), "id": p["id"]})
    ref = manifest["reference"]
    hv, hf, hn = _load(Path(ref["head_stl"]))
    head = {"verts": hv, "faces": hf, "normals": hn, "ghost": True, "alpha": 0.15}
    ev, ef, en = _load(Path(ref["no_contact_stl"]))
    env = {"verts": ev, "faces": ef, "normals": en, "rgb": (0.90, 0.22, 0.18), "alpha": 0.30}

    # lenses get slightly higher alpha for preview legibility
    prev = []
    for it in items_glasses:
        j = dict(it)
        if "LENS" in it["id"]:
            j["alpha"] = 0.34
        prev.append(j)

    overview = ((-94, 94), (-32, 128), (-58, 76))
    closeup = ((-42, 42), (-30, 24), (-46, 34))

    fig = plt.figure(figsize=(15.5, 11.2), dpi=150)
    fig.patch.set_facecolor("white")
    fig.suptitle(f"{scheme} · {SCHEME_TITLES[scheme]}  —  {name}", fontsize=17, fontweight="bold", y=0.975)

    ax1 = fig.add_subplot(2, 2, 1, projection="3d")
    _panel(ax1, [head] + prev, 10, -58, overview, "① 前 3/4 视图（含通用成人头部参考，仅作间隙检查）")

    ax2 = fig.add_subplot(2, 2, 2, projection="3d")
    _panel(ax2, [head] + prev, 4, -4, overview, "② 侧视图（颞侧镜腿接触垫 + 耳弯挂耳，鼻侧无任何零件）")

    ax3 = fig.add_subplot(2, 2, 3, projection="3d")
    _panel(ax3, prev, 0, -90, ((-80, 80), (-34, 18), (-52, 62)), "③ 正视图（仅眼镜零件，按材质着色）")

    ax4 = fig.add_subplot(2, 2, 4, projection="3d")
    ax4.set_facecolor("#fff7f5")
    _panel(ax4, [head, env] + prev, 6, -62, closeup, "④ 鼻梁区放大：头部 + 红色 NO_CONTACT 包络 + 镜框/镜片")

    fig.subplots_adjust(left=0.01, right=0.99, top=0.925, bottom=0.02, wspace=0.02, hspace=0.06)
    out = RENDERS / f"{scheme}_{MODEL_NAMES[scheme]}_preview.png"
    RENDERS.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, facecolor="white")
    plt.close(fig)
    return out


def render_closeup(manifest: dict) -> Path:
    """Two-panel close-up: temple contact pad and the nose side kept clear."""
    info = manifest["schemes"]["E"]
    prev = []
    prev_clear = []
    for p in info["parts"]:
        v, f, n_ = _load(ROOT / p["files"]["stl"])
        a = 0.34 if "LENS" in p["id"] else p.get("alpha", 1.0)
        it = {"verts": v, "faces": f, "normals": n_, "rgb": _hex_rgb(p["color"]), "alpha": a}
        prev.append(it)
        if "LENS" in p["id"]:
            prev_clear.append({**it, "alpha": 0.15})
        else:
            prev_clear.append(it)
    ref = manifest["reference"]
    hv, hf, hn = _load(Path(ref["head_stl"]))
    head = {"verts": hv, "faces": hf, "normals": hn, "ghost": True, "alpha": 0.12}
    ev, ef, en = _load(Path(ref["no_contact_stl"]))
    env = {"verts": ev, "faces": ef, "normals": en, "rgb": (0.90, 0.22, 0.18), "alpha": 0.18}

    fig = plt.figure(figsize=(15.0, 6.6), dpi=150)
    fig.patch.set_facecolor("white")
    fig.suptitle("E · 特写：颞侧镜腿接触垫（左）/ 鼻侧悬空无零件 + 禁入包络（右）",
                 fontsize=15, fontweight="bold", y=0.975)
    ax1 = fig.add_subplot(1, 2, 1, projection="3d")
    _panel(ax1, [head] + prev, 10, 148, ((46, 68), (32, 58), (0, 20)),
           "① 左侧镜腿内侧：保形定位座 + 硅胶接触垫（贴合颞部曲面）")
    ax2 = fig.add_subplot(1, 2, 2, projection="3d")
    ax2.set_facecolor("#fff7f5")
    _panel(ax2, [head, env] + prev_clear, 10, -74, ((8, 32), (-8, 24), (-19, 12)),
           "② 鼻侧 3/4：镜圈内侧无软垫 / 托臂，鼻梁区悬空（红色 NO_CONTACT 包络）")
    fig.subplots_adjust(left=0.005, right=0.995, top=0.90, bottom=0.0, wspace=0.0)
    out = RENDERS / "E_temple_closeup.png"
    RENDERS.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, facecolor="white")
    plt.close(fig)
    return out


def main():
    mpath = ROOT / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    outs = [render_preview(manifest), render_closeup(manifest)]
    for out in outs:
        print("rendered", out.relative_to(ROOT))
    return outs


if __name__ == "__main__":
    main()
