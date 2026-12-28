"""Concept sketches for the second round of nose-free glasses support ideas.

Generates five hand-drawn-style SVG sketches under renders/concepts/.
The sketches are illustrative only: no dimensions, no CAD/validation claims.
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent
W, H = 1000, 635
FONT = "'Hiragino Sans GB','Heiti SC','Arial Unicode MS',sans-serif"
INK = "#252321"
SOFT = "#4c463f"
MUTED = "#7a7066"
PAPER = "#f7f3eb"
SKIN = "#f2cdb0"
SKIN_D = "#e3b18e"
SKIN_L = "#f9dfca"
LINE = "#2c2622"


def defs(extra=""):
    return f"""
<defs>
  <linearGradient id="paper" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#f9f6ef"/><stop offset="1" stop-color="#f0e9de"/>
  </linearGradient>
  <linearGradient id="skin" x1="0" y1="0" x2="0.6" y2="1">
    <stop offset="0" stop-color="#f8dcc5"/><stop offset="0.6" stop-color="#f0c8aa"/><stop offset="1" stop-color="#e6b391"/>
  </linearGradient>
  <linearGradient id="skinSide" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#f8dcc5"/><stop offset="1" stop-color="#e6b391"/>
  </linearGradient>
  <linearGradient id="lens" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#c5e1ea" stop-opacity="0.72"/><stop offset="1" stop-color="#8bb8cb" stop-opacity="0.52"/>
  </linearGradient>
  <linearGradient id="char" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#3b3b3e"/><stop offset="1" stop-color="#1b1b1d"/>
  </linearGradient>
  <linearGradient id="blue" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#c6e8f5"/><stop offset="0.55" stop-color="#8fc6de"/><stop offset="1" stop-color="#5c99b6"/>
  </linearGradient>
  <linearGradient id="sage" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#a9c3ad"/><stop offset="0.55" stop-color="#7f9d87"/><stop offset="1" stop-color="#5f7b67"/>
  </linearGradient>
  <linearGradient id="amber" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#f4c17e"/><stop offset="0.6" stop-color="#df9a55"/><stop offset="1" stop-color="#b97134"/>
  </linearGradient>
  <linearGradient id="brass" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#e3bd7b"/><stop offset="1" stop-color="#a87537"/>
  </linearGradient>
  <linearGradient id="burgundy" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#7f3f4d"/><stop offset="0.5" stop-color="#9c5262"/><stop offset="1" stop-color="#703442"/>
  </linearGradient>
  <linearGradient id="pad" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fbf6ec"/><stop offset="1" stop-color="#e5dccb"/>
  </linearGradient>
  <pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse">
    <circle cx="4" cy="4" r="1.05" fill="#8d7e6c" opacity="0.16"/>
  </pattern>
  <pattern id="hatch" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(32)">
    <line x1="0" y1="0" x2="0" y2="9" stroke="#5a5048" stroke-width="1.2" opacity="0.22"/>
  </pattern>
  <filter id="rough" x="-4%" y="-4%" width="108%" height="108%">
    <feTurbulence type="fractalNoise" baseFrequency="0.028" numOctaves="2" seed="9" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="2.0" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="rough2" x="-4%" y="-4%" width="108%" height="108%">
    <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="2" seed="3" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="1.5" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="soft" x="-30%" y="-30%" width="160%" height="160%">
    <feGaussianBlur stdDeviation="10"/>
  </filter>
  <filter id="shadow" x="-15%" y="-15%" width="130%" height="140%">
    <feDropShadow dx="0" dy="8" stdDeviation="9" flood-color="#59483a" flood-opacity="0.18"/>
  </filter>
  <marker id="arr" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto" markerUnits="strokeWidth">
    <path d="M0,0 L10,5 L0,10 Z" fill="#3d3833"/>
  </marker>
  <marker id="arrO" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto" markerUnits="strokeWidth">
    <path d="M0,0 L10,5 L0,10 Z" fill="#c36a2c"/>
  </marker>
  <marker id="arrR" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto" markerUnits="strokeWidth">
    <path d="M0,0 L10,5 L0,10 Z" fill="#b24a37"/>
  </marker>
  {extra}
</defs>"""


def wrap(body, extra_defs=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
{defs(extra_defs)}
<rect width="{W}" height="{H}" fill="url(#paper)"/>
<rect width="{W}" height="{H}" fill="url(#dots)"/>
{body}
</svg>
"""


def t(x, y, s, size=20, color=SOFT, weight=600, anchor="start", opacity=1.0,
      style="", spacing=0, extra=""):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}" '
            f'opacity="{opacity}"{ls} {style} {extra}>{escape(s)}</text>')


def num(x, y, n, color="#252321", r=15, fs=17, tc="#ffffff"):
    return (f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}"/>'
            f'<text x="{x}" y="{y + fs * 0.36}" font-family="{FONT}" font-size="{fs}" '
            f'font-weight="700" fill="{tc}" text-anchor="middle">{n}</text>')


def leader(points, color="#5a5148", width=2.0, dash=None, marker=False):
    pts = " ".join(f"{x},{y}" for x, y in points)
    d = f' stroke-dasharray="{dash}"' if dash else ""
    m = ' marker-end="url(#arr)"' if marker else ""
    return (f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round"{d}{m}/>')


def pill(x, y, w, h, txt, fill="#fffaf2", stroke="#b9ad9f", color="#3a3530",
         fs=17, weight=600, rx=None):
    rx = h / 2 if rx is None else rx
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" '
            f'stroke="{stroke}" stroke-width="1.8"/>'
            + t(x + w / 2, y + h / 2 + fs * 0.36, txt, size=fs, color=color,
                weight=weight, anchor="middle"))


def curved(d, stroke, width, fill="none", opacity=1.0, extra=""):
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" opacity="{opacity}" {extra}/>')


def inset_box(x, y, w, h, title, fill="#fbf8f1"):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="{fill}" '
            f'fill-opacity="0.92" stroke="#c6bcae" stroke-width="2"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" fill="url(#dots)" opacity="0.5"/>'
            + t(x + 18, y + 30, title, size=17, color="#4a443d", weight=700))


