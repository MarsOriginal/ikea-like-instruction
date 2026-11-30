#!/usr/bin/env python3
"""Build an A4 visual work instruction (self-contained HTML) from instruction.json.

Usage:
    python build.py <instruction.json> [--out <dir>]

Writes <out>/<doc-number>.html and <out>/build-report.txt.
Exit code 1 if the report has errors (the HTML is still written for inspection).
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import math
import mimetypes
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

SKILL_DIR = Path(__file__).resolve().parent.parent
TEMPLATE = SKILL_DIR / "assets" / "template.html"
SYMBOLS = {"drill", "driver", "caulk-gun", "tape", "knife", "wrench", "hand", "screw", "two-person", "person",
           "kettle", "timer", "fork", "scissors", "hammer"}
MAX_TITLE = 60
MAX_TEXT = 200
PARTS_PER_SHEET = 9


def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def num(v) -> str:
    """Format a coordinate compactly."""
    return f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.infos: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    def info(self, msg: str) -> None:
        self.infos.append(msg)

    def text(self) -> str:
        lines = [f"ERRORS ({len(self.errors)})"] + [f"  - {e}" for e in self.errors]
        lines += [f"WARNINGS ({len(self.warnings)})"] + [f"  - {w}" for w in self.warnings]
        lines += [f"INFO ({len(self.infos)})"] + [f"  - {i}" for i in self.infos]
        return "\n".join(lines)


# --------------------------------------------------------------------------- images

def image_size(path: Path) -> tuple[float, float]:
    if path.suffix.lower() == ".svg":
        text = path.read_text(encoding="utf-8", errors="replace")
        m = re.search(r'viewBox\s*=\s*"([^"]+)"', text)
        if m:
            parts = [float(p) for p in re.split(r"[\s,]+", m.group(1).strip())]
            return parts[2], parts[3]
        w = re.search(r'\bwidth\s*=\s*"([\d.]+)', text)
        h = re.search(r'\bheight\s*=\s*"([\d.]+)', text)
        if w and h:
            return float(w.group(1)), float(h.group(1))
        raise ValueError(f"{path.name}: SVG has no viewBox or width/height")
    from PIL import Image  # imported lazily so SVG-only builds work without Pillow

    with Image.open(path) as im:
        return float(im.width), float(im.height)


_uri_cache: dict[Path, str] = {}


def data_uri(path: Path) -> str:
    if path not in _uri_cache:
        mime = "image/svg+xml" if path.suffix.lower() == ".svg" else (mimetypes.guess_type(path.name)[0] or "image/png")
        _uri_cache[path] = f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")
    return _uri_cache[path]


# --------------------------------------------------------------------------- build context

class Ctx:
    def __init__(self, data: dict, base: Path, rep: Report) -> None:
        self.data = data
        self.base = base
        self.rep = rep
        self.doc = data.get("doc", {})
        self.guide = data.get("profile", "work") == "guide"
        self.lang = self.doc.get("lang") or "en"
        self.mode = self.doc.get("mode", "photo")
        self.parts = {p.get("item"): p for p in data.get("parts", [])}
        self.tools = {t.get("id"): t for t in data.get("tools", [])}
        self.auto_open: list[dict] = []
        self.uid = 0
        self.figures: list[str] = []

    def next_id(self, prefix: str) -> str:
        self.uid += 1
        return f"{prefix}{self.uid}"

    def path(self, rel: str) -> Path:
        return (self.base / rel).resolve()

    def label(self, english: str) -> str:
        """Interface label in English, or the document's own translation from `doc.labels`."""
        return (self.doc.get("labels") or {}).get(english, english)


# --------------------------------------------------------------------------- overlays

def pts(points) -> str:
    return " ".join(f"{num(float(x))},{num(float(y))}" for x, y in points)


