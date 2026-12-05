#!/usr/bin/env python3
"""Compile a technical design Markdown spec (+ local SVG/PNG diagrams) into a
self-contained, zero-CDN, offline interactive single-file HTML specification."""

import argparse
import base64
import html
import os
import re
import shutil
import subprocess
import sys


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="{html_lang}" data-theme="light">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{page_title}</title>
<style>
:root {{
  --bg: #f8fafc;
  --surface: #ffffff;
  --surface-2: #f1f5f9;
  --text: #1e293b;
  --text-muted: #475569;
  --border: #e2e8f0;
  --border-strong: #cbd5e1;
  --navy: #1e3a5f;
  --accent: #2563eb;
  --accent-soft: #eff6ff;
  --code-bg: #f1f5f9;
  --code-block-bg: #0f172a;
  --code-block-text: #e2e8f0;
  --table-hdr-bg: #1e3a5f;
  --table-hdr-text: #ffffff;
  --table-zebra: #f8fafc;
  --shadow: 0 1px 3px rgba(15, 23, 42, .06), 0 4px 14px rgba(15, 23, 42, .04);
  --sidebar-w: 286px;
  --font-sans: "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  --font-mono: "JetBrains Mono", Menlo, Monaco, Consolas, "Courier New", monospace;
}}
[data-theme="dark"] {{
  --bg: #0b1120;
  --surface: #111827;
  --surface-2: #1e293b;
  --text: #e2e8f0;
  --text-muted: #94a3b8;
  --border: #1f2937;
  --border-strong: #334155;
  --navy: #93c5fd;
  --accent: #60a5fa;
  --accent-soft: rgba(59, 130, 246, .14);
  --code-bg: #1e293b;
  --code-block-bg: #020617;
  --code-block-text: #e2e8f0;
  --table-hdr-bg: #1e3a5f;
  --table-hdr-text: #f8fafc;
  --table-zebra: rgba(30, 41, 59, .45);
  --shadow: 0 2px 10px rgba(0, 0, 0, .35);
}}
* {{ box-sizing: border-box; }}
html {{ scroll-behavior: smooth; }}
body {{
  margin: 0;
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.72;
  color: var(--text);
  background: var(--bg);
}}

/* Top Bar */
.topbar {{
  position: sticky;
  top: 0;
  z-index: 40;
  height: 54px;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  gap: 12px;
  backdrop-filter: blur(8px);
}}
.topbar-left {{
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}}
.menu-btn {{
  display: none;
  border: 1px solid var(--border-strong);
  background: var(--surface-2);
  color: var(--text);
  border-radius: 6px;
  padding: 5px 9px;
  cursor: pointer;
  font-size: 14px;
}}
.brand-badge {{
  background: #1e3a5f;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  letter-spacing: .04em;
  padding: 3px 8px;
  border-radius: 5px;
  white-space: nowrap;
}}
.brand-title {{
  font-weight: 700;
  font-size: 14.5px;
  color: var(--text);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}}
.topbar-actions {{
  display: flex;
  align-items: center;
  gap: 8px;
}}
.btn {{
  border: 1px solid var(--border-strong);
  background: var(--surface-2);
  color: var(--text);
  border-radius: 7px;
  padding: 5px 11px;
  font-size: 12.5px;
  font-family: inherit;
  cursor: pointer;
  transition: all .15s ease;
  white-space: nowrap;
}}
.btn:hover {{
  border-color: var(--accent);
  color: var(--accent);
}}

/* Layout */
.layout {{
  display: flex;
  max-width: 1520px;
  margin: 0 auto;
}}
.sidebar {{
  position: sticky;
  top: 54px;
  height: calc(100vh - 54px);
  width: var(--sidebar-w);
  flex: 0 0 var(--sidebar-w);
  background: var(--surface);
  border-right: 1px solid var(--border);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}}
