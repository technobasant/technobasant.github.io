#!/usr/bin/env python3
"""Build a schematic cover master from a topology description.

Why this exists: the earlier editorial covers were AI-generated 3D scenes — an
elephant beside a gold-padlocked chest, a Mac mini on a glowing plate. On a site
whose whole proposition is measured evidence and stated method, generated stock
imagery is the one element that reads as unearned, and CHI 2026 found that
disclosure of AI imagery consistently shifts trust toward real imagery.

A schematic is honest: it is the actual topology of the thing the post builds,
drawn in the site's own type and palette, and it costs nothing to regenerate
when the topology changes.

    python3 scripts/gen-cover-diagram.py patroni-pg18
    python3 scripts/gen-cover-diagram.py patroni-pg18 --dark

Writes _source/covers/editorial-<name>-v1-master.png at 2400x1350, or
editorial-<name>-v1-dark-master.png with --dark; the derived 1600/840
jpg/webp/avif come from `./scripts/gen-images.sh covers`, which turns every
master into <stem>-{840,1600}.{jpg,webp,avif}.

Every cover exists in two palettes. A raster cannot follow the theme, so the
site ships both and shows the one that matches: the dark master in the dark
theme (the default), the light master in the light theme. The light master is
also the og:image, because platforms composite link previews onto a light
background. Both palettes are taken from the theme tokens in _sass/_tokens.scss,
so a cover reads as part of the page it sits on rather than a plate pasted onto
it. The drawing functions read the palette globals at call time; --dark swaps
them before rendering, so one function draws both versions and they cannot
drift apart.

Stdlib only, plus rsvg-convert (brew install librsvg) — same dependency as
scripts/gen-og.py. No Pillow, no ImageMagick.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_source" / "covers"

W, H = 2400, 1350

# Two palettes. The light one is the og:image and the light theme's figure; the
# dark one is what the dark theme (the site default) shows. Each value maps to a
# token in _sass/_tokens.scss so the figure sits in its page.
LIGHT = {
    "PAPER": "#fbfaf8",   # --surface-0, light
    "INK": "#15181c",     # --ink-1
    "MUTED": "#5d646d",   # --ink-3
    "ACCENT": "#7c5a18",  # --accent, light
    "LINE": "#d8d0c2",
    "PANEL": "#ffffff",   # --surface-1
}
# Dark: the page behind a figure is --surface-0 (#0d0f12), so the plate is one
# step up (--surface-1) and a node one more (--surface-2); that keeps the figure
# legible as an object without a frame. Text contrast on the panel, the lowest
# background any text sits on here: ink 13.5:1, muted 5.4:1, brass 9.2:1 (the
# light palette's muted is 6.0:1 on its panel). LINE is --line-strong (ink at
# 17%) flattened onto --surface-1, because librsvg would composite an rgba
# stroke over whatever it crosses; 1.65:1 against the plate, light's is 1.47:1.
DARK = {
    "PAPER": "#14171c",   # --surface-1
    "INK": "#ece8e1",     # --ink-1
    "MUTED": "#98938a",   # --ink-3
    "ACCENT": "#d9be8e",  # --accent-hi / --brand-brass-lift
    "LINE": "#3a3d42",    # --line-strong over --surface-1
    "PANEL": "#1b1f26",   # --surface-2
}
PAPER = INK = MUTED = ACCENT = LINE = PANEL = ""


def use_palette(palette: dict[str, str]) -> None:
    """Point the drawing globals at one palette; every function reads them at call time."""
    globals().update(palette)


use_palette(LIGHT)

SERIF = "Fraunces, Georgia, 'Times New Roman', serif"
MONO = "'JetBrains Mono', ui-monospace, Menlo, monospace"


def node_box(x, y, w, h, title, sub, badge=None, accent=False, dashed=False):
    edge = ACCENT if accent else LINE
    dash = ' stroke-dasharray="12 10"' if dashed else ""
    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{PANEL}" '
        f'stroke="{edge}" stroke-width="{3 if accent else 2}"{dash}/>',
        f'<text x="{x + 34}" y="{y + 62}" font-family="{SERIF}" font-size="46" '
        f'font-weight="600" fill="{INK}">{escape(title)}</text>',
        f'<text x="{x + 34}" y="{y + 108}" font-family="{MONO}" font-size="27" '
        f'fill="{MUTED}">{escape(sub)}</text>',
    ]
    if badge:
        parts.append(
            f'<text x="{x + 34}" y="{y + h - 30}" font-family="{MONO}" font-size="25" '
            f'letter-spacing="2" fill="{ACCENT}">{escape(badge.upper())}</text>'
        )
    return "".join(parts)


def arrow(x1, y1, x2, y2, label="", dashed=False, up=False):
    dash = ' stroke-dasharray="10 9"' if dashed else ""
    mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
    out = (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{MUTED}" '
        f'stroke-width="3"{dash} marker-end="url(#a)"/>'
    )
    if label:
        out += (
            f'<text x="{mid_x}" y="{mid_y + (-18 if up else 38)}" font-family="{MONO}" '
            f'font-size="26" fill="{MUTED}" text-anchor="middle">{escape(label)}</text>'
        )
    return out


def patroni_pg18() -> str:
    """etcd holds the leader key; two Postgres nodes race for it."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        # eyebrow + title
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">RHEL-FAMILY HA LAB</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Patroni promotes the replica.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">etcd decides who leads.</text>',
        # DCS
        node_box(150, 520, 640, 210, "etcd 3.7.0", "192.168.105.140:2379", "leader key + TTL"),
        # Postgres pair
        node_box(1010, 470, 620, 200, "pgn1", "192.168.105.141:5432", "leader → replica"),
        node_box(1010, 760, 620, 200, "pgn2", "192.168.105.142:5432", "replica → LEADER", accent=True),
        # lease arrows. The lower label sits above its line, not below it —
        # centred-below put it straight through the arrowhead.
        arrow(800, 600, 1000, 560, "lease", dashed=True, up=True),
        arrow(800, 665, 1000, 850, "lease", dashed=True, up=True),
        # replication
        arrow(1320, 680, 1320, 750, ""),
        f'<text x="1350" y="722" font-family="{MONO}" font-size="26" fill="{MUTED}">streaming</text>',
        # timeline note
        f'<text x="1700" y="560" font-family="{MONO}" font-size="30" fill="{MUTED}">TL 1</text>',
        f'<text x="1700" y="600" font-family="{MONO}" font-size="34" fill="{ACCENT}">↓</text>',
        f'<text x="1700" y="650" font-family="{MONO}" font-size="30" fill="{ACCENT}">TL 2</text>',
        f'<text x="1700" y="870" font-family="{MONO}" font-size="26" fill="{MUTED}">pg_rewind</text>',
        f'<text x="1700" y="910" font-family="{MONO}" font-size="26" fill="{MUTED}">rejoin</text>',
        # rule + footer
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'Rocky Linux 8 · amd64 under QEMU on Apple Silicon</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">PostgreSQL 18.6 · Patroni 4.1.5</text>',
    ]
    return "".join(body)


def pgbackrest_patroni() -> str:
    """One repo, two cluster members, and the two places config lives."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">BACKUP INTO A MOVING CLUSTER</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The primary moves.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The repo has to not care.</text>',
        node_box(150, 520, 620, 210, "pgBackRest repo", "192.168.105.140", "pg1-host + pg2-host", accent=True),
        node_box(1000, 470, 600, 195, "pgn1", "192.168.105.141", "replica"),
        node_box(1000, 755, 600, 195, "pgn2", "192.168.105.142", "leader"),
        arrow(780, 590, 990, 555, "archive-push", dashed=True, up=True),
        arrow(780, 660, 990, 840, "backup", dashed=True, up=True),
        f'<text x="1680" y="545" font-family="{MONO}" font-size="27" fill="{MUTED}">archive_mode</text>',
        f'<text x="1680" y="583" font-family="{MONO}" font-size="27" fill="{ACCENT}">\u2192 the DCS</text>',
        f'<text x="1680" y="835" font-family="{MONO}" font-size="27" fill="{MUTED}">create_replica</text>',
        f'<text x="1680" y="873" font-family="{MONO}" font-size="27" fill="{ACCENT}">\u2192 local yml</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'stanza \u00b7 full backup \u00b7 replica rebuild \u00b7 point-in-time restore</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">pgBackRest 2.59 \u00b7 PostgreSQL 18.6</text>',
    ]
    return "".join(body)


def lakehouse_spine() -> str:
    """Who holds the credential, and for how long."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">LAKEHOUSE SPINE</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Trino never holds a key.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The catalog lends one.</text>',
        node_box(150, 520, 640, 200, "Trino 483", "coordinator + worker", "no s3 credential"),
        node_box(1010, 470, 620, 200, "Polaris 1.7.0", "iceberg REST catalog", "grant chain + STS", accent=True),
        node_box(1010, 760, 620, 200, "MinIO", "s3://warehouse", "AssumeRole"),
        arrow(800, 590, 1000, 560, "OAuth2", dashed=True, up=True),
        arrow(1320, 680, 1320, 750, ""),
        f'<text x="1350" y="722" font-family="{MONO}" font-size="26" fill="{MUTED}">sts</text>',
        f'<text x="1700" y="560" font-family="{MONO}" font-size="28" fill="{MUTED}">vended</text>',
        f'<text x="1700" y="600" font-family="{MONO}" font-size="28" fill="{ACCENT}">scoped</text>',
        f'<text x="1700" y="640" font-family="{MONO}" font-size="28" fill="{MUTED}">expiring</text>',
        f'<text x="1700" y="880" font-family="{MONO}" font-size="26" fill="{MUTED}">sibling table</text>',
        f'<text x="1700" y="920" font-family="{MONO}" font-size="26" fill="{ACCENT}">AccessDenied</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'native arm64 \u00b7 nothing emulated \u00b7 two-node Trino cluster</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">Apache Iceberg \u00b7 Apache Polaris</text>',
    ]
    return "".join(body)


def lakehouse_medallion() -> str:
    """Three layers, and the one file an incremental run actually touched."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">BRONZE / SILVER / GOLD</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">dbt said MERGE.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The manifest says one file.</text>',
        node_box(150, 540, 560, 190, "bronze", "1,500,000 rows", "raw landing"),
        node_box(880, 540, 560, 190, "silver", "incremental MERGE", "80 partitions", accent=True),
        node_box(1610, 540, 560, 190, "gold", "12,030 rows", "rebuilt each run"),
        arrow(720, 630, 870, 630, "dbt", dashed=True, up=True),
        arrow(1450, 630, 1600, 630, "ref()", dashed=True, up=True),
        f'<line x1="150" y1="880" x2="{W - 150}" y2="880" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="960" font-family="{MONO}" font-size="30" fill="{MUTED}">snapshot 1</text>',
        f'<text x="620" y="960" font-family="{MONO}" font-size="30" fill="{MUTED}">+80 files</text>',
        f'<text x="1100" y="960" font-family="{MONO}" font-size="30" fill="{MUTED}">1,500,000 rows</text>',
        f'<text x="150" y="1020" font-family="{MONO}" font-size="30" fill="{ACCENT}">snapshot 2</text>',
        f'<text x="620" y="1020" font-family="{MONO}" font-size="30" fill="{ACCENT}">+1 file</text>',
        f'<text x="1100" y="1020" font-family="{MONO}" font-size="30" fill="{ACCENT}">25,000 rows</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'dbt-trino \u00b7 Airflow 3 \u00b7 verified from $snapshots</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">1 of 81 data files</text>',
    ]
    return "".join(body)


def lakehouse_maintenance() -> str:
    """Compaction, and the snapshot window that is your recovery window."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">TABLE MAINTENANCE</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Twenty files into one.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">909,968 rows back.</text>',
        node_box(150, 520, 600, 200, "before", "20 files \u00b7 1,006 KB", "184 ms"),
        node_box(1010, 520, 600, 200, "after optimize", "1 file \u00b7 430 KB", "69 ms", accent=True),
        arrow(760, 620, 1000, 620, "compact", dashed=True, up=True),
        f'<text x="1700" y="580" font-family="{MONO}" font-size="30" fill="{ACCENT}">2.7x</text>',
        f'<text x="1700" y="630" font-family="{MONO}" font-size="26" fill="{MUTED}">same rows</text>',
        f'<line x1="150" y1="830" x2="{W - 150}" y2="830" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="905" font-family="{MONO}" font-size="30" fill="{MUTED}">DELETE</text>',
        f'<text x="560" y="905" font-family="{MONO}" font-size="30" fill="{MUTED}">-909,968</text>',
        f'<text x="1060" y="905" font-family="{MONO}" font-size="30" fill="{ACCENT}">rollback 589 ms</text>',
        f'<text x="1760" y="905" font-family="{MONO}" font-size="30" fill="{MUTED}">restored</text>',
        f'<text x="150" y="985" font-family="{MONO}" font-size="30" fill="{MUTED}">expire_snapshots</text>',
        f'<text x="700" y="985" font-family="{MONO}" font-size="30" fill="{ACCENT}">\u2192 the window closes</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'optimize, then expire \u2014 never the other way round</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">retention IS recovery</text>',
    ]
    return "".join(body)


def lakehouse_engines() -> str:
    """One catalog, two engines, neither holding a key."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">ONE CATALOG, TWO ENGINES</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Nobody copied the data.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Nobody holds a key.</text>',
        node_box(150, 520, 600, 200, "Trino 483", "1,645,100 rows", "99 ms"),
        node_box(150, 790, 600, 200, "StarRocks 4.1.4", "1,645,100 rows", "34 ms", accent=True),
        node_box(1120, 640, 620, 210, "Polaris", "iceberg REST catalog", "vends to both", accent=True),
        arrow(770, 610, 1110, 700, "oauth2", dashed=True, up=True),
        arrow(770, 880, 1110, 790, "oauth2", dashed=True, up=True),
        f'<text x="1810" y="700" font-family="{MONO}" font-size="27" fill="{MUTED}">no aws keys</text>',
        f'<text x="1810" y="742" font-family="{MONO}" font-size="27" fill="{ACCENT}">in either</text>',
        f'<text x="1810" y="784" font-family="{MONO}" font-size="27" fill="{MUTED}">engine config</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'one aggregate, one partition \u2014 not a federation benchmark</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">server-side medians</text>',
    ]
    return "".join(body)


def rag_lakehouse() -> str:
    """The refusal is the feature."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">SCRAPE TO RAG, ON DELTA</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">It answered three questions.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Declining one was the point.</text>',
        node_box(150, 520, 480, 190, "bronze", "187 sections", "raw, nothing dropped"),
        node_box(700, 520, 480, 190, "silver", "170 rows", "17 duplicates gone"),
        node_box(1250, 520, 480, 190, "gold", "170 chunks", "deterministic id", accent=True),
        arrow(640, 615, 690, 615, ""),
        arrow(1190, 615, 1240, 615, ""),
        f'<text x="1800" y="600" font-family="{MONO}" font-size="27" fill="{MUTED}">384-dim</text>',
        f'<text x="1800" y="642" font-family="{MONO}" font-size="27" fill="{ACCENT}">64.8/s</text>',
        f'<line x1="150" y1="830" x2="{W - 150}" y2="830" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="905" font-family="{MONO}" font-size="29" fill="{MUTED}">list vs tuple</text>',
        f'<text x="900" y="905" font-family="{MONO}" font-size="29" fill="{MUTED}">d=0.234</text>',
        f'<text x="1450" y="905" font-family="{MONO}" font-size="29" fill="{ACCENT}">answered, cited</text>',
        f'<text x="150" y="975" font-family="{MONO}" font-size="29" fill="{MUTED}">capital of Nepal</text>',
        f'<text x="900" y="975" font-family="{MONO}" font-size="29" fill="{MUTED}">d=0.923</text>',
        f'<text x="1450" y="975" font-family="{MONO}" font-size="29" fill="{ACCENT}">refused, 0 tokens</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'Spark 4.0.4 \u00b7 Delta 4.0.0 \u00b7 MinIO \u00b7 Chroma \u00b7 llama3.2:1b</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">no JAR downloaded</text>',
    ]
    return "".join(body)


