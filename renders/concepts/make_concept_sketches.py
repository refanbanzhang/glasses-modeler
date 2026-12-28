"""Clear, flat concept sketches for the second round of nose-free glasses support ideas.

Five 1000x635 SVG diagrams under renders/concepts/.
Design rules:
  - no realistic faces, no textures, no wobble filters;
  - neutral grey head silhouette, black glasses, orange = new part, blue = air;
  - at most 3-4 large callouts per sketch.
These are illustrative diagrams, not engineering drawings.
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent
W, H = 1000, 635
FONT = "'Hiragino Sans GB','Heiti SC','Arial Unicode MS',sans-serif"

BG = "#f5f3ee"
INK = "#202124"
GREY_FILL = "#e7e2da"
GREY_DARK = "#d8d2c8"
GREY_STROKE = "#a9a095"
LINE_GREY = "#5b5650"
MUTED = "#6f6a62"
CARD = "#ffffff"
CARD_STROKE = "#d9d3c9"
ORANGE = "#e8792e"
ORANGE_DARK = "#8a4417"
RED = "#c94b39"
BLUE = "#2f8fbd"
BLUE_DARK = "#17475e"
GREEN = "#237a58"
GREEN_BG = "#e8f4ee"
GREEN_STROKE = "#b7d8c7"
BLUE_BG = "#e6f2f8"
BLUE_STROKE = "#b7d5e4"


def t(x, y, s, size=24, color=INK, weight=700, anchor="start", opacity=1.0,
      spacing=0, nl=None):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    lines = nl if nl else [s]
    if len(lines) == 1:
        return (f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" '
                f'font-weight="{weight}" fill="{color}" text-anchor="{anchor}" '
                f'opacity="{opacity}"{ls}>{escape(lines[0])}</text>')
    out = []
    for i, line in enumerate(lines):
        out.append(f'<text x="{x}" y="{y + i * size * 1.28}" font-family="{FONT}" '
                   f'font-size="{size}" font-weight="{weight}" fill="{color}" '
                   f'text-anchor="{anchor}" opacity="{opacity}"{ls}>{escape(line)}</text>')
    return "".join(out)


def wrap(body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<defs>
  <filter id="cardShadow" x="-10%" y="-20%" width="120%" height="150%">
    <feDropShadow dx="0" dy="3" stdDeviation="4" flood-color="#4a4035" flood-opacity="0.13"/>
  </filter>
  <linearGradient id="lens" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#d7eaf2" stop-opacity="0.66"/><stop offset="1" stop-color="#b4d3e0" stop-opacity="0.46"/>
  </linearGradient>
</defs>
<rect width="{W}" height="{H}" fill="{BG}"/>
{body}
</svg>
"""


def view_tag(x, y, label):
    w = 30 + len(label) * 21
    return (f'<rect x="{x}" y="{y}" width="{w}" height="38" rx="19" fill="{INK}"/>'
            + t(x + w / 2, y + 26, label, size=20, color="#ffffff", weight=700, anchor="middle"))


def stamp(x, y, w, h, label, fill=GREEN_BG, stroke=GREEN_STROKE, color=GREEN, fs=21):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>'
            + t(x + w / 2, y + h / 2 + fs * 0.36, label, size=fs, color=color, weight=700, anchor="middle"))


def edge_point(x, y, w, h, tx, ty):
    cx, cy = x + w / 2, y + h / 2
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    sx = (w / 2) / abs(dx) if dx else 1e9
    sy = (h / 2) / abs(dy) if dy else 1e9
    s = min(sx, sy)
    return cx + dx * s, cy + dy * s


def leader(edge, target, color=LINE_GREY, width=2.6, dashed=False, dot_color=None):
    ex, ey = edge
    tx, ty = target
    d = ' stroke-dasharray="8 7"' if dashed else ""
    out = (f'<line x1="{ex:.1f}" y1="{ey:.1f}" x2="{tx:.1f}" y2="{ty:.1f}" '
           f'stroke="{color}" stroke-width="{width}" stroke-linecap="round"{d}/>')
    c = dot_color or color
    out += f'<circle cx="{tx}" cy="{ty}" r="6" fill="{c}" stroke="#ffffff" stroke-width="2.5"/>'
    return out