def render_overlays(ovs: list, u: float, img_id: str, where: str, ctx: Ctx) -> str:
    sw = 2.6 * u
    br = 13 * u
    fs = 15 * u
    out: list[str] = []
    halo = f'stroke="#fff" stroke-width="{num(5 * u)}" stroke-linejoin="round" paint-order="stroke"'
    for i, ov in enumerate(ovs or []):
        t = ov.get("t")
        tag = f"{where} overlay #{i + 1} ({t})"
        try:
            if t == "balloon":
                n = ov["n"]
                if n not in ctx.parts:
                    ctx.rep.error(f"{tag}: item {n} is not in the parts list")
                x, y = ov["at"]
                if ov.get("to"):
                    tx, ty = ov["to"]
                    d = math.hypot(tx - x, ty - y) or 1
                    sx, sy = x + (tx - x) / d * br, y + (ty - y) / d * br
                    out.append(f'<path d="M{num(sx)} {num(sy)} L{num(tx)} {num(ty)}" stroke="#fff" stroke-width="{num(4 * u)}" fill="none"/>')
                    out.append(f'<path d="M{num(sx)} {num(sy)} L{num(tx)} {num(ty)}" stroke="#111" stroke-width="{num(1.5 * u)}" fill="none"/>')
                    out.append(f'<circle cx="{num(tx)}" cy="{num(ty)}" r="{num(2.6 * u)}" fill="#111" stroke="#fff" stroke-width="{num(1 * u)}"/>')
                out.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(br)}" fill="#fff" stroke="#111" stroke-width="{num(sw)}"/>')
                out.append(f'<text x="{num(x)}" y="{num(y + fs * 0.36)}" font-size="{num(fs)}" font-weight="800" text-anchor="middle">{esc(n)}</text>')
            elif t == "arrow":
                (x1, y1), (x2, y2) = ov["from"], ov["to"]
                bend = float(ov.get("bend", 0))
                if bend:
                    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                    dx, dy = x2 - x1, y2 - y1
                    cx, cy = mx - dy * bend / 2, my + dx * bend / 2
                    d = f"M{num(x1)} {num(y1)} Q{num(cx)} {num(cy)} {num(x2)} {num(y2)}"
                else:
                    d = f"M{num(x1)} {num(y1)} L{num(x2)} {num(y2)}"
                dash = f' stroke-dasharray="{num(7 * u)} {num(6 * u)}"' if ov.get("dash") else ""
                out.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{num(sw * 1.3 + 4 * u)}" stroke-linecap="round"/>')
                out.append(f'<path d="{d}" fill="none" stroke="#111" stroke-width="{num(sw * 1.3)}" stroke-linecap="round" marker-end="url(#ah)"{dash}/>')
            elif t == "rotate":
                x, y = ov["at"]
                r = float(ov["r"])
                cw = ov.get("dir", "cw") == "cw"
                a0, a1 = (math.radians(200), math.radians(-60)) if cw else (math.radians(-20), math.radians(240))
                sx, sy = x + r * math.cos(a0), y + r * math.sin(a0)
                ex, ey = x + r * math.cos(a1), y + r * math.sin(a1)
                d = f"M{num(sx)} {num(sy)} A{num(r)} {num(r)} 0 1 {1 if cw else 0} {num(ex)} {num(ey)}"
                out.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{num(sw * 1.3 + 4 * u)}"/>')
                out.append(f'<path d="{d}" fill="none" stroke="#111" stroke-width="{num(sw * 1.3)}" marker-end="url(#ah)"/>')
            elif t == "zoom":
                x, y, r = (float(v) for v in ov["from"])
                X, Y, R = (float(v) for v in ov["at"])
                s = R / r
                d = math.hypot(X - x, Y - y) or 1
                ux, uy = (X - x) / d, (Y - y) / d
                cid = ctx.next_id("clip")
                out.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="none" stroke="#fff" stroke-width="{num(4 * u)}"/>')
                out.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="none" stroke="#111" stroke-width="{num(1.8 * u)}"/>')
                out.append(f'<path d="M{num(x + ux * r)} {num(y + uy * r)} L{num(X - ux * R)} {num(Y - uy * R)}" stroke="#111" stroke-width="{num(1.8 * u)}"/>')
                out.append(f'<clipPath id="{cid}"><circle cx="{num(X)}" cy="{num(Y)}" r="{num(R)}"/></clipPath>')
                out.append(f'<circle cx="{num(X)}" cy="{num(Y)}" r="{num(R)}" fill="#fff"/>')
                out.append(f'<g clip-path="url(#{cid})"><use href="#{img_id}" transform="translate({num(X - x * s)} {num(Y - y * s)}) scale({num(s)})"/></g>')
                out.append(f'<circle cx="{num(X)}" cy="{num(Y)}" r="{num(R)}" fill="none" stroke="#111" stroke-width="{num(sw * 1.2)}"/>')
            elif t == "box":
                x, y, w, h = ov["rect"]
                out.append(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{num(4 * u)}" fill="none" stroke="#fff" stroke-width="{num(sw + 3 * u)}"/>')
                out.append(f'<rect x="{num(x)}" y="{num(y)}" width="{num(w)}" height="{num(h)}" rx="{num(4 * u)}" fill="none" stroke="#111" stroke-width="{num(sw)}" stroke-dasharray="{num(8 * u)} {num(6 * u)}"/>')
            elif t == "circle":
                x, y = ov["at"]
                r = float(ov["r"])
                dash = f' stroke-dasharray="{num(7 * u)} {num(5 * u)}"' if ov.get("dash") else ""
                out.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="none" stroke="#fff" stroke-width="{num(sw + 3 * u)}"/>')
                out.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(r)}" fill="none" stroke="#111" stroke-width="{num(sw)}"{dash}/>')
            elif t == "count":
                x, y = ov["at"]
                out.append(f'<text x="{num(x)}" y="{num(y)}" font-size="{num(fs * 1.35)}" font-weight="800" {halo}>{esc(ov["text"])}</text>')
            elif t == "label":
                x, y = ov["at"]
                anchor = ov.get("anchor", "start")
                out.append(f'<text x="{num(x)}" y="{num(y)}" font-size="{num(fs)}" font-weight="700" text-anchor="{anchor}" {halo}>{esc(ov["text"])}</text>')
            elif t == "bead":
                p = ov["points"]
                d = "M" + " L".join(f"{num(float(a))} {num(float(b))}" for a, b in p) + (" Z" if ov.get("closed") else "")
                out.append(f'<path d="{d}" fill="none" stroke="#111" stroke-width="{num(9 * u)}" stroke-linejoin="round" stroke-linecap="round"/>')
                out.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{num(4 * u)}" stroke-linejoin="round" stroke-linecap="round"/>')
            elif t == "line":
                dash = f' stroke-dasharray="{num(7 * u)} {num(6 * u)}"' if ov.get("dash") else ""
                out.append(f'<polyline points="{pts(ov["points"])}" fill="none" stroke="#fff" stroke-width="{num(sw + 3 * u)}" stroke-linejoin="round"/>')
                out.append(f'<polyline points="{pts(ov["points"])}" fill="none" stroke="#111" stroke-width="{num(sw)}" stroke-linejoin="round"{dash}/>')
            elif t == "mark":
                x, y = ov["at"]
                sym = "✓" if ov.get("ok", True) else "✕"
                out.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="{num(br * 1.15)}" fill="#fff" stroke="#111" stroke-width="{num(sw)}"/>')
                out.append(f'<text x="{num(x)}" y="{num(y + fs * 0.42)}" font-size="{num(fs * 1.25)}" font-weight="800" text-anchor="middle">{sym}</text>')
            elif t == "cross":
                x, y, w, h = ov["rect"]
                for d in (f"M{num(x)} {num(y)} L{num(x + w)} {num(y + h)}", f"M{num(x + w)} {num(y)} L{num(x)} {num(y + h)}"):
                    out.append(f'<path d="{d}" stroke="#fff" stroke-width="{num(sw * 1.8 + 4 * u)}" stroke-linecap="round"/>')
                    out.append(f'<path d="{d}" stroke="#111" stroke-width="{num(sw * 1.8)}" stroke-linecap="round"/>')
            elif t == "svg":
                out.append(ov["markup"])
            else:
                ctx.rep.error(f"{tag}: unknown overlay type")
        except (KeyError, TypeError, ValueError) as exc:
            ctx.rep.error(f"{tag}: malformed ({exc})")
    return "\n".join(out)