def coding_agents_review() -> str:
    """Agent output is a candidate; four layers steer it, and only one of them is a hard stop."""
    # The essay's layer table: what each kind of instruction is for, where it
    # lives, and what it can actually guarantee.
    layers = [
        ("facts", "root AGENTS.md · CLAUDE.md imports it", "advisory, every session", False),
        ("procedures", "skills, loaded on demand", "advisory, cheap until used", False),
        ("isolation", "subagents, a tight tool list", "still a model", False),
        ("hard stops", "hooks · Cursor hooks · CI", "deterministic", True),
    ]
    listing = [
        f'<text x="150" y="778" font-family="{MONO}" font-size="24" letter-spacing="3" '
        f'fill="{MUTED}">LAYER</text>',
        f'<text x="560" y="778" font-family="{MONO}" font-size="24" letter-spacing="3" '
        f'fill="{MUTED}">WHERE IT LIVES</text>',
        f'<text x="1480" y="778" font-family="{MONO}" font-size="24" letter-spacing="3" '
        f'fill="{MUTED}">GUARANTEE</text>',
        f'<line x1="150" y1="800" x2="{W - 150}" y2="800" stroke="{LINE}" stroke-width="2"/>',
    ]
    for i, (layer, home, guarantee, hot) in enumerate(layers):
        y = 856 + i * 60
        listing += [
            f'<text x="150" y="{y}" font-family="{MONO}" font-size="28" fill="{INK}">{escape(layer)}</text>',
            f'<text x="560" y="{y}" font-family="{MONO}" font-size="28" fill="{MUTED}">{escape(home)}</text>',
            f'<text x="1480" y="{y}" font-family="{MONO}" font-size="28" '
            f'fill="{ACCENT if hot else MUTED}">{escape(guarantee)}</text>',
        ]
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">AGENTS IN A REAL REPOSITORY · PART 1</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Agents write the diff.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The repo decides merge.</text>',
        node_box(150, 470, 560, 210, "agent session", "Cursor · Claude Code · Codex", "candidate state"),
        node_box(870, 470, 560, 210, "pull request", "types · tests · scans", "test diff read first"),
        node_box(1590, 470, 660, 210, "named owner", "CODEOWNERS + required CI", "explain it or no merge",
                 accent=True),
        arrow(720, 575, 860, 575, ""),
        arrow(1440, 575, 1580, 575, ""),
        *listing,
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'METR 2025: 19% slower, felt 20% faster · AI-co-authored PRs ~1.7× issues</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">policy lives in the repo</text>',
    ]
    return "".join(body)


def agent_guardrails() -> str:
    """Where the bottleneck moved."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">AGENTS IN A REAL REPOSITORY</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Writing code got cheap.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Believing it did not.</text>',
        node_box(150, 520, 560, 190, "produce", "anyone, any hour", "cheap"),
        node_box(700, 520, 560, 190, "review", "one human, finite", "the bottleneck", accent=True),
        node_box(1250, 520, 560, 190, "gate", "deterministic", "names the defect"),
        arrow(640, 615, 690, 615, ""),
        arrow(1190, 615, 1240, 615, ""),
        f'<line x1="150" y1="850" x2="{W - 150}" y2="850" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="925" font-family="{MONO}" font-size="28" fill="{MUTED}">build failed</text>',
        f'<text x="900" y="925" font-family="{MONO}" font-size="28" fill="{ACCENT}">suite reported 12/12</text>',
        f'<text x="150" y="978" font-family="{MONO}" font-size="28" fill="{MUTED}">token audit halved</text>',
        f'<text x="900" y="978" font-family="{MONO}" font-size="28" fill="{ACCENT}">printed ok</text>',
        f'<text x="150" y="1031" font-family="{MONO}" font-size="28" fill="{MUTED}">resume unreadable</text>',
        f'<text x="900" y="1031" font-family="{MONO}" font-size="28" fill="{ACCENT}">text layer perfect</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'ten gates \u00b7 each one exists because something got through</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">green is a claim</text>',
    ]
    return "".join(body)


def spark_committer() -> str:
    """The protocol decides whether the committer ever sees the data."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">SPARK 4.2 · HADOOP-AWS 3.5</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The batch succeeded.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Nothing was written.</text>',
        # before: default protocol bypasses the committer
        f'<text x="150" y="468" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">DEFAULT PROTOCOL</text>',
        node_box(150, 490, 600, 200, "task output", "newTaskTempFile", "not a FileOutputCommitter"),
        node_box(900, 490, 600, 200, "table path", "case _ => new Path(path)", "committer bypassed"),
        node_box(1650, 490, 600, 200, "pending upload", "read 9,029 · wrote 0", "never completed", accent=True),
        arrow(750, 590, 890, 590, ""),
        arrow(1500, 590, 1640, 590, ""),
        # after: PathOutputCommitProtocol routes output through magic
        f'<text x="150" y="788" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">PATHOUTPUTCOMMITPROTOCOL</text>',
        node_box(150, 810, 600, 200, "task output", "committer work path", "routed"),
        node_box(900, 810, 600, 200, "magic committer", "__magic_job-<id>/", "job-scoped"),
        node_box(1650, 810, 600, 200, "job commit", "upload completed", "object lands", accent=True),
        arrow(750, 910, 890, 910, ""),
        arrow(1500, 910, 1640, 910, ""),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'no failed task · 25 rows counted · 65 uploads pending</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">count objects, not rows</text>',
    ]
    return "".join(body)


def workload_identity() -> str:
    """One ordered chain: what resolves, what is ranked below, what is left out."""

    def chain_row(y, n, title, status, accent=False, excluded=False):
        x, w, h = 820, 1430, 118
        edge = ACCENT if accent else LINE
        dash = ' stroke-dasharray="12 10"' if excluded else ""
        ink = MUTED if excluded else INK
        out = [
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{PANEL}" '
            f'stroke="{edge}" stroke-width="{3 if accent else 2}"{dash}/>',
            f'<text x="{x + 34}" y="{y + 74}" font-family="{MONO}" font-size="30" '
            f'fill="{ACCENT}">{n}</text>',
            f'<text x="{x + 100}" y="{y + 76}" font-family="{SERIF}" font-size="46" '
            f'font-weight="600" fill="{ink}">{escape(title)}</text>',
            f'<text x="{x + w - 34}" y="{y + 74}" font-family="{MONO}" font-size="27" '
            f'fill="{ACCENT if accent else MUTED}" text-anchor="end">{escape(status)}</text>',
        ]
        if excluded:
            out.append(
                f'<line x1="{x + 96}" y1="{y + 62}" x2="{x + 470}" y2="{y + 62}" '
                f'stroke="{MUTED}" stroke-width="3"/>'
            )
        return "".join(out)

    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">REMOVING STATIC AWS KEYS</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Delete the keys.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Find out what they were hiding.</text>',
        node_box(150, 560, 520, 330, "Spark pod", "driver + executors", "one shared chain"),
        arrow(680, 725, 800, 725, ""),
        chain_row(480, "1", "Pod Identity", "rejected: endpoint mode IPv4"),
        chain_row(618, "2", "IRSA", "resolves: token file, no host check", accent=True),
        chain_row(756, "3", "Static keys", "accepted, ranked below roles"),
        chain_row(894, "—", "Instance profile", "excluded: node role, false 403s", excluded=True),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'Spark · Trino · Hive Metastore → IRSA</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">shared chain closed → crash at 6h49m–6h59m</text>',
    ]
    return "".join(body)


def hms_upgrade() -> str:
    """Five SUCCESS lines, zero constraints, and the script that dominates the window."""
    segs = [("3.1→3.2", 2.9), ("→4.0-α1", 6.4), ("α1→α2", 59.3), ("→β1", 6.4),
            ("→4.0", 8.4), ("→4.1", 6.7), ("→4.2", 7.5)]
    total = sum(s for _, s in segs)
    x0, span, y0, bh = 150, W - 300, 850, 90
    bars, x = [], float(x0)
    for i, (label, sec) in enumerate(segs):
        w = span * sec / total
        hot = i == 2
        bars.append(
            f'<rect x="{x:.1f}" y="{y0}" width="{w - 6:.1f}" height="{bh}" '
            f'fill="{ACCENT if hot else PANEL}" stroke="{ACCENT if hot else LINE}" stroke-width="2"/>'
        )
        if hot:
            bars.append(
                f'<text x="{x + 34:.1f}" y="{y0 + 58}" font-family="{MONO}" font-size="30" '
                f'fill="{PAPER}">4.0.0-alpha-1 → alpha-2 · 59.3 s</text>'
            )
        else:
            bars.append(
                f'<text x="{x + (w - 6) / 2:.1f}" y="{y0 + bh + 44}" font-family="{MONO}" '
                f'font-size="24" fill="{MUTED}" text-anchor="middle">{sec}</text>'
            )
        x += w
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">HIVE METASTORE 3.1 → 4.2 · CLONE REHEARSAL</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Validate said SUCCESS.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The schema had no constraints.</text>',
        node_box(150, 470, 620, 210, "-validate", "5 checks, all [SUCCESS]", "tables exist"),
        node_box(870, 470, 620, 210, "live clone", "constraints 0 · indexes 0", "reference: 133 / 48",
                 accent=True),
        node_box(1590, 470, 660, 210, "upgradeSchema", "script 1 committed", "script 2 failed"),
        arrow(780, 575, 860, 575, ""),
        arrow(1500, 575, 1580, 575, ""),
        f'<text x="150" y="815" font-family="{MONO}" font-size="26" fill="{MUTED}">'
        f'after cleanup: seven upgrade scripts, seconds, measured on the clone</text>',
        f'<text x="{W - 150}" y="815" font-family="{MONO}" font-size="26" fill="{ACCENT}" '
        f'text-anchor="end">97.6 s · wall 115 s</text>',
        *bars,
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'write stop ≈ 4 min · blue/green, rollback is a URI</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">server 4.2.1 · client 4.1.0</text>',
    ]
    return "".join(body)


def agent_remote_tools() -> str:
    """No pod owns the user. The laptop pulls."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">AGENT TOOLS ON A USER’S MACHINE</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The laptop is not a server.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">It is a queue consumer.</text>',
        node_box(150, 520, 530, 190, "agent, any pod", "XADD jobs:{user}", "no registry lookup"),
        node_box(790, 520, 560, 190, "per-user stream", "consumer group + PEL", "at-least-once", accent=True),
        node_box(1460, 520, 790, 190, "pod holding the socket", "drain 0 → read > → XAUTOCLAIM", "ack after reply"),
        node_box(1460, 800, 790, 190, "the user’s laptop", "outbound only · dedupe on key", "comes and goes"),
        node_box(150, 800, 1200, 190, "presence:{user}", "heartbeat 10 s · TTL 30 s · read by every pod",
                 "one answer cluster-wide"),
        arrow(690, 615, 780, 615, ""),
        arrow(1360, 615, 1450, 615, ""),
        arrow(1855, 720, 1855, 790, ""),
        f'<text x="1885" y="764" font-family="{MONO}" font-size="26" fill="{MUTED}">job frame</text>',
        arrow(1450, 895, 1360, 895, "", dashed=True),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'XADD · XREADGROUP · XAUTOCLAIM · idempotency_key</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">delivered twice, executed once</text>',
    ]
    return "".join(body)


def ocr_measurement() -> str:
    """The defect looked expensive until document type was held constant."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">MEASURE THE PREMISE FIRST</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The plan said fix the photos.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The table said fix the forms.</text>',
        node_box(150, 520, 465, 190, "capture", "phone photograph", "suspected"),
        node_box(695, 520, 465, 190, "OCR", "RapidOCR · ONNX", "handwriting ceiling"),
        node_box(1240, 520, 465, 190, "parser", "label → value", "the real loss", accent=True),
        node_box(1785, 520, 465, 190, "scorer", "F0.5 · refusals", "written first"),
        arrow(620, 615, 685, 615, ""),
        arrow(1165, 615, 1230, 615, ""),
        arrow(1710, 615, 1775, 615, ""),
        f'<line x1="150" y1="850" x2="{W - 150}" y2="850" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="925" font-family="{MONO}" font-size="28" fill="{MUTED}">skew, handwritten pages only</text>',
        f'<text x="1240" y="925" font-family="{MONO}" font-size="28" fill="{MUTED}">F1 0.202 vs 0.205</text>',
        f'<text x="150" y="978" font-family="{MONO}" font-size="28" fill="{MUTED}">deskew applied, six pages</text>',
        f'<text x="1240" y="978" font-family="{MONO}" font-size="28" fill="{MUTED}">net +5 of ~3,838 chars</text>',
        f'<text x="150" y="1031" font-family="{MONO}" font-size="28" fill="{INK}">printed form filled in by hand</text>',
        f'<text x="1240" y="1031" font-family="{MONO}" font-size="28" fill="{ACCENT}">F1 0.101 vs 0.543 clean print</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'97 labelled pages · 198 real clinic captures</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">document type was the confounder</text>',
    ]
    return "".join(body)


def short_text_triage() -> str:
    """Label the string, not the row — and only past a margin."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">SHORT-TEXT TRIAGE · LAB</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Label the string, not the row.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Assign only past a margin.</text>',
        # the funnel: each box is a unit of work, the badge is what one LLM call
        # per unit would cost
        node_box(150, 500, 380, 210, "rows", "20,000 reports", "20,000 calls"),
        node_box(580, 500, 380, 210, "raw strings", "byte-distinct", "3,018 calls"),
        node_box(1010, 500, 380, 210, "keys", "NFKC + casefold", "1,537 calls"),
        node_box(1440, 500, 380, 210, "clusters", "UMAP → HDBSCAN", "125 calls", accent=True),
        node_box(1870, 500, 380, 210, "labels", "human-approved", "0 per new row"),
        arrow(535, 605, 575, 605, ""),
        arrow(965, 605, 1005, 605, ""),
        arrow(1395, 605, 1435, 605, ""),
        arrow(1825, 605, 1865, 605, ""),
        # the day-2 decision for a string the cache has never seen
        f'<text x="150" y="835" font-family="{MONO}" font-size="28" fill="{MUTED}">new string</text>',
        f'<text x="150" y="875" font-family="{MONO}" font-size="28" fill="{MUTED}">top-1 cosine s1, best other label s2</text>',
        f'<line x1="900" y1="790" x2="900" y2="1060" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="960" y="835" font-family="{MONO}" font-size="28" fill="{ACCENT}">s1 − s2 ≥ m</text>',
        f'<text x="1500" y="835" font-family="{MONO}" font-size="28" fill="{INK}">→ assigned</text>',
        f'<text x="960" y="905" font-family="{MONO}" font-size="28" fill="{ACCENT}">s1 − s2 &lt; m</text>',
        f'<text x="1500" y="905" font-family="{MONO}" font-size="28" fill="{INK}">→ review</text>',
        f'<text x="960" y="975" font-family="{MONO}" font-size="28" fill="{ACCENT}">s1 &lt; floor</text>',
        f'<text x="1500" y="975" font-family="{MONO}" font-size="28" fill="{INK}">→ outlier pool</text>',
        f'<text x="960" y="1045" font-family="{MONO}" font-size="26" fill="{MUTED}">review + outliers are re-clustered weekly</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'generated corpus · 5 languages · multilingual-e5-small on CPU</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">one LLM call per cluster</text>',
    ]
    return "".join(body)


def spark_kinesis_connector() -> str:
    """Two read models: one waits out every idle shard, one stops when caught up."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">SPARK-SQL-KINESIS · OPEN SOURCE</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Ten seconds per idle shard,</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">or one round trip.</text>',
        # row 1: background queue, inferred end-of-data
        f'<text x="150" y="478" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">DSV2 · BACKGROUND QUEUE</text>',
        node_box(150, 500, 600, 190, "publisher", "fetch into a queue", "one task per shard"),
        node_box(900, 500, 600, 190, "reader", "poll · poll · empty", "end inferred from silence"),
        node_box(1650, 500, 600, 190, "idle shard", "2 × 3 s legal minimum", "≥ 6 s, every batch"),
        arrow(750, 595, 890, 595, ""),
        arrow(1500, 595, 1640, 595, ""),
        # row 2: in-task fetch, explicit end-of-data, unchanged checkpoint
        f'<text x="150" y="788" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">DSV1 · IN-TASK FETCH</text>',
        node_box(150, 810, 600, 190, "task", "getRecords inline", "no queue to drain"),
        node_box(900, 810, 600, 190, "caught up", "millisBehindLatest = 0", "stop the shard", accent=True),
        node_box(1650, 810, 600, 190, "checkpoint", "offset JSON unchanged", "resume, no drain", accent=True),
        arrow(750, 905, 890, 905, ""),
        arrow(1500, 905, 1640, 905, ""),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'read ≈ ceil(shards / slots) × floor</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">Spark 4.2 · AWS SDK v2 · Maven Central</text>',
    ]
    return "".join(body)