def callout(x, y, w, h, num, title, target, accent=ORANGE, fs=24, sub=None,
            lines=None, leader_color=LINE_GREY, dashed=False, title_color=INK,
            badge_text=None):
    """White label card with numbered badge, optional sub-line, and leader to target."""
    tx, ty = target
    ex, ey = edge_point(x, y, w, h, tx, ty)
    out = leader((ex, ey), target, color=leader_color, dashed=dashed)
    out += f'<g filter="url(#cardShadow)"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{CARD}" stroke="{CARD_STROKE}" stroke-width="2"/></g>'
    out += f'<circle cx="{x + 29}" cy="{y + h / 2}" r="17" fill="{accent}"/>'
    bt = badge_text if badge_text is not None else str(num)
    out += t(x + 29, y + h / 2 + 7, bt, size=19, color="#ffffff", weight=800, anchor="middle")
    tx0 = x + 56
    if sub:
        out += t(tx0, y + h / 2 - 4, title, size=fs, color=title_color, weight=700)
        out += t(tx0, y + h / 2 + 22, sub, size=18, color=MUTED, weight=500)
    elif lines:
        out += t(tx0, y + h / 2 - 2, "", size=fs, color=title_color, weight=700,
                 nl=lines)
    else:
        out += t(tx0, y + h / 2 + fs * 0.36, title, size=fs, color=title_color, weight=700)
    return out