.toc-search-wrap {{
  padding: 12px 14px 8px;
  border-bottom: 1px solid var(--border);
}}
.toc-search {{
  width: 100%;
  padding: 7px 10px;
  border-radius: 7px;
  border: 1px solid var(--border-strong);
  background: var(--bg);
  color: var(--text);
  font-size: 12.5px;
  font-family: inherit;
  outline: none;
}}
.toc-search:focus {{ border-color: var(--accent); }}
.toc-nav {{
  flex: 1;
  overflow-y: auto;
  padding: 10px 10px 28px;
}}
.toc-nav a {{
  display: block;
  text-decoration: none;
  color: var(--text-muted);
  padding: 5px 10px;
  border-radius: 6px;
  font-size: 13px;
  line-height: 1.45;
  margin-bottom: 2px;
  border-left: 2px solid transparent;
  transition: background .12s, color .12s;
}}
.toc-nav a.lvl-2 {{ font-weight: 600; color: var(--text); margin-top: 6px; }}
.toc-nav a.lvl-3 {{ padding-left: 20px; font-size: 12.4px; }}
.toc-nav a.lvl-4 {{ padding-left: 32px; font-size: 12px; opacity: .9; }}
.toc-nav a:hover {{ background: var(--surface-2); color: var(--accent); }}
.toc-nav a.active {{
  background: var(--accent-soft);
  color: var(--accent);
  border-left-color: var(--accent);
  font-weight: 600;
}}