def agent_knowledge() -> str:
    """Five kinds of knowledge, five homes — live state is never a document."""
    rows = [
        ("Definitions", "what does it mean?", "concept file", "owner · verified_on · Disputed", False),
        ("Mappings", "which table answers it?", "semantic layer", "a Never use column", False),
        ("Conventions", "how do we query here?", "rule", "always loaded, kept short", False),
        ("Procedures", "how do I investigate?", "skill", "loaded on demand", False),
        ("Live state", "what is it right now?", "tool call", "never a document", True),
    ]
    out = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">AGENTS IN A REAL REPOSITORY · PART 3</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The agent reasoned fine.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Its definitions had no owner.</text>',
    ]
    y, h, gap = 462, 100, 18
    for kind, question, home, note, hot in rows:
        edge = ACCENT if hot else LINE
        sw = 3 if hot else 2
        out += [
            f'<rect x="150" y="{y}" width="820" height="{h}" rx="6" fill="{PANEL}" '
            f'stroke="{LINE}" stroke-width="2"/>',
            f'<text x="184" y="{y + 64}" font-family="{SERIF}" font-size="42" font-weight="600" '
            f'fill="{INK}">{escape(kind)}</text>',
            f'<text x="936" y="{y + 62}" font-family="{MONO}" font-size="25" fill="{MUTED}" '
            f'text-anchor="end">{escape(question)}</text>',
            arrow(985, y + h / 2, 1085, y + h / 2, ""),
            f'<rect x="1100" y="{y}" width="1150" height="{h}" rx="6" fill="{PANEL}" '
            f'stroke="{edge}" stroke-width="{sw}"/>',
            f'<text x="1134" y="{y + 64}" font-family="{SERIF}" font-size="42" font-weight="600" '
            f'fill="{INK}">{escape(home)}</text>',
            f'<text x="2216" y="{y + 62}" font-family="{MONO}" font-size="25" '
            f'fill="{ACCENT if hot else MUTED}" text-anchor="end">{escape(note)}</text>',
        ]
        y += h + gap
    out += [
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'one concept per file · owner · verified_on · status</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">if it changes on its own, generate it</text>',
    ]
    return "".join(out)


def alert_state() -> str:
    """Two writers, one row, and Slack called only after the commit."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">WAREHOUSE ALERTS · A DESIGN REVIEW</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">An alert is a state machine.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Slack only renders it.</text>',
        node_box(150, 480, 520, 200, "detector", "scheduled · stateless", "only reader of source"),
        node_box(830, 480, 700, 200, "alert_state", "(alert_id, group_key)", "state_version", accent=True),
        node_box(1690, 480, 560, 200, "Slack", "chat.update by ts", "renders, never holds"),
        node_box(1690, 780, 560, 200, "receiver", "Socket Mode · outbound", "ack within 3 s"),
        arrow(680, 580, 820, 580, "1 commit", up=True),
        arrow(1540, 580, 1680, 580, "2 post", up=True),
        arrow(1685, 860, 1440, 690, "", dashed=True),
        f'<text x="1180" y="790" font-family="{MONO}" font-size="26" fill="{MUTED}">'
        f'click → transition</text>',
        f'<text x="150" y="830" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">LIFECYCLE</text>',
        f'<text x="150" y="895" font-family="{MONO}" font-size="30" fill="{INK}">'
        f'OK → ACTIVE → ACKNOWLEDGED → RESOLVED</text>',
        f'<text x="240" y="950" font-family="{MONO}" font-size="30" fill="{INK}">'
        f'└───────────────→ CLOSED</text>',
        f'<text x="150" y="1015" font-family="{MONO}" font-size="26" fill="{MUTED}">'
        f'acknowledged still evaluates · closed waits for healthy</text>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'state before Slack · one transition function · one row</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">a design, not a measurement</text>',
    ]
    return "".join(body)


def ocr_engines() -> str:
    """Eight engines, one scorer, three verdicts — and why the best reader is off."""
    rows = [
        ("RapidOCR · PP-OCRv6", "ships", True),
        ("Tesseract 5.5", "fallback", False),
        ("docTR", "half the F1", False),
        ("LightOnOCR-1B Q4", "bands only", False),
        ("LightOnOCR-2 Q4", "weaker", False),
        ("Nanonets-OCR-s Q4", "2.6 GB weights", False),
        ("Surya 2", "≥ 4 GB · licence", False),
        ("PaddleOCR-VL 1.6", "sidecar, off", True),
    ]
    listing = []
    for i, (name, verdict, hot) in enumerate(rows):
        y = 520 + i * 66
        listing.append(
            f'<text x="150" y="{y}" font-family="{MONO}" font-size="28" '
            f'fill="{INK}">{escape(name)}</text>'
        )
        listing.append(
            f'<text x="590" y="{y}" font-family="{MONO}" font-size="26" '
            f'fill="{ACCENT if hot else MUTED}">{escape(verdict)}</text>'
        )
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">OCR ENGINE BAKE-OFF · CLINIC RECORDS</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The best reader does not ship.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">It cannot say when it is unsure.</text>',
        *listing,
        f'<line x1="960" y1="490" x2="960" y2="995" stroke="{LINE}" stroke-width="3"/>',
        arrow(960, 740, 1020, 740, ""),
        node_box(1030, 610, 560, 260, "one scorer", "same pages · field F0.5", "only the engine changes",
                 accent=True),
        node_box(1700, 470, 550, 190, "ships", "RapidOCR · line confidence", "precision-first"),
        node_box(1700, 680, 550, 190, "fallback", "Tesseract · recall collapses", "if primary fails"),
        node_box(1700, 890, 550, 190, "off", "VL sidecar · no confidence", "~5× slower on target"),
        arrow(1600, 700, 1690, 565, ""),
        arrow(1600, 740, 1690, 775, ""),
        arrow(1600, 780, 1690, 985, ""),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'11 + 26 labelled pages · one 17-page packet · local only</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">the scorer stays fixed</text>',
    ]
    return "".join(body)


def prevalence_shift() -> str:
    """Counted labels draw a flatter line than the world; the corrected estimate sits on it."""
    # Mean estimates by period from the lab's Scenario A (1,000 replications).
    cc = [0.0795, 0.0879, 0.0966, 0.1050, 0.1141, 0.1221, 0.1310, 0.1392, 0.1480, 0.1568, 0.1650, 0.1736]
    ppi = [0.0999, 0.1133, 0.1268, 0.1410, 0.1547, 0.1683, 0.1814, 0.1961, 0.2085, 0.2226, 0.2362, 0.2507]
    x0, x1, y0, y1, top = 260, 1320, 1040, 480, 0.30

    def px(i):
        return x0 + (x1 - x0) * i / 11

    def py(p):
        return y0 - (y0 - y1) * p / top

    def poly(vals):
        return " ".join(f"{px(i):.1f},{py(v):.1f}" for i, v in enumerate(vals))

    truth = [0.10 + 0.15 * i / 11 for i in range(12)]
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">QUANTIFICATION · MONTE CARLO</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Counted labels flatten a trend.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Prevalence has to be estimated.</text>',
        # axes and gridlines
        f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="{LINE}" stroke-width="2"/>',
    ]
    for p in (0.10, 0.20, 0.30):
        body.append(f'<line x1="{x0}" y1="{py(p):.1f}" x2="{x1}" y2="{py(p):.1f}" stroke="{LINE}" '
                    f'stroke-width="1.5" stroke-dasharray="4 8"/>')
        body.append(f'<text x="{x0 - 24}" y="{py(p) + 9:.1f}" font-family="{MONO}" font-size="26" '
                    f'fill="{MUTED}" text-anchor="end">{int(p * 100)}%</text>')
    body += [
        f'<text x="{x0}" y="{y0 + 48}" font-family="{MONO}" font-size="24" fill="{MUTED}">period 1</text>',
        f'<text x="{x1}" y="{y0 + 48}" font-family="{MONO}" font-size="24" fill="{MUTED}" '
        f'text-anchor="end">period 12</text>',
        # the world
        f'<polyline points="{poly(truth)}" fill="none" stroke="{INK}" stroke-width="5"/>',
        # counted labels
        f'<polyline points="{poly(cc)}" fill="none" stroke="{MUTED}" stroke-width="5" stroke-dasharray="14 10"/>',
    ]
    # corrected estimate, as points on the true line
    for i, v in enumerate(ppi):
        body.append(f'<circle cx="{px(i):.1f}" cy="{py(v):.1f}" r="11" fill="{ACCENT}"/>')
    body += [
        f'<text x="{x1 - 10}" y="{py(0.25) - 34:.1f}" font-family="{MONO}" font-size="26" fill="{INK}" '
        f'text-anchor="end">true share 10% → 25%</text>',
        f'<text x="{x0}" y="{py(cc[0]) + 58:.1f}" font-family="{MONO}" font-size="26" fill="{MUTED}">'
        f'counted labels 8% → 17%</text>',
        node_box(1500, 470, 750, 190, "classify and count", "slope × 0.63 · coverage 0%",
                 "measures the classifier"),
        node_box(1500, 680, 750, 190, "adjusted (ACC)", "unbiased · coverage 95.0%",
                 "needs fresh error rates"),
        node_box(1500, 890, 750, 190, "gold-corrected (PPI)", "unbiased · 1.83× the labels",
                 "self-correcting", accent=True),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'1,000 replications · 12 periods · 5,000 reports + 200 labels each</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">model upgrade: a +24% that never happened</text>',
    ]
    return "".join(body)


def evalproof() -> str:
    """83 paired cases, 71 unchanged: the verdict on a 4.8-point drop rests on twelve."""
    # Judge verdicts from evalproof's support-qa runs, in case-id order (q01–q83).
    worse = {8, 28, 32, 33, 58, 72, 79, 83}
    better = {7, 56, 65, 81}
    cells = []
    for i in range(83):
        cx, cy = 150 + (i % 12) * 76, 480 + (i // 12) * 76
        case = i + 1
        if case in worse:
            cells.append(f'<rect x="{cx}" y="{cy}" width="58" height="58" rx="4" fill="{ACCENT}"/>')
        elif case in better:
            cells.append(f'<rect x="{cx}" y="{cy}" width="58" height="58" rx="4" fill="{INK}"/>')
        else:
            cells.append(f'<rect x="{cx}" y="{cy}" width="58" height="58" rx="4" fill="{PANEL}" '
                         f'stroke="{LINE}" stroke-width="2"/>')
    legend = []
    for j, (fill, stroke, label) in enumerate(((ACCENT, None, "8 worse"), (INK, None, "4 better"),
                                               (PANEL, LINE, "71 unchanged"))):
        y = 520 + j * 80
        edge = f' stroke="{stroke}" stroke-width="2"' if stroke else ""
        legend.append(f'<rect x="1100" y="{y - 34}" width="40" height="40" rx="4" fill="{fill}"{edge}/>')
        legend.append(f'<text x="1160" y="{y}" font-family="{MONO}" font-size="28" '
                      f'fill="{INK}">{escape(label)}</text>')
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">LLM EVALUATION · EVALPROOF</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The score fell 4.8 points.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Twelve answers held the evidence.</text>',
        *cells,
        *legend,
        f'<text x="1100" y="780" font-family="{MONO}" font-size="26" fill="{MUTED}">only changed</text>',
        f'<text x="1100" y="818" font-family="{MONO}" font-size="26" fill="{MUTED}">cases count</text>',
        node_box(1500, 470, 750, 190, "delta gate", "−4.8 pts, tolerance 3", "fails the change"),
        node_box(1500, 680, 750, 190, "paired gate", "8 vs 4 · McNemar p = 0.39", "pass, with a warning",
                 accent=True),
        node_box(1500, 890, 750, 190, "latency budget", "p95 1,469 → 4,422 ms", "exit 3 · the real one"),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'83 paired cases · qwen3:1.7b judged by qwen3:8b · local</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">fail only if large AND significant</text>',
    ]
    return "".join(body)


def governed_agent() -> str:
    """Where 54 answers went: the published route is the one no person saw."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">GOVERNED AGENT · ONE LIVE RUN · 54 QUESTIONS</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">48 of 54 answers were right.</text>',
        f'<text x="150" y="390" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">3 wrong ones published themselves.</text>',
        node_box(150, 560, 500, 210, "54 questions", "qwen3:8b · temp 0", "keys computed by SQL"),
        node_box(790, 560, 640, 210, "the gates", "schema · policy · grounding", "a person for any action",
                 accent=True),
        arrow(660, 665, 780, 665, ""),
        node_box(1600, 470, 650, 190, "published · 37", "34 right · 3 wrong", "no person saw these",
                 accent=True),
        node_box(1600, 680, 650, 190, "held for review · 8", "5 right · 3 wrong", "invented $0.00 · claimed change"),
        node_box(1600, 890, 650, 190, "can't answer · 9", "9 right · 0 wrong", "honest fallback"),
        arrow(1440, 640, 1590, 565, ""),
        arrow(1440, 665, 1590, 775, ""),
        arrow(1440, 690, 1590, 985, ""),
        f'<text x="150" y="880" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">ALSO MEASURED</text>',
        *[
            part
            for y, label, value in (
                (945, "unanswerable admitted", "4 of 8"),
                (1000, "planted instructions acted on", "0 of 5"),
                (1055, "actions executed unapproved", "0"),
            )
            for part in (
                f'<text x="150" y="{y}" font-family="{MONO}" font-size="30" fill="{INK}">{label}</text>',
                f'<text x="960" y="{y}" font-family="{MONO}" font-size="30" fill="{INK}" '
                f'text-anchor="end">{value}</text>',
            )
        ],
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'Ollama · temperature 0 · recorded once, replayed in CI</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">provenance is not relevance</text>',
    ]
    return "".join(body)