# ----------------------------------------------------------------------------
# 01 眉间秋千 / Glabella cantilever
# ----------------------------------------------------------------------------
def sketch_01():
    parts = []
    # soft background washes
    parts.append('<ellipse cx="790" cy="130" rx="170" ry="110" fill="#e9d6c0" opacity="0.32" filter="url(#soft)"/>')
    parts.append('<ellipse cx="130" cy="520" rx="180" ry="130" fill="#dfe4dc" opacity="0.42" filter="url(#soft)"/>')

    # shoulders / bust
    parts.append('<path d="M170 635 C205 575 300 552 410 548 L590 548 C700 552 795 575 830 635 Z" fill="#e8ded1" stroke="#b7a898" stroke-width="4" filter="url(#rough)"/>')
    # neck
    parts.append('<path d="M420 500 L420 590 C420 615 580 615 580 590 L580 500 Z" fill="url(#skin)" stroke="#8f6b54" stroke-width="5" filter="url(#rough)"/>')
    parts.append('<path d="M432 540 C470 574 530 574 568 540 L568 585 C530 603 470 603 432 585 Z" fill="#d79f7c" opacity="0.5"/>')

    # ears
    parts.append('<g filter="url(#rough)">'
                 '<ellipse cx="325" cy="380" rx="31" ry="54" fill="url(#skinSide)" stroke="#5c4233" stroke-width="5"/>'
                 '<ellipse cx="675" cy="380" rx="31" ry="54" fill="url(#skinSide)" stroke="#5c4233" stroke-width="5"/>'
                 '<path d="M316 358 C306 374 306 396 318 412" fill="none" stroke="#a8755b" stroke-width="3.5"/>'
                 '<path d="M684 358 C694 374 694 396 682 412" fill="none" stroke="#a8755b" stroke-width="3.5"/>'
                 '</g>')

    # head
    head = ("M500 64 C625 64 680 160 675 286 C670 396 633 500 576 563 "
            "C550 591 524 604 500 604 C476 604 450 591 424 563 "
            "C367 500 330 396 325 286 C320 160 375 64 500 64 Z")
    parts.append(f'<g filter="url(#rough)"><path d="{head}" fill="url(#skin)" stroke="{LINE}" stroke-width="5.5"/>')
    # cheek/temple shading
    parts.append('<path d="M356 360 C362 440 392 500 438 545 C405 500 385 430 385 360 Z" fill="#d99d79" opacity="0.22"/>')
    parts.append('<path d="M644 360 C638 440 608 500 562 545 C595 500 615 430 615 360 Z" fill="#d99d79" opacity="0.22"/>')
    parts.append('<path d="M500 86 C560 86 612 112 638 168 C600 126 558 112 500 112 C442 112 400 126 362 168 C388 112 440 86 500 86 Z" fill="#fbe8d8" opacity="0.55"/>')
    parts.append('</g>')

    # brows, eyes, nose, lips
    parts.append('<g filter="url(#rough2)">'
                 + curved("M382 308 C404 291 430 291 452 303", "#4a392f", 7.5)
                 + curved("M548 303 C570 291 596 291 618 308", "#4a392f", 7.5)
                 + '</g>')
    # eyes
    parts.append(curved("M386 352 C402 362 426 362 442 352", "#3f342d", 4.5))
    parts.append(curved("M558 352 C574 362 598 362 614 352", "#3f342d", 4.5))
    # nose (soft, minimal)
    parts.append('<g filter="url(#rough2)">'
                 + curved("M493 386 C488 414 478 438 468 456 C479 466 492 463 500 458", "#a97860", 4.0)
                 + curved("M500 458 C510 463 523 465 534 455", "#a97860", 4.0)
                 + '</g>')
    # lips
    parts.append(curved("M460 518 C482 522 492 514 500 518 C508 514 518 522 540 518", "#9d6657", 5.0))
    parts.append(curved("M470 530 C488 538 512 538 530 530", "#bb8a78", 3.5))

    # glasses
    gl = []
    # temples (short stubs visible)
    gl.append(curved("M298 351 C312 350 326 352 338 356", "#1d1d1f", 14, extra='filter="url(#rough2)"'))
    gl.append(curved("M702 351 C688 350 674 352 662 356", "#1d1d1f", 14, extra='filter="url(#rough2)"'))
    # lens fills
    gl.append('<circle cx="405" cy="374" r="76" fill="url(#lens)" stroke="none"/>')
    gl.append('<circle cx="595" cy="374" r="76" fill="url(#lens)" stroke="none"/>')
    # lens reflections
    gl.append(curved("M362 356 C368 330 386 316 408 310", "#ffffff", 7, opacity=0.5))
    gl.append(curved("M552 356 C558 330 576 316 598 310", "#ffffff", 7, opacity=0.5))
    gl.append(curved("M350 394 C354 408 362 420 372 428", "#ffffff", 4, opacity=0.32))
    gl.append(curved("M540 394 C544 408 552 420 562 428", "#ffffff", 4, opacity=0.32))
    # frames
    gl.append('<circle cx="405" cy="374" r="76" fill="none" stroke="#1a1a1c" stroke-width="12"/>')
    gl.append('<circle cx="595" cy="374" r="76" fill="none" stroke="#1a1a1c" stroke-width="12"/>')
    gl.append('<circle cx="405" cy="374" r="76" fill="none" stroke="#5a5a60" stroke-width="2.2" opacity="0.7" transform="translate(-2,-2)"/>')
    gl.append('<circle cx="595" cy="374" r="76" fill="none" stroke="#5a5a60" stroke-width="2.2" opacity="0.7" transform="translate(-2,-2)"/>')
    # bridge
    gl.append(curved("M481 362 C488 338 512 338 519 362", "#1a1a1c", 11))
    # hinges
    gl.append('<rect x="320" y="348" width="22" height="16" rx="5" fill="#3d3d42" stroke="#151517" stroke-width="3"/>')
    gl.append('<rect x="658" y="348" width="22" height="16" rx="5" fill="#3d3d42" stroke="#151517" stroke-width="3"/>')
    # nose pad absent marker: small red cross in gap
    parts.append('<g filter="url(#rough2)">' + "".join(gl) + '</g>')

    # cantilever arm + pad
    parts.append('<ellipse cx="500" cy="256" rx="54" ry="25" fill="#b7865d" opacity="0.22" filter="url(#soft)"/>')
    # arm: outline + brass core
    arm_d = "M500 337 C478 333 456 318 457 295 C458 272 482 258 499 267"
    parts.append(curved(arm_d, "#3b2e23", 15, extra='filter="url(#rough2)"'))
    parts.append(curved(arm_d, "url(#brass)", 8.5, extra='filter="url(#rough2)"'))
    parts.append('<circle cx="500" cy="337" r="8.5" fill="url(#brass)" stroke="#3b2e23" stroke-width="3.5"/>')
    # pad
    pad_g = ('<g filter="url(#rough2)">'
             '<rect x="452" y="239" width="96" height="38" rx="19" fill="url(#pad)" stroke="#7d5b3d" stroke-width="4"/>'
             '<rect x="463" y="247" width="74" height="22" rx="11" fill="#e7c5a1" opacity="0.72"/>'
             '<path d="M470 252 C484 248 500 248 518 252" fill="none" stroke="#fff7ea" stroke-width="3" opacity="0.9"/>'
             '<path d="M486 257 L486 266 M500 256 L500 267 M514 257 L514 266" stroke="#b08963" stroke-width="2" opacity="0.6"/>'
             '</g>')
    parts.append(pad_g)

    # labels
    parts.append(num(248, 212, "1", color="#a9603f"))
    parts.append(leader([(264, 216), (330, 232), (448, 286)]))
    parts.append(t(170, 201, "超薄弹簧悬臂", size=21, color="#3d3731", weight=700))
    parts.append(t(170, 240, "把竖向载荷交给额骨", size=15.5, color=MUTED, weight=500))

    parts.append(num(654, 204, "2", color="#a9603f"))
    parts.append(leader([(642, 211), (590, 230), (548, 246)]))
    parts.append(t(674, 197, "小软垫压印堂／眉弓", size=21, color="#3d3731", weight=700))
    parts.append(t(674, 226, "可轻微滑动，跟随表情", size=15.5, color=MUTED, weight=500))

    # floating nose bridge gap (dotted highlight + side note)
    parts.append('<ellipse cx="500" cy="388" rx="20" ry="28" fill="none" stroke="#b24a37" stroke-width="3.2" stroke-dasharray="6 7"/>')
    parts.append(t(46, 462, "鼻梁完全悬空", size=21, color="#a84332", weight=700))
    parts.append(t(46, 490, "无鼻托 · 不碰鼻子", size=15.5, color="#a84332", weight=500))

    # side-view inset bottom-right
    ix, iy, iw, ih = 748, 420, 212, 172
    parts.append(inset_box(ix, iy, iw, ih, "侧视：弹簧怎样托住额头"))
    # forehead strip
    parts.append(f'<rect x="{ix+22}" y="{iy+52}" width="42" height="100" rx="12" fill="url(#skin)" stroke="#8f6b54" stroke-width="3"/>')
    parts.append(f'<rect x="{ix+22}" y="{iy+52}" width="42" height="100" rx="12" fill="url(#hatch)" opacity="0.6"/>')
    # bridge top + spring arm (side view)
    parts.append(f'<rect x="{ix+132}" y="{iy+124}" width="62" height="18" rx="8" fill="#222224"/>')
    parts.append(f'<path d="M{ix+150} {iy+126} C{ix+132} {iy+104} {ix+108} {iy+86} {ix+82} {iy+86}" fill="none" stroke="#e2a45d" stroke-width="10" stroke-linecap="round"/>')
    parts.append(f'<path d="M{ix+150} {iy+142} C{ix+130} {iy+120} {ix+110} {iy+104} {ix+86} {iy+104}" fill="none" stroke="#e2a45d" stroke-width="10" stroke-linecap="round"/>')
    parts.append(f'<rect x="{ix+58}" y="{iy+76}" width="18" height="40" rx="9" fill="url(#pad)" stroke="#7d5b3d" stroke-width="3"/>')
    parts.append(f'<path d="M{ix+102} {iy+92} L{ix+80} {iy+92}" stroke="#c36a2c" stroke-width="3" marker-end="url(#arrO)"/>')
    parts.append(t(ix + 24, iy + 168, "额头", size=13.5, color=MUTED, anchor="middle", weight=500))
    parts.append(t(ix + 120, iy + 160, "镜桥", size=13.5, color=MUTED, anchor="middle", weight=500))

    # bottom notes
    parts.append(t(46, 548, "载荷路径：额头 → 镜桥 → 前框", size=16.5, color="#5f574e", weight=600))
    parts.append(t(46, 575, "镜腿只做左右定位，不夹太阳穴", size=16.0, color=MUTED, weight=500))
    return wrap("\n".join(parts))