/* Main Content */
.main {{
  flex: 1;
  min-width: 0;
  padding: 28px 40px 80px;
}}
.hero {{
  background: linear-gradient(135deg, #1e3a5f 0%, #254e82 65%, #1d4ed8 100%);
  color: #ffffff;
  border-radius: 14px;
  padding: 28px 32px;
  margin-bottom: 26px;
  box-shadow: var(--shadow);
}}
.hero-kicker {{
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: .09em;
  text-transform: uppercase;
  opacity: .85;
  margin-bottom: 8px;
}}
.hero h1 {{
  margin: 0 0 8px;
  font-size: 27px;
  line-height: 1.28;
  color: #ffffff;
  border: none;
  padding: 0;
}}
.hero-sub {{
  margin: 0 0 14px;
  font-size: 15px;
  opacity: .92;
}}
.hero-pills {{
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}}
.pill {{
  background: rgba(255, 255, 255, .15);
  border: 1px solid rgba(255, 255, 255, .25);
  color: #fff;
  font-size: 12px;
  padding: 3px 10px;
  border-radius: 999px;
}}

.doc-card {{
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 14px;
  padding: 30px 36px 46px;
  box-shadow: var(--shadow);
}}

/* Typography */
.doc-card h1 {{ display: none; }}
.doc-card h2 {{
  margin: 40px 0 16px;
  padding-bottom: 8px;
  font-size: 21px;
  color: var(--navy);
  border-bottom: 2px solid var(--accent);
  scroll-margin-top: 72px;
}}
.doc-card h2:first-of-type {{ margin-top: 6px; }}
.doc-card h3 {{
  margin: 28px 0 12px;
  font-size: 17px;
  color: var(--navy);
  scroll-margin-top: 72px;
}}
.doc-card h4 {{
  margin: 20px 0 8px;
  font-size: 15.2px;
  color: var(--accent);
  scroll-margin-top: 72px;
}}
.doc-card p {{ margin: 0 0 12px; }}
.doc-card ul, .doc-card ol {{ margin: 6px 0 14px; padding-left: 22px; }}
.doc-card li {{ margin-bottom: 5px; }}
.doc-card hr {{
  border: none;
  border-top: 1px solid var(--border);
  margin: 28px 0;
}}
.doc-card blockquote {{
  margin: 14px 0 18px;
  padding: 14px 18px;
  background: var(--accent-soft);
  border-left: 4px solid var(--accent);
  border-radius: 0 8px 8px 0;
  color: var(--text);
}}
.doc-card blockquote p:last-child {{ margin-bottom: 0; }}
.doc-card code {{
  font-family: var(--font-mono);
  font-size: 0.87em;
  background: var(--code-bg);
  color: var(--navy);
  padding: 1.5px 5px;
  border-radius: 4px;
}}

/* Code blocks */
.code-wrap {{
  position: relative;
  margin: 14px 0 18px;
}}
.doc-card pre {{
  margin: 0;
  padding: 16px 18px;
  background: var(--code-block-bg);
  color: var(--code-block-text);
  border-radius: 9px;
  overflow-x: auto;
  font-size: 12.8px;
  line-height: 1.58;
  border: 1px solid var(--border-strong);
}}
.doc-card pre code {{
  background: transparent;
  color: inherit;
  padding: 0;
  font-size: inherit;
}}
.copy-btn {{
  position: absolute;
  top: 8px;
  right: 10px;
  border: 1px solid rgba(148, 163, 184, .35);
  background: rgba(30, 41, 59, .85);
  color: #e2e8f0;
  border-radius: 6px;
  padding: 3px 9px;
  font-size: 11.5px;
  cursor: pointer;
  opacity: .85;
}}
.copy-btn:hover {{ opacity: 1; border-color: #60a5fa; }}

/* Tables */
.table-shell {{
  margin: 14px 0 22px;
  border: 1px solid var(--border);
  border-radius: 9px;
  overflow: hidden;
}}
.table-toolbar {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 7px 12px;
  background: var(--surface-2);
  border-bottom: 1px solid var(--border);
  gap: 10px;
}}
.table-filter {{
  width: 240px;
  max-width: 65%;
  padding: 4px 9px;
  border-radius: 6px;
  border: 1px solid var(--border-strong);
  background: var(--surface);
  color: var(--text);
  font-size: 12.2px;
  outline: none;
}}
.table-filter:focus {{ border-color: var(--accent); }}
.table-count {{ font-size: 12px; color: var(--text-muted); }}
.table-scroll {{ overflow-x: auto; }}
.doc-card table {{
  width: 100%;
  border-collapse: collapse;
  font-size: 13.5px;
}}
.doc-card th {{
  background: var(--table-hdr-bg);
  color: var(--table-hdr-text);
  font-weight: 600;
  text-align: left;
  padding: 9px 12px;
  white-space: nowrap;
}}
.doc-card td {{
  padding: 8px 12px;
  border-top: 1px solid var(--border);
  vertical-align: top;
}}
.doc-card tbody tr:nth-child(even) {{ background: var(--table-zebra); }}
.doc-card tbody tr:hover {{ background: var(--accent-soft); }}

/* Diagrams / Figures */
figure.diagram-box {{
  margin: 20px 0 24px;
  padding: 14px;
  background: #ffffff;
  border: 1px solid var(--border-strong);
  border-radius: 10px;
  text-align: center;
  cursor: zoom-in;
  transition: box-shadow .15s, border-color .15s;
}}
figure.diagram-box:hover {{
  border-color: var(--accent);
  box-shadow: 0 6px 20px rgba(37, 99, 235, .12);
}}
figure.diagram-box svg,
figure.diagram-box img {{
  max-width: 100%;
  height: auto;
  display: block;
  margin: 0 auto;
}}
figure.diagram-box figcaption {{
  margin-top: 10px;
  font-size: 12.8px;
  color: #475569;
  font-weight: 500;
}}
.zoom-hint {{
  font-size: 11px;
  color: #64748b;
  margin-left: 8px;
}}

/* Lightbox Modal */
.lightbox {{
  display: none;
  position: fixed;
  inset: 0;
  z-index: 100;
  background: rgba(15, 23, 42, .82);
  padding: 24px;
  align-items: center;
  justify-content: center;
}}
.lightbox.open {{ display: flex; }}
.lightbox-inner {{
  background: #ffffff;
  border-radius: 12px;
  max-width: 96vw;
  max-height: 92vh;
  overflow: auto;
  padding: 18px 20px;
  position: relative;
  box-shadow: 0 20px 50px rgba(0, 0, 0, .45);
}}
.lightbox-inner svg,
.lightbox-inner img {{
  max-width: none;
  width: min(1280px, 88vw);
  height: auto;
  display: block;
}}
.lightbox-close {{
  position: sticky;
  top: 0;
  float: right;
  border: none;
  background: #1e3a5f;
  color: #fff;
  border-radius: 6px;
  padding: 5px 12px;
  cursor: pointer;
  font-size: 12.5px;
  margin-bottom: 8px;
}}

/* Responsive */
@media (max-width: 980px) {{
  .menu-btn {{ display: inline-block; }}
  .sidebar {{
    position: fixed;
    left: -100%;
    z-index: 50;
    transition: left .2s ease;
    box-shadow: 0 10px 30px rgba(0, 0, 0, .25);
  }}
  .sidebar.open {{ left: 0; }}
  .main {{ padding: 18px 14px 60px; }}
  .doc-card {{ padding: 20px 16px 32px; }}
}}

/* Print to PDF */
@media print {{
  html, body {{ background: #ffffff !important; color: #1e293b !important; font-size: 11.5pt; }}
  .topbar, .sidebar, .copy-btn, .table-toolbar, .zoom-hint, .lightbox {{ display: none !important; }}
  .layout {{ display: block; }}
  .main {{ padding: 0; }}
  .doc-card {{ border: none; box-shadow: none; padding: 0; }}
  .hero {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; break-after: avoid; }}
  .doc-card h2 {{ break-before: page; break-after: avoid; }}
  .doc-card h2:first-of-type {{ break-before: auto; }}
  .doc-card h3, .doc-card h4 {{ break-after: avoid; }}
  figure.diagram-box, .code-wrap, tr {{ break-inside: avoid; }}
  thead {{ display: table-header-group; }}
  .table-scroll {{ overflow: visible; }}
  .doc-card pre {{ white-space: pre-wrap; word-break: break-word; background: #f8fafc !important; color: #0f172a !important; }}
}}
</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-left">
    <button class="menu-btn" id="menuBtn" aria-label="{ui_toc_btn}">☰ {ui_toc_btn}</button>
    <span class="brand-badge">{version_badge}</span>
    <span class="brand-title">{page_title}</span>
  </div>
  <div class="topbar-actions">
    <button class="btn" id="themeBtn">🌗 {ui_theme_btn}</button>
    <button class="btn" onclick="window.print()">🖨️ {ui_print_btn}</button>
  </div>
</header>

<div class="layout">
  <aside class="sidebar" id="sidebar">
    <div class="toc-search-wrap">
      <input class="toc-search" id="tocSearch" type="search" placeholder="{ui_toc_placeholder}">
    </div>
    <nav class="toc-nav" id="tocNav"></nav>
  </aside>

  <main class="main">
    <section class="hero">
      <div class="hero-kicker">TECHNICAL ARCHITECTURE SPECIFICATION · {version_badge}</div>
      <h1>{hero_title}</h1>
      <p class="hero-sub">{hero_subtitle}</p>
      <div class="hero-pills">{hero_pills}</div>
    </section>

    <article class="doc-card" id="docContent">
{body_html}
    </article>
  </main>
</div>

<div class="lightbox" id="lightbox">
  <div class="lightbox-inner">
    <button class="lightbox-close" id="lightboxClose">{ui_close_btn}</button>
    <div id="lightboxStage"></div>
  </div>
</div>

<script>
(function() {{
  const UI = {{
    copy: {js_copy},
    copied: {js_copied},
    copyFail: {js_copy_fail},
    filterPlaceholder: {js_filter_placeholder},
    totalPrefix: {js_total_prefix},
    totalSuffix: {js_total_suffix},
    matchPrefix: {js_match_prefix}
  }};

  // 1. Theme persistence
  const root = document.documentElement;
  const saved = localStorage.getItem('tech-spec-theme');
  if (saved === 'dark' || saved === 'light') root.setAttribute('data-theme', saved);
  document.getElementById('themeBtn').addEventListener('click', () => {{
    const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-theme', next);
    localStorage.setItem('tech-spec-theme', next);
  }});

  // 2. Mobile drawer
  const sidebar = document.getElementById('sidebar');
  document.getElementById('menuBtn').addEventListener('click', () => sidebar.classList.toggle('open'));

  // 3. Build TOC + ScrollSpy
  const content = document.getElementById('docContent');
  const tocNav = document.getElementById('tocNav');
  const headings = Array.from(content.querySelectorAll('h2, h3, h4'));
  const tocLinks = [];
  headings.forEach((h, idx) => {{
    if (!h.id) h.id = 'sec-' + idx;
    const a = document.createElement('a');
    a.href = '#' + h.id;
    a.textContent = h.textContent.trim();
    a.className = 'lvl-' + h.tagName.substring(1);
    a.addEventListener('click', () => sidebar.classList.remove('open'));
    tocNav.appendChild(a);
    tocLinks.push({{ el: h, link: a }});
  }});

  document.getElementById('tocSearch').addEventListener('input', (e) => {{
    const q = e.target.value.trim().toLowerCase();
    tocLinks.forEach(({{ link }}) => {{
      link.style.display = (!q || link.textContent.toLowerCase().includes(q)) ? '' : 'none';
    }});
  }});

  const observer = new IntersectionObserver((entries) => {{
    entries.forEach(entry => {{
      if (entry.isIntersecting) {{
        tocLinks.forEach(({{ el, link }}) => link.classList.toggle('active', el === entry.target));
      }}
    }});
  }}, {{ rootMargin: '-70px 0px -75% 0px', threshold: 0 }});
  headings.forEach(h => observer.observe(h));

  // 4. Copy buttons on code blocks
  content.querySelectorAll('pre').forEach(pre => {{
    const wrap = document.createElement('div');
    wrap.className = 'code-wrap';
    pre.parentNode.insertBefore(wrap, pre);
    wrap.appendChild(pre);
    const btn = document.createElement('button');
    btn.className = 'copy-btn';
    btn.textContent = UI.copy;
    btn.addEventListener('click', async () => {{
      try {{
        await navigator.clipboard.writeText(pre.innerText);
        btn.textContent = UI.copied;
        setTimeout(() => btn.textContent = UI.copy, 1500);
      }} catch (_) {{ btn.textContent = UI.copyFail; }}
    }});
    wrap.appendChild(btn);
  }});

  // 5. Table shells & live filter for large tables (>= 8 rows)
  content.querySelectorAll('table').forEach(tbl => {{
    const shell = document.createElement('div');
    shell.className = 'table-shell';
    const scroll = document.createElement('div');
    scroll.className = 'table-scroll';
    tbl.parentNode.insertBefore(shell, tbl);
    const rows = Array.from(tbl.querySelectorAll('tbody tr'));
    if (rows.length >= 8) {{
      const bar = document.createElement('div');
      bar.className = 'table-toolbar';
      const input = document.createElement('input');
      input.className = 'table-filter';
      input.type = 'search';
      input.placeholder = UI.filterPlaceholder;
      const count = document.createElement('span');
      count.className = 'table-count';
      count.textContent = UI.totalPrefix + rows.length + UI.totalSuffix;
      input.addEventListener('input', () => {{
        const q = input.value.trim().toLowerCase();
        let shown = 0;
        rows.forEach(r => {{
          const ok = !q || r.innerText.toLowerCase().includes(q);
          r.style.display = ok ? '' : 'none';
          if (ok) shown++;
        }});
        count.textContent = q ? (UI.matchPrefix + shown + ' / ' + rows.length + UI.totalSuffix) : (UI.totalPrefix + rows.length + UI.totalSuffix);
      }});
      bar.appendChild(input);
      bar.appendChild(count);
      shell.appendChild(bar);
    }}
    scroll.appendChild(tbl);
    shell.appendChild(scroll);
  }});

  // 6. Click-to-zoom lightbox on diagrams
  const lb = document.getElementById('lightbox');
  const stage = document.getElementById('lightboxStage');
  const closeLb = () => lb.classList.remove('open');
  document.getElementById('lightboxClose').addEventListener('click', closeLb);
  lb.addEventListener('click', (e) => {{ if (e.target === lb) closeLb(); }});
  document.addEventListener('keydown', (e) => {{ if (e.key === 'Escape') closeLb(); }});
  content.querySelectorAll('figure.diagram-box').forEach(fig => {{
    fig.addEventListener('click', () => {{
      const graphic = fig.querySelector('svg, img');
      if (!graphic) return;
      stage.innerHTML = '';
      stage.appendChild(graphic.cloneNode(true));
      lb.classList.add('open');
    }});
  }});
}})();
</script>
</body>
</html>
"""


def render_markdown_via_pandoc(md_text):
    pandoc = shutil.which("pandoc")
    if not pandoc:
        raise RuntimeError("pandoc not found in PATH. Please install pandoc to compile Markdown.")
    proc = subprocess.run(
        [
            pandoc,
            "--from=markdown+pipe_tables+fenced_code_blocks+backtick_code_blocks+strikeout+raw_html",
            "--to=html5",
            "--no-highlight",
        ],
        input=md_text.encode("utf-8"),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=True,
    )
    return proc.stdout.decode("utf-8")


def inline_diagrams(body_html, base_dir, zoom_hint="(Click to zoom)"):
    """Inline local SVG files directly as vector <svg>, or PNG/JPG as Base64 data URIs,
    wrapping every figure cleanly with click-to-zoom hint."""

    svg_seq = [0]

    def namespace_svg_ids(svg_txt):
        prefix = f"d{svg_seq[0]}-"
        svg_seq[0] += 1
        ids = set(re.findall(r'\bid="([^"]+)"', svg_txt))
        for old_id in ids:
            new_id = prefix + old_id
            svg_txt = svg_txt.replace(f'id="{old_id}"', f'id="{new_id}"')
            svg_txt = svg_txt.replace(f'url(#{old_id})', f'url(#{new_id})')
            svg_txt = svg_txt.replace(f'href="#{old_id}"', f'href="#{new_id}"')
        return svg_txt

    def resolve_svg_or_img(src):
        if src.startswith(("http://", "https://", "data:")):
            return None, src
        abs_path = os.path.normpath(os.path.join(base_dir, src))
        # Prefer sibling .svg if markdown linked .png and .svg exists!
        if abs_path.lower().endswith(".png"):
            svg_alt = abs_path[:-4] + ".svg"
            if os.path.isfile(svg_alt):
                abs_path = svg_alt
        if not os.path.isfile(abs_path):
            return None, src
        if abs_path.lower().endswith(".svg"):
            with open(abs_path, "r", encoding="utf-8") as f:
                svg_txt = f.read().strip()
            svg_txt = re.sub(r"^<\?xml[^>]*\?>\s*", "", svg_txt)
            svg_txt = namespace_svg_ids(svg_txt)
            return "svg", svg_txt
        ext = os.path.splitext(abs_path)[1].lower().lstrip(".")
        mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}.get(ext, "image/png")
        with open(abs_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")
        return "data", f"data:{mime};base64,{b64}"

    # Match Pandoc <figure><img src="..." alt="..." /><figcaption ...>...</figcaption></figure>
    fig_re = re.compile(
        r'<figure>\s*<img\s+[^>]*src="([^"]+)"[^>]*alt="([^"]*)"[^>]*/?>\s*(?:<figcaption[^>]*>(.*?)</figcaption>)?\s*</figure>',
        re.DOTALL,
    )

    def repl_fig(m):
        src, alt, cap = m.group(1), m.group(2), (m.group(3) or m.group(2) or "").strip()
        kind, payload = resolve_svg_or_img(src)
        if kind == "svg":
            graphic = payload
        elif kind == "data":
            graphic = f'<img src="{payload}" alt="{html.escape(alt)}" />'
        else:
            graphic = f'<img src="{html.escape(src)}" alt="{html.escape(alt)}" />'
        cap_html = f'<figcaption>{cap}<span class="zoom-hint">{html.escape(zoom_hint)}</span></figcaption>' if cap else ""
        return f'<figure class="diagram-box">{graphic}{cap_html}</figure>'

    body_html = fig_re.sub(repl_fig, body_html)

    # Also catch bare <p><img src="..." alt="..." /></p>
    img_p_re = re.compile(r'<p>\s*<img\s+[^>]*src="([^"]+)"[^>]*alt="([^"]*)"[^>]*/?>\s*</p>', re.DOTALL)
    body_html = img_p_re.sub(lambda m: repl_fig(type("M", (), {"group": lambda _, i: [None, m.group(1), m.group(2), m.group(2)][i]})()), body_html)
    return body_html


def extract_front_metadata(md_text):
    title = ""
    subtitle = ""
    for line in md_text.splitlines():
        s = line.strip()
        if not title and s.startswith("# "):
            title = s[2:].strip()
        elif title and not subtitle and s.startswith("**") and s.endswith("**") and len(s) > 4:
            subtitle = s[2:-2].strip()
            break
    return title, subtitle


UI_STRINGS = {
    "en": {
        "html_lang": "en",
        "toc_btn": "Contents",
        "theme_btn": "Toggle Theme",
        "print_btn": "Print / Export PDF",
        "toc_placeholder": "Filter sections...",
        "close_btn": "Close (ESC)",
        "copy": "Copy",
        "copied": "Copied ✓",
        "copy_fail": "Copy failed",
        "filter_placeholder": "Filter rows by field or keyword...",
        "total_prefix": "",
        "total_suffix": " rows",
        "match_prefix": "Matched ",
        "zoom_hint": " (click to zoom)",
        "default_title": "Technical Design Specification",
        "default_subtitle": "System Architecture, Contracts, Data Model & Operations Runbook",
        "default_pills": ["Offline Single-File HTML", "Inline Vector SVGs", "Dark/Light & Print PDF"],
    },
    "zh": {
        "html_lang": "zh-CN",
        "toc_btn": "目录",
        "theme_btn": "切换主题",
        "print_btn": "打印 / 导出 PDF",
        "toc_placeholder": "过滤章节目录...",
        "close_btn": "关闭 (ESC)",
        "copy": "复制",
        "copied": "已复制 ✓",
        "copy_fail": "复制失败",
        "filter_placeholder": "按字段名 / 关键词筛选本表...",
        "total_prefix": "共 ",
        "total_suffix": " 条",
        "match_prefix": "匹配 ",
        "zoom_hint": "（点击放大查看）",
        "default_title": "技术方案设计文档",
        "default_subtitle": "系统架构、接口契约、数据模型与运维规范",
        "default_pills": ["离线单文件 HTML", "内联高清矢量 SVG", "支持暗亮主题与 PDF 打印"],
    },
}


def detect_lang(md_text, lang_arg):
    if lang_arg in ("en", "zh"):
        return lang_arg
    cjk_count = len(re.findall(r"[\u4e00-\u9fff]", md_text))
    return "zh" if cjk_count >= 20 else "en"


def main():
    parser = argparse.ArgumentParser(description="Compile Markdown tech design spec into offline single-file HTML.")
    parser.add_argument("--input", required=True, help="Path to source Markdown file")
    parser.add_argument("--output", required=True, help="Path to destination HTML file")
    parser.add_argument("--title", default="", help="Override document title")
    parser.add_argument("--subtitle", default="", help="Override subtitle")
    parser.add_argument("--version", default="V1.0 BASELINE", help="Version badge text")
    parser.add_argument("--pills", default="", help="Comma-separated header badge pills")
    parser.add_argument("--lang", choices=["auto", "en", "zh"], default="auto", help="UI chrome language (default: auto)")
    args = parser.parse_args()

    in_path = os.path.abspath(args.input)
    out_path = os.path.abspath(args.output)
    base_dir = os.path.dirname(in_path)

    with open(in_path, "r", encoding="utf-8") as f:
        md_text = f.read()

    lang = detect_lang(md_text, args.lang)
    ui = UI_STRINGS[lang]

    auto_title, auto_sub = extract_front_metadata(md_text)
    title = args.title or auto_title or ui["default_title"]
    subtitle = args.subtitle or auto_sub or ui["default_subtitle"]

    # Strip the top "# Title" and immediate "**Subtitle**" line from body so hero isn't duplicated
    cleaned_lines = md_text.splitlines()
    if cleaned_lines and cleaned_lines[0].strip().startswith("# "):
        cleaned_lines.pop(0)
        while cleaned_lines and not cleaned_lines[0].strip():
            cleaned_lines.pop(0)
        if cleaned_lines and cleaned_lines[0].strip().startswith("**") and cleaned_lines[0].strip().endswith("**"):
            cleaned_lines.pop(0)
    body_md = "\n".join(cleaned_lines)

    body_html = render_markdown_via_pandoc(body_md)
    body_html = inline_diagrams(body_html, base_dir, zoom_hint=ui["zoom_hint"])

    pill_list = [p.strip() for p in args.pills.split(",") if p.strip()] if args.pills else ui["default_pills"]
    pills_html = "".join(f'<span class="pill">{html.escape(p)}</span>' for p in pill_list)

    import json as _json
    final_html = HTML_TEMPLATE.format(
        html_lang=ui["html_lang"],
        page_title=html.escape(title),
        version_badge=html.escape(args.version),
        hero_title=html.escape(title),
        hero_subtitle=html.escape(subtitle),
        hero_pills=pills_html,
        body_html=body_html,
        ui_toc_btn=html.escape(ui["toc_btn"]),
        ui_theme_btn=html.escape(ui["theme_btn"]),
        ui_print_btn=html.escape(ui["print_btn"]),
        ui_toc_placeholder=html.escape(ui["toc_placeholder"]),
        ui_close_btn=html.escape(ui["close_btn"]),
        js_copy=_json.dumps(ui["copy"], ensure_ascii=False),
        js_copied=_json.dumps(ui["copied"], ensure_ascii=False),
        js_copy_fail=_json.dumps(ui["copy_fail"], ensure_ascii=False),
        js_filter_placeholder=_json.dumps(ui["filter_placeholder"], ensure_ascii=False),
        js_total_prefix=_json.dumps(ui["total_prefix"], ensure_ascii=False),
        js_total_suffix=_json.dumps(ui["total_suffix"], ensure_ascii=False),
        js_match_prefix=_json.dumps(ui["match_prefix"], ensure_ascii=False),
    )

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(final_html)

    svg_count = final_html.count("<svg")
    print(f"Built single-file HTML ({lang}): {out_path} ({len(final_html) // 1024} KB, {svg_count} inline SVGs)")


if __name__ == "__main__":
    main()