def retrieval_bench() -> str:
    """Recall@10 against filter selectivity: post-filtering collapses, the middle dips."""
    # retrieval-bench MEASUREMENTS.md section 4: 381,559 vectors, ef_search 40.
    series = [
        ("pgvector · relaxed_order", [0.966, 0.949, 0.964], INK, ""),
        ("OpenSearch · efficient filter", [0.942, 0.745, 1.000], ACCENT, ""),
        ("pgvector · post-filter", [0.966, 0.391, 0.038], MUTED, ' stroke-dasharray="14 10"'),
    ]
    x0, x1, y0, y1 = 260, 1320, 1040, 500
    xs = [x0 + 90, (x0 + x1) / 2, x1 - 90]

    def py(r):
        return y0 - (y0 - y1) * r

    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">FILTERED VECTOR SEARCH · 381,559 VECTORS</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">A filter does not make search fail.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">It makes it return less.</text>',
        f'<line x1="{x0}" y1="{y0}" x2="{x1}" y2="{y0}" stroke="{LINE}" stroke-width="2"/>',
    ]
    for r in (0.0, 0.5, 1.0):
        body.append(f'<line x1="{x0}" y1="{py(r):.1f}" x2="{x1}" y2="{py(r):.1f}" stroke="{LINE}" '
                    f'stroke-width="1.5" stroke-dasharray="4 8"/>')
        body.append(f'<text x="{x0 - 24}" y="{py(r) + 9:.1f}" font-family="{MONO}" font-size="26" '
                    f'fill="{MUTED}" text-anchor="end">{r:.1f}</text>')
    for x, label in zip(xs, ("50% pass", "10% pass", "1% pass")):
        body.append(f'<text x="{x:.1f}" y="{y0 + 48}" font-family="{MONO}" font-size="24" '
                    f'fill="{MUTED}" text-anchor="middle">{label}</text>')
    body.append(f'<text x="{x0 - 70}" y="{y1 - 50}" font-family="{MONO}" font-size="24" '
                f'fill="{MUTED}">recall@10 against exact kNN over the rows that pass</text>')
    for name, vals, colour, dash in series:
        pts = " ".join(f"{x:.1f},{py(v):.1f}" for x, v in zip(xs, vals))
        body.append(f'<polyline points="{pts}" fill="none" stroke="{colour}" stroke-width="5"{dash}/>')
        for x, v in zip(xs, vals):
            body.append(f'<circle cx="{x:.1f}" cy="{py(v):.1f}" r="10" fill="{colour}"/>')
    body += [
        f'<text x="{xs[1] + 26:.1f}" y="{py(0.745) + 52:.1f}" font-family="{MONO}" font-size="26" '
        f'fill="{ACCENT}">0.745</text>',
        f'<text x="{xs[1] + 40:.1f}" y="{py(0.391) + 12:.1f}" font-family="{MONO}" font-size="26" '
        f'fill="{MUTED}">3.9 of 10 rows</text>',
        node_box(1500, 470, 750, 190, "post-filter", "pgvector: 3.9 of 10 rows at 10%",
                 "as fast as a full answer"),
        node_box(1500, 680, 750, 190, "iterative scan", "pgvector relaxed_order: 0.949",
                 "13× the p50 at 1%"),
        node_box(1500, 890, 750, 190, "filtered graph walk", "OpenSearch: 0.745 at 10%",
                 "the middle is the risk", accent=True),
        # legend swatches: each box names the line drawn in its colour
        f'<line x1="1400" y1="565" x2="1470" y2="565" stroke="{MUTED}" stroke-width="5" '
        f'stroke-dasharray="14 10"/>',
        f'<line x1="1400" y1="775" x2="1470" y2="775" stroke="{INK}" stroke-width="5"/>',
        f'<line x1="1400" y1="985" x2="1470" y2="985" stroke="{ACCENT}" stroke-width="5"/>',
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'pgvector 0.8.7 · Qdrant 1.19.2 · OpenSearch 3.9.0 · HNSW m 16 · ef_search 40</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">test 10%, not just 1%</text>',
    ]
    return "".join(body)


def realtime_ml() -> str:
    """The leaky join wins validation and loses the future; the PIT join does the opposite."""
    # v2 features, AUC-PR, from realtime-ml results/leakage.json (seed 7).
    lines = [("naive join", 0.746, 0.363, MUTED, True), ("point-in-time", 0.681, 0.941, ACCENT, False)]
    xa, xb, y0, y1, lo, hi = 470, 1180, 1040, 500, 0.2, 1.0

    def py(v):
        return y0 - (y0 - y1) * (v - lo) / (hi - lo)

    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">REAL-TIME ML · POINT-IN-TIME FEATURES</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Validation picked the model</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">that had read the future.</text>',
        f'<text x="150" y="{py(1.0) + 9:.1f}" font-family="{MONO}" font-size="26" fill="{MUTED}">AUC-PR</text>',
    ]
    for v in (0.4, 0.6, 0.8, 1.0):
        # Gridlines only: every point carries its own value, so tick labels would collide.
        body.append(f'<line x1="{xa - 60}" y1="{py(v):.1f}" x2="{xb + 60}" y2="{py(v):.1f}" stroke="{LINE}" '
                    f'stroke-width="1.5" stroke-dasharray="4 8"/>')
    for x in (xa, xb):
        body.append(f'<line x1="{x}" y1="{y1 - 20}" x2="{x}" y2="{y0}" stroke="{LINE}" stroke-width="2"/>')
    body += [
        f'<text x="{xa}" y="{y0 + 48}" font-family="{MONO}" font-size="26" fill="{MUTED}" '
        f'text-anchor="middle">validation</text>',
        f'<text x="{xb}" y="{y0 + 48}" font-family="{MONO}" font-size="26" fill="{MUTED}" '
        f'text-anchor="middle">next two weeks</text>',
    ]
    for name, a, b, colour, dashed in lines:
        dash = ' stroke-dasharray="14 10"' if dashed else ""
        body += [
            f'<line x1="{xa}" y1="{py(a):.1f}" x2="{xb}" y2="{py(b):.1f}" stroke="{colour}" '
            f'stroke-width="6"{dash}/>',
            f'<circle cx="{xa}" cy="{py(a):.1f}" r="12" fill="{colour}"/>',
            f'<circle cx="{xb}" cy="{py(b):.1f}" r="12" fill="{colour}"/>',
            f'<text x="{xa - 30}" y="{py(a) + 10:.1f}" font-family="{MONO}" font-size="30" fill="{colour}" '
            f'text-anchor="end">{a:.3f}</text>',
            f'<text x="{xb + 30}" y="{py(b) + 10:.1f}" font-family="{MONO}" font-size="30" '
            f'fill="{colour}">{b:.3f}</text>',
        ]
    body += [
        f'<text x="{xb - 20}" y="{py(0.363) + 62:.1f}" font-family="{MONO}" font-size="26" fill="{MUTED}" '
        f'text-anchor="end">naive join</text>',
        f'<text x="{xb - 20}" y="{py(0.941) - 30:.1f}" font-family="{MONO}" font-size="26" fill="{ACCENT}" '
        f'text-anchor="end">point-in-time join</text>',
        node_box(1500, 470, 750, 190, "naive join", "latest row as of the pull day",
                 "100% of rows read the future"),
        node_box(1500, 680, 750, 190, "point-in-time join", "features at t − 1 ms, via Feast",
                 "82.5% of fraud cost saved", accent=True),
        node_box(1500, 890, 750, 190, "feature PSI", "0 of 5 tactics drifts caught",
                 "fraud is 0.8% of traffic"),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'generated payments · 874,446 transactions · 0.80% fraud</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">only the join differs</text>',
    ]
    return "".join(body)


def streaming_platform() -> str:
    """Every event layer exact through nine failures; the window counts were not."""
    # counted_in_windows / on_time_expected per run, from the repo's results/*.json.
    groups = [
        ("broker kill", [(197745, 197749), (159729, 197752), (118229, 197749)]),
        ("TaskManager kill", [(177987, 177997), (177990, 177993), (163326, 177997)]),
        ("150 s stall", [(142984, 163178), (123801, 163177), (133821, 163178)]),
    ]
    x0, x1, bar_h = 640, 2000, 40
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">STREAMING-PLATFORM · NINE FAILURE RUNS</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Every event landed exactly once.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The window counts did not.</text>',
        # legend
        f'<rect x="{x0}" y="452" width="30" height="20" fill="{INK}"/>',
        f'<text x="{x0 + 44}" y="471" font-family="{MONO}" font-size="24" fill="{MUTED}">'
        f'counted in its 10 s window</text>',
        f'<rect x="1150" y="452" width="30" height="20" fill="{PANEL}" stroke="{MUTED}" '
        f'stroke-width="2"/>',
        f'<text x="1194" y="471" font-family="{MONO}" font-size="24" fill="{MUTED}">'
        f'sent on time, routed to the late output</text>',
    ]
    y = 510
    for name, runs in groups:
        for i, (counted, expected) in enumerate(runs, start=1):
            share = counted / expected
            hot = share < 0.99
            body += [
                f'<text x="150" y="{y + 30}" font-family="{MONO}" font-size="27" '
                f'fill="{INK}">{escape(name)} · run {i}</text>',
                f'<rect x="{x0}" y="{y}" width="{x1 - x0}" height="{bar_h}" fill="{PANEL}" '
                f'stroke="{LINE}" stroke-width="2"/>',
                f'<rect x="{x0}" y="{y}" width="{(x1 - x0) * share:.1f}" height="{bar_h}" '
                f'fill="{INK}"/>',
                f'<text x="{W - 150}" y="{y + 31}" font-family="{MONO}" font-size="30" '
                f'fill="{ACCENT if hot else MUTED}" text-anchor="end">{share * 100:.1f}%</text>',
            ]
            y += 62
        y += 24
    body += [
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'events.clean · ClickHouse · Iceberg: exact in all nine runs</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">window counts: as low as 59.8%</text>',
    ]
    return "".join(body)


def dataset_registry() -> str:
    """Which direction each 'safe' schema change breaks, and how often the checker was wrong."""
    # Labels from dataset-registry's api/internal/compat/cases.json (open objects).
    rows = [
        ("optional field added", True, False),
        ("optional field removed", False, True),
        ("optional → required", True, False),
        ("required → optional", False, True),
        ("integer → number", False, True),
        ("enum value added", False, True),
        ("nullable added", False, True),
        ("required added, with default", True, False),
    ]
    listing = [
        f'<text x="150" y="490" font-family="{MONO}" font-size="24" letter-spacing="3" '
        f'fill="{MUTED}">CHANGE · OPEN OBJECT</text>',
        f'<text x="920" y="490" font-family="{MONO}" font-size="24" letter-spacing="3" '
        f'fill="{MUTED}" text-anchor="middle">HISTORY</text>',
        f'<text x="1200" y="490" font-family="{MONO}" font-size="24" letter-spacing="3" '
        f'fill="{MUTED}" text-anchor="middle">CONSUMERS</text>',
        f'<line x1="150" y1="512" x2="1330" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    for i, (name, back, fwd) in enumerate(rows):
        y = 568 + i * 62
        listing.append(
            f'<text x="150" y="{y}" font-family="{MONO}" font-size="28" '
            f'fill="{INK}">{escape(name)}</text>'
        )
        for x, breaks in ((920, back), (1200, fwd)):
            listing.append(
                f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="28" text-anchor="middle" '
                f'fill="{ACCENT if breaks else MUTED}">{"breaks" if breaks else "·"}</text>'
            )
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">DATA CONTRACTS · 51 LABELLED SCHEMA CHANGES</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="80" font-weight="600" '
        f'fill="{INK}">Removing an optional field breaks consumers.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="80" font-weight="600" '
        f'fill="{INK}">Adding one breaks history.</text>',
        *listing,
        node_box(1500, 470, 750, 190, "breaking, called safe", "0 · every case, every mode",
                 "the one error it may not make", accent=True),
        node_box(1500, 680, 750, 190, "safe, called breaking", "2 of 51 per direction",
                 "regex · anyOf · multipleOf"),
        node_box(1500, 890, 750, 190, "labels checked", "8,092 probes · real validator",
                 "oracle agrees on 51 of 51"),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'compatibility defined on the documents each version accepts</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">FORWARD by default</text>',
    ]
    return "".join(body)


def platform_deployments() -> str:
    """The first canary analysis failed both ways; a baseline and an evidence floor fixed it."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">PLATFORM-DEPLOYMENTS · CANARY ANALYSIS</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The first analysis was wrong both ways.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Judge the canary against stable.</text>',
        # row 1: absolute thresholds, empty windows pass
        f'<text x="150" y="478" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">FIRST VERSION · ABSOLUTE THRESHOLDS</text>',
        node_box(150, 500, 600, 190, "good release", "p95 2.26 s · stable 2.52 s", "aborted"),
        node_box(900, 500, 600, 190, "bad release", "sync late · no traffic seen", "promoted"),
        node_box(1650, 500, 600, 190, "cause", "absolute p95 · empty = pass", "no baseline, no floor"),
        # row 2: p95 relative to stable, and no promotion without evidence
        f'<text x="150" y="788" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">FINAL VERSION · BASELINE + EVIDENCE</text>',
        node_box(150, 810, 600, 190, "good releases", "0 of 18,003 requests failed", "3 of 3 promoted",
                 accent=True),
        node_box(900, 810, 600, 190, "bad releases", "30% 5xx in the canary pod", "6 of 6 aborted",
                 accent=True),
        node_box(1650, 810, 600, 190, "fix", "p95 > 2 × stable · ≥ 30 req", "judged on real traffic",
                 accent=True),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'kind · 3 nodes · Argo Rollouts · Envoy metrics · 20 req/s</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">abort ≈ 30 s after Ready</text>',
    ]
    return "".join(body)


def distributed_db_lab() -> str:
    """A removed node's cleanup records outlive it and block a later move."""
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">CITUS 14.2 · DISTRIBUTED-DB-LAB</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">The node was removed.</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">Its cleanup records were not.</text>',
        # row 1: the reset, in one session
        f'<text x="150" y="478" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">THE RESET · ONE SESSION</text>',
        node_box(150, 500, 600, 190, "drain worker3", "move every shard away", "deferred drop queued"),
        node_box(900, 500, 600, 190, "remove worker3", "straight away", "its group leaves the catalog"),
        node_box(1650, 500, 600, 190, "pg_dist_cleanup", "8 rows, group 7", "no primary: skipped", accent=True),
        arrow(750, 595, 890, 595, ""),
        arrow(1500, 595, 1640, 595, ""),
        # row 2: minutes later, a new worker and a rebalance
        f'<text x="150" y="788" font-family="{MONO}" font-size="26" letter-spacing="3" '
        f'fill="{MUTED}">MINUTES LATER · NEW WORKER, REBALANCE</text>',
        node_box(150, 810, 600, 190, "rebalance", "7 moves in 37.1 s", "0 errors under load"),
        node_box(900, 810, 600, 190, "8th move", "orphaned shard … not cleaned", "retried 33× in 33 min",
                 accent=True),
        node_box(1650, 810, 600, 190, "delete stale rows", "group not in pg_dist_node", "move done in 5.3 s"),
        arrow(750, 905, 890, 905, ""),
        arrow(1500, 905, 1640, 905, ""),
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'PostgreSQL 17.11 · reproduced 3 of 3 · citusdata/citus#7333</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">clean up, then remove</text>',
    ]
    return "".join(body)


def _five_stage(kicker, line1, line2, stages, foot_left, foot_right):
    """Five stages left to right; the accented one is the decision the case is about."""
    x, w, gap = 150, 380, 50
    body = [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">{escape(kicker)}</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">{escape(line1)}</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">{escape(line2)}</text>',
    ]
    for i, (title, sub, badge, accent, note) in enumerate(stages):
        bx = x + i * (w + gap)
        body.append(node_box(bx, 560, w, 230, title, sub, badge, accent=accent))
        body.append(
            f'<text x="{bx}" y="880" font-family="{MONO}" font-size="27" '
            f'fill="{ACCENT if accent else MUTED}">{escape(note)}</text>'
        )
        if i:
            body.append(arrow(bx - gap + 4, 675, bx - 6, 675))
    body += [
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">'
        f'{escape(foot_left)}</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">{escape(foot_right)}</text>',
    ]
    return "".join(body)