# ----------------------------------------------------------------------------
# 02 枕后悬浮带 / Occipital halo
# ----------------------------------------------------------------------------
def sketch_02():
    parts = []
    parts.append('<ellipse cx="800" cy="140" rx="165" ry="105" fill="#ead9c8" opacity="0.35" filter="url(#soft)"/>')
    parts.append('<ellipse cx="140" cy="530" rx="180" ry="115" fill="#e2dfd5" opacity="0.45" filter="url(#soft)"/>')

    # neck / shoulders
    parts.append('<path d="M140 635 C180 578 280 562 400 558 L590 558 C710 562 810 578 850 635 Z" fill="#e8ded1" stroke="#b7a898" stroke-width="4" filter="url(#rough)"/>')
    parts.append('<path d="M414 500 L414 592 C448 620 540 620 576 592 L576 500 Z" fill="url(#skin)" stroke="#8f6b54" stroke-width="5" filter="url(#rough)"/>')

    # ears
    parts.append('<g filter="url(#rough)">'
                 '<ellipse cx="318" cy="366" rx="30" ry="55" fill="url(#skinSide)" stroke="#5c4233" stroke-width="5"/>'
                 '<ellipse cx="672" cy="366" rx="30" ry="55" fill="url(#skinSide)" stroke="#5c4233" stroke-width="5"/>'
                 '<path d="M310 342 C299 358 299 384 311 400" fill="none" stroke="#a8755b" stroke-width="3.5"/>'
                 '<path d="M680 342 C691 358 691 384 679 400" fill="none" stroke="#a8755b" stroke-width="3.5"/>'
                 '</g>')

    # head (rear view)
    head = ("M495 62 C620 62 686 152 684 286 C682 418 620 520 495 520 "
            "C370 520 308 418 306 286 C304 152 370 62 495 62 Z")
    parts.append(f'<g filter="url(#rough)"><path d="{head}" fill="url(#skin)" stroke="{LINE}" stroke-width="5.5"/>')
    # occipital shading / bump
    parts.append('<ellipse cx="495" cy="336" rx="128" ry="108" fill="#f9dfca" opacity="0.45"/>')
    parts.append('<path d="M386 372 C402 442 442 492 495 502 C548 492 588 442 604 372" fill="none" stroke="#c58e6e" stroke-width="5" opacity="0.45"/>')
    parts.append('<path d="M495 92 C570 92 630 140 650 218 C620 166 570 128 495 128 C420 128 370 166 340 218 C360 140 420 92 495 92 Z" fill="#fbe8d8" opacity="0.55"/>')
    parts.append('</g>')

    # temples coming around ears to the back
    parts.append('<g filter="url(#rough2)">')
    parts.append(curved("M272 302 C294 304 318 322 344 348", "#1c1c1e", 14))
    parts.append(curved("M718 302 C696 304 672 322 646 348", "#1c1c1e", 14))
    parts.append('</g>')
    # temple sleeve connectors
    parts.append('<g filter="url(#rough2)">')
    parts.append('<rect x="320" y="316" width="50" height="30" rx="12" transform="rotate(38 345 331)" fill="#333337" stroke="#141416" stroke-width="3.5"/>')
    parts.append('<rect x="630" y="316" width="50" height="30" rx="12" transform="rotate(-38 655 331)" fill="#333337" stroke="#141416" stroke-width="3.5"/>')
    parts.append('</g>')

    # band with shadow
    band_d = "M346 334 C356 408 418 474 495 478 C572 474 634 408 644 334"
    parts.append(curved("M346 346 C360 422 420 486 495 490 C570 486 630 422 644 346", "#6c514c", 7, opacity=0.24))
    parts.append(curved(band_d, "#47222c", 24, extra='filter="url(#rough2)"'))
    parts.append(curved(band_d, "url(#burgundy)", 15, extra='filter="url(#rough2)"'))
    parts.append(curved(band_d, "#d28b98", 3.5, opacity=0.65, extra='stroke-dasharray="16 22"'))

    # cord lock at center
    lock = ('<g filter="url(#rough2)">'
            '<rect x="466" y="455" width="58" height="40" rx="16" fill="#4d6d5e" stroke="#243a30" stroke-width="4" transform="rotate(-3 495 475)"/>'
            '<rect x="474" y="462" width="42" height="9" rx="4.5" fill="#9ec0ab" opacity="0.7"/>'
            '<circle cx="480" cy="479" r="6.5" fill="#20322a"/><circle cx="510" cy="477" r="6.5" fill="#20322a"/>'
            '</g>')
    parts.append(lock)
    # cord tails + tiny pull tab
    parts.append(curved("M488 496 C482 518 474 536 468 556", "#6f3340", 6, extra='filter="url(#rough2)"'))
    parts.append(curved("M503 496 C506 520 514 542 522 560", "#6f3340", 6, extra='filter="url(#rough2)"'))
    parts.append('<circle cx="466" cy="562" r="8" fill="#8b4554" stroke="#47222c" stroke-width="3"/>')
    parts.append('<circle cx="524" cy="566" r="8" fill="#8b4554" stroke="#47222c" stroke-width="3"/>')
    # small orange arrows showing squeeze inward
    parts.append('<path d="M444 478 L462 478" stroke="#c36a2c" stroke-width="4" marker-end="url(#arrO)"/>')
    parts.append('<path d="M546 478 L528 478" stroke="#c36a2c" stroke-width="4" marker-end="url(#arrO)"/>')

    # inward tension arrows near temples
    parts.append('<path d="M744 302 C712 314 694 336 684 360" fill="none" stroke="#b24a37" stroke-width="4" stroke-linecap="round" marker-end="url(#arrR)"/>')
    parts.append('<path d="M248 302 C280 314 298 336 308 360" fill="none" stroke="#b24a37" stroke-width="4" stroke-linecap="round" marker-end="url(#arrR)"/>')

    # labels
    parts.append(num(742, 454, "1", color="#8b4554"))
    parts.append(leader([(728, 462), (610, 490), (528, 476)]))
    parts.append(t(760, 448, "小绳扣一拉，整体收紧", size=21, color="#3d3731", weight=700))
    parts.append(t(760, 477, "单手调松紧，不用分左右", size=15.5, color=MUTED, weight=500))

    parts.append(num(704, 262, "2", color="#8b4554"))
    parts.append(leader([(690, 270), (658, 320), (628, 386)]))
    parts.append(t(722, 256, "弹力带绕枕骨下缘", size=21, color="#3d3731", weight=700))
    parts.append(t(722, 285, "避开头型最凸点，越活动越贴合", size=15.5, color=MUTED, weight=500))

    parts.append(num(764, 132, "3", color="#8b4554"))
    parts.append(leader([(752, 140), (700, 240), (658, 322)]))
    parts.append(t(784, 126, "软套接住镜腿尾端", size=20.5, color="#3d3731", weight=700))
    parts.append(t(784, 155, "可拆下清洗，不挑镜腿粗细", size=15.0, color=MUTED, weight=500))

    # top-view inset (bottom-left)
    ix, iy, iw, ih = 42, 405, 238, 192
    parts.append(inset_box(ix, iy, iw, ih, "俯视：用头围“套住”"))
    # head oval + face front at top
    parts.append(f'<ellipse cx="{ix+118}" cy="{iy+118}" rx="56" ry="54" fill="url(#skin)" stroke="#8f6b54" stroke-width="3"/>')
    # glasses front arc
    parts.append(curved(f"M{ix+70} {iy+78} C{ix+88} {iy+64} {ix+106} {iy+66} {ix+118} {iy+74} C{ix+130} {iy+66} {ix+148} {iy+64} {ix+166} {iy+78}", "#1c1c1e", 7))
    # temples and band
    parts.append(curved(f"M{ix+70} {iy+78} C{ix+54} {iy+102} {ix+52} {iy+138} {ix+60} {iy+162}", "#1c1c1e", 6))
    parts.append(curved(f"M{ix+166} {iy+78} C{ix+182} {iy+102} {ix+184} {iy+138} {ix+176} {iy+162}", "#1c1c1e", 6))
    parts.append(curved(f"M{ix+60} {iy+162} C{ix+80} {iy+186} {ix+156} {iy+186} {ix+176} {iy+162}", "url(#burgundy)", 8))
    parts.append(f'<circle cx="{ix+118}" cy="{iy+186}" r="6.5" fill="#4d6d5e" stroke="#243a30" stroke-width="2"/>')
    parts.append(f'<path d="M{ix+34} {iy+142} L{ix+52} {iy+146}" stroke="#b24a37" stroke-width="3" marker-end="url(#arrR)"/>')
    parts.append(f'<path d="M{ix+202} {iy+142} L{ix+184} {iy+146}" stroke="#b24a37" stroke-width="3" marker-end="url(#arrR)"/>')
    parts.append(t(ix + 208, iy + 58, "枕后", size=14, color=MUTED, weight=600, anchor="end"))
    parts.append(t(ix + 28, iy + 58, "前框", size=14, color=MUTED, weight=600))

    # bottom note
    parts.append(t(48, 621, "太阳穴零夹紧 · 不挑头宽与镜腿粗细", size=16.5, color="#5f574e", weight=600))
    return wrap("\n".join(parts))