def strip(pts, color, width, opacity=1.0):
    p = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return (f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linecap="round" stroke-linejoin="round" opacity="{opacity}"/>')


# ---------------------------------------------------------------------------
# 01 眉间秋千
# ---------------------------------------------------------------------------
def sketch_01():
    p = []
    p.append(view_tag(34, 32, "正视图"))
    # ears behind head (neutral grey silhouette)
    p.append(f'<ellipse cx="334" cy="368" rx="22" ry="44" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    p.append(f'<ellipse cx="666" cy="368" rx="22" ry="44" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    # head
    p.append(f'<ellipse cx="500" cy="345" rx="150" ry="195" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    # minimal nose hint, moved down to leave a visible air gap under the bridge
    p.append(f'<path d="M500 392 C486 416 480 438 487 450 C494 459 506 459 513 450 C520 438 514 416 500 392 Z" fill="{GREY_DARK}"/>')
    # glasses
    p.append('<g>')
    p.append('<circle cx="405" cy="374" r="76" fill="url(#lens)"/>')
    p.append('<circle cx="595" cy="374" r="76" fill="url(#lens)"/>')
    p.append('<circle cx="405" cy="374" r="76" fill="none" stroke="#1f1f21" stroke-width="12"/>')
    p.append('<circle cx="595" cy="374" r="76" fill="none" stroke="#1f1f21" stroke-width="12"/>')
    p.append('<path d="M481 362 C488 334 512 334 519 362" fill="none" stroke="#1f1f21" stroke-width="11" stroke-linecap="round"/>')
    p.append('<path d="M322 362 L276 349" fill="none" stroke="#1f1f21" stroke-width="13" stroke-linecap="round"/>')
    p.append('<path d="M678 362 L724 349" fill="none" stroke="#1f1f21" stroke-width="13" stroke-linecap="round"/>')
    p.append('<rect x="318" y="352" width="22" height="18" rx="5" fill="#1f1f21"/>')
    p.append('<rect x="660" y="352" width="22" height="18" rx="5" fill="#1f1f21"/>')
    p.append('</g>')
    # cantilever: dark outline + orange core
    arm = "M500 338 C474 326 463 304 470 286 C478 266 494 257 500 260"
    p.append(f'<path d="{arm}" fill="none" stroke="{INK}" stroke-width="20" stroke-linecap="round"/>')
    p.append(f'<path d="{arm}" fill="none" stroke="{ORANGE}" stroke-width="12" stroke-linecap="round"/>')
    p.append(f'<circle cx="500" cy="338" r="10" fill="{INK}"/><circle cx="500" cy="338" r="4" fill="{ORANGE}"/>')
    # pad
    p.append(f'<rect x="446" y="238" width="108" height="40" rx="20" fill="{ORANGE}" stroke="{INK}" stroke-width="4"/>')
    p.append('<rect x="457" y="246" width="86" height="8" rx="4" fill="#ffd6b3" opacity="0.9"/>')
    # small pressing marks above pad
    p.append('<path d="M478 226 L478 214 M500 224 L500 210 M522 226 L522 214" stroke="#b35a21" stroke-width="4" stroke-linecap="round" opacity="0.8"/>')
    # callouts
    p.append(callout(34, 86, 264, 58, 1, "软垫顶住眉间", target=(446, 254)))
    p.append(callout(34, 160, 304, 58, 2, "弹簧臂从镜桥伸出", target=(463, 290)))
    p.append(callout(34, 468, 306, 58, 3, "镜腿只定位，不夹脸", target=(292, 352)))
    p.append(callout(592, 560, 372, 56, "!", "无鼻托：鼻梁和镜桥不接触", target=(503, 376),
                     accent=RED, fs=22, title_color=RED, leader_color=RED, dashed=True))
    return wrap("\n".join(p))


# ---------------------------------------------------------------------------
# 02 枕后悬浮带
# ---------------------------------------------------------------------------
def sketch_02():
    p = []
    p.append(view_tag(34, 32, "俯视图"))
    # nose (front) behind head top
    p.append(f'<ellipse cx="480" cy="180" rx="19" ry="25" fill="{GREY_DARK}" stroke="{GREY_STROKE}" stroke-width="3.5"/>')
    # ears
    p.append(f'<ellipse cx="338" cy="365" rx="15" ry="33" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    p.append(f'<ellipse cx="622" cy="365" rx="15" ry="33" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    # head
    p.append(f'<ellipse cx="480" cy="345" rx="134" ry="172" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    # glasses rims (top view)
    p.append('<g fill="none" stroke="#1f1f21" stroke-linecap="round">')
    p.append('<path d="M356 210 C360 174 390 154 422 156 C448 158 468 174 474 194" stroke-width="12"/>')
    p.append('<path d="M486 194 C492 174 512 158 538 156 C570 154 600 174 604 210" stroke-width="12"/>')
    p.append('<path d="M474 190 C478 180 482 180 486 190" stroke-width="10"/>')
    p.append('<path d="M356 210 C326 264 314 336 326 424 L341 470" stroke-width="13"/>')
    p.append('<path d="M604 210 C634 264 646 336 634 424 L619 470" stroke-width="13"/>')
    p.append('</g>')
    # temple-tip sleeves
    p.append('<rect x="329" y="458" width="25" height="46" rx="11" transform="rotate(9 341 481)" fill="#1f1f21"/>')
    p.append('<rect x="606" y="458" width="25" height="46" rx="11" transform="rotate(-9 619 481)" fill="#1f1f21"/>')
    # elastic band
    band = "M341 504 C356 562 412 586 480 586 C548 586 604 562 619 504"
    p.append(f'<path d="{band}" fill="none" stroke="{INK}" stroke-width="26" stroke-linecap="round"/>')
    p.append(f'<path d="{band}" fill="none" stroke="{ORANGE}" stroke-width="17" stroke-linecap="round"/>')
    # cord lock
    p.append(f'<rect x="443" y="564" width="74" height="42" rx="16" fill="{INK}" stroke="{BG}" stroke-width="3"/>')
    p.append(f'<rect x="456" y="577" width="48" height="7" rx="3.5" fill="{ORANGE}"/>')
    p.append(f'<rect x="474" y="603" width="12" height="22" rx="6" fill="{ORANGE}" stroke="{INK}" stroke-width="2.5"/>')
    # inward arrows near the sleeves
    p.append('<g fill="#c94b39">')
    p.append('<path d="M278 506 L302 506 L302 496 L320 510 L302 524 L302 514 L278 514 Z"/>')
    p.append('<path d="M682 506 L658 506 L658 496 L640 510 L658 524 L658 514 L682 514 Z"/>')
    p.append('</g>')
    # callouts
    p.append(callout(34, 86, 306, 58, 1, "弹力带接在镜腿尾端", target=(337, 486)))
    p.append(callout(676, 262, 260, 58, 2, "绕到后脑勺下方", target=(604, 562)))
    p.append(callout(676, 520, 298, 58, 3, "小扣一拉，整体收紧", target=(519, 586), fs=23))
    p.append(stamp(34, 546, 304, 52, "太阳穴不夹紧，靠头围套住"))
    return wrap("\n".join(p))


# ---------------------------------------------------------------------------
# 03 耳根鞍托
# ---------------------------------------------------------------------------
def sketch_03():
    p = []
    p.append(view_tag(34, 32, "侧视图"))
    # clean head silhouette facing left (neutral grey, no facial features)
    head = ("M470 78 C632 78 750 192 752 350 C754 480 700 562 630 602 L630 635 "
            "L468 635 C470 590 452 554 418 532 C376 505 338 480 310 446 "
            "C294 426 288 408 288 390 C258 386 240 366 242 342 C244 318 260 300 286 294 "
            "C278 274 282 252 296 236 C306 200 336 164 382 126 C410 102 440 84 470 78 Z")
    p.append(f'<path d="{head}" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    # ear
    ear = ("M586 308 C600 274 646 268 670 296 C694 324 692 374 674 410 "
           "C660 438 632 452 608 438 C592 428 590 408 600 394 C582 378 574 340 586 308 Z")
    p.append(f'<path d="{ear}" fill="{GREY_DARK}" stroke="#6f675e" stroke-width="4.5"/>')
    p.append('<path d="M602 318 C616 298 644 302 656 322 C666 340 660 364 650 382" fill="none" stroke="#6f675e" stroke-width="4.5" stroke-linecap="round"/>')
    p.append('<path d="M612 346 C624 334 640 340 642 356 C642 372 630 386 618 392" fill="none" stroke="#6f675e" stroke-width="4" stroke-linecap="round"/>')
    p.append('<path d="M602 414 C612 420 626 414 636 398" fill="none" stroke="#6f675e" stroke-width="4" stroke-linecap="round"/>')
    # glasses side view
    p.append('<ellipse cx="332" cy="316" rx="34" ry="72" fill="url(#lens)" stroke="#1f1f21" stroke-width="11"/>')
    p.append('<path d="M378 292 C436 294 494 300 550 308" fill="none" stroke="#1f1f21" stroke-width="13" stroke-linecap="round"/>')
    p.append('<rect x="354" y="283" width="28" height="18" rx="6" fill="#1f1f21"/>')
    # sleeve
    p.append('<rect x="520" y="286" width="62" height="30" rx="14" transform="rotate(7 551 301)" fill="#1f1f21"/>')
    # saddle back wing
    p.append(f'<path d="M640 292 C690 274 728 308 724 356 C720 406 694 448 654 464 C670 430 686 390 680 348 C676 322 660 304 640 292 Z" fill="{ORANGE}" stroke="{INK}" stroke-width="4"/>')
    p.append('<path d="M686 314 C701 330 705 354 701 376" fill="none" stroke="#ffd0a8" stroke-width="6" stroke-linecap="round" opacity="0.85"/>')
    # saddle top cradle over ear root
    p.append(f'<path d="M574 302 C590 270 632 258 658 280 C670 290 676 304 672 320 C650 300 620 298 598 314 Z" fill="{ORANGE}" stroke="{INK}" stroke-width="4"/>')
    p.append('<path d="M594 292 C612 276 638 276 654 290" fill="none" stroke="#ffd0a8" stroke-width="5" stroke-linecap="round" opacity="0.85"/>')
    # callouts
    p.append(callout(676, 86, 286, 58, 1, "软鞍座坐在耳根上", target=(630, 282)))
    p.append(callout(676, 156, 286, 58, 2, "后瓣绕过耳后挂住", target=(706, 378)))
    p.append(callout(34, 88, 294, 56, 3, "镜腿只连接，不夹脸", target=(474, 297), fs=23))
    p.append(stamp(34, 548, 254, 52, "✓ 正面几乎看不见"))
    return wrap("\n".join(p))


# ---------------------------------------------------------------------------
# 04 等压气囊
# ---------------------------------------------------------------------------
def sketch_04():
    p = []
    p.append(view_tag(34, 32, "俯视图"))
    # nose (front)
    p.append(f'<ellipse cx="445" cy="180" rx="19" ry="25" fill="{GREY_DARK}" stroke="{GREY_STROKE}" stroke-width="3.5"/>')
    # ears
    p.append(f'<ellipse cx="303" cy="365" rx="15" ry="33" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    p.append(f'<ellipse cx="587" cy="365" rx="15" ry="33" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    # head
    p.append(f'<ellipse cx="445" cy="345" rx="134" ry="176" fill="{GREY_FILL}" stroke="{GREY_STROKE}" stroke-width="4"/>')
    # glasses rims + temples
    p.append('<g fill="none" stroke="#1f1f21" stroke-linecap="round">')
    p.append('<path d="M321 212 C325 176 355 156 387 158 C413 160 433 176 439 196" stroke-width="12"/>')
    p.append('<path d="M451 196 C457 176 477 160 503 158 C535 156 565 176 569 212" stroke-width="12"/>')
    p.append('<path d="M439 192 Q445 182 451 192" stroke-width="10"/>')
    p.append('<path d="M321 212 C292 268 279 338 291 424 L307 478" stroke-width="13"/>')
    p.append('<path d="M569 212 C598 268 611 338 599 424 L583 478" stroke-width="13"/>')
    p.append('</g>')
    # bladders
    for bx in (292, 576):
        p.append(f'<rect x="{bx}" y="282" width="26" height="102" rx="13" fill="{BLUE}" stroke="{BLUE_DARK}" stroke-width="4"/>')
        p.append(f'<rect x="{bx + 6}" y="292" width="5" height="58" rx="2.5" fill="#9fd4ec" opacity="0.85"/>')
        p.append(f'<rect x="{bx + 5}" y="274" width="16" height="16" rx="6" fill="{BLUE}" stroke="{BLUE_DARK}" stroke-width="3"/>')
    # tubes: outline then core
    left_tube = "M305 274 C316 246 330 220 350 202 C374 180 408 156 438 150"
    right_tube = "M593 274 C582 246 568 220 548 202 C524 180 490 156 460 150"
    main_tube = "M446 150 C486 132 532 128 566 142 C604 158 626 236 628 326 C630 394 638 440 652 470"
    for d in (left_tube, right_tube, main_tube):
        p.append(f'<path d="{d}" fill="none" stroke="{BLUE_DARK}" stroke-width="9" stroke-linecap="round"/>')
    for d in (left_tube, right_tube, main_tube):
        p.append(f'<path d="{d}" fill="none" stroke="#8ccbe6" stroke-width="4.5" stroke-linecap="round"/>')
    p.append(f'<circle cx="446" cy="150" r="10" fill="{BLUE}" stroke="{BLUE_DARK}" stroke-width="3.5"/>')
    # bulb
    bulb = ("M646 478 C652 462 680 458 692 476 C702 492 692 508 702 528 "
            "C720 564 700 602 664 602 C628 602 606 568 628 532 C640 514 636 494 646 478 Z")
    p.append(f'<path d="{bulb}" fill="{ORANGE}" stroke="{INK}" stroke-width="4.5"/>')
    p.append('<path d="M636 540 C628 560 636 580 654 590" fill="none" stroke="#ffd0a8" stroke-width="6" stroke-linecap="round" opacity="0.85"/>')
    p.append(f'<rect x="643" y="456" width="30" height="24" rx="9" transform="rotate(-12 658 468)" fill="#ffffff" stroke="{INK}" stroke-width="3.5"/>')
    p.append(f'<circle cx="649" cy="468" r="5" fill="{RED}"/>')
    # callouts
    p.append(callout(34, 86, 260, 58, 1, "两侧气囊同时鼓", target=(306, 322)))
    p.append(callout(674, 86, 304, 58, 2, "一根细管沿镜框连通", target=(568, 146), fs=23))
    p.append(callout(670, 338, 306, 58, 3, "捏球充气，按阀放气", target=(680, 512), fs=23))
    p.append(stamp(34, 550, 252, 50, "两侧压力自动相等", fill=BLUE_BG, stroke=BLUE_STROKE, color="#1c5f82"))
    return wrap("\n".join(p))


# ---------------------------------------------------------------------------
# 05 三段咔哒舌
# ---------------------------------------------------------------------------
def sketch_05():
    p = []
    p.append(view_tag(34, 32, "局部剖视"))
    # temple bar
    p.append('<rect x="90" y="288" width="820" height="70" rx="12" fill="#dcd9d4" stroke="#8f8a83" stroke-width="4"/>')
    p.append('<path d="M106 302 L894 302" stroke="#f4f1ec" stroke-width="5" stroke-linecap="round" opacity="0.8"/>')
    p.append(t(856, 332, "镜腿", size=24, color="#6f6a62"))
    # clip frame
    p.append(f'<rect x="350" y="212" width="42" height="188" rx="16" fill="{INK}"/>')
    p.append(f'<rect x="608" y="212" width="42" height="188" rx="16" fill="{INK}"/>')
    p.append(f'<rect x="350" y="384" width="300" height="38" rx="15" fill="{INK}"/>')
    p.append(f'<rect x="350" y="184" width="300" height="42" rx="16" fill="{INK}"/>')
    # cutaway window
    p.append(f'<rect x="390" y="192" width="206" height="66" rx="10" fill="{BG}" stroke="#8f8a83" stroke-width="3"/>')
    # sliding shoe with 3 V notches (rack)
    rack = ("M424 424 L424 234 L450 234 L462 250 L474 234 L488 234 L500 250 "
            "L512 234 L526 234 L538 250 L550 234 L576 234 L576 424 Z")
    p.append(f'<path d="{rack}" fill="#fffdf8" stroke="#6f6a62" stroke-width="4" stroke-linejoin="round"/>')
    p.append('<rect x="460" y="322" width="80" height="9" rx="4.5" fill="#ded6c9"/>')
    p.append('<rect x="460" y="344" width="80" height="9" rx="4.5" fill="#ded6c9"/>')
    # orange flexure tongue + pawl in centre notch
    tongue = "M372 214 C402 201 436 204 462 222 C478 232 488 242 496 250"
    p.append(f'<path d="{tongue}" fill="none" stroke="{INK}" stroke-width="17" stroke-linecap="round"/>')
    p.append(f'<path d="{tongue}" fill="none" stroke="{ORANGE}" stroke-width="10" stroke-linecap="round"/>')
    p.append(f'<circle cx="372" cy="214" r="10" fill="{ORANGE}" stroke="{INK}" stroke-width="4"/>')
    p.append(f'<path d="M490 243 L507 250 L490 259 Z" fill="{ORANGE}" stroke="{INK}" stroke-width="3.5" stroke-linejoin="round"/>')
    # carriage neck + pad
    p.append('<rect x="476" y="418" width="48" height="16" rx="5" fill="#fffdf8" stroke="#6f6a62" stroke-width="3.5"/>')
    p.append('<rect x="402" y="430" width="196" height="46" rx="22" fill="#fbf7ef" stroke="#6f6a62" stroke-width="4"/>')
    p.append('<path d="M430 443 C462 437 538 437 570 443" fill="none" stroke="#ffffff" stroke-width="5" stroke-linecap="round"/>')
    # ghost pad positions
    for gy in (460, 492):
        p.append(f'<rect x="402" y="{gy}" width="196" height="46" rx="22" fill="none" stroke="{ORANGE}" stroke-width="3.5" stroke-dasharray="10 7"/>')
    # skin band
    p.append('<rect x="120" y="552" width="760" height="44" rx="8" fill="#efe9e0" stroke="#b5ada2" stroke-width="3"/>')
    p.append(t(862, 581, "太阳穴皮肤（示意）", size=20, color="#7b7369", anchor="end"))
    # travel arrow
    p.append(f'<path d="M322 432 L322 536" stroke="{ORANGE}" stroke-width="5" stroke-linecap="round"/>')
    p.append(f'<path d="M322 428 L313 444 L331 444 Z" fill="{ORANGE}"/>')
    p.append(f'<path d="M322 540 L313 524 L331 524 Z" fill="{ORANGE}"/>')
    # top press arrow + labels
    p.append(f'<path d="M516 62 L516 170" stroke="{ORANGE}" stroke-width="8" stroke-linecap="round"/>')
    p.append(f'<path d="M516 182 L500 158 L532 158 Z" fill="{ORANGE}"/>')
    p.append(t(540, 92, "手指往下拨", size=24))
    p.append(t(540, 120, "咔哒一声就到位", size=18, color=MUTED, weight=500))
    # callouts
    p.append(callout(34, 86, 300, 58, 1, "弹性舌片和夹体一体", target=(402, 206)))
    p.append(callout(686, 92, 278, 58, 2, "三个齿 = 三档定位", target=(540, 240), fs=23))
    p.append(callout(690, 418, 270, 54, 3, "滑鞋带着软垫走", target=(602, 466), fs=23))
    p.append(stamp(690, 484, 270, 46, "✓ 无金属 · 每侧 2 个零件", fs=19))
    # plain two-line tag for the three preload positions (no badge, no duplicate number)
    p.append('<g filter="url(#cardShadow)"><rect x="34" y="450" width="258" height="64" rx="14" fill="#ffffff" stroke="#d9d3c9" stroke-width="2"/></g>')
    p.append(t(52, 478, "三档预紧", size=22, color="#b35a21"))
    p.append(t(52, 503, "0.5 / 1.0 / 1.5 mm", size=19, color=INK))
    return wrap("\n".join(p))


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