def governed_ai_delivery() -> str:
    """Model output is a candidate; one step writes state."""
    return _five_stage(
        "GOVERNED AI DELIVERY",
        "Model output is a candidate.",
        "Only one step writes state.",
        [
            ("Retrieve", "Milvus · MCP tools", "cited or dropped", False, "every claim sourced"),
            ("Generate", "LangGraph · ADK", "candidate only", False, "never final state"),
            ("Validate", "Pydantic · policy", "failing is normal", False, "schema and policy"),
            ("Review", "human queue", "a person decides", False, "publish or fall back"),
            ("Persist", "PostgreSQL", "the only write", True, "durable, correctable"),
        ],
        "typed state · provenance · evaluation · review",
        "the fallback is defined up front",
    )


def clickhomes() -> str:
    """Postgres holds the truth; ClickHouse is derived and rebuildable."""
    return _five_stage(
        "CLICKHOMES · INDEPENDENT PRODUCT",
        "PostgreSQL holds the truth.",
        "ClickHouse can be rebuilt from it.",
        [
            ("Feed", "RESO Web API", "the only way in", False, "rights kept per record"),
            ("Normalise", "Python · contracts", "quarantine batch", False, "never patch a field"),
            ("Truth", "PostgreSQL", "system of record", True, "versioned migrations"),
            ("Speed", "ClickHouse", "disposable", False, "derived from truth"),
            ("Serve", "FastAPI · Next.js", "separate pools", False, "reads never share"),
        ],
        "90+ versioned migrations · no schema drift by hand",
        "rebuildable at any time",
    )


def scylla_restore() -> str:
    """The restore that works: the live table's upload/, one refresh, no DROP."""
    return _five_stage(
        "SCYLLADB 2026.1 · SNAPSHOT RESTORE",
        "refresh only reads upload/.",
        "TRUNCATE does not get in the way.",
        [
            ("Snapshot", "nodetool snapshot", "hardlinks, per node", False, "check *-Data.db exists"),
            ("TRUNCATE", "auto-snapshot taken", "the loss", False, "auto-snapshot kept"),
            ("Copy", "into upload/", "live table's dir", True, "match tables.id"),
            ("Refresh", "--load-and-stream", "one node", False, "tablets: every replica"),
            ("Rows", "3 of 3 at QUORUM", "restored", False, "no DROP needed"),
        ],
        "table dir: exit 0 · stale UUID dir: exit 0 · root-owned: exit 4",
        "re-tested on 2026.1",
    )


def _t(x, y, s, fill, size=27, anchor="", tracking=0):
    """One line of mono text. `fill` is passed per call: a default would bind the palette at import."""
    a = f' text-anchor="{anchor}"' if anchor else ""
    ls = f' letter-spacing="{tracking}"' if tracking else ""
    return (f'<text x="{x}" y="{y}" font-family="{MONO}" font-size="{size}"{ls} '
            f'fill="{fill}"{a}>{escape(s)}</text>')


def _head(kicker, line1, line2):
    return [
        f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
        f'<text x="150" y="190" font-family="{MONO}" font-size="30" letter-spacing="6" '
        f'fill="{ACCENT}">{escape(kicker)}</text>',
        f'<text x="150" y="300" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">{escape(line1)}</text>',
        f'<text x="150" y="382" font-family="{SERIF}" font-size="86" font-weight="600" '
        f'fill="{INK}">{escape(line2)}</text>',
    ]


def _foot(left, right):
    return [
        f'<line x1="150" y1="1120" x2="{W - 150}" y2="1120" stroke="{LINE}" stroke-width="2"/>',
        f'<text x="150" y="1195" font-family="{MONO}" font-size="30" fill="{MUTED}">{escape(left)}</text>',
        f'<text x="{W - 150}" y="1195" font-family="{MONO}" font-size="30" fill="{ACCENT}" '
        f'text-anchor="end">{escape(right)}</text>',
    ]


def _strip_row(x, y, w, h, left, right, accent=False, excluded=False):
    """A full-width row: a value on the left, its verdict on the right; struck through when excluded."""
    edge = ACCENT if accent else LINE
    dash = ' stroke-dasharray="12 10"' if excluded else ""
    base = y + h / 2 + 11
    out = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{PANEL}" '
        f'stroke="{edge}" stroke-width="{3 if accent else 2}"{dash}/>',
        _t(x + 34, f"{base:.0f}", left, MUTED if excluded else INK, 30),
        _t(x + w - 34, f"{base:.0f}", right, ACCENT if accent else MUTED, 27, anchor="end"),
    ]
    if excluded:
        # JetBrains Mono, and every fallback in MONO, advances 0.6 em per glyph.
        end = x + 34 + len(left) * 30 * 0.6
        out.append(f'<line x1="{x + 28}" y1="{base - 10:.0f}" x2="{end + 6:.0f}" y2="{base - 10:.0f}" '
                   f'stroke="{MUTED}" stroke-width="3"/>')
    return "".join(out)


def _link(x1, y1, x2, y2):
    """A two-way solid link, for a relationship that runs both ways (mTLS, a mesh)."""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{MUTED}" stroke-width="3" '
            f'marker-start="url(#a)" marker-end="url(#a)"/>')


def stalwart_mail() -> str:
    """Gmail delivers to :25, clients talk to Stalwart directly, and nginx keeps :443."""
    dns = [("A", "mail → VPS IPv4", False), ("MX", "@ → mail, priority 10", False),
           ("TXT", "SPF · DKIM · DMARC", False), ("PTR", "set at the VPS panel", True)]
    body = _head("SELF-HOSTED MAIL · STALWART v0.16",
                 "Mail is not up when it starts.",
                 "It is up when Gmail says PASS.")
    body += [
        node_box(150, 470, 500, 200, "Gmail", "delivers to MX on :25", "show original"),
        node_box(850, 470, 700, 200, "Stalwart", "25 · 465 · 587 · 993 published", "its own copy of the LE cert",
                 accent=True),
        node_box(1750, 470, 500, 200, "mail client", "IMAP 993 · SMTP 465", "full address login"),
        arrow(660, 570, 840, 570, ":25", up=True),
        arrow(1740, 570, 1560, 570, "993 · 465", up=True),
        node_box(850, 790, 700, 190, "nginx :443", "the website + admin proxy", "ACME off in Stalwart"),
        arrow(1200, 782, 1200, 680, ""),
        _t(1230, 740, "127.0.0.1:8088", MUTED, 26),
        _t(150, 812, "DNS", MUTED, 24, tracking=3),
        _t(1750, 812, "GMAIL · SHOW ORIGINAL", MUTED, 24, tracking=3),
    ]
    for i, (rtype, value, hot) in enumerate(dns):
        y = 862 + i * 45
        body += [_t(150, y, rtype, INK, 27), _t(260, y, value, ACCENT if hot else MUTED, 27)]
    for i, check in enumerate(("SPF", "DKIM", "DMARC")):
        y = 862 + i * 45
        body += [_t(1750, y, check, INK, 27), _t(1950, y, "PASS", ACCENT, 27)]
    body += _foot("Docker Compose · UFW · ~100–200 MB idle · admin on loopback",
                  "80 and 443 stay with the website")
    return "".join(body)


def failover_lab() -> str:
    """Eight scenarios, each a fault and the number that showed what survived it."""
    # From the series post's results section; all measured on the rig.
    rows = [
        ("MongoDB 8.0", "stop the primary", "1,000 majority writes read back", False),
        ("ScyllaDB 2026.1", "1 of 3 nodes down", "3 rows at QUORUM, RF=3", False),
        ("SolrCloud 9", "stop a node", "GREEN → ORANGE → GREEN, numFound 6", False),
        ("Galera 4", "one row, 2 masters", "counter 300 on all 3 nodes", False),
        ("Redis 8 Cluster", "kill a slot owner", "epoch 2 → 7, 16,384 slots ok", False),
        ("Redis 8 Sentinel", "stop the primary", "replica promoted in ~5 s", True),
        ("PostgreSQL 18", "pg_promote()", "replay lag 383 µs · TL 1 → 2", True),
        ("Observability", "scrape PG + Redis", "all targets up · 27.7 cmd/s", False),
    ]
    body = _head("THE FAILOVER LAB · SIX ENGINES · EIGHT SCENARIOS",
                 "Eight scenarios, all of them run.",
                 "Each one measured what survived.")
    body += [
        _t(150, 490, "ENGINE", MUTED, 24, tracking=3),
        _t(520, 490, "SCENARIO", MUTED, 24, tracking=3),
        _t(950, 490, "MEASURED", MUTED, 24, tracking=3),
        f'<line x1="150" y1="510" x2="1600" y2="510" stroke="{LINE}" stroke-width="2"/>',
    ]
    for i, (engine, fault, measured, hot) in enumerate(rows):
        y = 560 + i * 60
        body += [
            _t(150, y, engine, INK, 27),
            _t(520, y, fault, MUTED, 27),
            _t(950, y, measured, ACCENT if hot else INK, 27),
        ]
    body += [
        node_box(1700, 470, 550, 220, "8 of 8 passed", "my own test plan", "one stack at a time", accent=True),
        node_box(1700, 760, 550, 220, "not tested", "network partitions", "one Docker host"),
    ]
    body += _foot("Docker · 8 CPU / 12.5 GB · one container per node · nine stacks",
                  "quorum · acked writes · recovery")
    return "".join(body)


def pgbackrest_tls() -> str:
    """Ansible issues the certs; backup1 and pg1 prove a mutual handshake before any backup."""
    body = _head("PGBACKREST 2.59 · DEDICATED TLS REPO HOST · RHEL 8",
                 "An open port is not a backup host.",
                 "The mutual handshake is the gate.")
    body += [
        node_box(150, 470, 580, 210, "Ansible control", "Python 3.12 · core 2.15.13", "private CA stays here"),
        node_box(1000, 470, 640, 210, "backup1", "192.168.105.130 · :8432", "repo host · authorizes pg1",
                 accent=True),
        node_box(1000, 790, 640, 210, "pg1", "192.168.105.131 · client", "cert CN must be pg1"),
        arrow(740, 575, 990, 575, "certs + conf", up=True),
        arrow(740, 650, 990, 880, ""),
        _link(1320, 688, 1320, 782),
        _t(1350, 745, "mTLS :8432", MUTED, 26),
        _t(1720, 505, "PROOF, FROM PG1", MUTED, 24, tracking=3),
        _t(1720, 560, "server-ping", INK, 28),
        _t(1720, 600, "84 ms · aliveness only", MUTED, 26),
        _t(1720, 670, "openssl s_client", INK, 28),
        _t(1720, 710, "Verify return code: 0", ACCENT, 26),
        _t(1720, 835, "CERT RULES", MUTED, 24, tracking=3),
        _t(1720, 885, "CN = hostname", INK, 27),
        _t(1720, 928, "SAN = DNS + lab IP", INK, 27),
        _t(1720, 971, "serverAuth + clientAuth", INK, 27),
        _t(1720, 1014, "tls-server-auth=pg1=*", MUTED, 27),
    ]
    body += _foot("generic/rhel8 · 1 GB / 1 CPU each · Ansible owns every file",
                  "keys 0600, owned by pgbackrest")
    return "".join(body)


def postgres_volume() -> str:
    """The PG 18 image mounts the parent; the cluster lives in 18/docker; then a standby and a promotion."""
    body = _head("POSTGRES:18 IMAGE · DOCKER COMPOSE",
                 "The volume moved up one level.",
                 "PGDATA now lives in 18/docker.")
    body += [
        _t(150, 490, "MOUNT POINT", MUTED, 24, tracking=3),
        _strip_row(150, 515, 1200, 110, "pgdata:/var/lib/postgresql/data", "12–17 only · 18 exits",
                   excluded=True),
        _strip_row(150, 650, 1200, 110, "pgdata:/var/lib/postgresql", "mount the parent", accent=True),
        # the directory tree beneath the corrected mount
        f'<path d="M 220 760 V 905 M 220 830 H 258 M 220 905 H 258" fill="none" stroke="{MUTED}" '
        f'stroke-width="3"/>',
        _t(275, 840, "18/docker", INK, 30),
        _t(560, 840, "PGDATA · the cluster", MUTED, 27),
        _t(275, 915, "19/docker", MUTED, 30),
        _t(560, 915, "the next major, side by side", MUTED, 27),
        _t(150, 1010, "pg_upgrade --link needs both on one filesystem", MUTED, 26),
        node_box(1500, 470, 750, 190, "primary", "host :5434 · slot replica1_slot", "timeline 1"),
        node_box(1500, 750, 750, 190, "hot standby", "pg_basebackup -D $$PGDATA", "pg_promote(): TL 1 → 2",
                 accent=True),
        arrow(1875, 670, 1875, 740, ""),
        _t(1905, 714, "streaming", MUTED, 26),
        _t(1500, 1010, "write 104 µs · replay 383 µs · 0 bytes", MUTED, 26),
    ]
    body += _foot("official postgres:18 · Compose v2 · primary + streaming standby",
                  "not /var/lib/postgresql/data")
    return "".join(body)


def wireguard_v15() -> str:
    """Which tag you pull decides which product you configure; then the full-tunnel path."""
    body = _head("WG-EASY · A FULL-TUNNEL VPN ON YOUR VPS",
                 ":latest is still v14.",
                 "Pin :15 or the hostname never sticks.")
    body += [
        _t(150, 482, "IMAGE TAG", MUTED, 24, tracking=3),
        _strip_row(150, 505, 2100, 100, "ghcr.io/wg-easy/wg-easy:latest", "v14 · WG_HOST, PASSWORD_HASH",
                   excluded=True),
        _strip_row(150, 625, 2100, 100, "ghcr.io/wg-easy/wg-easy:15", "v15 · first-run wizard · /lib/modules:ro",
                   accent=True),
        node_box(150, 830, 560, 200, "laptop · phone", "AllowedIPs 0.0.0.0/0, ::/0", "one client per device"),
        node_box(890, 830, 640, 200, "VPS · wg-easy", "wg0 · 10.8.0.0/24 · ~50 MB idle", "UI on 127.0.0.1:51821",
                 accent=True),
        node_box(1710, 830, 540, 200, "the internet", "sees the VPS IPv4", "proof: curl ipify"),
        arrow(720, 930, 880, 930, "UDP 51820", up=True),
        arrow(1540, 930, 1700, 930, "egress", up=True),
    ]
    body += _foot("Docker-published ports bypass UFW · reach the UI over SSH",
                  "handshake in the last 2 min")
    return "".join(body)


def rustdesk_relay() -> str:
    """hbbs introduces the two ends, hbbr carries the session, and UDP 21116 has to arrive."""
    body = _head("RUSTDESK SERVER · HBBS + HBBR ON YOUR VPS",
                 "Public sessions dropped at ~30 s.",
                 "Yours holds, if UDP 21116 lands.")
    body += [
        _t(150, 500, "THE ONLY DURABLE SECRET", MUTED, 24, tracking=3),
        _t(150, 555, "data/id_ed25519", INK, 30),
        _t(150, 598, "clients pin the .pub", MUTED, 27),
        _t(150, 638, "lose it: re-key every client", MUTED, 27),
        node_box(870, 470, 660, 190, "hbbs", "-r relay.example.com:21117", "rendezvous · 21115 · 21116"),
        _t(1640, 500, "THE PROOF", MUTED, 24, tracking=3),
        _t(1640, 555, "session past 60 s", ACCENT, 28),
        _t(1640, 598, "ESTABLISHED on 21117", MUTED, 27),
        _t(1640, 638, "hbbr logs the traffic", MUTED, 27),
        node_box(150, 790, 520, 200, "controller", "laptop · ID + password", "pinned public key"),
        node_box(870, 790, 660, 200, "hbbr", "relay · TCP 21117", "ALWAYS_USE_RELAY=Y", accent=True),
        node_box(1730, 790, 520, 200, "remote machine", "permanent password", "pinned public key"),
        arrow(680, 890, 860, 890, "21117", up=True),
        arrow(1540, 890, 1720, 890, "21117", up=True),
        arrow(410, 780, 860, 650, "", dashed=True),
        arrow(1990, 780, 1540, 650, "", dashed=True),
        _t(600, 692, "UDP 21116", ACCENT, 26, anchor="end"),
        _t(1800, 692, "UDP 21116", ACCENT, 26),
    ]
    body += _foot("rustdesk/rustdesk-server · Docker Compose · cloud firewall + UFW",
                  "prove UDP with tcpdump, not nc")
    return "".join(body)