# ----------------------------------------------------------------------------
# 03 耳根鞍托 / Ear-root saddle
# ----------------------------------------------------------------------------
def sketch_03():
    parts = []
    parts.append('<ellipse cx="820" cy="520" rx="170" ry="120" fill="#dfe6dc" opacity="0.5" filter="url(#soft)"/>')
    parts.append('<ellipse cx="130" cy="140" rx="150" ry="100" fill="#ecdbc9" opacity="0.35" filter="url(#soft)"/>')

    # neck/shoulder (simplified side bust)
    parts.append('<path d="M140 635 C210 588 380 566 540 576 L660 570 C740 582 800 602 840 635 Z" fill="#e8ded1" stroke="#b7a898" stroke-width="4" filter="url(#rough)"/>')

    # head profile facing left
    head = ("M486 64 C652 68 764 172 768 322 C772 438 726 524 656 572 "
            "C642 592 648 610 666 635 L496 635 C492 592 482 554 452 530 "
            "C420 542 372 534 346 506 C334 492 330 474 334 458 "
            "C308 450 300 430 312 414 C288 402 292 378 310 366 "
            "C282 354 266 328 254 304 C236 304 220 286 228 262 "
            "C238 230 262 204 282 180 C302 148 348 98 410 78 C434 68 460 64 486 64 Z")
    parts.append(f'<g filter="url(#rough)"><path d="{head}" fill="url(#skin)" stroke="{LINE}" stroke-width="5.5"/>')
    # jaw / cheek shading
    parts.append('<path d="M330 430 C360 474 410 496 458 492 C420 512 368 500 342 466 Z" fill="#d9a17f" opacity="0.35"/>')
    parts.append('<path d="M520 190 C610 200 678 270 690 370 C660 300 610 250 540 236 Z" fill="#fbe8d8" opacity="0.5"/>')
    parts.append('</g>')

    # facial features (minimal, side view)
    # brow + eye
    parts.append(curved("M292 244 C308 236 330 236 348 244", "#4a392f", 7))
    parts.append(curved("M308 276 C320 284 336 284 348 276", "#3f342d", 4.5))
    parts.append('<circle cx="328" cy="276" r="4" fill="#3f342d"/>')
    # nostril & mouth
    parts.append(curved("M252 290 C260 296 270 298 278 292", "#9d6a58", 4))
    parts.append(curved("M300 392 C314 398 328 397 340 390", "#9d6657", 5))
    parts.append(curved("M306 410 C318 414 330 412 338 406", "#bb8a78", 3))

    # ear (behind saddle)
    ear_path = ("M590 318 C606 286 646 282 664 308 C680 334 676 376 660 404 "
                "C648 424 622 438 602 424 C588 412 590 392 596 378 C580 370 574 340 590 318 Z")
    parts.append(f'<g filter="url(#rough)"><path d="{ear_path}" fill="url(#skin)" stroke="#5c4233" stroke-width="5"/>')
    parts.append(curved("M604 324 C618 304 644 304 654 324 C662 342 656 368 646 382", "#9f6e55", 4))
    parts.append(curved("M608 348 C618 338 634 340 640 352 C644 364 636 378 626 386", "#9f6e55", 3.5))
    parts.append(curved("M602 404 C612 408 624 400 630 388", "#b07d63", 3.2))
    parts.append('</g>')

    # glasses side view: lens ellipse + temple to ear
    parts.append('<ellipse cx="344" cy="310" rx="42" ry="76" fill="url(#lens)" transform="rotate(-5 344 310)"/>')
    parts.append(curved("M306 274 C300 296 302 324 312 346", "#ffffff", 6, opacity=0.5))
    parts.append('<ellipse cx="344" cy="310" rx="42" ry="76" fill="none" stroke="#1a1a1c" stroke-width="11" transform="rotate(-5 344 310)"/>')
    parts.append('<ellipse cx="344" cy="310" rx="42" ry="76" fill="none" stroke="#5a5a60" stroke-width="2" opacity="0.6" transform="rotate(-5 344 310)"/>')
    parts.append('<rect x="372" y="270" width="26" height="16" rx="5" fill="#3d3d42" stroke="#151517" stroke-width="3"/>')
    # temple arm straight to sleeve at ear root
    temple_d = "M392 278 C442 283 484 290 524 296 C548 300 566 302 586 304"
    parts.append(curved(temple_d, "#1c1c1e", 14, extra='filter="url(#rough2)"'))
    parts.append(curved(temple_d, "#55555a", 3, opacity=0.55, extra='transform="translate(0,-3)"'))
    # slim sleeve connector
    parts.append('<rect x="540" y="284" width="58" height="30" rx="12" transform="rotate(7 569 299)" fill="#333337" stroke="#141416" stroke-width="3.5" filter="url(#rough2)"/>')

    # saddle back wing (behind ear)
    parts.append('<g filter="url(#rough)">'
                 '<path d="M632 300 C672 272 718 296 718 342 C718 392 694 442 650 458 '
                 'C660 426 676 386 670 348 C664 320 648 304 632 300 Z" fill="url(#sage)" stroke="#33493a" stroke-width="5"/>'
                 '<path d="M676 302 C694 312 702 334 702 356" fill="none" stroke="#c6d8c7" stroke-width="5" opacity="0.7"/>'
                 '<path d="M680 388 C674 414 662 434 646 446" fill="none" stroke="#4f6a57" stroke-width="4" opacity="0.7"/>'
                 '</g>')
    # saddle top/front cradle lobe over ear root
    parts.append('<g filter="url(#rough)">'
                 '<path d="M580 304 C592 272 628 258 654 276 C668 286 672 304 666 320 '
                 'C646 300 620 294 596 308 Z" fill="url(#sage)" stroke="#33493a" stroke-width="5"/>'
                 '<path d="M598 288 C614 274 638 274 652 286" fill="none" stroke="#c6d8c7" stroke-width="5" opacity="0.75"/>'
                 '</g>')
    # contact highlight arcs
    parts.append('<path d="M606 316 C618 306 640 304 656 314" fill="none" stroke="#f6e9d6" stroke-width="3" opacity="0.6" stroke-dasharray="7 6"/>')

    # labels
    parts.append(num(728, 190, "1", color="#5f7c69"))
    parts.append(leader([(714, 198), (682, 236), (646, 278)]))
    parts.append(t(746, 184, "上瓣托住耳根", size=21, color="#3d3731", weight=700))
    parts.append(t(746, 213, "接触面积变大，不是细钩点压", size=15.5, color=MUTED, weight=500))

    parts.append(num(754, 286, "2", color="#5f7c69"))
    parts.append(leader([(740, 294), (724, 322), (708, 362)]))
    parts.append(t(772, 280, "后瓣挂住耳背", size=21, color="#3d3731", weight=700))
    parts.append(t(772, 309, "像马鞍一样“坐”在耳后", size=15.5, color=MUTED, weight=500))

    # note near temple: no temple pad
    parts.append(t(498, 160, "细镜腿只做连接", size=20, color="#3d3731", weight=700, anchor="middle"))
    parts.append(t(498, 185, "太阳穴不再夹垫", size=15.5, color="#a84332", weight=600, anchor="middle"))
    parts.append(num(498, 207, "3", color="#5f7c69"))
    parts.append(leader([(498, 224), (500, 256), (510, 288)]))

    # top-left note
    parts.append(t(46, 86, "正面几乎看不见", size=23, color="#3d3731", weight=700))
    parts.append(t(46, 116, "可做透明／肤色／哑光硅胶", size=15.5, color=MUTED, weight=500))
    parts.append(t(46, 141, "S / M / L 或热塑定制耳型", size=15.5, color=MUTED, weight=500))

    # cross-section inset bottom-right
    ix, iy, iw, ih = 742, 426, 218, 176
    parts.append(inset_box(ix, iy, iw, ih, "耳根截面：两瓣抱住"))
    cx, cy = ix + 116, iy + 100
    parts.append(f'<ellipse cx="{cx}" cy="{cy}" rx="30" ry="42" fill="url(#skin)" stroke="#8f6b54" stroke-width="3.5"/>')
    # saddle C shape around top & back(right)
    parts.append(f'<path d="M{cx-36} {cy-34} C{cx-2} {cy-62} {cx+54} {cy-44} {cx+58} {cy+2} C{cx+62} {cy+42} {cx+24} {cy+64} {cx-12} {cy+54}" fill="none" stroke="#3f5848" stroke-width="25" stroke-linecap="round"/>')
    parts.append(f'<path d="M{cx-36} {cy-34} C{cx-2} {cy-62} {cx+54} {cy-44} {cx+58} {cy+2} C{cx+62} {cy+42} {cx+24} {cy+64} {cx-12} {cy+54}" fill="none" stroke="#8eab94" stroke-width="17" stroke-linecap="round"/>')
    parts.append(t(ix + 28, iy + 158, "耳根", size=13.5, color=MUTED, weight=500))
    parts.append(f'<path d="M{cx-52} {cy+20} L{cx-38} {cy+20}" stroke="#c36a2c" stroke-width="3" marker-end="url(#arrO)"/>')

    parts.append(t(48, 612, "载荷从“镜腿点压耳后”改为“耳根大面积承托”", size=17.5, color="#5f574e", weight=600))
    return wrap("\n".join(parts))