# --------------------------------------------------------------------------- figures

def render_figure(fig: dict | None, where: str, ctx: Ctx, free: bool = False) -> str:
    if not fig:
        ctx.rep.error(f"{where}: missing figure")
        return '<div class="fig"><span class="sub">NO FIGURE</span></div>'
    src = fig.get("src")
    path = ctx.path(src) if src else None
    if not path or not path.exists():
        ctx.rep.error(f"{where}: figure file not found: {src}")
        return f'<div class="fig"><span class="sub">MISSING: {esc(src)}</span></div>'
    kind = fig.get("kind", ctx.mode)
    if kind == "photo":
        log = Path(str(path) + ".edit.json")
        if fig.get("unedited"):
            ctx.rep.info(f"{where}: photo used unedited: {src}")
        elif not log.exists():
            ctx.rep.error(f"{where}: photo {src} has no edit log ({log.name}). Run prep_photo.py or set \"unedited\": true.")
        else:
            ctx.rep.info(f"{where}: photo {src} (edit log present)")
    elif kind == "illustration":
        geo = fig.get("geometry")
        if geo not in ("cad", "measured", "estimated"):
            ctx.rep.error(f"{where}: illustration needs \"geometry\": cad | measured | estimated")
        elif geo == "estimated":
            ctx.auto_open.append({"text": f"Figure geometry is estimated, not measured ({where}). Provide dimensions or CAD and redraw.", "source": src, "auto": True})
        if path.suffix.lower() not in (".svg", ".png"):
            ctx.rep.warn(f"{where}: illustration source is {path.suffix} — expected .svg or .png line work")
    elif kind == "schematic" and not ctx.guide:
        ctx.rep.error(f"{where}: schematic figures require the guide profile")
    elif kind != "schematic":
        ctx.rep.error(f"{where}: unknown figure kind {kind!r}")
    try:
        W, H = image_size(path)
    except Exception as exc:  # noqa: BLE001
        ctx.rep.error(f"{where}: cannot read image size: {exc}")
        return '<div class="fig"></div>'
    vx, vy, vw, vh = fig.get("crop") or (0, 0, W, H)
    u = max(vw / 700.0, vh / 560.0)
    img_id = ctx.next_id("img")
    ov = render_overlays(fig.get("overlays", []), u, img_id, where, ctx)
    origin = f" ({fig['source']})" if fig.get("source") else ""
    ctx.figures.append(f"{where}: {src}{origin}")
    label = esc(fig.get("alt") or fig.get("caption") or where)
    svg = (
        f'<svg viewBox="{num(float(vx))} {num(float(vy))} {num(float(vw))} {num(float(vh))}" preserveAspectRatio="xMidYMid meet" role="img" aria-label="{label}">'
        f'<defs><image id="{img_id}" href="{data_uri(path)}" x="0" y="0" width="{num(W)}" height="{num(H)}" preserveAspectRatio="none"/></defs>'
        f'<use href="#{img_id}"/>{ov}</svg>'
    )
    cap = f'<div class="cap">{esc(fig["caption"])}</div>' if fig.get("caption") else ""
    # the frame takes the figure's aspect ratio so it hugs the picture instead of letterboxing it
    return f'<div class="fig{" free" if free else ""}" style="--ar:{num(float(vw))}/{num(float(vh))}">{svg}</div>{cap}'


def picture(item: dict, ctx: Ctx, where: str, cls: str = "") -> str:
    """Small picture of a part/tool: image file or built-in symbol."""
    if item.get("image"):
        p = ctx.path(item["image"])
        if p.exists():
            return f'<img class="{cls}" src="{data_uri(p)}" alt="{esc(item.get("name", ""))}">'
        ctx.rep.error(f"{where}: image not found: {item['image']}")
    sym = item.get("symbol")
    if sym:
        if sym not in SYMBOLS:
            ctx.rep.error(f"{where}: unknown symbol {sym!r}")
        return f'<svg class="sym {cls}" viewBox="0 0 100 70"><use href="#sym-{esc(sym)}" width="100" height="70"/></svg>'
    return ""