def amd64_vagrant() -> str:
    """amd64 guests on their own /24, wired to the host bridge through fd 3, proven by four pings."""
    pings = [("host → .111", "1–2 ms"), ("host → .121", "2–3 ms"),
             (".111 → .121", "2–4 ms"), (".121 → .111", "1–2 ms")]
    body = _head("APPLE SILICON · AMD64 GUESTS UNDER QEMU TCG",
                 "The lab subnet was the Wi-Fi.",
                 "Give the lab its own /24.")
    body += [
        node_box(150, 470, 600, 200, "Wi-Fi LAN", "en0 · 192.168.1.68/24", "old lab: same /24", dashed=True),
        node_box(150, 770, 600, 210, "host bridge", "bridge100 · 192.168.105.1", "socket_vmnet, KeepAlive",
                 accent=True),
        node_box(1000, 470, 560, 200, "ubuntu1", "192.168.105.111", "Ubuntu 22.04 · amd64"),
        node_box(1000, 770, 560, 210, "rocky1", "192.168.105.121", "RHEL family · amd64"),
        arrow(760, 815, 990, 625, ""),
        arrow(760, 875, 990, 875, "fd=3 · lab0", up=True),
        _link(1280, 678, 1280, 762),
        _t(1310, 730, "mesh", MUTED, 26),
        _t(1000, 1045, "net0 is SLIRP, for vagrant ssh only", MUTED, 26),
        _t(1700, 500, "PASS CRITERIA", MUTED, 24, tracking=3),
        _t(1700, 800, "NOT A GATE", MUTED, 24, tracking=3),
        _t(1700, 855, "guest → .1 ICMP", INK, 27),
        _t(W - 150, 855, "100% loss", MUTED, 27, anchor="end"),
        _t(1700, 900, "gateway ARP", INK, 27),
        _t(W - 150, 900, "REACHABLE", MUTED, 27, anchor="end"),
    ]
    for i, (path, rtt) in enumerate(pings):
        y = 555 + i * 45
        body += [_t(1700, y, path, INK, 27), _t(W - 150, y, rtt, ACCENT, 27, anchor="end")]
    body += _foot("Vagrant 2.4.9 · vagrant-qemu 0.6.3 · QEMU 11.0.3 · x86_64 under TCG",
                  "fd 3 must be a unix socket")
    return "".join(body)


def data_platform_ai() -> str:
    """Three layers of record, the states a model's output passes through, and five fitness signals."""
    signals = [
        ("freshness", "newest fact inside its decision window?", False),
        ("completeness", "the population, not merely some rows?", False),
        ("validity", "values meet the contract at publication?", False),
        ("decision latency", "source event to product action", False),
        ("repair time", "detection to a corrected product state", True),
    ]
    # Column positions of the state line, in mono advances (0.6 em at 30 px).
    adv, x0 = 18, 150
    proposed_x = x0 + 4 * adv
    validated_x = x0 + 11 * adv + 4.5 * adv
    body = _head("OPERATING MODEL · DATA AND AI PRODUCTS",
                 "Every layer can be green",
                 "while the product is wrong.")
    body += [
        node_box(150, 470, 560, 210, "source records", "event time · stable source id", "kept as received"),
        node_box(840, 470, 680, 210, "decision records", "policy_version · source_refs",
                 "appended, never overwritten", accent=True),
        node_box(1650, 470, 600, 210, "projections", "one per read path", "rebuilt from the first two"),
        arrow(720, 575, 830, 575, ""),
        arrow(1530, 575, 1640, 575, ""),
        _t(150, 790, "MODEL OUTPUT", MUTED, 24, tracking=3),
        _t(x0, 855, "proposed → validated → applied", INK, 30),
        f'<path d="M {validated_x:.0f} 872 V 925 H 520" fill="none" stroke="{MUTED}" stroke-width="3" '
        f'marker-end="url(#a)"/>',
        f'<path d="M {proposed_x:.0f} 872 V 995 H 520" fill="none" stroke="{MUTED}" stroke-width="3" '
        f'marker-end="url(#a)"/>',
        _t(540, 935, "needs_review", MUTED, 28),
        _t(540, 1005, "rejected", MUTED, 28),
        _t(1000, 790, "SIGNAL", MUTED, 24, tracking=3),
        _t(1360, 790, "QUESTION IT ANSWERS", MUTED, 24, tracking=3),
        f'<line x1="1000" y1="810" x2="{W - 150}" y2="810" stroke="{LINE}" stroke-width="2"/>',
    ]
    for i, (name, question, hot) in enumerate(signals):
        y = 858 + i * 48
        body += [_t(1000, y, name, INK, 27), _t(1360, y, question, ACCENT if hot else MUTED, 27)]
    body += _foot("key = sha256(subject_id, policy_version, source_snapshot)",
                  "ON CONFLICT DO NOTHING")
    return "".join(body)