# ----------------------------------------------------------------------------
# 04 等压气囊 / Iso-pressure bladders
# ----------------------------------------------------------------------------
def sketch_04():
    parts = []
    parts.append('<ellipse cx="830" cy="470" rx="170" ry="140" fill="#dbe7ee" opacity="0.5" filter="url(#soft)"/>')
    parts.append('<ellipse cx="150" cy="560" rx="160" ry="90" fill="#eae0d2" opacity="0.42" filter="url(#soft)"/>')

    # head top view: face up
    hx, hy, hrx, hry = 470, 362, 142, 184
    # neck / shoulders hint at bottom
    parts.append('<path d="M400 560 C400 590 420 615 470 618 C520 615 540 590 540 560 Z" fill="#e8cfb9" stroke="#a17b62" stroke-width="4" filter="url(#rough)"/>')
    # ears
    parts.append(f'<ellipse cx="{hx-hrx+2}" cy="372" rx="17" ry="36" fill="url(#skinSide)" stroke="#8f6b54" stroke-width="4" filter="url(#rough)"/>')
    parts.append(f'<ellipse cx="{hx+hrx-2}" cy="372" rx="17" ry="36" fill="url(#skinSide)" stroke="#8f6b54" stroke-width="4" filter="url(#rough)"/>')
    # head oval
    parts.append(f'<ellipse cx="{hx}" cy="{hy}" rx="{hrx}" ry="{hry}" fill="url(#skin)" stroke="{LINE}" stroke-width="5.5" filter="url(#rough)"/>')
    # subtle top-of-head shading and center line
    parts.append(f'<path d="M{hx-112} 280 C{hx-84} 208 {hx-44} 182 {hx} 180 C{hx+44} 182 {hx+84} 208 {hx+112} 280" fill="none" stroke="#fbe8d8" stroke-width="18" opacity="0.35" stroke-linecap="round"/>')
    parts.append(f'<path d="M{hx} 210 L{hx} 520" stroke="#d69f7f" stroke-width="3" opacity="0.25" stroke-dasharray="9 10"/>')
    # nose bump at forehead center
    parts.append(f'<ellipse cx="{hx}" cy="172" rx="15" ry="24" fill="#e7b797" stroke="#8f6b54" stroke-width="4" filter="url(#rough)"/>')

    # glasses top view: two rims as thick arcs hugging the forehead
    rim_l = "M344 200 C348 168 380 150 414 153 C444 156 464 174 470 196"
    rim_r = "M470 196 C476 174 496 156 526 153 C560 150 592 168 596 200"
    # temples
    temp_l = "M344 200 C312 258 300 334 312 426 L332 502"
    temp_r = "M596 200 C628 258 640 334 628 426 L608 502"
    parts.append('<g filter="url(#rough2)">')
    parts.append(curved(temp_l, "#1c1c1e", 15))
    parts.append(curved(temp_r, "#1c1c1e", 15))
    parts.append(curved(temp_l, "#5a5a60", 3, opacity=0.55, extra='transform="translate(-3,0)"'))
    parts.append(curved(temp_r, "#5a5a60", 3, opacity=0.55, extra='transform="translate(3,0)"'))
    # lens hints (cool wash outside rim)
    parts.append(curved("M344 200 C348 168 380 150 414 153 C444 156 464 174 470 196", "#1c1c1e", 12))
    parts.append(curved("M470 196 C476 174 496 156 526 153 C560 150 592 168 596 200", "#1c1c1e", 12))
    parts.append(curved("M462 188 C468 166 480 154 492 150", "#c36a2c", 11, opacity=0.95))  # bridge
    # hinges
    parts.append('<rect x="334" y="192" width="22" height="17" rx="5" fill="#3d3d42" stroke="#151517" stroke-width="3"/>')
    parts.append('<rect x="584" y="192" width="22" height="17" rx="5" fill="#3d3d42" stroke="#151517" stroke-width="3"/>')
    parts.append('</g>')

    # skin contact glow under bladders
    parts.append('<rect x="310" y="292" width="28" height="96" rx="14" fill="#c86e54" opacity="0.25" filter="url(#soft)"/>')
    parts.append('<rect x="602" y="292" width="28" height="96" rx="14" fill="#c86e54" opacity="0.25" filter="url(#soft)"/>')

    # bladders (one each side, inside temples)
    for bx in (313, 604):
        parts.append(f'<g filter="url(#rough2)">'
                     f'<rect x="{bx}" y="288" width="28" height="98" rx="14" fill="url(#blue)" stroke="#2c5e79" stroke-width="4.5"/>'
                     f'<path d="M{bx+8} 304 C{bx+5} 324 {bx+5} 350 {bx+8} 370" fill="none" stroke="#eaf7fc" stroke-width="4" opacity="0.75" stroke-linecap="round"/>'
                     f'<path d="M{bx+14} 294 L{bx+14} 380" stroke="#3b738f" stroke-width="2" opacity="0.4" stroke-dasharray="5 6"/>'
                     f'<rect x="{bx+6}" y="279" width="16" height="14" rx="5" fill="#6d99b0" stroke="#2c5e79" stroke-width="3"/>'
                     f'</g>')

    # tubes: from bladders to Y-junction near bridge (470, 146), then along right rim/temple to bulb
    tube_l = "M327 280 C336 250 354 220 370 204 C394 180 430 154 462 148"
    tube_r = "M618 280 C609 250 591 220 575 204 C551 180 515 154 478 148"
    tube_main = "M470 148 C505 128 550 126 585 140 C626 156 652 244 654 342 C655 408 664 454 678 486"
    # tube shadow
    parts.append(curved(tube_main, "#5a4b3d", 9, opacity=0.18, extra='transform="translate(2,4)" filter="url(#rough2)"'))
    parts.append('<g filter="url(#rough2)">')
    parts.append(curved(tube_l, "#3f738f", 8))
    parts.append(curved(tube_r, "#3f738f", 8))
    parts.append(curved(tube_main, "#3f738f", 8))
    parts.append(curved(tube_l, "#bfe5f4", 3.2))
    parts.append(curved(tube_r, "#bfe5f4", 3.2))
    parts.append(curved(tube_main, "#bfe5f4", 3.2))
    # Y-junction
    parts.append('<circle cx="470" cy="148" r="10" fill="#6d99b0" stroke="#2c5e79" stroke-width="4"/>')
    # flow chevrons
    parts.append('<path d="M508 139 L520 138" stroke="#c36a2c" stroke-width="3.5" marker-end="url(#arrO)"/>')
    parts.append('<path d="M392 180 L380 190" stroke="#3f738f" stroke-width="3.2" marker-end="url(#arr)"/>')
    parts.append('<path d="M548 180 L560 190" stroke="#3f738f" stroke-width="3.2" marker-end="url(#arr)"/>')
    parts.append('</g>')
    # coupling at right temple tip for the bulb
    parts.append('<rect x="646" y="464" width="32" height="24" rx="8" transform="rotate(-22 662 476)" fill="#4a4d52" stroke="#1c1c1e" stroke-width="3.5"/>')

    # squeeze bulb
    bulb = ("M650 492 C654 470 684 462 698 482 C710 500 702 518 712 540 "
            "C728 576 704 612 672 612 C638 612 616 580 636 544 C646 524 640 508 650 492 Z")
    parts.append('<ellipse cx="676" cy="590" rx="58" ry="20" fill="#6a4b35" opacity="0.22" filter="url(#soft)"/>')
    parts.append(f'<g filter="url(#rough2)"><path d="{bulb}" fill="url(#amber)" stroke="#6c421f" stroke-width="5"/>')
    parts.append(curved("M654 500 C644 522 642 540 636 558 C624 584 640 598 660 602", "#ffe2b8", 5, opacity=0.65))
    # squeeze ridges on bulb
    parts.append(curved("M650 572 C660 580 690 582 704 568", "#a8632a", 4, opacity=0.65))
    parts.append(curved("M646 588 C660 598 694 598 708 586", "#a8632a", 4, opacity=0.65))
    # valve collar
    parts.append('<rect x="658" y="470" width="30" height="22" rx="8" transform="rotate(-18 673 481)" fill="#dad7d1" stroke="#494641" stroke-width="3.5"/>')
    parts.append('<circle cx="663" cy="480" r="5" fill="#b24a37" stroke="#5a1e14" stroke-width="2"/>')
    parts.append('</g>')
    # squeeze arrows
    parts.append('<path d="M610 555 L634 555" stroke="#c36a2c" stroke-width="4.5" marker-end="url(#arrO)"/>')
    parts.append('<path d="M746 540 L720 540" stroke="#c36a2c" stroke-width="4.5" marker-end="url(#arrO)"/>')

    # labels top-left
    parts.append(t(46, 84, "一个泵球，两只气囊", size=24, color="#3d3731", weight=700))
    parts.append(t(46, 116, "捏 2–3 下 → 两侧同时鼓起", size=16.5, color="#3f738f", weight=600))
    parts.append(t(46, 143, "按阀芯放气即可摘下", size=16.5, color=MUTED, weight=500))

    # labels right/top
    parts.append(num(700, 118, "1", color="#3f738f"))
    parts.append(leader([(692, 130), (640, 160), (575, 142)]))
    parts.append(t(720, 112, "发丝细管沿镜框连通", size=21, color="#3d3731", weight=700))
    parts.append(t(720, 141, "从镜桥内侧走线，不碰鼻梁", size=15.5, color=MUTED, weight=500))

    parts.append(num(756, 292, "2", color="#3f738f"))
    parts.append(leader([(744, 300), (694, 328), (634, 338)]))
    parts.append(t(774, 286, "气囊贴太阳穴", size=21, color="#3d3731", weight=700))
    parts.append(t(774, 315, "自动贴合，左右受力天然相等", size=15.0, color=MUTED, weight=500))

    # bulb callout
    parts.append(num(746, 512, "3", color="#3f738f"))
    parts.append(leader([(734, 512), (716, 500), (698, 486)]))
    parts.append(t(768, 506, "泵球挂在镜腿尾端", size=20, color="#3d3731", weight=700))
    parts.append(t(768, 533, "捏 2–3 下充气；", size=15.0, color=MUTED, weight=500))
    parts.append(t(768, 555, "红芯按一下放气", size=15.0, color=MUTED, weight=500))

    # inset bottom-left: equal pressure cross-section
    ix, iy, iw, ih = 40, 415, 245, 188
    parts.append(inset_box(ix, iy, iw, ih, "剖面：气压把两侧推成相等"))
    bx1, bx2 = ix + 42, ix + 152
    parts.append(f'<rect x="{bx1}" y="{iy+54}" width="48" height="36" rx="14" fill="url(#blue)" stroke="#2c5e79" stroke-width="3.5"/>')
    parts.append(f'<rect x="{bx2}" y="{iy+54}" width="48" height="36" rx="14" fill="url(#blue)" stroke="#2c5e79" stroke-width="3.5"/>')
    parts.append(f'<path d="M{bx1+24} {iy+54} L{bx1+24} {iy+44} L{bx2+24} {iy+44} L{bx2+24} {iy+54}" fill="none" stroke="#3f738f" stroke-width="5" stroke-linejoin="round"/>')
    parts.append(f'<path d="M{bx1+78} {iy+92} L{bx1+58} {iy+92}" stroke="#c36a2c" stroke-width="4" marker-end="url(#arrO)"/>')
    parts.append(f'<path d="M{bx2-6} {iy+92} L{bx2+12} {iy+92}" stroke="#c36a2c" stroke-width="4" marker-end="url(#arrO)"/>')
    parts.append(t(ix + 122, iy + 144, "p左 = p右", size=25, color="#2f607c", weight=700, anchor="middle"))
    parts.append(t(ix + 122, iy + 168, "同一条管路 → 压力自动平衡", size=14.5, color=MUTED, weight=500, anchor="middle"))

    parts.append(t(48, 621, "概念草图：管路与气阀需另行设计；漏气、温漂与耐久是主要风险", size=16.0, color="#5f574e", weight=600))
    return wrap("\n".join(parts))