def ball(n) -> str:
    return f'<span class="ball">{esc(n)}</span>'


# --------------------------------------------------------------------------- sheets

def sheet(inner: str, cls: str = "") -> dict:
    return {"html": inner, "cls": cls}


def cover_sheet(ctx: Ctx, status: str, fig: str) -> dict:
    d = ctx.doc
    name = d.get("name") or str(d.get("title", "")).upper()
    tr = ctx.label
    models = " · ".join(d.get("models", []))
    badges = "".join(f'<span class="badge">{esc(b)}</span>' for b in d.get("badges", []))
    heading = f'<header><h1 class="name">{esc(name)}</h1>'
    if name.casefold() != str(d.get("title", "")).casefold():
        heading += f'<div class="title">{esc(d["title"])}</div>'
    if d.get("subtitle"):
        heading += f'<p class="intro">{esc(d["subtitle"])}</p>'
    heading += "</header>"
    if badges:
        badges = f'<div class="badges">{badges}</div>'

    if ctx.guide:
        facts = []
        for fact in d.get("facts", []):
            if not isinstance(fact, dict) or not fact.get("label") or fact.get("value") in (None, ""):
                ctx.rep.error("doc.facts entries need a label and value")
                continue
            facts.append(f'<div><dt>{esc(fact["label"])}</dt><dd>{esc(fact["value"])}</dd></div>')
        rail = f'<dl class="facts">{"".join(facts)}</dl>' if facts else ""
        prep = ""
        if d.get("preparation"):
            prep = (f'<div class="prep"><strong>{tr("Have ready")}</strong>'
                    f'<span>{esc(d["preparation"])}</span></div>')
        if not fig:
            links = (f'<li><a href="#step-{n}">{esc(st.get("title"))}</a></li>'
                     for n, st in enumerate(ctx.data.get("steps", []), 1))
            fig = f'<ol class="contents">{"".join(links)}</ol>'
        return sheet(f'{heading}{badges}{fig}<div class="cover-base">{rail}{prep}</div>', "cover")

    rows = [
        (tr("Document no."), d.get("number")), (tr("Revision"), d.get("revision")),
        (tr("Date"), d.get("date")), (tr("Models"), models),
        (tr("Figures"), tr("Photographs") if ctx.mode == "photo" else tr("Technical illustrations")),
        (tr("Source"), d.get("source")), (tr("Status"), status),
    ]
    if d.get("company"):
        rows.insert(0, (tr("Company"), d["company"]))
    table = "".join(f'<tr><th scope="row">{esc(k)}</th><td>{esc(v)}</td></tr>' for k, v in rows if v)
    return sheet(f'{heading}{fig}{badges}<table class="doc">{table}</table>', "cover")


def part_card(p: dict, ctx: Ctx) -> str:
    where = f"part {p.get('item')}"
    pic = picture(p, ctx, where)
    pn = p.get("part_no")
    # Hardware-sheet layout: the part number runs vertically beside the picture, the count sits under it.
    pn_html = f'<span class="pno" title="{ctx.label("Part no.")}">{esc(pn)}</span>' if pn else ""
    torque = f'<div class="meta">{ctx.label("Torque")} <b>{esc(p["torque"])}</b></div>' if p.get("torque") else ""
    note = f'<div class="meta">{esc(p["note"])}</div>' if p.get("note") else ""
    qty = p.get("qty", "")
    qty_txt = f"{qty}×" if isinstance(qty, (int, float)) else esc(qty)
    return (
        f'<div class="part"><div class="pic">{pic}{pn_html}</div>'
        f'<div class="qty">{qty_txt}</div>'
        f'<div class="nm">{ball(p.get("item"))}<span>{esc(p.get("name"))}</span></div>'
        f'{torque}{note}</div>'
    )


def parts_sheets(ctx: Ctx) -> list[dict]:
    parts = ctx.data.get("parts", [])
    tools = ctx.data.get("tools", [])
    if not parts and not tools:
        return []
    chunks = [parts[i:i + PARTS_PER_SHEET] for i in range(0, len(parts), PARTS_PER_SHEET)]
    out = []
    part_title = ctx.label("Materials") if ctx.guide else ctx.label("Parts")
    tool_title = ctx.label("Equipment") if ctx.guide else ctx.label("Tools")
    for ci, chunk in enumerate(chunks):
        head = part_title + (f" ({ci + 1}/{len(chunks)})" if len(chunks) > 1 else "")
        inner = f'<h2 class="page">{head}</h2>'
        inner += '<div class="parts">' + "".join(part_card(p, ctx) for p in chunk) + "</div>"
        out.append(sheet(inner))
    # Reserve room on the last material sheet according to its occupied grid rows.
    capacity = (4 - math.ceil(len(chunks[-1]) / 3)) * 4 if chunks else 0
    offset = 0
    while offset < len(tools):
        on_material_sheet = offset == 0 and capacity > 0
        group = tools[offset:offset + (capacity if on_material_sheet else 20)]
        cards = []
        for tool in group:
            spec = f'<div>{esc(tool["spec"])}</div>' if tool.get("spec") else ""
            cards.append(f'<div class="tool">{picture(tool, ctx, "tool " + str(tool.get("id")))}'
                         f'<b>{esc(tool.get("name"))}</b>{spec}</div>')
        block = f'<h2 class="page">{tool_title}</h2><div class="tools">{"".join(cards)}</div>'
        if on_material_sheet:
            out[-1]["html"] += block
        else:
            out.append(sheet(block))
        offset += len(group)
    return out