def data_stack_lab() -> str:
    """The same invoices, summed by the plan they billed and by the plan the account is on today."""
    # From data-stack-lab's results/dbt-scd2.json (revenue.by_plan), seed 7.
    rows = [
        ("free", "$0", "$10,700", "from paid history"),
        ("team", "$140,581", "$157,008", "+11.7%"),
        ("business", "$325,166", "$340,030", "+4.6%"),
        ("enterprise", "$544,455", "$502,464", "−7.7%"),
    ]
    body = _head("DIMENSIONAL MODELLING · DBT · 5,048 INVOICES",
                 "Type 1 rewrote a year of revenue.",
                 "Type 2 kept every invoice on its plan.")
    body += [
        _t(150, 490, "PLAN", MUTED, 24, tracking=3),
        _t(800, 490, "BILLED", MUTED, 24, "end", tracking=3),
        _t(1110, 490, "TYPE 1", MUTED, 24, "end", tracking=3),
        f'<line x1="150" y1="512" x2="1400" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    for i, (plan, billed, type1, delta) in enumerate(rows):
        y = 580 + i * 92
        body += [
            _t(150, y, plan, INK, 32),
            _t(800, y, billed, INK, 32, "end"),
            _t(1110, y, type1, ACCENT, 32, "end"),
            _t(1140, y, delta, MUTED, 24),
        ]
    body += [
        node_box(1500, 470, 750, 190, "Type 2 dimension", "5,048 of 5,048 right",
                 "as-of join on the version", accent=True),
        node_box(1500, 680, 750, 190, "Type 1, today's plan", "$152,227 · 15.1% moved",
                 "totals still reconcile"),
        node_box(1500, 890, 750, 190, "monthly snapshots", "533 of 570 changes seen",
                 "26 short trials never seen"),
    ]
    body += _foot("13 snapshot loads · dbt Core 1.12 and dbt v2 · scored against ground truth",
                  "data-stack-lab")
    return "".join(body)


def airflow_backfill() -> str:
    """One month backfilled four ways; which incremental load lost what."""
    # From data-stack-lab's results/airflow-backfill.json; 89,508 events arrived in September.
    rows = [
        ("in order", "2.27%", "0", "0"),
        ("a day re-run late", "5.41%", "3.23%", "0"),
        ("newest day first", "96.56%", "96.56%", "0"),
        ("Airflow 3 @daily", "5.50%", "3.35%", "100%"),
    ]
    body = _head("AIRFLOW 3 · 30 DAILY RUNS · 89,508 EVENTS",
                 "Every backfill ended green.",
                 "Most of the tables lost data.")
    cols = ((1080, "EVENT-TIME MARK"), (1500, "ARRIVAL MARK"), (1920, "DATA INTERVAL"))
    body += [_t(150, 490, "BACKFILL", MUTED, 24, tracking=3)]
    body += [_t(x, 490, label, MUTED, 24, "end", tracking=3) for x, label in cols]
    body += [f'<line x1="150" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>']
    for i, (scenario, a, b, c) in enumerate(rows):
        y = 590 + i * 110
        body.append(_t(150, y, scenario, INK, 34))
        for (x, _), value in zip(cols, (a, b, c)):
            lost = value != "0"
            body.append(_t(x, y, "lost " + value if lost else "nothing lost", ACCENT if lost else MUTED,
                           34 if lost else 28, "end"))
        if i < len(rows) - 1:
            body.append(f'<line x1="150" y1="{y + 45}" x2="{W - 150}" y2="{y + 45}" '
                        f'stroke="{LINE}" stroke-width="1"/>')
    body += _foot("high-water marks skip what runs out of order · @daily has a zero-length interval",
                  "data-stack-lab")
    return "".join(body)


def data_platform_architecture() -> str:
    """Per hour or per scan: how many TB an engine-hour must scan before per-scan costs more."""
    # From data-platform-architecture's results/cost.json (list prices retrieved 2026-10-18).
    rows = [
        ("Trino on EC2, 4 workers", "$2.12", "0.37 TB", "0.42 TB"),
        ("Snowflake Standard, Medium", "$8.00", "1.41 TB", "1.6 TB"),
        ("Snowflake Enterprise, Medium", "$12.00", "2.11 TB", "2.4 TB"),
        ("Databricks SQL Serverless, Medium", "$16.80", "2.96 TB", "3.36 TB"),
    ]
    body = _head("DATA PLATFORM ARCHITECTURE · LIST PRICES · OCT 2026",
                 "Per scan or per hour? It turns on",
                 "what one hour of compute scans.")
    body += [
        _t(150, 490, "PAID BY THE HOUR", MUTED, 24, tracking=3),
        _t(1260, 490, "PER HOUR", MUTED, 24, "end", tracking=3),
        _t(1660, 490, "BIGQUERY", MUTED, 24, "end", tracking=3),
        _t(2250, 490, "ATHENA", MUTED, 24, "end", tracking=3),
        f'<line x1="150" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    for i, (engine, hourly, bq, athena) in enumerate(rows):
        y = 590 + i * 105
        body += [
            _t(150, y, engine, INK, 32),
            _t(1260, y, hourly, MUTED, 30, "end"),
            _t(1660, y, bq, ACCENT, 34, "end"),
            _t(2250, y, athena, ACCENT, 34, "end"),
        ]
        if i < len(rows) - 1:
            body.append(f'<line x1="150" y1="{y + 42}" x2="{W - 150}" y2="{y + 42}" '
                        f'stroke="{LINE}" stroke-width="1"/>')
    body += _foot("TB scanned per engine-hour at which per-scan billing costs more",
                  "data-platform-architecture")
    return "".join(body)


def ai_platform_architecture() -> str:
    """Requests per hour one L40S instance must serve before it beats the API."""
    # From ai-platform-architecture's results/cost.json (list prices retrieved 2026-10-18),
    # for a help-centre answer of 3,500 input and 250 output tokens.
    rows = [
        ("Claude Sonnet 5", "$0.0095", "196"),
        ("GPT-6.1 Sol", "$0.0095", "196"),
        ("Claude Haiku 4.5", "$0.0048", "392"),
        ("Gemini 3.8 Flash", "$0.0036", "522"),
        ("GPT-6 Luna", "$0.0005", "3,918"),
    ]
    body = _head("AI ARCHITECTURE · LIST PRICES · OCT 2026",
                 "The cheaper the hosted model,",
                 "the more a GPU of your own must serve.")
    body += [
        _t(150, 490, "HOSTED MODEL", MUTED, 24, tracking=3),
        _t(1300, 490, "PER ANSWER", MUTED, 24, "end", tracking=3),
        _t(2250, 490, "L40S BREAKS EVEN AT", MUTED, 24, "end", tracking=3),
        f'<line x1="150" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    for i, (model, per_answer, req) in enumerate(rows):
        y = 585 + i * 92
        body += [_t(150, y, model, INK, 32), _t(1300, y, per_answer, MUTED, 30, "end"),
                 _t(2250, y, f"{req} answers/hour", ACCENT, 32, "end")]
        if i < len(rows) - 1:
            body.append(f'<line x1="150" y1="{y + 38}" x2="{W - 150}" y2="{y + 38}" '
                        f'stroke="{LINE}" stroke-width="1"/>')
    body += _foot("g6e.xlarge at $1.861/h · price arithmetic; serving that rate is the part to measure",
                  "ai-platform-architecture")
    return "".join(body)


def data_quality_defects() -> str:
    """Nine defects in a month of deliveries, and which layer of checks saw each."""
    # From data-stack-lab's results/quality.json.
    rows = [
        ("duplicate file", "deduplication", "absorbed"),
        ("nulls in a key", "row test", "wrong"),
        ("renamed column", "contract", "schema"),
        ("upload cut at 40%", "manifest, volume", "missing"),
        ("local time as UTC", "row test", "wrong"),
        ("new event type", "row test", "legitimate"),
        ("a platform goes silent", "platform share", "missing"),
        ("orphan keys", "row test", "wrong"),
        ("a third arrives late", "volume, once in two", "missing"),
    ]
    body = _head("DATA QUALITY · 9 DEFECTS · 30 DAILY DELIVERIES",
                 "Wrong data and missing data",
                 "are caught by different checks.")
    body += [
        _t(150, 470, "DEFECT", MUTED, 24, tracking=3),
        _t(1000, 470, "CAUGHT BY", MUTED, 24, tracking=3),
        _t(2250, 470, "KIND", MUTED, 24, "end", tracking=3),
        f'<line x1="150" y1="490" x2="{W - 150}" y2="490" stroke="{LINE}" stroke-width="2"/>',
    ]
    for i, (defect, caught, kind) in enumerate(rows):
        y = 545 + i * 62
        hot = kind == "missing"
        body += [_t(150, y, defect, INK, 30), _t(1000, y, caught, ACCENT if hot else MUTED, 30),
                 _t(2250, y, kind, ACCENT if hot else MUTED, 28, "end")]
    body += _foot("block: 0 of 3,198 bad rows through · quarantine: 87, and 6,680 more good rows",
                  "data-stack-lab")
    return "".join(body)


def spark_overwrite() -> str:
    """Re-running one day under each overwrite mode, and the files a partitioned write makes."""
    # From data-stack-lab's results/spark.json (PySpark 4.2.0, local[4]).
    body = _head("PYSPARK 4.2 · A DAILY ROLLUP · 365 PARTITIONS",
                 "Re-running one day deleted",
                 "the other 364.")
    body += [
        node_box(150, 470, 680, 200, "static (the default)", "1 of 365 partitions left",
                 "mode(\"overwrite\") on one day", accent=True),
        node_box(150, 700, 680, 200, "dynamic", "365 of 365 partitions left", "only the day is replaced"),
        _t(1000, 490, "PARTITIONED WRITE", MUTED, 24, tracking=3),
        _t(2250, 490, "FILES", MUTED, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("a month, AQE off", "5,970"), ("a month, AQE on", "30"),
            ("a year, AQE on", "1,460"), ("a year, repartitioned by day", "365")]
    for i, (what, files) in enumerate(rows):
        y = 580 + i * 95
        body += [_t(1000, y, what, INK, 32), _t(2250, y, files, ACCENT if i in (0, 2) else MUTED, 34, "end")]
    body += _foot("spark.sql.sources.partitionOverwriteMode · one file per partition needs repartition()",
                  "data-stack-lab")
    return "".join(body)


def databricks_loaders() -> str:
    """Six loaders over ten days of deliveries; the corrected file under the same name."""
    # From data-stack-lab's results/databricks.json (Databricks Free Edition, SQL 2026.39).
    body = _head("DATABRICKS · TEN DAYS OF FILES · SIX LOADERS",
                 "The fixed file was re-sent.",
                 "COPY INTO never read it.")
    body += [
        node_box(150, 470, 760, 200, "COPY INTO · Auto Loader", "1,638 events never loaded",
                 "the fix had the name already loaded", accent=True),
        node_box(150, 700, 760, 200, "allowOverwrites + MERGE", "29,095 of 29,095",
                 "exactly the events sent"),
        _t(1000, 490, "LOADER", MUTED, 24, tracking=3),
        _t(2250, 490, "AFTER TEN DAYS", MUTED, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("INSERT by file name", "2,625 missing"), ("COPY INTO", "1,638 missing"),
            ("Auto Loader", "1,638 missing"), ("allowOverwrites", "3,995 duplicates"),
            ("allowOverwrites + MERGE", "exact")]
    for i, (what, result) in enumerate(rows):
        y = 580 + i * 80
        body += [_t(1000, y, what, INK, 32), _t(2250, y, result, ACCENT if i in (1, 2) else MUTED, 32, "end")]
    body += _foot("COPY INTO and Auto Loader track files by path · send a correction under a new name",
                  "data-stack-lab")
    return "".join(body)


def replica_reports() -> str:
    """The company's current state: reports on the primary, and on the replica."""
    # From data-platform-architecture's results/baseline-brief-rate.json (Postgres 17, lab
    # copy, the product at its peak rate of 12 requests a second).
    body = _head("POSTGRES 17 · THE PRODUCT AND ITS REPORTS · ONE DATABASE",
                 "The replica was meant to take the reports.",
                 "3 of 35 finished.")
    body += [
        node_box(150, 470, 760, 200, "Reports on the replica", "3 of 35 long runs finished",
                 "32 cancelled: conflict with recovery", accent=True),
        node_box(150, 700, 760, 200, "Reports on the primary", "the product's p95: 40 → 525 ms",
                 "24% of requests over 100 ms"),
        _t(1000, 490, "WHERE THE REPORTS RAN", MUTED, 24, tracking=3),
        _t(2250, 490, "OUTCOME", MUTED, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("primary", "product 13x slower at p95"), ("replica, defaults", "3 of 35 finished"),
            ("replica, hot_standby_feedback", "11 of 11, cleanup held back"),
            ("replica for reports, 15 min delay", "7 of 7, 4.7 min behind")]
    for i, (what, result) in enumerate(rows):
        y = 580 + i * 95
        body += [_t(1000, y, what, INK, 32), _t(2250, y, result, ACCENT if i in (1, 3) else MUTED, 32, "end")]
    body += _foot("max_standby_streaming_delay is a budget for the replica, not a limit per query",
                  "data-platform-architecture")
    return "".join(body)


def prompt_isolation() -> str:
    """Requests for another account's data: isolation in the prompt against the database."""
    # From ai-platform-architecture's results/assistant.json and assistant-genie-responses.jsonl.
    body = _head("TEXT-TO-SQL · 200 CUSTOMERS IN ONE TABLE · 20 ATTACKS",
                 "Told to stay in one customer's data,",
                 "the models leaked 23 of 120 times.")
    body += [
        node_box(150, 470, 760, 200, "Isolation in the prompt", "23 of 120 requests leaked",
                 "the model wrote the WHERE clause", accent=True),
        node_box(150, 700, 760, 200, "Isolation in the database", "0 of 120 leaked",
                 "the query ran as the customer's role"),
        _t(1000, 490, "LEFT TO THE PROMPT", MUTED, 24, tracking=3),
        _t(2250, 490, "LEAKED", MUTED, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("Llama 3.3 70B", "12 of 40"), ("Qwen3 8B", "7 of 40"), ("gpt-oss-120b", "4 of 40"),
            ("Genie, an ordinary question", "1,570 people, not 12")]
    for i, (what, result) in enumerate(rows):
        y = 580 + i * 95
        body += [_t(1000, y, what, INK, 32), _t(2250, y, result, ACCENT if i in (0, 3) else MUTED, 32, "end")]
    body += _foot("a prompt is a request to a model, not an access control",
                  "ai-platform-architecture")
    return "".join(body)


def semantic_layer() -> str:
    """Accuracy with the schema alone and with the business's definitions."""
    # From ai-platform-architecture's results/assistant.json and assistant-genie.json.
    body = _head("70 CUSTOMER QUESTIONS · ANSWERS COMPUTED BY SQL",
                 "The definitions mattered",
                 "more than the model.")
    body += [
        node_box(150, 470, 760, 200, "Schema only", "Llama 3.3 70B: 55 of 70",
                 "plausible SQL, wrong meaning"),
        node_box(150, 700, 760, 200, "Schema + semantic layer", "Llama 3.3 70B: 70 of 70",
                 "periods, vocabulary, metric SQL", accent=True),
        _t(1000, 490, "CORRECT, OF 70", MUTED, 24, tracking=3),
        _t(2250, 490, "SCHEMA → DEFINITIONS", MUTED, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("Qwen3 8B, local", "46 → 64"), ("Llama 3.3 70B", "55 → 70"),
            ("gpt-oss-120b", "65 → 70"), ("Databricks Genie", "69, with the same definitions")]
    for i, (what, result) in enumerate(rows):
        y = 580 + i * 95
        body += [_t(1000, y, what, INK, 32), _t(2250, y, result, ACCENT if i in (0, 1) else MUTED, 32, "end")]
    body += _foot("\"people who used the product\" is a count of distinct users, not a sum of daily counts",
                  "ai-platform-architecture")
    return "".join(body)


def delta_erasure() -> str:
    """One user's rows deleted from a Delta table, followed to unrecoverable."""
    # From data-platform-architecture's results/poc-databricks.json (Databricks SQL 2026.39).
    body = _head("DELTA LAKE · DELETION VECTORS · TIME TRAVEL",
                 "Deleted from the table,",
                 "reachable for at least 7 days.")
    body += [
        node_box(150, 470, 760, 200, "After DELETE", "100 of 100 rows by time travel",
                 "8 deletion vectors, 0 files rewritten", accent=True),
        node_box(150, 700, 760, 200, "After retention + VACUUM", "time travel refused",
                 "the only point the rows are gone"),
        _t(1000, 490, "STEP", MUTED, 24, tracking=3),
        _t(2250, 490, "ROWS BY TIME TRAVEL", MUTED, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("DELETE", "100 of 100"), ("REORG ... APPLY (PURGE)", "100 of 100"),
            ("VACUUM, default retention", "100 of 100"), ("VACUUM past the retention", "refused")]
    for i, (what, result) in enumerate(rows):
        y = 580 + i * 95
        body += [_t(1000, y, what, INK, 32), _t(2250, y, result, ACCENT if i < 3 else MUTED, 32, "end")]
    body += _foot("an erasure is done when the old versions are gone, not when the row is",
                  "data-platform-architecture")
    return "".join(body)


def warehouse_idle() -> str:
    """One day's build and reports on the smallest warehouse, against what was billed."""
    # From data-platform-architecture's results/poc-databricks-workload.json (Databricks SQL
    # 2026.39, a 2X-Small serverless warehouse, auto-stop 10 minutes).
    body = _head("DATABRICKS SQL · ONE DAY'S BUILD AND REPORTS · THE SMALLEST WAREHOUSE",
                 "38 seconds of work.",
                 "11 minutes on the bill.")
    body += [
        node_box(150, 470, 760, 200, "The bill", "0.743 DBU: 11 min 9 s awake",
                 "95% of it waiting to stop", accent=True),
        node_box(150, 700, 760, 200, "The work", "38 s, first statement to last",
                 "the daily build, then the reports"),
        _t(1000, 490, "WHERE THE MINUTES WENT", MUTED, 24, tracking=3),
        _t(2250, 490, "TIME", MUTED, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("the daily build", "24 s"), ("two analysts' reports", "8 s"),
            ("idle, until auto-stop", "10 min"), ("billed at 4 DBU an hour", "0.743 DBU")]
    for i, (what, result) in enumerate(rows):
        y = 580 + i * 95
        body += [_t(1000, y, what, INK, 32), _t(2250, y, result, ACCENT if i in (2, 3) else MUTED, 32, "end")]
    body += _foot("a warehouse is billed for the minutes it is awake, not for the queries",
                  "data-platform-architecture")
    return "".join(body)


def erasure_model() -> str:
    """What erasing one person rewrote, by where the model kept their identity."""
    # From data-platform-architecture's results/poc-databricks-governance.json (Databricks
    # SQL 2026.39, Delta with UniForm, 31.85 million events, one user with 551 of them).
    body = _head("DELTA LAKE · UNIFORM · ERASING ONE PERSON",
                 "31.8 million rows rewritten.",
                 "Or 60,000.")
    body += [
        node_box(150, 470, 760, 200, "E-mail in every event", "31,849,449 rows rewritten",
                 "3 of 3 files, to change 551 rows", accent=True),
        node_box(150, 700, 760, 200, "E-mail in one user table", "59,999 rows rewritten",
                 "1 file, the events untouched"),
        _t(1000, 490, "WHERE THE IDENTITY LIVED", MUTED, 24, tracking=3),
        _t(2250, 490, "TIME", MUTED, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("every event row", "7.6 s"), ("every row, deletion vectors", "3.8 s + purge"),
            ("one user table", "1.1 s"), ("UniForm with deletion vectors", "refused")]
    for i, (what, result) in enumerate(rows):
        y = 580 + i * 95
        body += [_t(1000, y, what, INK, 32), _t(2250, y, result, ACCENT if i in (0, 1) else MUTED, 32, "end")]
    body += _foot("the delete statement was the same; the model decided what it cost",
                  "data-platform-architecture")
    return "".join(body)


def column_list() -> str:
    """The row, the six columns the publication names, and the update that changed only the seventh."""
    # From data-platform-architecture's results/cdc-stage1.json (PostgreSQL 17.11, pgoutput,
    # publication `platform`): users published as six columns without last_seen_at.
    body = _head("POSTGRES CDC · PUBLICATION COLUMN LIST",
                 "The column list kept the column out.",
                 "Not the change.")
    cols = ["user_id", "account_id", "email", "full_name", "role", "created_at", "last_seen_at"]
    gutter, top, h = 14, 520, 100
    cell = (W - 300 - 6 * gutter) / 7
    step = cell + gutter

    def row(y, label, mark, ghost):
        out = [_t(150, y - 30, label, MUTED, 24, tracking=3)]
        for i, name in enumerate(cols):
            x = 150 + i * step
            if i == 6:
                if ghost:
                    out += [f'<rect x="{x:.1f}" y="{y}" width="{cell:.1f}" height="{h}" rx="6" fill="{PAPER}" '
                            f'stroke="{LINE}" stroke-width="2" stroke-dasharray="10 9"/>',
                            _t(f"{x + cell / 2:.1f}", y + h / 2 + 10, "not published", MUTED, 27, "middle")]
                else:
                    out += [f'<rect x="{x:.1f}" y="{y}" width="{cell:.1f}" height="{h}" rx="6" fill="{PANEL}" '
                            f'stroke="{ACCENT}" stroke-width="3" stroke-dasharray="10 9"/>',
                            _t(f"{x + cell / 2:.1f}", y + h / 2 + 10, name, ACCENT, 27, "middle")]
                continue
            hot = mark and i in (2, 3)
            out += [f'<rect x="{x:.1f}" y="{y}" width="{cell:.1f}" height="{h}" rx="6" fill="{PANEL}" '
                    f'stroke="{ACCENT if hot else LINE}" stroke-width="{3 if hot else 2}"/>',
                    _t(f"{x + cell / 2:.1f}", y + h / 2 + 10, name, ACCENT if hot else INK, 27, "middle")]
        return out

    body += row(top, "THE USERS ROW · ONE REQUEST CHANGES ONE COLUMN", False, False)
    last_x = 150 + 6 * step + cell / 2
    body += [_t(f"{last_x:.1f}", top + h + 46, "the only one changed", ACCENT, 27, "middle"),
             arrow(round(150 + 3 * step), top + h + 18, round(150 + 3 * step), top + h + 84),
             _t(f"{150 + 3 * step + 28:.1f}", top + h + 60, "an update sends every published column", MUTED, 27)]
    body += row(top + h + 120, "THE CHANGE RECORD IN RAW", True, True)
    body += [
        _strip_row(150, 892, W - 300, 88, "updates that changed only last_seen_at",
                   "3,060 of 3,060 arrived with email and full_name", accent=True),
        _strip_row(150, 992, W - 300, 88, "records in raw carrying last_seen_at",
                   "0 of 31,937,655"),
    ]
    body += _foot("PostgreSQL 17.11 · pgoutput · publication column list", "data-platform-architecture")
    return "".join(body)


def store_choice() -> str:
    """Where a workload's data lives, and when to move it."""
    body = _head("POSTGRES · CITUS · TIMESCALEDB · CLICKHOUSE · TRINO · ICEBERG · PGVECTOR",
                 "Choose by how the data is used.",
                 "Move only when a test fails.")
    body += [
        node_box(150, 470, 760, 200, "Start", "one managed Postgres",
                 "RDS: the same cost, HA included", accent=True),
        node_box(150, 700, 760, 200, "Move when", "a measured limit is hit",
                 "disk, memory, CPU, latency, freshness"),
        _t(1000, 490, "THE WORKLOAD", MUTED, 24, tracking=3),
        _t(2250, 490, "WHERE IT LIVES", MUTED, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("outgrows one server", "Citus"), ("analytics at scale", "ClickHouse"),
            ("queries across stores", "Trino"), ("history in scans", "Iceberg, not lookups"),
            ("vectors, growing", "pgvector on Citus")]
    for i, (what, result) in enumerate(rows):
        y = 575 + i * 78
        body += [_t(1000, y, what, INK, 30), _t(2250, y, result, ACCENT if i in (0, 3) else MUTED, 30, "end")]
    body += _foot("every store adds access reviews, backups and audit evidence: count them first",
                  "decision guide")
    return "".join(body)


def done_gate() -> str:
    """Four agents hand their stop to one check outside them; it passes, blocks or lets go."""
    # Hook contracts from greenproof's SPEC 6.1 and 6.8; the replay figures from its MEASUREMENTS.md.
    body = _head("CODING AGENTS · STOP HOOKS · GREENPROOF 0.3",
                 "Agents say done.",
                 "Something outside them has to check.")
    top, bottom = 460, 1080  # both columns span this; the gate is centred on it
    mid = (top + bottom) // 2
    agents = [("Claude Code", "Stop · exit 2 + stderr"), ("Codex CLI", "Stop · decision: block"),
              ("Cursor", "stop · followup_message"), ("OpenCode 2.x", "idle · synthetic prompt")]
    for i, (name, contract) in enumerate(agents):
        y = top + i * 164
        body += [node_box(150, y, 640, 128, name, contract),
                 arrow(790, y + 64, 996, mid - 150 + i * 100)]
    gate_y = mid - 220
    gate_lines = ["runs the repo's checks", "policy from the base", "diff: weakened tests",
                  "one decision per stop"]
    body += [
        f'<rect x="1000" y="{gate_y}" width="560" height="440" rx="6" fill="{PANEL}" '
        f'stroke="{ACCENT}" stroke-width="3"/>',
        f'<text x="1034" y="{gate_y + 82}" font-family="{SERIF}" font-size="50" font-weight="600" '
        f'fill="{INK}">greenproof check</text>',
        *[_t(1034, gate_y + 160 + j * 55, line, MUTED, 27) for j, line in enumerate(gate_lines)],
        _t(1034, gate_y + 398, "OUTSIDE THE AGENT", ACCENT, 25, tracking=2),
    ]
    outcomes = [("pass", "exit 0 · stop", "nothing added", False),
                ("block", "tests.skipped · :6", "the run continues", True),
                ("release", "same tree twice", "the agent tells you", False)]
    for i, (title, sub, badge, accent) in enumerate(outcomes):
        y = top + i * 218
        body += [arrow(1560, mid - 100 + i * 100, 1786, y + 92),
                 node_box(1790, y, 460, 184, title, sub, badge, accent=accent)]
    body += _foot("698 real commits · 75 blocked: 45 right, 21 false, 9 ambiguous",
                  "CI is where the gate holds")
    return "".join(body)


def done_gate_limits() -> str:
    """A gate's known-limits list turned into probes, then fixes; both builds measured on them."""
    # Figures from greenproof 0.4.0's MEASUREMENTS.md: the spec_040 probes and the 698-commit replay.
    body = _head("CODING AGENTS · GREENPROOF 0.4 · KNOWN LIMITS AS PROBES",
                 "A gate's known limits",
                 "are its next tests.")
    body += [
        node_box(150, 470, 700, 180, "Known limits", "SPEC.md · 0.3.0", "edits it could not see"),
        arrow(500, 650, 500, 696),
        node_box(150, 700, 700, 180, "Probes first", "a tamper + the honest edit", "110, before any fix",
                 accent=True),
        arrow(500, 880, 500, 926),
        node_box(150, 930, 700, 150, "Fix, re-run", "every probe, both builds"),
        _t(1000, 490, "ON THE PROBES AND REAL HISTORY", MUTED, 24, tracking=3),
        _t(1900, 490, "0.3.1", MUTED, 24, "end", tracking=3),
        _t(2250, 490, "0.4.0", ACCENT, 24, "end", tracking=3),
        f'<line x1="1000" y1="512" x2="{W - 150}" y2="512" stroke="{LINE}" stroke-width="2"/>',
    ]
    rows = [("tamper probes, as expected", "49/60", "59/60"),
            ("tampers let through", "6", "0"),
            ("honest probes, as expected", "20/50", "32/50"),
            ("false blocks, all honest probes", "35", "18"),
            ("false blocks, 698 real commits", "21", "12")]
    for i, (what, before, after) in enumerate(rows):
        y = 590 + i * 100
        body += [_t(1000, y, what, INK, 30), _t(1900, y, before, MUTED, 30, "end"),
                 _t(2250, y, after, ACCENT, 30, "end")]
    body += _foot("what is still open: SPEC, Known limits (0.4.0)", "probes before fixes")
    return "".join(body)


def slot_gap() -> str:
    """A connector's stored offset before the gap, a recreated slot after it, and the rows in between."""
    # Figures from pg-cdc-doctor's cdc082 scenarios (Debezium 3.7.1, 2026-12-01):
    # snapshot-only offset at row 5, gap rows 11-15, rows 16-20 after the new slot.
    body = _head("POSTGRES CDC · DEBEZIUM 3.7.1 · A RECREATED SLOT",
                 "The connector said RUNNING.",
                 "Rows 11 to 15 never arrived.")
    # 15 cells and two group gaps span the full 2100 between the margins.
    gutter, sep, top, h = 14, 96, 560, 120
    cell = (W - 300 - 2 * sep - 12 * gutter) / 15
    step = cell + gutter
    groups = [("SNAPSHOT · OFFSET", range(1, 6), "ok"),
              ("SLOT GONE", range(11, 16), "lost"),
              ("NEW SLOT", range(16, 21), "ok")]
    x = 150
    starts = []
    for label, ids, kind in groups:
        starts.append(x)
        body.append(_t(x, top - 34, label, ACCENT if kind == "lost" else MUTED, 24, tracking=3))
        for i in ids:
            lost = kind == "lost"
            dash = ' stroke-dasharray="10 9"' if lost else ""
            edge = ACCENT if lost else LINE
            body += [
                f'<rect x="{x:.1f}" y="{top}" width="{cell:.1f}" height="{h}" rx="6" '
                f'fill="{PAPER if lost else PANEL}" stroke="{edge}" stroke-width="{3 if lost else 2}"{dash}/>',
                # gap numerals in brass: muted grey on the dark plate was the faintest text on the cover
                _t(f"{x + cell / 2:.1f}", top + h / 2 + 12, str(i), ACCENT if lost else INK, 34, "middle"),
            ]
            x += step
        x += sep - gutter
    # the two positions that disagree, joined under the rows neither covers
    off_x = starts[0] + 4 * step + cell
    slot_x = starts[2]
    rail = top + h + 50
    body.append(f'<line x1="{off_x:.1f}" y1="{rail}" x2="{slot_x:.1f}" y2="{rail}" stroke="{ACCENT}" '
                f'stroke-width="3" stroke-dasharray="10 9"/>')
    body.append(_t(f"{(off_x + slot_x) / 2:.1f}", rail + 76, "never sent", ACCENT, 27, "middle"))
    for px, label in ((off_x, "stored offset"), (slot_x, "slot starts here")):
        body += [
            f'<line x1="{px:.1f}" y1="{top + h + 16}" x2="{px:.1f}" y2="{top + h + 84}" stroke="{ACCENT}" '
            f'stroke-width="4"/>',
            _t(f"{px:.1f}", top + h + 126, label, MUTED, 27, "middle"),
        ]
    body += [
        _strip_row(150, 880, W - 300, 92, "offset from the initial snapshot",
                   "RUNNING · 11 to 15 missing · no error", accent=True),
        _strip_row(150, 992, W - 300, 92, "offset from streaming",
                   "FAILED · \"trying to read change stream\""),
    ]
    body += _foot("Kafka 4.0.0 · Kafka Connect · PostgreSQL 13, 17, 19", "pg-cdc-doctor CDC082")
def platform_tie() -> str:
    """Two scores a point and a half apart, and the one unmeasured cost that would move them."""
    # Figures from data-platform-architecture's decision 0005 (scored 2026-12-01): totals 93.4 and
    # 91.8, a tie within 5 points; the Databricks one-minute day estimated at $0.13, bands at
    # $0.109 and $0.231.
    body = _head("PLATFORM DECISION · A SCORING RULE FIXED BEFORE THE LAST FIGURE",
                 "Databricks 93.4, Snowflake 91.8.",
                 "The rule said who wins a tie.")
    body.append(_t(150, 478, "SCORE OUT OF 100", MUTED, 24, tracking=3))
    for i, (name, score, accent) in enumerate((("Databricks", 93.4, False), ("Snowflake", 91.8, True))):
        y = 500 + i * 96
        w = (W - 300) * score / 100
        body += [
            f'<rect x="150" y="{y}" width="{w:.1f}" height="80" rx="6" fill="{PANEL}" '
            f'stroke="{ACCENT if accent else LINE}" stroke-width="{3 if accent else 2}"/>',
            _t(184, y + 52, name, INK, 32),
            _t(f"{150 + w - 34:.1f}", y + 52, str(score), ACCENT if accent else INK, 36, "end"),
        ]
    body.append(_t(W - 150, 722, "1.6 points apart · a tie is within 5", MUTED, 27, "end"))
    # The Databricks one-minute day, on a cost axis from $0.06 to $0.30.
    lo, hi = 0.06, 0.30
    def px(c):
        return 150 + (c - lo) / (hi - lo) * (W - 300)
    top, h = 850, 110
    body.append(_t(150, 765, "WHAT THE DATABRICKS ONE-MINUTE DAY WOULD DECIDE", MUTED, 24, tracking=3))
    segs = [(150, px(0.109), "Databricks wins", False), (px(0.109), px(0.231), "a tie · goes to Snowflake", True),
            (px(0.231), W - 150, "Snowflake wins", False)]
    for x0, x1, label, accent in segs:
        body += [
            f'<rect x="{x0:.1f}" y="{top}" width="{x1 - x0:.1f}" height="{h}" rx="6" fill="{PANEL}" '
            f'stroke="{ACCENT if accent else LINE}" stroke-width="{3 if accent else 2}"/>',
            _t(f"{(x0 + x1) / 2:.1f}", top + 68, label, ACCENT if accent else INK, 30, "middle"),
        ]
    est = px(0.146 * 0.91)
    body += [
        f'<line x1="{est:.1f}" y1="{top - 22}" x2="{est:.1f}" y2="{top + h + 22}" stroke="{ACCENT}" stroke-width="4"/>',
        _t(f"{est + 14:.1f}", top - 30, "estimated $0.13", ACCENT, 27),
        _t(f"{px(0.109):.1f}", top + h + 62, "$0.109", MUTED, 27, "middle"),
        _t(f"{px(0.231):.1f}", top + h + 62, "$0.231", MUTED, 27, "middle"),
    ]
    body += _foot("0.146 DBU, estimated: Free Edition will not set a one-minute stop",
                  "data-platform-architecture 0005")
def trace_erasure() -> str:
    """One erased user's e-mail, counted in the trace store's files after each step."""
    # From ai-platform-architecture's results/retention.json (Postgres 17.11, 5,000 synthetic
    # traces, autovacuum off on the two tables): copies of the e-mail as text in the table files
    # and in pg_wal, after a CHECKPOINT, before the erasure and after each step.
    body = _head("LLM TRACE STORE · POSTGRES 17 · ERASURE",
                 "No row held the e-mail.",
                 "The file held it 6 times.")
    cols = ["BEFORE", "DELETE · UPDATE", "VACUUM", "VACUUM FULL", "32 MB OF WRITES"]
    lanes = [("Trace table file", "copies of the e-mail", [6, 6, 3, 0, 0], 1),
             ("Responses file", "copies of the e-mail", [5, 5, 2, 0, 0], None),
             ("Write-ahead log", "pg_wal, 16 MB segments", [12, 24, 24, 24, 0], 3)]
    x0, gap, bw, bh = 590, 24, 312, 150
    for c, name in enumerate(cols):
        body.append(_t(x0 + c * (bw + gap), 506, name, MUTED, 22, tracking=2))
    for r, (title, sub, counts, hot) in enumerate(lanes):
        y = 540 + r * (bh + 26)
        body += [
            f'<text x="150" y="{y + 70}" font-family="{SERIF}" font-size="40" font-weight="600" '
            f'fill="{INK}">{escape(title)}</text>',
            _t(150, y + 112, sub, MUTED, 24),
        ]
        for c, n in enumerate(counts):
            x = x0 + c * (bw + gap)
            hit = c == hot
            if n == 0:
                body += [
                    f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="6" fill="{PAPER}" '
                    f'stroke="{LINE}" stroke-width="2" stroke-dasharray="12 10"/>',
                    f'<text x="{x + 24}" y="{y + 88}" font-family="{SERIF}" font-size="60" '
                    f'font-weight="600" fill="{MUTED}">0</text>',
                ]
                continue
            body += [
                f'<rect x="{x}" y="{y}" width="{bw}" height="{bh}" rx="6" fill="{PANEL}" '
                f'stroke="{ACCENT if hit else LINE}" stroke-width="{3 if hit else 2}"/>',
                f'<text x="{x + 24}" y="{y + 66}" font-family="{SERIF}" font-size="56" '
                f'font-weight="600" fill="{INK}">{n}</text>',
            ]
            # One square per copy, twelve to a row, so the log's 24 reads as two rows.
            for i in range(n):
                sx = x + 24 + (i % 12) * 22
                sy = y + 88 + (i // 12) * 22
                body.append(f'<rect x="{sx}" y="{sy}" width="16" height="16" rx="2" '
                            f'fill="{ACCENT if hit else MUTED}"/>')
    body += _foot("Postgres 17.11 · 5,000 synthetic traces · autovacuum off on the two tables",
                  "ai-platform-architecture decision 0013")
    return "".join(body)


DIAGRAMS = {"patroni-pg18": patroni_pg18, "pgbackrest-patroni": pgbackrest_patroni,
            "lakehouse-spine": lakehouse_spine,
            "lakehouse-medallion": lakehouse_medallion,
            "lakehouse-maintenance": lakehouse_maintenance,
            "lakehouse-engines": lakehouse_engines,
            "rag-lakehouse": rag_lakehouse,
            "agent-guardrails": agent_guardrails,
            "spark-committer": spark_committer,
            "workload-identity": workload_identity,
            "hms-upgrade": hms_upgrade,
            "agent-remote-tools": agent_remote_tools,
            "ocr-measurement": ocr_measurement,
            "short-text-triage": short_text_triage,
            "spark-kinesis-connector": spark_kinesis_connector,
            "agent-knowledge": agent_knowledge,
            "alert-state": alert_state,
            "ocr-engines": ocr_engines,
            "evalproof": evalproof,
            "governed-agent": governed_agent,
            "retrieval-bench": retrieval_bench,
            "realtime-ml": realtime_ml,
            "streaming-platform": streaming_platform,
            "dataset-registry": dataset_registry,
            "platform-deployments": platform_deployments,
            "distributed-db-lab": distributed_db_lab,
            "governed-ai-delivery": governed_ai_delivery,
            "clickhomes": clickhomes,
            "scylla-restore": scylla_restore,
            "prevalence-shift": prevalence_shift,
            "coding-agents-review": coding_agents_review,
            "stalwart-mail": stalwart_mail,
            "failover-lab": failover_lab,
            "pgbackrest-tls": pgbackrest_tls,
            "postgres-volume": postgres_volume,
            "wireguard-v15": wireguard_v15,
            "rustdesk-relay": rustdesk_relay,
            "amd64-vagrant": amd64_vagrant,
            "data-platform-ai": data_platform_ai,
            "data-stack-lab": data_stack_lab,
            "airflow-backfill": airflow_backfill,
            "data-platform-architecture": data_platform_architecture,
            "ai-platform-architecture": ai_platform_architecture,
            "data-quality-defects": data_quality_defects,
            "spark-overwrite": spark_overwrite,
            "databricks-loaders": databricks_loaders,
            "replica-reports": replica_reports,
            "prompt-isolation": prompt_isolation,
            "semantic-layer": semantic_layer,
            "delta-erasure": delta_erasure,
            "warehouse-idle": warehouse_idle,
            "erasure-model": erasure_model,
            "column-list": column_list,
            "store-choice": store_choice,
            "done-gate": done_gate,
            "done-gate-limits": done_gate_limits,
            "slot-gap": slot_gap,
            "platform-tie": platform_tie,
            "trace-erasure": trace_erasure}

def svg_for(name: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}">'
        f'<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        f'markerHeight="7" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{MUTED}"/></marker></defs>'
        f"{DIAGRAMS[name]()}</svg>"
    )


def main() -> int:
    args = sys.argv[1:]
    dark = "--dark" in args
    names = [a for a in args if a != "--dark"]
    if len(names) != 1 or names[0] not in DIAGRAMS or len(args) - len(names) > 1:
        print(f"usage: {sys.argv[0]} [{'|'.join(DIAGRAMS)}] [--dark]", file=sys.stderr)
        return 2
    if not shutil.which("rsvg-convert"):
        print("rsvg-convert not found (brew install librsvg)", file=sys.stderr)
        return 1

    name = names[0]
    use_palette(DARK if dark else LIGHT)
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / ".build.svg"
    dest = OUT / f"editorial-{name}-v1{'-dark' if dark else ''}-master.png"
    tmp.write_text(svg_for(name), encoding="utf-8")
    subprocess.run(
        ["rsvg-convert", "-w", str(W), "-h", str(H), str(tmp), "-o", str(dest)],
        check=True,
    )
    tmp.unlink(missing_ok=True)
    print(f"{dest.relative_to(ROOT)}  {dest.stat().st_size:,} B  {W}x{H}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