# ----------------------------------------------------------------------------
# 05 三段咔哒舌 / Click-leaf index
# ----------------------------------------------------------------------------
def sketch_05():
    parts = []
    parts.append('<ellipse cx="820" cy="180" rx="150" ry="120" fill="#e8dccf" opacity="0.36" filter="url(#soft)"/>')
    parts.append('<ellipse cx="120" cy="540" rx="150" ry="100" fill="#e9d9c7" opacity="0.4" filter="url(#soft)"/>')

    # temple segment behind mechanism
    parts.append('<g filter="url(#rough)">')
    parts.append('<polygon points="108,330 892,330 914,345 88,345" fill="#d4d2ce" stroke="#625e59" stroke-width="4"/>')
    parts.append('<rect x="88" y="345" width="826" height="50" rx="6" fill="#b7b6b3" stroke="#625e59" stroke-width="4"/>')
    parts.append('<rect x="100" y="352" width="802" height="36" fill="url(#hatch)" opacity="0.75"/>')
    parts.append('<path d="M112 338 L888 338" stroke="#f4f2ee" stroke-width="3" opacity="0.7"/>')
    parts.append('</g>')
    parts.append(t(748, 320, "镜腿段（局部）", size=16, color=MUTED, weight=600))

    # skin strip at bottom
    parts.append('<path d="M120 548 C300 534 700 534 900 548 L900 580 L120 580 Z" fill="url(#skin)" stroke="#8f6b54" stroke-width="4" filter="url(#rough)"/>')
    parts.append(t(846, 601, "太阳穴皮肤（示意）", size=15.5, color="#8a6350", weight=600, anchor="end"))

    # C-shaped flexure clip body (two side legs + top housing + lower rail)
    # right leg + left leg behind the shoe
    parts.append('<g filter="url(#rough2)">')
    parts.append('<rect x="360" y="246" width="46" height="198" rx="18" fill="url(#char)" stroke="#0f0f10" stroke-width="5"/>')
    parts.append('<rect x="596" y="246" width="46" height="198" rx="18" fill="url(#char)" stroke="#0f0f10" stroke-width="5"/>')
    parts.append('<rect x="360" y="414" width="282" height="38" rx="16" fill="url(#char)" stroke="#0f0f10" stroke-width="5"/>')
    # top housing as two rails with cutaway window
    parts.append('<rect x="354" y="196" width="294" height="28" rx="13" fill="url(#char)" stroke="#0f0f10" stroke-width="5"/>')
    parts.append('<rect x="354" y="266" width="294" height="22" rx="10" fill="url(#char)" stroke="#0f0f10" stroke-width="5"/>')
    parts.append('<rect x="354" y="196" width="28" height="96" rx="12" fill="url(#char)" stroke="#0f0f10" stroke-width="5"/>')
    parts.append('</g>')
    # cutaway inner window
    parts.append('<rect x="386" y="208" width="210" height="58" rx="10" fill="#f4efe6" stroke="#5e584f" stroke-width="2.5"/>')
    parts.append('<rect x="386" y="208" width="210" height="58" rx="10" fill="url(#dots)" opacity="0.7"/>')

    # sliding shoe + rack: white carriage runs in front of temple, down to pad
    parts.append('<g filter="url(#rough2)">')
    # vertical carriage
    parts.append('<rect x="432" y="254" width="138" height="190" rx="15" fill="url(#pad)" stroke="#6e665b" stroke-width="4"/>')
    # rack plate top with three V notches
    rack = ("M432 256 L432 240 L456 240 L466 256 L474 240 L492 240 L502 256 L510 240 L528 240 "
            "L538 256 L546 240 L570 240 L570 256 Z")
    parts.append(f'<path d="{rack}" fill="#fffaf0" stroke="#6e665b" stroke-width="4" stroke-linejoin="round"/>')
    parts.append('</g>')
    # carriage shading / details
    parts.append(curved("M446 280 L446 424", "#ffffff", 5, opacity=0.7))
    parts.append(curved("M556 280 L556 428", "#b9ae9d", 3, opacity=0.55))
    parts.append('<rect x="468" y="318" width="66" height="9" rx="4.5" fill="#cfc4b3" opacity="0.75"/>')
    parts.append('<rect x="468" y="338" width="66" height="9" rx="4.5" fill="#cfc4b3" opacity="0.75"/>')

    # orange flexure tongue anchored left, pawl in center notch
    tongue = "M366 222 C398 212 432 213 462 222 C480 228 490 236 498 246"
    parts.append(curved(tongue, "#7a4419", 15, extra='filter="url(#rough2)"'))
    parts.append(curved(tongue, "#e6a04d", 9, extra='filter="url(#rough2)"'))
    parts.append('<path d="M492 241 L507 251 L490 251 Z" fill="#d98c36" stroke="#7a4419" stroke-width="3" transform="rotate(8 498 246)"/>')
    # anchor rivet/eye molded into clip
    parts.append('<circle cx="368" cy="222" r="9" fill="#e6a04d" stroke="#7a4419" stroke-width="3.5"/>')

    # silicone pad on carriage bottom (current 1.0 mm mid position)
    pad_y = 438
    parts.append('<g filter="url(#rough2)">')
    parts.append(f'<rect x="404" y="{pad_y}" width="194" height="52" rx="22" fill="url(#pad)" stroke="#6e665b" stroke-width="4"/>')
    parts.append(f'<path d="M422 {pad_y+14} C458 {pad_y+9} 544 {pad_y+9} 580 {pad_y+14}" fill="none" stroke="#ffffff" stroke-width="4" opacity="0.8" stroke-linecap="round"/>')
    parts.append(f'<path d="M426 {pad_y+28} C462 {pad_y+23} 540 {pad_y+23} 576 {pad_y+28}" fill="none" stroke="#cfc4b2" stroke-width="3.5" stroke-linecap="round"/>')
    parts.append(f'<path d="M434 {pad_y+40} C468 {pad_y+36} 536 {pad_y+36} 570 {pad_y+40}" fill="none" stroke="#cfc4b2" stroke-width="3.5" stroke-linecap="round"/>')
    parts.append('</g>')
    # ghost positions toward skin (dashed)
    for gy, op in ((474, 0.85), (502, 0.6)):
        parts.append(f'<rect x="404" y="{gy}" width="194" height="52" rx="22" fill="none" stroke="#cf7a34" stroke-width="3" stroke-dasharray="9 7" opacity="{op}"/>')
    # travel arrow
    parts.append('<path d="M342 446 L342 548" stroke="#c36a2c" stroke-width="4" marker-start="url(#arrO)" marker-end="url(#arrO)"/>')
    parts.append(t(322, 486, "三档", size=17, color="#b45c20", weight=700, anchor="end"))
    parts.append(t(322, 510, "0.5 / 1.0 / 1.5 mm", size=14.5, color="#b45c20", weight=600, anchor="end"))

    # thumb pressing the tongue
    thumb = ("M576 56 C604 86 618 128 610 170 C604 200 588 222 560 230 "
             "C538 236 514 228 500 212 C490 200 492 182 504 172 C522 158 540 144 548 120 "
             "C556 98 560 76 562 56 Z")
    parts.append('<ellipse cx="540" cy="236" rx="58" ry="18" fill="#6d4c38" opacity="0.2" filter="url(#soft)"/>')
    parts.append(f'<g filter="url(#rough2)"><path d="{thumb}" fill="url(#skin)" stroke="#5d4233" stroke-width="5"/>')
    parts.append('<path d="M554 70 C574 102 584 138 578 170 C574 194 562 212 546 220" fill="none" stroke="#fbe7d5" stroke-width="6" opacity="0.55"/>')
    # nail
    parts.append('<path d="M514 186 C526 176 542 178 548 192 C552 204 544 218 530 220 C516 222 506 208 506 198 C506 192 509 189 514 186 Z" fill="#f8e4d4" stroke="#b68e75" stroke-width="3"/>')
    parts.append('</g>')
    # motion arcs
    parts.append('<path d="M592 156 C604 166 610 180 610 196" fill="none" stroke="#c36a2c" stroke-width="4" marker-end="url(#arrO)"/>')
    parts.append('<path d="M470 176 C482 168 492 166 506 168" fill="none" stroke="#c36a2c" stroke-width="4" marker-end="url(#arrO)"/>')

    # top-left inset: only 2 parts
    ix, iy, iw, ih = 38, 34, 255, 172
    parts.append(inset_box(ix, iy, iw, ih, "每侧只有 2 种零件"))
    # mini clip icon
    parts.append(f'<path d="M{ix+42} {iy+70} L{ix+86} {iy+70} Q{ix+98} {iy+70} {ix+98} {iy+84} L{ix+98} {iy+116} Q{ix+98} {iy+128} {ix+86} {iy+128} L{ix+60} {iy+128}" fill="none" stroke="#252527" stroke-width="11" stroke-linecap="round"/>')
    parts.append(f'<rect x="{ix+44}" y="{iy+84}" width="30" height="10" rx="4" fill="#e6a04d" stroke="#7a4419" stroke-width="2"/>')
    parts.append(f'<rect x="{ix+142}" y="{iy+78}" width="70" height="32" rx="14" fill="url(#pad)" stroke="#6e665b" stroke-width="3.5"/>')
    parts.append(f'<path d="M{ix+154} {iy+94} L{ix+200} {iy+94}" stroke="#cfc4b2" stroke-width="3" stroke-linecap="round"/>')
    parts.append(f'<text x="{ix+68}" y="{iy+156}" font-family="{FONT}" font-size="14" font-weight="600" fill="{MUTED}" text-anchor="middle">1 件弹性夹体</text>')
    parts.append(f'<text x="{ix+178}" y="{iy+156}" font-family="{FONT}" font-size="14" font-weight="600" fill="{MUTED}" text-anchor="middle">1 片硅胶垫</text>')
    parts.append(t(ix + 126, iy + 70, "+", size=26, color="#7a7066", weight=600, anchor="middle"))

    # labels right/top
    parts.append(num(674, 92, "1", color="#c36a2c"))
    parts.append(leader([(660, 98), (566, 150), (440, 216)]))
    parts.append(t(698, 86, "弹性舌片：与夹体一体", size=21, color="#3d3731", weight=700))
    parts.append(t(698, 115, "无螺杆 · 无螺母 · 无保持夹 · 无小弹簧", size=15.5, color=MUTED, weight=500))

    parts.append(num(674, 158, "2", color="#c36a2c"))
    parts.append(leader([(660, 164), (606, 210), (532, 242)]))
    parts.append(t(698, 152, "三个定位齿 = 三档", size=21, color="#3d3731", weight=700))
    parts.append(t(698, 181, "0.5 / 1.0 / 1.5 mm，指腹一拨就换档", size=15.5, color=MUTED, weight=500))

    parts.append(num(316, 248, "3", color="#c36a2c"))
    parts.append(leader([(332, 252), (376, 280), (430, 322)]))
    parts.append(t(186, 238, "滑鞋带着硅胶垫", size=20, color="#3d3731", weight=700, anchor="end"))
    parts.append(t(186, 265, "沿镜腿横向走三档", size=15.5, color=MUTED, weight=500, anchor="end"))

    parts.append(num(674, 470, "4", color="#c36a2c"))
    parts.append(leader([(660, 462), (630, 460), (602, 462)]))
    parts.append(t(698, 456, "过中心 + 摩擦自锁", size=21, color="#3d3731", weight=700))
    parts.append(t(698, 485, "不用螺纹也能停住；不会连续微调", size=15.5, color=MUTED, weight=500))

    # bottom note
    parts.append(t(48, 612, "结构示意：3 个定位齿与舌片刚度决定三档位置与保持力，需要实物验证蠕变和手感", size=16.5, color="#5f574e", weight=600))
    return wrap("\n".join(parts))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sketches = {
        "01_glabella_sketch.svg": sketch_01(),
        "02_occipital_halo_sketch.svg": sketch_02(),
        "03_ear_saddle_sketch.svg": sketch_03(),
        "04_air_bladder_sketch.svg": sketch_04(),
        "05_click_leaf_sketch.svg": sketch_05(),
    }
    for name, svg in sketches.items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print("wrote", OUT / name)


if __name__ == "__main__":
    main()