# --------------------------------------------------------------------------- "before you start" scenes
# Original line drawings built from one figure so every scene shares the same hand.

INK = "#111"


def tube(d: str, w: float = 7.0) -> str:
    """An outlined limb or rod: dark stroke with a white core."""
    return (f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{w + 2.8}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')


def person(x: float, g: float, arms: tuple[str, str], mood: str = "smile", s: float = 1.0, lean: float = 0) -> str:
    """A standing figure with its feet on y=g. Arm paths are relative to the hips (0,0 = between the feet)."""
    face = {"smile": "M-5 -93 Q0 -88 5 -93", "frown": "M-5 -89 Q0 -94 5 -89", "flat": "M-4 -91 H4"}[mood]
    body = (
        tube("M-6 -44 L-8 -2", 8) + tube("M6 -44 L8 -2", 8)
        + f'<path d="M-15 -70 Q-15 -80 -7 -80 H7 Q15 -80 15 -70 L13 -40 H-13 Z" fill="#fff" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>'
        + tube(arms[0], 6.5) + tube(arms[1], 6.5)
        + f'<circle cx="0" cy="-96" r="12.5" fill="#fff" stroke="{INK}" stroke-width="2.4"/>'
        + f'<path d="{face}" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>'
    )
    return f'<g transform="translate({x} {g}) rotate({lean}) scale({s})">{body}</g>'


def flatpack(x: float, y: float, w: float, h: float, t: float = 7) -> str:
    """A flat-pack panel lying on the floor, drawn as a slab in oblique view."""
    sk = h * 0.55
    top = f"M{x} {y} L{x + w} {y} L{x + w - sk} {y + h} L{x - sk} {y + h} Z"
    front = f"M{x - sk} {y + h} L{x + w - sk} {y + h} L{x + w - sk} {y + h + t} L{x - sk} {y + h + t} Z"
    side = f"M{x + w} {y} L{x + w} {y + t} L{x + w - sk} {y + h + t} L{x + w - sk} {y + h} Z"
    return "".join(f'<path d="{d}" fill="#fff" stroke="{INK}" stroke-width="2.2" stroke-linejoin="round"/>' for d in (front, side, top))


def rug(x: float, y: float, w: float, h: float) -> str:
    sk = h * 0.55
    out = [f'<path d="M{x} {y} L{x + w} {y} L{x + w - sk} {y + h} L{x - sk} {y + h} Z" fill="#fff" stroke="{INK}" stroke-width="2"/>']
    for k in range(1, 12):  # woven texture
        fx = x + w * k / 12
        out.append(f'<path d="M{fx:.1f} {y} L{fx - sk:.1f} {y + h}" stroke="{INK}" stroke-width=".7" opacity=".55"/>')
    for k in range(0, 23):  # fringe on the short edges
        fx = x - sk + w * k / 22
        out.append(f'<path d="M{fx:.1f} {y + h} l-2 6" stroke="{INK}" stroke-width="1"/>')
        out.append(f'<path d="M{x + w * k / 22:.1f} {y} l2 -6" stroke="{INK}" stroke-width="1"/>')
    return "".join(out)


ARMS_DOWN = ("M-13 -74 L-17 -42", "M13 -74 L17 -42")


def scene(name: str) -> str:
    g = 132
    if name == "point":
        inner = person(60, g, ("M-13 -74 L-17 -42", "M13 -74 L44 -96"), "smile")
    elif name == "alone":
        inner = (person(88, g, ("M-13 -74 L-40 -58", "M13 -74 L-20 -50"), "frown", lean=-8)
                 + '<g transform="rotate(-14 110 80)"><rect x="-6" y="74" width="190" height="16" rx="1.5" fill="#fff" stroke="#111" stroke-width="2.4"/></g>'
                 + '<path d="M60 26 q-4 7 0 9 q4 -2 0 -9 M72 18 q-3 6 0 8 q3 -2 0 -8" fill="#fff" stroke="#111" stroke-width="1.6"/>')
    elif name == "two":
        inner = (person(42, g, ("M-13 -74 L-4 -62", "M13 -74 L26 -60"), "smile")
                 + person(178, g, ("M-13 -74 L-26 -60", "M13 -74 L4 -62"), "smile")
                 + '<rect x="34" y="56" width="152" height="15" rx="1.5" fill="#fff" stroke="#111" stroke-width="2.4"/>')
    elif name == "floor":
        inner = (f'<path d="M6 {g} H214" stroke="#111" stroke-width="2"/>'
                 + flatpack(70, 96, 120, 18) + flatpack(78, 86, 104, 14)
                 + '<path d="M58 124 l6 -5 l4 6 l6 -6 l4 6 M150 125 l6 -5 l4 6 l6 -6" fill="none" stroke="#111" stroke-width="1.8" stroke-linejoin="round"/>')
    elif name == "rug":
        inner = rug(52, 98, 160, 26) + flatpack(78, 92, 116, 16) + flatpack(86, 82, 100, 13)
    elif name == "confused":
        inner = (person(70, g, ("M-13 -74 L4 -58", "M13 -74 L22 -58"), "frown")
                 + '<rect x="66" y="66" width="34" height="26" rx="1" fill="#fff" stroke="#111" stroke-width="2.2" transform="rotate(-8 83 79)"/>'
                 + '<circle cx="130" cy="30" r="15" fill="#fff" stroke="#111" stroke-width="2.2"/><text x="130" y="38" font-size="22" font-weight="800" text-anchor="middle">?</text>'
                 + '<circle cx="104" cy="44" r="3" fill="#fff" stroke="#111" stroke-width="1.6"/><circle cx="112" cy="36" r="2" fill="#111"/>')
    elif name == "phone":
        inner = (person(70, g, ("M-13 -74 L-17 -42", "M13 -74 L18 -100"), "smile")
                 + '<path d="M84 26 q10 -6 12 4 l-4 4 q-4 -4 -8 -1 Z" fill="#111"/>'
                 + '<path d="M104 26 q8 8 0 16 M112 20 q13 14 0 28" fill="none" stroke="#111" stroke-width="2" stroke-linecap="round"/>')
    else:
        raise ValueError(name)
    return f'<svg viewBox="0 0 220 140" role="img" aria-label="{esc(name)}">{inner}</svg>'


def before_sheet(ctx: Ctx) -> list[dict]:
    """The 'before you start' page: tools, helpers, a soft surface and where to get help."""
    b = ctx.data.get("before")
    if not b:
        return []
    tr = ctx.label
    panels = []
    tools = b.get("tools") or []
    for t in tools:
        if t not in SYMBOLS:
            ctx.rep.error(f"before.tools: unknown symbol {t!r}")
    if tools:
        icons = "".join(f'<svg class="sym" viewBox="0 0 100 70"><use href="#sym-{esc(t)}" width="100" height="70"/></svg>' for t in tools if t in SYMBOLS)
        panels.append(f'<div class="bpanel"><div class="half">{scene("point")}</div><div class="toolbox" aria-label="{tr("Tools")}">{icons}</div></div>')
    people = b.get("people")
    if people == 2:
        panels.append(f'<div class="bpanel"><div class="half x">{scene("alone")}</div><div class="half">{scene("two")}</div></div>')
    elif people == 1 and b.get("people_note"):
        panels.append(f'<div class="bpanel"><div class="half">{scene("point")}</div><p class="bnote">{esc(b["people_note"])}</p></div>')
    if b.get("surface"):
        panels.append(f'<div class="bpanel"><div class="half x">{scene("floor")}</div><div class="half">{scene("rug")}</div></div>')
    if b.get("help"):
        panels.append(f'<div class="bpanel"><div class="half">{scene("confused")}</div>'
                      f'<div class="half help">{scene("phone")}<p class="bnote">{esc(b["help"])}</p></div></div>')
    if not panels:
        return []
    return [sheet(f'<div class="before">{"".join(panels)}</div>', "before-sheet")]


def render_inset(inset: dict, where: str, ctx: Ctx) -> str:
    """Use a separate, sourced sketch for an action the main photo cannot show."""
    if not isinstance(inset, dict) or not all(isinstance(inset.get(k), str) and inset[k].strip()
                                              for k in ("src", "caption", "source")):
        ctx.rep.error(f"{where}: inset requires src, caption and source")
        return ""
    path = ctx.path(inset["src"])
    if not path.is_file() or path.suffix.lower() != ".svg":
        ctx.rep.error(f"{where}: inset must be a local SVG file: {inset['src']}")
        return ""
    try:
        root = ET.parse(path).getroot()
        if root.tag != "{http://www.w3.org/2000/svg}svg" or not root.get("viewBox"):
            raise ValueError("expected SVG with a viewBox")
    except (ET.ParseError, ValueError) as exc:
        ctx.rep.error(f"{where}: invalid inset {inset['src']}: {exc}")
        return ""
    ctx.rep.info(f"{where}: inset {inset['src']} based on {inset['source']}")
    caption = esc(inset["caption"])
    return (f'<figure class="inset"><img src="{data_uri(path)}" alt="{caption}">'
            f'<figcaption>{caption}</figcaption></figure>')


def step_html(n: int, st: dict, ctx: Ctx) -> str:
    where = f"step {n}"
    title = st.get("title", "")
    if not title:
        ctx.rep.error(f"{where}: missing title")
    elif len(title) > MAX_TITLE:
        ctx.rep.warn(f"{where}: title is {len(title)} characters (max {MAX_TITLE})")
    source = st.get("source")
    if source:
        ctx.rep.info(f"{where} source: {source}")
    elif not ctx.guide:
        ctx.rep.error(f"{where}: missing source reference")
    if len(st.get("text", "")) > MAX_TEXT:
        ctx.rep.warn(f"{where}: text is {len(st['text'])} characters (max {MAX_TEXT}) — split the step or move detail to a note")

    chips = []
    for use in st.get("uses", []):
        item = use.get("item")
        p = ctx.parts.get(item)
        if not p:
            ctx.rep.error(f"{where}: uses item {item}, which is not in the parts list")
            continue
        q = use.get("qty", "")
        torque = f' · <span class="spec">{esc(p["torque"])}</span>' if p.get("torque") else ""
        chips.append(f'<span class="chip">{ball(item)}<span class="q">{esc(q)}{"×" if isinstance(q, (int, float)) else ""}</span>'
                     f'{picture(p, ctx, where)}<span>{esc(p.get("name"))}{torque}</span></span>')
    for tid in st.get("tools", []):
        t = ctx.tools.get(tid)
        if not t:
            ctx.rep.error(f"{where}: tool {tid!r} is not in the tools list")
            continue
        spec = f' <span class="spec">{esc(t["spec"])}</span>' if t.get("spec") else ""
        chips.append(f'<span class="chip">{picture(t, ctx, where)}<span>{esc(t.get("name"))}{spec}</span></span>')
    strip = f'<div class="strip">{"".join(chips)}</div>' if chips else ""

    lis = []
    for w in st.get("warnings", []):
        lis.append(f'<div class="li warn"><span class="ic">⚠</span><span>{esc(w)}</span></div>')
    for note in st.get("notes", []):
        lis.append(f'<div class="li note"><span class="ic">i</span><span>{esc(note)}</span></div>')
    for c in st.get("checks", []):
        lis.append(f'<div class="li check"><span class="ic" aria-label="{ctx.label("Check")}">✓</span><span>{esc(c)}</span></div>')
    lists = f'<div class="lists">{"".join(lis)}</div>' if lis else ""

    extra = ""
    if st.get("lookalike"):
        panels = []
        for k, la in enumerate(st["lookalike"]):
            wrong = la.get("wrong")
            pic = picture(la, ctx, f"{where} look-alike {k + 1}")
            panels.append(f'<div class="panel{" x" if wrong else ""}"><span class="mk">{"✕" if wrong else "✓"}</span>{pic}<span>{esc(la.get("label"))}</span></div>')
        extra += f'<div class="row" style="--n:{max(len(panels), 2)}">{"".join(panels)}</div>'
    if st.get("compare"):
        cmp_ = st["compare"]
        panels = []
        for key, mk, cls in (("ok", "✓", ""), ("no", "✕", " no")):
            if key in cmp_:
                c = cmp_[key]
                panels.append(f'<div class="panel{cls}"><span class="mk">{mk}</span>{render_figure(c.get("figure"), f"{where} compare {key}", ctx)}'
                              f'<span>{esc(c.get("caption"))}</span></div>')
        extra += f'<div class="row" style="--n:2">{"".join(panels)}</div>'

    text = f'<div class="stext">{esc(st["text"])}</div>' if st.get("text") else ""
    fig = render_figure(st.get("figure"), where, ctx)
    details = strip + lists
    if "inset" in st:
        inset = render_inset(st["inset"], where, ctx)
        if inset and st.get("size") != "half":
            details = f'<div class="detail-notes"><div>{details}</div>{inset}</div>'
        elif inset:
            fig = f'<div class="photo-detail"><div>{fig}</div>{inset}</div>'
    subhead = ""
    if source and not ctx.guide:
        subhead = f'<div class="src">{ctx.label("Source")} · {esc(source)}</div>'
    # The guide's reading order also applies to print and assistive technology.
    operation = text + fig
    if ctx.guide:
        operation = fig + text
    marks = ""
    if st.get("bag") not in (None, ""):
        # open this hardware bag now
        marks += f'<span class="bag" title="{ctx.label("Hardware bag")}">{esc(st["bag"])}</span>'
    if st.get("people", 1) not in (1, None):
        if st["people"] != 2:
            ctx.rep.error(f"{where}: people must be 1 or 2")
        marks += (f'<svg class="people" viewBox="0 0 130 120" role="img" aria-label="{ctx.label("Two people")}">'
                  f'<use href="#sym-two-person" width="130" height="120"/></svg>')
    marks = f'<div class="marks">{marks}</div>' if marks else ""
    return (
        f'<article id="step-{n}" class="step {"half" if st.get("size") == "half" else "full"}">'
        f'<div class="shead"><div class="snum">{n}</div><div class="stitle"><h2>{esc(title)}</h2>'
        f'{subhead}</div>{marks}</div>{operation}{details}{extra}</article>'
    )


def step_sheets(ctx: Ctx) -> list[dict]:
    steps = ctx.data.get("steps", [])
    out: list[dict] = []
    i = 0
    while i < len(steps):
        st = steps[i]
        if st.get("size") == "half" and i + 1 < len(steps) and steps[i + 1].get("size") == "half":
            out.append(sheet(step_html(i + 1, st, ctx) + step_html(i + 2, steps[i + 1], ctx)))
            i += 2
        else:
            out.append(sheet(step_html(i + 1, st, ctx)))
            i += 1
    return out


# --------------------------------------------------------------------------- checks

def cross_check(ctx: Ctx) -> None:
    d = ctx.doc
    if ctx.data.get("profile", "work") not in ("work", "guide"):
        ctx.rep.error("profile must be 'work' or 'guide'")
    for key in (("title", "mode") if ctx.guide else ("number", "title", "revision", "mode")):
        if not d.get(key):
            ctx.rep.error(f"doc.{key} is required")
    modes = ("photo", "illustration", "schematic") if ctx.guide else ("photo", "illustration")
    if ctx.mode not in modes:
        ctx.rep.error(f"doc.mode must be one of {modes}")
    if not ctx.data.get("steps"):
        ctx.rep.error("no steps")
    seen = set()
    for p in ctx.data.get("parts", []):
        if p.get("item") in seen:
            ctx.rep.error(f"duplicate item number {p.get('item')}")
        seen.add(p.get("item"))
        for key in ("item", "name", "qty"):
            if p.get(key) in (None, ""):
                ctx.rep.error(f"part {p.get('item')}: {key} is required")
    totals: dict = {}
    for st in ctx.data.get("steps", []):
        for use in st.get("uses", []):
            if use.get("count", True) and isinstance(use.get("qty"), (int, float)):
                totals[use.get("item")] = totals.get(use.get("item"), 0) + use["qty"]
    for item, p in ctx.parts.items():
        q = p.get("qty")
        if isinstance(q, (int, float)):
            used = totals.get(item, 0)
            if used != q:
                ctx.rep.warn(f"item {item} ({p.get('name')}): parts list says {q}, steps use {used}")
        if not any(item == u.get("item") for st in ctx.data.get("steps", []) for u in st.get("uses", [])):
            ctx.rep.warn(f"item {item} ({p.get('name')}) is never used in a step")
    missing_pn = [str(p.get("item")) for p in ctx.data.get("parts", []) if not p.get("part_no")]
    texts = " ".join(str(o.get("text", "")).lower() for o in ctx.data.get("open_items", []))
    already = re.search(r"(part|drawing)\s*(/\s*drawing\s*)?(no\b|nos\b|number)", texts)
    if missing_pn and not already and not ctx.guide:
        ctx.auto_open.append({"text": f"Part number missing for item(s) {', '.join(missing_pn)}.", "source": "Parts list", "auto": True})


# --------------------------------------------------------------------------- main

def build(json_path: Path, out_dir: Path | None) -> int:
    rep = Report()
    data = json.loads(json_path.read_text(encoding="utf-8-sig"))
    ctx = Ctx(data, json_path.parent, rep)
    cross_check(ctx)

    # Render every figure before counting open items: figure checks can add auto open items.
    d0 = ctx.doc
    cover_fig = render_figure(d0["cover_figure"], "cover", ctx, free=True) if d0.get("cover_figure") else ""
    body = step_sheets(ctx)
    parts = parts_sheets(ctx)
    open_items = list(data.get("open_items", [])) + ctx.auto_open
    so = data.get("signoff", {})
    if ctx.guide:
        status = ctx.label("Draft") if open_items else ctx.label("Guide")
    elif open_items:
        item_label = "open item" if len(open_items) == 1 else "open items"
        status = ctx.label(f"DRAFT — not released for production ({len(open_items)} {item_label})")
    elif not (so.get("approved", {}).get("name") and so.get("approved", {}).get("date")):
        status = ctx.label("Not released — sign-off incomplete")
    else:
        status = ctx.label("Released")
    sheets = [cover_sheet(ctx, status, cover_fig)] + before_sheet(ctx) + parts + body
    if d0.get("source"):
        rep.info(f"Document source: {d0['source']}")
    for entry in ctx.figures:
        rep.info(f"Figure: {entry}")
    for item in open_items:
        rep.info(f"Open item ({item.get('source') or 'source unspecified'}): {item.get('text', '')}")
    for revision in data.get("revisions", []):
        rep.info("Revision: " + json.dumps(revision, ensure_ascii=False))
    for role, person in so.items():
        rep.info(f"Sign-off {role}: " + json.dumps(person, ensure_ascii=False))

    d = ctx.doc
    total = len(sheets)
    revision = f'{ctx.label("Rev")} {d["revision"]}' if d.get("revision") else ""
    foot_left = " · ".join(str(x) for x in (d.get("company"), d.get("number"), revision) if x)
    html_sheets = []
    for k, s in enumerate(sheets, 1):
        bar = f'<div class="draftbar">{esc(status)}</div>' if open_items and not ctx.guide else ""
        imprint = f'<span>{esc(foot_left)}</span>' if foot_left else ""
        page_title = f'<span>{esc(d.get("title"))}</span>' if not ctx.guide else ""
        # Booklet folio: outer corner (left on even pages); controlled WIs keep "page / total".
        folio = f"{k}" if ctx.guide else f"{k} / {total}"
        side = "even" if k % 2 == 0 else "odd"
        html_sheets.append(
            f'<section class="sheet {side} {s["cls"]}">{bar}<div class="body">{s["html"]}</div>'
            f'<footer class="sfoot">{imprint}{page_title}'
            f'<span class="folio">{folio}</span></footer></section>'
        )
    tpl = TEMPLATE.read_text(encoding="utf-8")
    title = " · ".join(str(x) for x in (d.get("number"), d.get("title"), revision) if x)
    out_html = (tpl.replace("{{LANG}}", esc(ctx.lang)).replace("{{PROFILE}}", "guide" if ctx.guide else "work")
                .replace("{{TITLE}}", esc(title)).replace("{{SHEETS}}", "\n".join(html_sheets)))

    out_dir = out_dir or (json_path.parent / "out")
    out_dir.mkdir(parents=True, exist_ok=True)
    basename = "-".join(str(x) for x in (d.get("number"), d.get("title")) if x)
    slug = re.sub(r"[^\w.-]+", "-", basename).strip(".-")[:120].rstrip(".") or "guide"
    if re.match(r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)", slug, re.I):
        slug = "_" + slug
    out_file = out_dir / f"{slug}.html"
    out_file.write_text(out_html, encoding="utf-8")
    rep.info(f"sheets: {total}  steps: {len(data.get('steps', []))}  open items: {len(open_items)}  status: {status}")
    rep.info(f"written: {out_file}")
    (out_dir / "build-report.txt").write_text(rep.text(), encoding="utf-8")
    print(rep.text())
    print(f"\nOUTPUT {out_file}")
    return 1 if rep.errors else 0


def main() -> None:
    # Windows pipes often use a legacy code page even for an entirely UTF-8 job.
    if not sys.stdout.isatty():
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    sys.exit(build(a.json.resolve(), a.out.resolve() if a.out else None))


if __name__ == "__main__":
    main()
