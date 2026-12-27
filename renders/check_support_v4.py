"""Side/top point-cloud check for the v5 compact adjustable accessory.

Uses the same placement as accessory/build_viewer_glb.py (first entry in GLASSES).
Saved to renders/viewer_check/support_v5_check.png.
Run: .venv/bin/python renders/check_support_v4.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from accessory.build_viewer_glb import GLASSES, head_stats, placed_points  # noqa: E402


def main() -> None:
    hsize, _hc, S = head_stats()
    g = GLASSES[0]
    slug, _name, filename, tweaks = g
    gpts, eye_y, front_z = placed_points(ROOT / "assets/glasses" / filename, tweaks, hsize)
    head = trimesh.load(str(ROOT / "assets/male-head-base-mesh.glb"), force="scene").to_geometry()
    hpts, _ = trimesh.sample.sample_surface(head, 60000, seed=1)
    acc = trimesh.load(str(ROOT / "accessory/out/accessory_per_glasses" / f"{slug}.glb"), force="scene")
    acc_pts = []
    for node in acc.graph.nodes_geometry:
        transform, geom_name = acc.graph[node]
        mesh = acc.geometry[geom_name].copy()
        mesh.apply_transform(transform)
        v = np.asarray(mesh.vertices, float)
        acc_pts.append(v[::3])
    acc_pts = np.vstack(acc_pts)

    fig, axes = plt.subplots(1, 2, figsize=(15, 6.5), dpi=160)
    # side view (right side): x-axis = front(+Z) in mm, y-axis = up
    ax = axes[0]
    m = hpts[:, 0] > 0.2
    ax.scatter(hpts[m, 2] * S, hpts[m, 1] * S, s=0.4, c="#9db4c8", alpha=0.5)
    mg = gpts[:, 0] > 0.2
    ax.scatter(gpts[mg, 2] * S, gpts[mg, 1] * S, s=1.2, c="#8a4b2a")
    ma = acc_pts[:, 0] > 0.2
    ax.scatter(acc_pts[ma, 2] * S, acc_pts[ma, 1] * S, s=6, c="#e08a2e", marker="s")
    ax.set_xlabel("front (+Z) mm"); ax.set_ylabel("up (Y) mm")
    ax.set_title("side, right: glasses (brown) / accessory (orange) / head")
    ax.set_aspect("equal")
    # top view
    ax = axes[1]
    ax.scatter(hpts[:, 2] * S, hpts[:, 0] * S, s=0.4, c="#9db4c8", alpha=0.5)
    ax.scatter(gpts[:, 2] * S, gpts[:, 0] * S, s=1.2, c="#8a4b2a")
    ax.scatter(acc_pts[:, 2] * S, acc_pts[:, 0] * S, s=6, c="#e08a2e", marker="s")
    ax.set_xlabel("front (+Z) mm"); ax.set_ylabel("right (+X) mm")
    ax.set_title("top: accessory should sit on the head outline")
    ax.set_aspect("equal")
    fig.suptitle(f"v5 compact support check — accessory (orange) vs head surface (blue), {slug}")
    fig.tight_layout()
    out = ROOT / "renders/viewer_check/support_v5_check.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    print(f"wrote {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
