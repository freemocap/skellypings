"""
Standalone HTML renderer for the SkellyPings interactive dashboard.

Generates a single self-contained HTML file with:
  - Verified / Unverified / All toggle + App selector
  - Tab 1: User Analytics (Plotly.js charts matching freemocap.org/data.html plus
    SkellyPings-specific version adoption, OS/arch, event types, and hardware specs)
  - Tab 2: Growth Animation (HTML5 Canvas 2D playback with polar spirals,
    version adoption wave, and cumulative timelines)
"""

from __future__ import annotations

import json
from typing import Any

PLOTLY_CDN_URL = "https://cdn.plot.ly/plotly-2.35.2.min.js"
LEAFLET_CSS_URL = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
LEAFLET_JS_URL = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"


def render_dashboard_html(
    dashboard_data: dict[str, Any],
    *,
    title: str = "SkellyPings Data Dashboard",
    embed_data: bool = True,
    external_json_url: str = "./skellypings_dashboard_data.json",
) -> str:
    """Render the complete interactive dashboard HTML document."""
    embedded_script = ""
    if embed_data:
        safe_json = json.dumps(dashboard_data, separators=(",", ":")).replace("</", "<\\/")
        embedded_script = f'<script id="skellypings-data" type="application/json">{safe_json}</script>'

    return (
        _HTML_TEMPLATE.replace("__TITLE__", title)
        .replace("__PLOTLY_CDN__", PLOTLY_CDN_URL)
        .replace("__LEAFLET_CSS__", LEAFLET_CSS_URL)
        .replace("__LEAFLET_JS__", LEAFLET_JS_URL)
        .replace("__EMBEDDED_DATA__", embedded_script)
        .replace("__EXTERNAL_JSON_URL__", json.dumps(external_json_url))
    )


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>__TITLE__</title>
  <link rel="stylesheet" href="__LEAFLET_CSS__" />
  <script src="__LEAFLET_JS__"></script>
  <script src="__PLOTLY_CDN__"></script>
  <style>
    :root {
      --bg-page: #14141c;
      --bg-surface: #1c1c28;
      --bg-card: #212130;
      --bg-control: #27273a;
      --border-subtle: rgba(255, 255, 255, 0.09);
      --border-strong: rgba(255, 255, 255, 0.18);
      --text-primary: #f1f5f9;
      --text-secondary: #94a3b8;
      --text-muted: #64748b;
      --accent-purple: #a78bfa;
      --accent-purple-bg: rgba(139, 92, 246, 0.12);
      --accent-purple-border: rgba(167, 139, 250, 0.35);
      --accent-green: #34d399;
      --accent-green-bg: rgba(16, 185, 129, 0.12);
      --accent-green-border: rgba(52, 211, 153, 0.35);
      --accent-amber: #fbbf24;
      --accent-amber-bg: rgba(245, 158, 11, 0.12);
      --accent-amber-border: rgba(251, 191, 36, 0.35);
      --accent-cyan: #22d3ee;
      --radius-lg: 14px;
      --radius-md: 10px;
      --radius-sm: 8px;
    }

    * {
      box-sizing: border-box;
    }

    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, sans-serif;
      background: var(--bg-page);
      color: var(--text-primary);
      line-height: 1.5;
    }

    .container {
      max-width: 1380px;
      margin: 0 auto;
      padding: 28px 24px 64px;
    }

    .header {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 16px;
      margin-bottom: 18px;
    }

    .header h1 {
      margin: 0;
      font-size: 1.8rem;
      font-weight: 700;
      letter-spacing: -0.02em;
    }

    .header-sub {
      color: var(--text-secondary);
      font-size: 0.86rem;
      margin-top: 3px;
    }

    .header-sub a {
      color: var(--accent-cyan);
      text-decoration: none;
      font-weight: 600;
    }

    .header-sub a:hover {
      text-decoration: underline;
    }

    .kpi-primary {
      position: relative;
      z-index: 1100;
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 12px;
    }

    .kpi-headline {
      position: relative;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-top: 3px solid var(--accent-cyan);
      border-radius: var(--radius-md);
      padding: 15px 16px 13px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      text-align: left;
      cursor: pointer;
      transition: transform 0.15s ease, border-color 0.15s ease, background 0.15s ease;
    }

    .kpi-headline:hover {
      transform: translateY(-2px);
      border-color: var(--border-strong);
      background: var(--bg-card);
      z-index: 20;
    }

    .kpi-headline.users { border-top-color: var(--accent-purple); }
    .kpi-headline.pings { border-top-color: var(--accent-green); }
    .kpi-headline.returning { border-top-color: var(--accent-cyan); }
    .kpi-headline.per-user { border-top-color: #60a5fa; }
    .kpi-headline.countries { border-top-color: var(--accent-amber); }

    .kpi-headline .kpi-val {
      font-size: 1.85rem;
      font-weight: 800;
      letter-spacing: -0.03em;
      line-height: 1.1;
      font-variant-numeric: tabular-nums;
    }

    .kpi-headline.users .kpi-val { color: var(--accent-purple); }
    .kpi-headline.pings .kpi-val { color: var(--accent-green); }
    .kpi-headline.returning .kpi-val { color: var(--accent-cyan); }
    .kpi-headline.per-user .kpi-val {
      color: #60a5fa;
      display: flex;
      align-items: baseline;
      gap: 6px;
      flex-wrap: nowrap;
      white-space: nowrap;
    }

    .kpi-sd-inline {
      font-size: 1.05rem;
      font-weight: 600;
      color: var(--text-secondary);
      letter-spacing: -0.01em;
    }
    .kpi-headline.countries .kpi-val { color: var(--accent-amber); }

    .kpi-headline .kpi-lbl {
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.07em;
      text-transform: uppercase;
      color: var(--text-secondary);
      margin-top: 6px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;
    }

    .kpi-info-dot {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 15px;
      height: 15px;
      border-radius: 999px;
      border: 1px solid rgba(148, 163, 184, 0.4);
      color: var(--text-secondary);
      font-size: 0.65rem;
      font-weight: 700;
      text-transform: none;
      letter-spacing: 0;
      flex-shrink: 0;
    }

    .kpi-popover {
      position: absolute;
      left: 0;
      right: 0;
      top: calc(100% + 8px);
      min-width: 225px;
      padding: 12px 14px;
      border-radius: var(--radius-sm);
      background: rgba(15, 18, 30, 0.97);
      backdrop-filter: blur(12px);
      border: 1px solid var(--border-strong);
      box-shadow: 0 12px 28px rgba(0, 0, 0, 0.55);
      opacity: 0;
      visibility: hidden;
      transform: translateY(-4px);
      transition: opacity 0.15s ease, transform 0.15s ease, visibility 0.15s ease;
      pointer-events: none;
      z-index: 1000;
    }

    .kpi-headline:hover .kpi-popover,
    .kpi-headline:focus-visible .kpi-popover {
      opacity: 1;
      visibility: visible;
      transform: translateY(0);
    }

    .kpi-headline.countries .kpi-popover {
      left: auto;
      right: 0;
    }

    .kpi-pop-note {
      font-size: 0.78rem;
      line-height: 1.45;
      color: var(--text-secondary);
      font-weight: 400;
      margin: 0;
    }

    .kpi-pop-row {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 12px;
      padding: 4px 0;
      border-bottom: 1px solid rgba(255, 255, 255, 0.06);
      font-size: 0.8rem;
      font-variant-numeric: tabular-nums;
    }

    .kpi-pop-row:last-child {
      border-bottom: none;
    }

    .kpi-pop-key {
      color: var(--text-secondary);
      font-weight: 500;
    }

    .kpi-pop-val {
      color: var(--text-primary);
      font-weight: 700;
    }

    .window-strip {
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      background: var(--bg-page);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-sm);
      margin-top: -4px;
      margin-bottom: 20px;
      overflow: hidden;
    }

    .window-card {
      appearance: none;
      background: transparent;
      border: none;
      border-right: 1px solid var(--border-subtle);
      border-top: 2px solid transparent;
      padding: 10px 10px 9px;
      text-align: center;
      cursor: pointer;
      color: inherit;
      font-family: inherit;
      transition: background 0.15s ease, border-color 0.15s ease;
    }

    .window-card:last-child {
      border-right: none;
    }

    .window-card:hover {
      background: rgba(255, 255, 255, 0.04);
    }

    .window-card.active {
      background: rgba(34, 211, 238, 0.1);
      border-top-color: var(--accent-cyan);
    }

    .window-lbl {
      font-size: 0.7rem;
      font-weight: 700;
      letter-spacing: 0.05em;
      text-transform: uppercase;
      color: var(--text-muted);
      margin-bottom: 5px;
    }

    .window-card.active .window-lbl {
      color: var(--accent-cyan);
    }

    .window-primary {
      font-size: 0.86rem;
      font-weight: 700;
      color: var(--text-primary);
      font-variant-numeric: tabular-nums;
      line-height: 1.3;
    }

    .window-secondary {
      font-size: 0.73rem;
      color: var(--text-secondary);
      font-variant-numeric: tabular-nums;
      line-height: 1.35;
    }

    .section-toggle {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 0.8rem;
      font-weight: 500;
      color: var(--text-secondary);
      cursor: pointer;
      white-space: nowrap;
    }

    .toolbar {
      position: sticky;
      top: 0;
      z-index: 900;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 14px;
      padding: 12px 16px;
      background: rgba(20, 22, 34, 0.94);
      backdrop-filter: blur(10px);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      margin-bottom: 20px;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
    }

    .filter-group {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
    }

    .filter-label {
      font-size: 0.8rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-secondary);
    }

    .segmented {
      display: inline-flex;
      background: var(--bg-page);
      padding: 4px;
      border-radius: var(--radius-md);
      border: 1px solid var(--border-subtle);
      gap: 4px;
    }

    .seg-btn {
      border: none;
      background: transparent;
      color: var(--text-secondary);
      padding: 7px 14px;
      border-radius: 7px;
      font-size: 0.86rem;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: all 0.15s ease;
    }

    .seg-btn:hover {
      color: var(--text-primary);
      background: rgba(255, 255, 255, 0.05);
    }

    .seg-btn.active {
      background: var(--bg-control);
      color: var(--text-primary);
      box-shadow: inset 0 0 0 1px var(--accent-purple-border);
    }

    .seg-badge {
      font-size: 0.74rem;
      padding: 1px 6px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.08);
      color: var(--text-secondary);
    }

    .seg-btn.active .seg-badge {
      background: rgba(167, 139, 250, 0.22);
      color: var(--accent-purple);
    }

    select.anim-select {
      background: var(--bg-page);
      color: var(--text-primary);
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-sm);
      padding: 7px 12px;
      font-size: 0.88rem;
      font-weight: 500;
      cursor: pointer;
    }

    .tab-bar {
      display: flex;
      justify-content: center;
      gap: 12px;
      margin-bottom: 22px;
    }

    .tab-btn {
      background: var(--bg-surface);
      color: var(--text-secondary);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      padding: 11px 22px;
      font-size: 0.95rem;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.15s ease;
    }

    .tab-btn:hover {
      color: var(--text-primary);
      border-color: var(--border-strong);
    }

    .tab-btn.active {
      color: var(--text-primary);
      background: #232838;
      border-color: var(--accent-cyan);
      box-shadow: 0 0 0 1px rgba(34, 211, 238, 0.25);
    }

    .tab-panel {
      display: none;
    }

    .tab-panel.active {
      display: block;
    }

    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 22px;
    }

    .kpi-card {
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      padding: 16px 14px;
      text-align: center;
      transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), border-color 0.22s ease;
    }

    @keyframes eraSwapFade {
      0% { opacity: 0.45; transform: translateY(4px); }
      100% { opacity: 1; transform: translateY(0); }
    }

    .era-animating {
      animation: eraSwapFade 220ms cubic-bezier(0.22, 1, 0.36, 1) both;
    }

    .map-hover-tip {
      position: absolute;
      pointer-events: none;
      z-index: 650;
      padding: 5px 9px;
      border-radius: 6px;
      background: rgba(15, 23, 42, 0.94);
      border: 1px solid rgba(148, 163, 184, 0.35);
      color: #f8fafc;
      font-size: 0.76rem;
      font-weight: 500;
      white-space: nowrap;
      box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
      display: none;
    }

    .kpi-val {
      font-size: 1.5rem;
      font-weight: 700;
      color: var(--text-primary);
    }

    .kpi-lbl {
      font-size: 0.78rem;
      color: var(--text-secondary);
      margin-top: 4px;
    }

    .section-heading {
      margin: 28px 0 12px;
      font-size: 1.05rem;
      font-weight: 700;
      letter-spacing: 0.02em;
      color: var(--text-primary);
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .section-heading::after {
      content: "";
      flex: 1;
      height: 1px;
      background: var(--border-subtle);
    }

    .grid-2 {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 16px;
      margin-bottom: 16px;
    }

    .grid-1 {
      display: grid;
      grid-template-columns: 1fr;
      gap: 16px;
      margin-bottom: 16px;
    }

    .chart-card {
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      padding: 16px 18px 12px;
      min-height: 360px;
      display: flex;
      flex-direction: column;
    }

    .chart-card.compact {
      min-height: 320px;
    }

    .chart-title {
      margin: 0;
      font-size: 1.02rem;
      font-weight: 700;
      color: var(--text-primary);
    }

    .chart-subtitle {
      margin: 2px 0 10px;
      font-size: 0.82rem;
      color: var(--text-secondary);
    }

    .chart-plot {
      width: 100%;
      flex: 1;
      min-height: 270px;
    }

    .empty-state {
      flex: 1;
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--text-muted);
      font-size: 0.9rem;
      border: 1px dashed var(--border-subtle);
      border-radius: var(--radius-sm);
      padding: 24px;
      text-align: center;
    }

    .methodology {
      margin-top: 28px;
      padding: 16px 18px;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      font-size: 0.85rem;
      color: var(--text-secondary);
    }

    .methodology strong {
      color: var(--text-primary);
    }

    /* Tab 2: Growth Animation — compact single-viewport cockpit */
    .anim-controls {
      background: linear-gradient(180deg, #211f38 0%, #1b1b2b 100%);
      border: 1px solid var(--accent-purple-border);
      border-radius: var(--radius-md);
      padding: 10px 16px;
      margin-bottom: 12px;
    }

    .anim-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
    }

    .play-btn {
      background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);
      color: #ffffff;
      border: 2px solid #fbbf24;
      border-radius: var(--radius-sm);
      padding: 6px 16px;
      font-size: 0.9rem;
      font-weight: 700;
      cursor: pointer;
      box-shadow: 0 0 14px rgba(139, 92, 246, 0.35);
      min-width: 98px;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
    }

    .play-btn svg {
      width: 13px;
      height: 13px;
      fill: currentColor;
      flex-shrink: 0;
    }

    .play-btn:hover {
      filter: brightness(1.08);
    }

    .date-slider {
      flex: 1;
      min-width: 180px;
      accent-color: #fbbf24;
      cursor: pointer;
    }

    .anim-date {
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      font-size: 0.96rem;
      font-weight: 700;
      color: var(--accent-amber);
      min-width: 96px;
    }

    .anim-inline-label {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 0.82rem;
      color: var(--text-secondary);
    }

    .anim-stats-bar {
      display: flex;
      flex-wrap: wrap;
      justify-content: center;
      gap: 20px;
      margin-top: 8px;
      padding-top: 8px;
      border-top: 1px solid rgba(255, 255, 255, 0.08);
      font-size: 0.86rem;
    }

    .anim-stat-val {
      font-weight: 800;
      color: var(--accent-purple);
      margin-right: 4px;
    }

    .anim-stat-val.green { color: var(--accent-green); }
    .anim-stat-val.amber { color: var(--accent-amber); }

    .anim-top-grid {
      display: grid;
      grid-template-columns: 1.45fr 1fr;
      gap: 12px;
      margin-bottom: 12px;
    }

    .anim-bottom-grid {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }

    .canvas-card {
      background: #171726;
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      padding: 10px 12px;
      display: flex;
      flex-direction: column;
    }

    .canvas-card .chart-title {
      font-size: 0.9rem;
      margin-bottom: 6px;
    }

    .canvas-wrap {
      position: relative;
      width: 100%;
      height: 215px;
    }

    .canvas-wrap.top-panel {
      height: 330px;
    }

    .canvas-wrap canvas {
      width: 100%;
      height: 100%;
      display: block;
    }

    .hero-sub {
      margin-top: 6px;
      font-size: 0.78rem;
      color: var(--text-secondary);
      font-weight: 500;
    }

    .map-card {
      position: relative;
      isolation: isolate;
      z-index: 1;
      padding: 0;
      min-height: 0;
      overflow: hidden;
    }

    .map-box {
      position: relative;
      width: 100%;
      height: 500px;
      border-radius: var(--radius-lg);
      overflow: hidden;
      background: #111520;
    }

    .map-box.anim-map-box {
      height: 330px;
      border-radius: var(--radius-md);
      border: 1px solid var(--border-subtle);
    }

    .map-options {
      position: absolute;
      top: 12px;
      right: 12px;
      z-index: 650;
    }

    .map-options summary {
      list-style: none;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 12px;
      border-radius: var(--radius-sm);
      background: rgba(20, 22, 34, 0.9);
      backdrop-filter: blur(8px);
      border: 1px solid var(--border-strong);
      color: var(--text-primary);
      font-size: 0.78rem;
      font-weight: 600;
      user-select: none;
    }

    .map-options summary::-webkit-details-marker {
      display: none;
    }

    .map-options summary::after {
      content: "\25BE";
      font-size: 0.72rem;
      color: var(--text-secondary);
    }

    .map-options[open] summary::after {
      content: "\25B4";
    }

    .map-toolbar {
      margin-top: 6px;
      display: flex;
      flex-direction: column;
      gap: 8px;
      padding: 12px 14px;
      background: rgba(20, 22, 34, 0.94);
      backdrop-filter: blur(10px);
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-sm);
      font-size: 0.8rem;
      color: var(--text-secondary);
      min-width: 210px;
      box-shadow: 0 8px 24px rgba(0, 0, 0, 0.45);
    }

    .map-toolbar label {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      cursor: pointer;
    }

    .map-toolbar label.check-row {
      justify-content: flex-start;
    }

    .map-toolbar input[type="range"] {
      width: 72px;
      accent-color: #a78bfa;
    }

    .map-header-row {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      margin-bottom: 10px;
    }

    .map-controls-inline {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
      font-size: 0.82rem;
      color: var(--text-secondary);
    }

    .canvas-wrap canvas {
      width: 100%;
      height: 100%;
      display: block;
    }

    .legend-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
      margin-top: 8px;
      font-size: 0.78rem;
      color: var(--text-secondary);
    }

    .legend-swatch {
      display: inline-flex;
      align-items: center;
      gap: 5px;
    }

    .legend-dot {
      width: 10px;
      height: 10px;
      border-radius: 3px;
      display: inline-block;
    }

    .plotly-warning {
      display: none;
      margin-bottom: 16px;
      padding: 12px 16px;
      border-radius: var(--radius-md);
      background: rgba(245, 158, 11, 0.14);
      border: 1px solid var(--accent-amber-border);
      color: var(--accent-amber);
      font-size: 0.88rem;
    }

    @media (max-width: 1024px) {
      .kpi-primary { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .window-strip { grid-template-columns: repeat(3, minmax(0, 1fr)); }
      .grid-2 { grid-template-columns: 1fr; }
      .anim-top-grid { grid-template-columns: 1fr; }
      .anim-bottom-grid { grid-template-columns: 1fr; }
    }

    @media (max-width: 680px) {
      .kpi-primary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .window-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  </style>
</head>
<body>
  <div class="container">
    <header class="header">
      <div>
        <h1>__TITLE__</h1>
        <div class="header-sub" id="meta-subtitle">Loading...</div>
      </div>
      <div class="header-sub" id="meta-range"></div>
    </header>

    <div class="plotly-warning" id="plotly-warning">
      Plotly.js unavailable offline. KPI cards and Growth Animation still work offline.
    </div>

    <section class="toolbar" aria-label="Dashboard filters">
      <div class="filter-group" id="era-group" style="display:none;">
        <span class="filter-label">Dataset</span>
        <div class="segmented" id="era-toggle" role="group" aria-label="Dataset filter">
          <button class="seg-btn active" data-era="combined" type="button">All</button>
          <button class="seg-btn" data-era="v1" type="button">V1</button>
          <button class="seg-btn" data-era="v2" type="button">V2</button>
          <button class="seg-btn" data-era="compare" type="button">Compare</button>
        </div>
      </div>

      <div class="filter-group" id="ver-group">
        <span class="filter-label">Source</span>
        <div class="segmented" id="verification-toggle" role="group" aria-label="Source filter">
          <button class="seg-btn active" data-ver="all" type="button">
            All <span class="seg-badge" id="badge-all">0</span>
          </button>
          <button class="seg-btn" data-ver="verified" type="button">
            Official <span class="seg-badge" id="badge-verified">0</span>
          </button>
          <button class="seg-btn" data-ver="unverified" type="button">
            Local / Dev <span class="seg-badge" id="badge-unverified">0</span>
          </button>
        </div>
      </div>
    </section>

    <nav class="tab-bar" role="tablist">
      <button class="tab-btn active" data-tab="analytics" role="tab" aria-selected="true" type="button">
        User Analytics
      </button>
      <button class="tab-btn" data-tab="animation" role="tab" aria-selected="false" type="button">
        Growth Animation
      </button>
    </nav>

    <!-- TAB 1: USER ANALYTICS -->
    <main id="tab-analytics" class="tab-panel active">
      <section class="kpi-primary">
        <button class="kpi-headline users" type="button" data-scroll-target="chart-cum-users">
          <div class="kpi-val" id="stat-unique-users">0</div>
          <div class="kpi-lbl">Unique Users <span class="kpi-info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <p class="kpi-pop-note">Distinct users counted by random anonymous IDs in V2 (2026+) and anonymized IPs in V1 (2022 to 2026). Raw IPs are never stored.</p>
          </div>
        </button>
        <button class="kpi-headline pings" type="button" data-scroll-target="chart-cum-pings">
          <div class="kpi-val" id="stat-total-pings">0</div>
          <div class="kpi-lbl">Total Sessions <span class="kpi-info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <p class="kpi-pop-note">Total FreeMoCap app launches (app_opened events) across all users. Other telemetry hooks are excluded from session counts.</p>
          </div>
        </button>
        <button class="kpi-headline returning" type="button" data-scroll-target="chart-user-tiers">
          <div class="kpi-val" id="stat-repeat-rate">0%</div>
          <div class="kpi-lbl">Returning Users (2+) <span class="kpi-info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <p class="kpi-pop-note">Share of unique users who launched FreeMoCap at least twice.</p>
          </div>
        </button>
        <button class="kpi-headline per-user" type="button" data-scroll-target="chart-return-scatter">
          <div class="kpi-val"><span id="stat-mean-val">0</span><span class="kpi-sd-inline" id="stat-sd-inline">&plusmn; 0</span></div>
          <div class="kpi-lbl">Sessions per User <span class="kpi-info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <div class="kpi-pop-row"><span class="kpi-pop-key">Mean</span><span class="kpi-pop-val" id="stat-pop-mean">0</span></div>
            <div class="kpi-pop-row"><span class="kpi-pop-key">Standard Deviation</span><span class="kpi-pop-val" id="stat-sd-val">0</span></div>
            <div class="kpi-pop-row"><span class="kpi-pop-key">Maximum</span><span class="kpi-pop-val" id="stat-max-val">0</span></div>
          </div>
        </button>
        <button class="kpi-headline countries" type="button" data-scroll-target="chart-by-country">
          <div class="kpi-val" id="stat-countries">0</div>
          <div class="kpi-lbl">Countries <span class="kpi-info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <p class="kpi-pop-note">Distinct countries resolved via approximate IP geolocation at ingest. Raw IP addresses are discarded immediately.</p>
          </div>
        </button>
      </section>

      <div class="grid-1" id="geo-map-section">
        <div class="chart-card map-card">
          <details class="map-options">
            <summary>Map Options</summary>
            <div class="map-toolbar">
              <label class="check-row"><input id="map-show-heat" type="checkbox" checked /> Heatmap</label>
              <label class="check-row"><input id="map-show-markers" type="checkbox" checked /> Markers</label>
              <label class="check-row"><input id="map-scale-markers" type="checkbox" checked /> Scale by sessions</label>
              <label class="check-row" id="map-v1-toggle-wrap" style="display:none;"><input id="map-show-v1" type="checkbox" checked /> <span style="color:#f59e0b;font-weight:700;">V1</span></label>
              <label class="check-row" id="map-v2-toggle-wrap" style="display:none;"><input id="map-show-v2" type="checkbox" checked /> <span style="color:#22d3ee;font-weight:700;">V2</span></label>
              <label>Colormap
                <select id="map-colormap" class="anim-select">
                  <option value="plasma" selected>Plasma</option>
                  <option value="viridis">Viridis</option>
                  <option value="inferno">Inferno</option>
                  <option value="magma">Magma</option>
                </select>
              </label>
              <label>Opacity <input id="map-heat-opacity" type="range" min="0.15" max="1" step="0.05" value="0.72" /></label>
              <label>Basemap
                <select id="map-basemap" class="anim-select">
                  <option value="dark" selected>Dark Gray</option>
                  <option value="light">Light Gray</option>
                  <option value="street">Street Map</option>
                  <option value="none">None</option>
                </select>
              </label>
            </div>
          </details>
          <div id="world-map" class="map-box"></div>
        </div>
      </div>

      <section class="window-strip" id="window-strip" role="group" aria-label="Filter map by time window">
        <button class="window-card active" type="button" data-window="all">
          <div class="window-lbl">All Time</div>
          <div class="window-primary" id="win-all-active">0 active</div>
          <div class="window-secondary" id="win-all-new">0 new</div>
          <div class="window-secondary" id="win-all-pings">0 sessions</div>
        </button>
        <button class="window-card" type="button" data-window="1y">
          <div class="window-lbl">Last Year</div>
          <div class="window-primary" id="win-1y-active">0 active</div>
          <div class="window-secondary" id="win-1y-new">0 new</div>
          <div class="window-secondary" id="win-1y-pings">0 sessions</div>
        </button>
        <button class="window-card" type="button" data-window="6m">
          <div class="window-lbl">Last 6 Months</div>
          <div class="window-primary" id="win-6m-active">0 active</div>
          <div class="window-secondary" id="win-6m-new">0 new</div>
          <div class="window-secondary" id="win-6m-pings">0 sessions</div>
        </button>
        <button class="window-card" type="button" data-window="30d">
          <div class="window-lbl">Last 30 Days</div>
          <div class="window-primary" id="win-30d-active">0 active</div>
          <div class="window-secondary" id="win-30d-new">0 new</div>
          <div class="window-secondary" id="win-30d-pings">0 sessions</div>
        </button>
        <button class="window-card" type="button" data-window="7d">
          <div class="window-lbl">Last 7 Days</div>
          <div class="window-primary" id="win-7d-active">0 active</div>
          <div class="window-secondary" id="win-7d-new">0 new</div>
          <div class="window-secondary" id="win-7d-pings">0 sessions</div>
        </button>
        <button class="window-card" type="button" data-window="24h">
          <div class="window-lbl">Last 24 Hours</div>
          <div class="window-primary" id="win-24h-active">0 active</div>
          <div class="window-secondary" id="win-24h-new">0 new</div>
          <div class="window-secondary" id="win-24h-pings">0 sessions</div>
        </button>
      </section>

      <h2 class="section-heading">
        Growth &amp; Activity
        <label class="section-toggle" id="growth-total-toggle-wrap" style="display:none;">
          <input id="growth-show-total" type="checkbox" checked /> Overlay Total
        </label>
      </h2>
      <div class="grid-2">
        <div class="chart-card">
          <h3 class="chart-title">Total Users Over Time</h3>
          <div class="chart-plot" id="chart-cum-users"></div>
        </div>
        <div class="chart-card">
          <h3 class="chart-title">New Users Each Day</h3>
          <div class="chart-plot" id="chart-new-users"></div>
        </div>
        <div class="chart-card">
          <h3 class="chart-title">Total Activity Over Time</h3>
          <div class="chart-plot" id="chart-cum-pings"></div>
        </div>
        <div class="chart-card">
          <h3 class="chart-title">Daily Activity</h3>
          <div class="chart-plot" id="chart-daily-pings"></div>
        </div>
      </div>

      <h2 class="section-heading">Retention &amp; Engagement</h2>
      <div class="grid-2">
        <div class="chart-card compact">
          <h3 class="chart-title">Users by Activity Tier</h3>
          <div class="chart-plot" id="chart-user-tiers"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">User Lifespan</h3>
          <p class="chart-subtitle" id="lifespan-subtitle"></p>
          <div class="chart-plot" id="chart-lifespan"></div>
        </div>
      </div>
      <div class="grid-1">
        <div class="chart-card compact">
          <div class="map-header-row">
            <h3 class="chart-title">Return Frequency</h3>
            <div class="segmented" id="return-scale-toggle" role="group" aria-label="Return frequency axis scale">
              <button class="seg-btn active" data-scale="log" type="button">Log-Log</button>
              <button class="seg-btn" data-scale="linear" type="button">Linear</button>
            </div>
          </div>
          <div class="chart-plot" id="chart-return-scatter"></div>
        </div>
      </div>

      <h2 class="section-heading">Temporal Patterns</h2>
      <div class="grid-2">
        <div class="chart-card compact">
          <h3 class="chart-title">Activity by Hour (UTC)</h3>
          <div class="chart-plot" id="chart-hourly"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">Activity by Day (UTC)</h3>
          <div class="chart-plot" id="chart-weekday"></div>
        </div>
      </div>

      <h2 class="section-heading">Versions</h2>
      <div class="grid-1">
        <div class="chart-card">
          <h3 class="chart-title">Version Adoption Over Time</h3>
          <div class="chart-plot" id="chart-version-time"></div>
        </div>
      </div>
      <div class="grid-2">
        <div class="chart-card compact">
          <h3 class="chart-title">Top App Versions (Users)</h3>
          <div class="chart-plot" id="chart-by-version-users"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">Top App Versions (Sessions)</h3>
          <div class="chart-plot" id="chart-by-version-pings"></div>
        </div>
      </div>

      <h2 class="section-heading">Platform &amp; Hardware</h2>
      <div class="grid-2">
        <div class="chart-card compact">
          <h3 class="chart-title">Operating Systems</h3>
          <div class="chart-plot" id="chart-by-os"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">Architecture &amp; Python</h3>
          <div class="chart-plot" id="chart-arch-py"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">System RAM</h3>
          <p class="chart-subtitle" id="ram-subtitle"></p>
          <div class="chart-plot" id="chart-ram"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">Physical CPU Cores</h3>
          <p class="chart-subtitle" id="cpu-subtitle"></p>
          <div class="chart-plot" id="chart-cpu"></div>
        </div>
      </div>

      <h2 class="section-heading">Countries</h2>
      <div class="grid-1">
        <div class="chart-card">
          <div class="map-header-row">
            <h3 class="chart-title" id="country-chart-title">Countries</h3>
            <div class="map-controls-inline">
              <input id="country-search" type="search" placeholder="Filter countries..." style="background:var(--bg-page);color:var(--text-primary);border:1px solid var(--border-strong);border-radius:8px;padding:6px 11px;font-size:0.86rem;min-width:210px;" />
            </div>
          </div>
          <p class="chart-subtitle" id="country-subtitle"></p>
          <div class="chart-plot" id="chart-by-country"></div>
        </div>
      </div>

      <div class="methodology" id="methodology-note"></div>
    </main>

    <!-- TAB 2: GROWTH ANIMATION -->
    <section id="tab-animation" class="tab-panel">
      <div class="anim-controls">
        <div class="anim-row">
          <button id="play-btn" class="play-btn" type="button"><svg viewBox="0 0 16 16"><polygon points="3,2 14,8 3,14"/></svg><span>Play</span></button>
          <input id="date-slider" class="date-slider" type="range" min="0" max="0" value="0" />
          <span id="anim-date" class="anim-date">--</span>

          <label class="anim-inline-label">
            Speed
            <select id="anim-speed" class="anim-select">
              <option value="1">1&times;</option>
              <option value="2" selected>2&times;</option>
              <option value="5">5&times;</option>
              <option value="10">10&times;</option>
            </select>
          </label>

          <label class="anim-inline-label">
            Smooth
            <select id="anim-smooth" class="anim-select">
              <option value="1">Off</option>
              <option value="7">7d</option>
              <option value="14">14d</option>
              <option value="30" selected>30d</option>
            </select>
          </label>

          <label class="anim-inline-label">
            <input id="anim-loop" type="checkbox" /> Loop
          </label>
        </div>

        <div class="anim-stats-bar">
          <span><span class="anim-stat-val" id="anim-stat-users">0</span>users</span>
          <span><span class="anim-stat-val green" id="anim-stat-pings">0</span>sessions</span>
          <span><span class="anim-stat-val amber" id="anim-stat-countries">0</span>countries</span>
          <span><span class="anim-stat-val amber" id="anim-stat-versions">0</span>active versions</span>
          <span><span class="anim-stat-val" id="anim-stat-day-pings">0</span>sessions on day</span>
        </div>
      </div>

      <div class="anim-top-grid">
        <div class="canvas-card" id="anim-map-section">
          <h3 class="chart-title">Global Growth Map</h3>
          <div id="anim-world-map" class="map-box anim-map-box"></div>
        </div>
        <div class="canvas-card">
          <h3 class="chart-title">Cumulative Totals</h3>
          <div class="canvas-wrap top-panel">
            <canvas id="canvas-cumulative"></canvas>
          </div>
        </div>
      </div>

      <div class="anim-bottom-grid">
        <div class="canvas-card">
          <h3 class="chart-title">New Users / Day</h3>
          <div class="canvas-wrap">
            <canvas id="canvas-spiral-users"></canvas>
          </div>
        </div>
        <div class="canvas-card">
          <h3 class="chart-title">Daily Sessions</h3>
          <div class="canvas-wrap">
            <canvas id="canvas-spiral-pings"></canvas>
          </div>
        </div>
        <div class="canvas-card">
          <h3 class="chart-title">Version Wave</h3>
          <div class="canvas-wrap">
            <canvas id="canvas-version-wave"></canvas>
          </div>
          <div class="legend-bar" id="wave-legend"></div>
        </div>
      </div>
    </section>
  </div>

  __EMBEDDED_DATA__

  <script>
    (function () {
      const EXTERNAL_JSON_URL = __EXTERNAL_JSON_URL__;
      const COLOR_V1 = "#f59e0b";
      const COLOR_V2 = "#22d3ee";
      const COLOR_TOTAL_USERS = "#c084fc";
      const COLOR_TOTAL_PINGS = "#34d399";
      const YEAR_SPIRAL_COLORS = ["#f59e0b", "#f43f5e", "#c084fc", "#22d3ee", "#34d399", "#fbbf24"];
      const VERSION_PALETTE = [
        "#f59e0b", "#22d3ee", "#34d399", "#f472b6",
        "#a78bfa", "#ef4444", "#60a5fa", "#e879f9", "#94a3b8"
      ];

      let DATA = null;
      let currentEra = "v2";
      let currentVer = "all";
      let currentApp = "all";
      let currentTab = "analytics";
      let currentReturnScale = "log";
      let currentMapWindow = "all";
      let mergedMapCache = {};

      // Animation state
      let animIdx = 0;
      let animPlaying = false;
      let animRaf = null;
      let animLastTick = 0;
      let animAccum = 0;

      // Leaflet map instances & custom heatmap canvas overlay
      let worldMap = null;
      let worldTileLayer = null;
      let worldHeatLayer = null;
      let worldMarkerLayer = null;
      let worldHoverTip = null;
      let animMap = null;
      let animTileLayer = null;
      let animCanvasLayer = null;
      let animPointData = [];
      let animPoolKey = "";
      const animPointCache = {};
      let analyticsDirty = false;
      let animationDirty = false;
      let chartQueueToken = 0;
      let animTransitionRaf = null;
      let animTransitionAlpha = 1;

      const COLORMAPS = {
        plasma: [[13,8,135],[126,3,168],[204,71,120],[248,149,64],[240,249,33]],
        viridis: [[68,1,84],[59,82,139],[33,145,140],[94,201,98],[253,231,37]],
        inferno: [[0,0,4],[87,16,110],[188,55,84],[249,142,9],[252,255,164]],
        magma: [[0,0,4],[81,18,124],[183,55,121],[252,137,97],[252,253,191]]
      };

      function buildColorLUT(name) {
        const stops = COLORMAPS[name] || COLORMAPS.plasma;
        const lut = new Uint8ClampedArray(256 * 4);
        for (let i = 0; i < 256; i++) {
          const t = i / 255;
          const s = t * (stops.length - 1);
          const idx = Math.min(stops.length - 2, Math.floor(s));
          const f = s - idx;
          const c0 = stops[idx], c1 = stops[idx + 1];
          lut[i * 4] = Math.round(c0[0] + (c1[0] - c0[0]) * f);
          lut[i * 4 + 1] = Math.round(c0[1] + (c1[1] - c0[1]) * f);
          lut[i * 4 + 2] = Math.round(c0[2] + (c1[2] - c0[2]) * f);
          // Smooth alpha ramp so low density fades cleanly into the dark basemap
          lut[i * 4 + 3] = i < 6 ? 0 : Math.min(255, Math.round(Math.pow(t, 0.7) * 245));
        }
        return lut;
      }

      function createHeatmapOverlay(map) {
        const Overlay = window.L.Layer.extend({
          initialize() {
            this._pts = [];
            this._colormap = "plasma";
            this._opacity = 0.72;
            this._visible = true;
            this._lut = buildColorLUT("plasma");
            this._kernel = null;
            this._lastKey = "";
          },
          onAdd(m) {
            this._map = m;
            this._canvas = window.L.DomUtil.create("canvas", "leaflet-zoom-animated");
            this._canvas.style.pointerEvents = "none";
            this._canvas.style.position = "absolute";
            this._canvas.style.transition = "opacity 220ms ease";
            m.getPanes().overlayPane.appendChild(this._canvas);
            m.on("moveend zoomend resize viewreset", this._redraw, this);
            this._redraw();
          },
          onRemove(m) {
            m.off("moveend zoomend resize viewreset", this._redraw, this);
            if (this._canvas && this._canvas.parentNode) this._canvas.parentNode.removeChild(this._canvas);
          },
          setData(pts, opts = {}) {
            const nextPts = pts || [];
            const nextMap = opts.colormap || this._colormap;
            const nextVis = opts.visible !== undefined ? opts.visible : this._visible;
            const nextOp = opts.opacity !== undefined ? opts.opacity : this._opacity;
            const dataKey = opts.key || `${nextPts.length}:${nextMap}:${nextVis}`;

            const sameRaster = dataKey === this._lastKey && nextPts.length === this._pts.length;
            this._pts = nextPts;
            if (nextMap !== this._colormap) {
              this._colormap = nextMap;
              this._lut = buildColorLUT(this._colormap);
            }
            this._opacity = nextOp;
            this._visible = nextVis;

            if (sameRaster && this._canvas) {
              this._canvas.style.opacity = String(this._visible ? this._opacity : 0);
              return;
            }
            this._lastKey = dataKey;
            this._redraw();
          },
          _getKernel(r) {
            if (this._kernel && this._kernel.width === r * 2) return this._kernel;
            const c = document.createElement("canvas");
            c.width = c.height = r * 2;
            const g = c.getContext("2d");
            const grad = g.createRadialGradient(r, r, 0, r, r, r);
            grad.addColorStop(0, "rgba(0,0,0,1)");
            grad.addColorStop(0.45, "rgba(0,0,0,0.45)");
            grad.addColorStop(1, "rgba(0,0,0,0)");
            g.fillStyle = grad;
            g.fillRect(0, 0, r * 2, r * 2);
            this._kernel = c;
            return c;
          },
          _redraw() {
            if (!this._map || !this._canvas) return;
            const size = this._map.getSize();
            const topLeft = this._map.containerPointToLayerPoint([0, 0]);
            window.L.DomUtil.setPosition(this._canvas, topLeft);
            this._canvas.width = size.x;
            this._canvas.height = size.y;
            this._canvas.style.opacity = String(this._opacity);
            const ctx = this._canvas.getContext("2d");
            ctx.clearRect(0, 0, size.x, size.y);
            if (!this._visible || !this._pts.length || size.x === 0 || size.y === 0) return;

            const zoom = this._map.getZoom();
            const radius = Math.max(10, Math.min(28, Math.round(12 + zoom * 2.5)));
            const kernel = this._getKernel(radius);
            const intensity = this._pts.length > 5000 ? 0.08 : this._pts.length > 1000 ? 0.14 : 0.25;

            ctx.globalAlpha = intensity;
            for (let i = 0; i < this._pts.length; i++) {
              const pt = this._pts[i];
              const p = this._map.latLngToContainerPoint([pt.lat, pt.lon]);
              if (p.x < -radius || p.y < -radius || p.x > size.x + radius || p.y > size.y + radius) continue;
              ctx.drawImage(kernel, p.x - radius, p.y - radius);
            }
            ctx.globalAlpha = 1;

            const img = ctx.getImageData(0, 0, size.x, size.y);
            const d = img.data;
            const lut = this._lut;
            for (let i = 0; i < d.length; i += 4) {
              const a = d[i + 3];
              if (a > 0) {
                const j = a * 4;
                d[i] = lut[j];
                d[i + 1] = lut[j + 1];
                d[i + 2] = lut[j + 2];
                d[i + 3] = lut[j + 3];
              }
            }
            ctx.putImageData(img, 0, 0);
          }
        });
        return new Overlay().addTo(map);
      }

      function createWorldMarkerOverlay(map) {
        if (!window.L || !map) return null;
        const Overlay = window.L.Layer.extend({
          initialize() {
            this._pts = [];
            this._visible = true;
            this._scaleByCount = true;
            this._isDual = false;
            this._projected = [];
          },
          onAdd(m) {
            this._map = m;
            this._canvas = window.L.DomUtil.create("canvas", "leaflet-zoom-animated");
            this._canvas.style.pointerEvents = "none";
            this._canvas.style.position = "absolute";
            this._canvas.style.transition = "opacity 220ms ease";
            m.getPanes().overlayPane.appendChild(this._canvas);
            m.on("move zoom resize viewreset", this._redraw, this);
            m.on("mousemove", this._onHover, this);
            m.on("mouseout", this._onOut, this);
            this._redraw();
          },
          onRemove(m) {
            m.off("move zoom resize viewreset", this._redraw, this);
            m.off("mousemove", this._onHover, this);
            m.off("mouseout", this._onOut, this);
            if (this._canvas && this._canvas.parentNode) this._canvas.parentNode.removeChild(this._canvas);
          },
          setData(pts, opts = {}) {
            this._pts = pts || [];
            this._visible = opts.visible !== undefined ? opts.visible : true;
            this._scaleByCount = opts.scaleByCount !== undefined ? opts.scaleByCount : true;
            this._isDual = !!opts.isDual;
            if (this._canvas && opts.animate) {
              this._canvas.style.opacity = "0.25";
              requestAnimationFrame(() => { if (this._canvas) this._canvas.style.opacity = "1"; });
            }
            this._redraw();
          },
          _redraw() {
            if (!this._map || !this._canvas) return;
            const size = this._map.getSize();
            const topLeft = this._map.containerPointToLayerPoint([0, 0]);
            window.L.DomUtil.setPosition(this._canvas, topLeft);
            const dpr = window.devicePixelRatio || 1;
            const w = Math.max(1, size.x);
            const h = Math.max(1, size.y);
            if (this._canvas.width !== Math.floor(w * dpr) || this._canvas.height !== Math.floor(h * dpr)) {
              this._canvas.width = Math.floor(w * dpr);
              this._canvas.height = Math.floor(h * dpr);
              this._canvas.style.width = `${w}px`;
              this._canvas.style.height = `${h}px`;
            }
            const ctx = this._canvas.getContext("2d");
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            ctx.clearRect(0, 0, w, h);
            this._projected = [];
            if (!this._visible || !this._pts.length) return;

            const scaleByCount = this._scaleByCount;
            const isDual = this._isDual;

            const drawPass = (eraFilter, fillStyle, strokeStyle, alpha) => {
              ctx.globalAlpha = alpha;
              ctx.fillStyle = fillStyle;
              ctx.strokeStyle = strokeStyle;
              ctx.lineWidth = eraFilter === "v2" && isDual ? 0.6 : 0.4;
              ctx.beginPath();
              for (let i = 0; i < this._pts.length; i++) {
                const pt = this._pts[i];
                if (eraFilter && pt.era !== eraFilter) continue;
                const p = this._map.latLngToContainerPoint([pt._jLat, pt._jLon]);
                if (p.x < -8 || p.x > w + 8 || p.y < -8 || p.y > h + 8) continue;
                const isV2 = pt.era === "v2";
                const r = scaleByCount
                  ? Math.min(isV2 ? 4.2 : 3.0, (isV2 ? 1.5 : 1.1) + Math.log2(Math.max(1, pt.count)) * (isV2 ? 0.55 : 0.4))
                  : (isV2 ? 1.9 : 1.3);
                ctx.moveTo(p.x + r, p.y);
                ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
                this._projected.push(p.x, p.y, i);
              }
              ctx.fill();
              ctx.stroke();
            };

            if (isDual) {
              drawPass("v1", COLOR_V1, "rgba(15,23,42,0.7)", 0.72);
              drawPass("v2", COLOR_V2, "rgba(15,23,42,0.85)", 0.92);
            } else {
              drawPass(null, COLOR_V2, "rgba(15,23,42,0.8)", 0.82);
            }
            ctx.globalAlpha = 1;
          },
          _onHover(e) {
            if (!worldHoverTip || !this._visible || !this._projected.length) return;
            const mx = e.containerPoint.x;
            const my = e.containerPoint.y;
            let bestIdx = -1;
            let bestD2 = 64; // 8px hit radius
            const arr = this._projected;
            for (let k = arr.length - 3; k >= 0; k -= 3) {
              const dx = arr[k] - mx;
              const dy = arr[k + 1] - my;
              const d2 = dx * dx + dy * dy;
              if (d2 < bestD2) {
                bestD2 = d2;
                bestIdx = arr[k + 2];
                if (d2 < 4) break;
              }
            }
            if (bestIdx >= 0) {
              const pt = this._pts[bestIdx];
              const place = [pt.city, pt.region, pt.country].filter(Boolean).join(", ");
              worldHoverTip.textContent = `${pt.era.toUpperCase()} · ${place} · ${fmtInt(pt.count)} session${pt.count === 1 ? "" : "s"}`;
              worldHoverTip.style.left = `${mx + 12}px`;
              worldHoverTip.style.top = `${Math.max(8, my - 28)}px`;
              worldHoverTip.style.display = "block";
            } else {
              worldHoverTip.style.display = "none";
            }
          },
          _onOut() {
            if (worldHoverTip) worldHoverTip.style.display = "none";
          }
        });
        return new Overlay().addTo(map);
      }

      const BASEMAPS = {
        dark: {
          url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
          attr: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ"
        },
        light: {
          url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
          attr: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ"
        },
        street: {
          url: "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
          attr: "Tiles &copy; Esri"
        }
      };

      function fmtCompact(n) {
        if (n >= 1_000_000) return (n / 1_000_000).toFixed(1) + "M";
        if (n >= 10_000) return (n / 1_000).toFixed(1) + "K";
        if (n >= 1_000) return (n / 1_000).toFixed(2).replace(/\.00$/, "") + "K";
        return String(n);
      }

      function fmtInt(n) {
        return Number(n || 0).toLocaleString();
      }

      function sumUsers(rows) {
        return (rows || []).reduce((acc, r) => acc + (r.users || 0), 0);
      }

      function fmtShare(count, total) {
        const pct = total ? (count / total) * 100 : 0;
        return pct > 0 && pct < 0.1 ? "<0.1%" : `${pct.toFixed(1)}%`;
      }

      function fmtCountShare(count, total) {
        return `${fmtInt(count)} (${fmtShare(count, total)})`;
      }

      function getV2Slice(ver = currentVer, app = currentApp) {
        if (!DATA || !DATA.slices) return null;
        return DATA.slices[`${ver}::${app}`] || DATA.slices["all::all"] || null;
      }

      function getV1Slice() {
        return (DATA && DATA.v1_slice) || null;
      }

      function getCombinedSlice(ver = currentVer, app = currentApp) {
        if (!DATA || !DATA.combined_slices) return null;
        return DATA.combined_slices[`${ver}::${app}`] || DATA.combined_slices["all::all"] || null;
      }

      function getSlice(ver = currentVer, app = currentApp, era = currentEra) {
        if (era === "v1") return getV1Slice();
        if ((era === "combined" || era === "compare") && getCombinedSlice(ver, app)) {
          return getCombinedSlice(ver, app);
        }
        return getV2Slice(ver, app);
      }

      function getMapPoints(ver = currentVer, app = currentApp, era = currentEra) {
        const key = `${era}::${ver}::${app}`;
        if (mergedMapCache[key]) return mergedMapCache[key];
        const decorate = (arr, eraTag) => arr.map((p, idx) => ({
          ...p,
          era: eraTag,
          _jLat: p.lat + (((idx * 2654435761 % 1000) / 1000) - 0.5) * 0.14,
          _jLon: p.lon + (((idx * 1597334677 % 1000) / 1000) - 0.5) * 0.14
        }));
        let pts = [];
        if (era === "v1") {
          pts = decorate((getV1Slice() && getV1Slice().map_data) || [], "v1");
        } else if ((era === "compare" || era === "combined") && getV1Slice()) {
          const dualKey = `dual::${ver}::${app}`;
          if (!mergedMapCache[dualKey]) {
            const v1Pts = decorate(getV1Slice().map_data || [], "v1");
            const v2Pts = decorate((getV2Slice(ver, app) && getV2Slice(ver, app).map_data) || [], "v2");
            mergedMapCache[dualKey] = v1Pts.concat(v2Pts).sort((a, b) => (a.first_date < b.first_date ? -1 : a.first_date > b.first_date ? 1 : 0));
          }
          pts = mergedMapCache[dualKey];
        } else {
          pts = decorate((getV2Slice(ver, app) && getV2Slice(ver, app).map_data) || [], "v2");
        }
        mergedMapCache[key] = pts;
        return pts;
      }

      function basePlotlyLayout(overrides = {}) {
        return Object.assign({
          paper_bgcolor: "rgba(0,0,0,0)",
          plot_bgcolor: "rgba(0,0,0,0)",
          font: { color: "#cbd5e1", family: "-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", size: 12 },
          margin: { l: 52, r: 20, t: 12, b: 42 },
          xaxis: { gridcolor: "rgba(255,255,255,0.06)", zerolinecolor: "rgba(255,255,255,0.12)" },
          yaxis: { gridcolor: "rgba(255,255,255,0.06)", zerolinecolor: "rgba(255,255,255,0.12)" },
          legend: { orientation: "h", yanchor: "bottom", y: 1.02, xanchor: "right", x: 1, font: { size: 11 } },
          hoverlabel: { bgcolor: "#1e293b", bordercolor: "#475569", font: { color: "#f8fafc" } }
        }, overrides);
      }

      const PLOTLY_CONFIG = { responsive: true, displaylogo: false };

      // Plotly's toolbar covers this strip at the top of a chart (always on touch screens), so bar labels must start below it.
      const TOOLBAR_HEIGHT = 26;

      function isNearViewport(el) {
        if (!el) return false;
        const r = el.getBoundingClientRect();
        return r.bottom >= -250 && r.top <= (window.innerHeight || 900) + 250;
      }

      function triggerSwapAnim(el) {
        if (!el) return;
        el.classList.remove("era-animating");
        void el.offsetWidth;
        el.classList.add("era-animating");
      }

      function showEmpty(elId, message) {
        const el = document.getElementById(elId);
        if (!el) return;
        if (window.Plotly && el._fullLayout) {
          try { window.Plotly.purge(el); } catch (_) {}
        }
        el.innerHTML = `<div class="empty-state">${message}</div>`;
      }

      let pendingChartTasks = [];
      let chartQueueBatching = false;

      function resetChartQueue() {
        chartQueueToken++;
        pendingChartTasks = [];
        chartQueueBatching = true;
      }

      function enqueueOrRunChart(elId, fn) {
        const el = document.getElementById(elId);
        if (!chartQueueBatching || isNearViewport(el)) {
          fn();
        } else {
          pendingChartTasks.push(fn);
        }
      }

      function flushChartQueue() {
        chartQueueBatching = false;
        const tasks = pendingChartTasks;
        pendingChartTasks = [];
        if (!tasks.length) return;
        const token = chartQueueToken;
        let cursor = 0;
        function pump() {
          if (token !== chartQueueToken) return;
          const end = Math.min(tasks.length, cursor + 2);
          while (cursor < end) {
            tasks[cursor++]();
          }
          if (cursor < tasks.length) requestAnimationFrame(pump);
        }
        requestAnimationFrame(pump);
      }

      function plotOrEmpty(elId, traces, layout, isEmpty, emptyMsg) {
        const run = () => {
          if (!window.Plotly) {
            showEmpty(elId, "Plotly.js unavailable offline.");
            return;
          }
          if (isEmpty) {
            showEmpty(elId, emptyMsg || "No data for this filter.");
            return;
          }
          const el = document.getElementById(elId);
          if (!el) return;
          if (!el._fullLayout) {
            el.innerHTML = "";
          }
          window.Plotly.react(el, traces, basePlotlyLayout(layout), PLOTLY_CONFIG);
          if (isNearViewport(el)) {
            triggerSwapAnim(el);
          }
        };
        enqueueOrRunChart(elId, run);
      }

      function updateBadges() {
        for (const mode of ["all", "verified", "unverified"]) {
          const s = getSlice(mode, currentApp, "v2");
          const badge = document.getElementById(`badge-${mode}`);
          if (badge && s) badge.textContent = fmtCompact(s.stats.total_pings);
        }
        const isV1Only = currentEra === "v1";
        document.getElementById("ver-group").style.opacity = isV1Only ? "0.45" : "1";
      }

      function computeWindowsFallback(slice) {
        const ts = (slice && slice.time_series) || [];
        const st = (slice && slice.stats) || {};
        const specs = [["24h", 1], ["7d", 7], ["30d", 30], ["6m", 180], ["1y", 365]];
        const out = {};
        if (!ts.length) {
          for (const [k] of specs) out[k] = { pings: 0, new_users: 0, active_users: 0 };
          out.all = { pings: st.total_pings || 0, new_users: st.unique_users || 0, active_users: st.unique_users || 0 };
          return out;
        }
        const lastMs = Date.parse(ts[ts.length - 1].date + "T00:00:00Z");
        for (const [k, days] of specs) {
          const cutoff = new Date(lastMs - (days - 1) * 86400000).toISOString().slice(0, 10);
          let pings = 0, new_users = 0, active_users = 0;
          for (const row of ts) {
            if (row.date >= cutoff) {
              pings += row.daily_pings || 0;
              new_users += row.new_users || 0;
              active_users += row.daily_users || 0;
            }
          }
          out[k] = { pings, new_users, active_users };
        }
        out.all = { pings: st.total_pings || 0, new_users: st.unique_users || 0, active_users: st.unique_users || 0 };
        return out;
      }

      const WINDOW_DAYS = { "24h": 1, "7d": 7, "30d": 30, "6m": 180, "1y": 365 };

      function getWindowCutoffDate(slice, winKey) {
        if (!winKey || winKey === "all") return null;
        const days = WINDOW_DAYS[winKey];
        if (!days) return null;
        const lastDate = (slice && slice.stats && slice.stats.last_date)
          || (slice && slice.time_series && slice.time_series.length ? slice.time_series[slice.time_series.length - 1].date : null);
        if (!lastDate) return null;
        const lastMs = Date.parse(lastDate + "T00:00:00Z");
        return new Date(lastMs - (days - 1) * 86400000).toISOString().slice(0, 10);
      }

      function renderWindowStrip(primary, v1, v2, isCompare) {
        const keys = ["all", "1y", "6m", "30d", "7d", "24h"];
        if (isCompare && v1 && v2) {
          const w1 = v1.windows || computeWindowsFallback(v1);
          const w2 = v2.windows || computeWindowsFallback(v2);
          for (const k of keys) {
            const a = w1[k] || { pings: 0, new_users: 0, active_users: 0 };
            const b = w2[k] || { pings: 0, new_users: 0, active_users: 0 };
            document.getElementById(`win-${k}-active`).textContent = `${fmtCompact(a.active_users)} | ${fmtCompact(b.active_users)} active`;
            document.getElementById(`win-${k}-new`).textContent = `${fmtCompact(a.new_users)} | ${fmtCompact(b.new_users)} new`;
            document.getElementById(`win-${k}-pings`).textContent = `${fmtCompact(a.pings)} | ${fmtCompact(b.pings)} sessions`;
          }
          return;
        }
        const w = (primary && primary.windows) || computeWindowsFallback(primary);
        for (const k of keys) {
          const item = w[k] || { pings: 0, new_users: 0, active_users: 0 };
          document.getElementById(`win-${k}-active`).textContent = `${fmtInt(item.active_users)} active`;
          document.getElementById(`win-${k}-new`).textContent = `${fmtInt(item.new_users)} new`;
          document.getElementById(`win-${k}-pings`).textContent = `${fmtInt(item.pings)} sessions`;
        }
      }

      function renderAnalytics() {
        analyticsDirty = false;
        resetChartQueue();
        const isCompare = currentEra === "compare" && !!getV1Slice();
        const isCombined = currentEra === "combined" && !!getCombinedSlice();
        const v1 = (isCompare || isCombined || currentEra === "v1") ? getV1Slice() : null;
        const v2 = (isCompare || isCombined || currentEra === "v2") ? getV2Slice() : null;
        const primary = isCombined ? getCombinedSlice() : (currentEra === "v1" ? v1 : (v2 || v1));
        if (!primary) return;

        document.querySelectorAll(".kpi-headline, .kpi-card, .window-card").forEach(card => {
          if (isNearViewport(card)) triggerSwapAnim(card);
        });

        const hasBothEras = (isCompare || isCombined) && !!getV1Slice();
        document.getElementById("map-v1-toggle-wrap").style.display = hasBothEras ? "inline-flex" : "none";
        document.getElementById("map-v2-toggle-wrap").style.display = hasBothEras ? "inline-flex" : "none";
        const growthTotalWrap = document.getElementById("growth-total-toggle-wrap");
        if (growthTotalWrap) growthTotalWrap.style.display = isCombined && !!v1 && !!v2 ? "inline-flex" : "none";
        const showTotalOverlay = isCombined && (!document.getElementById("growth-show-total") || document.getElementById("growth-show-total").checked);

        if (isCompare && v1 && v2) {
          const s1 = v1.stats, s2 = v2.stats;
          document.getElementById("stat-unique-users").textContent = `${fmtCompact(s1.unique_users)} | ${fmtCompact(s2.unique_users)}`;
          document.getElementById("stat-total-pings").textContent = `${fmtCompact(s1.total_pings)} | ${fmtCompact(s2.total_pings)}`;
          document.getElementById("stat-countries").textContent = `${fmtInt(s1.countries)} | ${fmtInt(s2.countries)}`;
          document.getElementById("stat-repeat-rate").textContent = `${s1.repeat_rate.toFixed(1)}% | ${s2.repeat_rate.toFixed(1)}%`;
          document.getElementById("stat-mean-val").textContent = `${s1.mean_per_user.toFixed(2)} | ${s2.mean_per_user.toFixed(2)}`;
          document.getElementById("stat-sd-inline").textContent = "";
          document.getElementById("stat-pop-mean").textContent = `${s1.mean_per_user.toFixed(2)} | ${s2.mean_per_user.toFixed(2)}`;
          document.getElementById("stat-sd-val").textContent = `${(s1.sd_per_user || 0).toFixed(1)} | ${(s2.sd_per_user || 0).toFixed(1)}`;
          document.getElementById("stat-max-val").textContent = `${fmtInt(s1.max_per_user || 0)} | ${fmtInt(s2.max_per_user || 0)}`;
          document.getElementById("meta-range").textContent = `V1 ${s1.first_date} to ${s1.last_date} · V2 ${s2.first_date || "--"} to ${s2.last_date || "--"}`;
        } else {
          const st = primary.stats;
          document.getElementById("stat-unique-users").textContent = fmtInt(st.unique_users);
          document.getElementById("stat-total-pings").textContent = fmtInt(st.total_pings);
          document.getElementById("stat-countries").textContent = fmtInt(st.countries || 0);
          document.getElementById("stat-repeat-rate").textContent = `${st.repeat_rate.toFixed(1)}%`;
          document.getElementById("stat-mean-val").textContent = st.mean_per_user.toFixed(2);
          document.getElementById("stat-sd-inline").textContent = `± ${(st.sd_per_user || 0).toFixed(1)}`;
          document.getElementById("stat-pop-mean").textContent = st.mean_per_user.toFixed(2);
          document.getElementById("stat-sd-val").textContent = (st.sd_per_user || 0).toFixed(1);
          document.getElementById("stat-max-val").textContent = fmtInt(st.max_per_user || 0);
          document.getElementById("meta-range").textContent = st.first_date
            ? `${st.first_date} to ${st.last_date}`
            : "No data";
        }
        renderWindowStrip(primary, v1, v2, isCompare);

        enqueueOrRunChart("world-map", () => renderWorldMap(primary));

        const ts1 = (v1 && v1.time_series) || [];
        const ts2 = (v2 && v2.time_series) || [];
        const tsCombined = isCombined ? (primary.time_series || []) : [];

        // 1. Cumulative Users
        const cumUserTraces = [];
        if (isCombined && v1 && v2) {
          if (ts1.length) {
            cumUserTraces.push({
              x: ts1.map(d => d.date), y: ts1.map(d => d.cumulative_users),
              type: "scatter", mode: "lines", fill: "tozeroy",
              line: { color: COLOR_V1, width: 2.2 }, fillcolor: "rgba(245, 158, 11, 0.14)",
              name: "V1"
            });
          }
          if (ts2.length) {
            cumUserTraces.push({
              x: ts2.map(d => d.date), y: ts2.map(d => d.cumulative_users),
              type: "scatter", mode: "lines", fill: "tozeroy",
              line: { color: COLOR_V2, width: 2.4 }, fillcolor: "rgba(34, 211, 238, 0.18)",
              name: "V2"
            });
          }
          if (showTotalOverlay && tsCombined.length) {
            cumUserTraces.push({
              x: tsCombined.map(d => d.date), y: tsCombined.map(d => d.cumulative_users),
              type: "scatter", mode: "lines",
              line: { color: COLOR_TOTAL_USERS, width: 2.8 },
              name: "Total"
            });
          }
        } else {
          if (v1 && ts1.length) {
            cumUserTraces.push({
              x: ts1.map(d => d.date), y: ts1.map(d => d.cumulative_users),
              type: "scatter", mode: "lines", fill: "tozeroy",
              line: { color: COLOR_V1, width: 2.4 }, fillcolor: "rgba(245, 158, 11, 0.15)",
              name: "V1"
            });
          }
          if (v2 && ts2.length) {
            cumUserTraces.push({
              x: ts2.map(d => d.date), y: ts2.map(d => d.cumulative_users),
              type: "scatter", mode: "lines", fill: "tozeroy",
              line: { color: COLOR_V2, width: 2.8 }, fillcolor: "rgba(34, 211, 238, 0.18)",
              name: "V2"
            });
          }
        }
        plotOrEmpty("chart-cum-users", cumUserTraces, { yaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" } }, cumUserTraces.length === 0);

        // 2. New Users Each Day
        const newUserTraces = [];
        if ((isCompare || isCombined) && v1 && v2) {
          if (ts1.length) newUserTraces.push(
            { x: ts1.map(d => d.date), y: ts1.map(d => d.new_users), type: "scatter", mode: "markers", marker: { size: 3, color: "rgba(245,158,11,0.42)" }, name: "V1 Daily" },
            { x: ts1.map(d => d.date), y: ts1.map(d => d.avg_30d_new_users), type: "scatter", mode: "lines", line: { color: COLOR_V1, width: 2.4 }, name: "V1 30d Avg" }
          );
          if (ts2.length) newUserTraces.push(
            { x: ts2.map(d => d.date), y: ts2.map(d => d.new_users), type: "scatter", mode: "markers", marker: { size: 3.5, color: "rgba(34,211,238,0.52)" }, name: "V2 Daily" },
            { x: ts2.map(d => d.date), y: ts2.map(d => d.avg_30d_new_users), type: "scatter", mode: "lines", line: { color: COLOR_V2, width: 2.8 }, name: "V2 30d Avg" }
          );
          if (showTotalOverlay && tsCombined.length) newUserTraces.push(
            { x: tsCombined.map(d => d.date), y: tsCombined.map(d => d.avg_30d_new_users), type: "scatter", mode: "lines", line: { color: COLOR_TOTAL_USERS, width: 2.4, dash: "dot" }, name: "Total 30d Avg" }
          );
        } else {
          const ts = primary.time_series || [];
          const dates = ts.map(d => d.date);
          if (ts.length) newUserTraces.push(...buildRollingTraces(
            dates, ts.map(d => d.new_users), ts.map(d => d.avg_7d_new_users), ts.map(d => d.sd_7d_new_users),
            ts.map(d => d.avg_30d_new_users), ts.map(d => d.sd_30d_new_users),
            currentEra === "v1" ? COLOR_V1 : COLOR_V2,
            "rgba(251, 191, 36, 0.26)",
            "rgba(167, 139, 250, 0.22)",
            "rgba(226, 232, 240, 0.35)"
          ));
        }
        plotOrEmpty("chart-new-users", newUserTraces, { yaxis: { title: "New Users", rangemode: "tozero", gridcolor: "rgba(255,255,255,0.06)" } }, newUserTraces.length === 0);

        // 3. Cumulative Pings
        const cumPingTraces = [];
        if (isCombined && v1 && v2) {
          if (ts1.length) {
            cumPingTraces.push({
              x: ts1.map(d => d.date), y: ts1.map(d => d.cumulative_pings),
              type: "scatter", mode: "lines", fill: "tozeroy",
              line: { color: COLOR_V1, width: 2.2 }, fillcolor: "rgba(245, 158, 11, 0.14)",
              name: "V1"
            });
          }
          if (ts2.length) {
            cumPingTraces.push({
              x: ts2.map(d => d.date), y: ts2.map(d => d.cumulative_pings),
              type: "scatter", mode: "lines", fill: "tozeroy",
              line: { color: COLOR_V2, width: 2.4 }, fillcolor: "rgba(34, 211, 238, 0.18)",
              name: "V2"
            });
          }
          if (showTotalOverlay && tsCombined.length) {
            cumPingTraces.push({
              x: tsCombined.map(d => d.date), y: tsCombined.map(d => d.cumulative_pings),
              type: "scatter", mode: "lines",
              line: { color: COLOR_TOTAL_PINGS, width: 2.8 },
              name: "Total"
            });
          }
        } else {
          if (v1 && ts1.length) {
            cumPingTraces.push({
              x: ts1.map(d => d.date), y: ts1.map(d => d.cumulative_pings),
              type: "scatter", mode: "lines", fill: "tozeroy",
              line: { color: COLOR_V1, width: 2.4 }, fillcolor: "rgba(245, 158, 11, 0.15)",
              name: "V1"
            });
          }
          if (v2 && ts2.length) {
            cumPingTraces.push({
              x: ts2.map(d => d.date), y: ts2.map(d => d.cumulative_pings),
              type: "scatter", mode: "lines", fill: "tozeroy",
              line: { color: COLOR_V2, width: 2.8 }, fillcolor: "rgba(34, 211, 238, 0.18)",
              name: "V2"
            });
          }
        }
        plotOrEmpty("chart-cum-pings", cumPingTraces, { yaxis: { title: "Sessions", gridcolor: "rgba(255,255,255,0.06)" } }, cumPingTraces.length === 0);

        // 4. Daily Activity
        const dailyPingTraces = [];
        if ((isCompare || isCombined) && v1 && v2) {
          if (ts1.length) dailyPingTraces.push(
            { x: ts1.map(d => d.date), y: ts1.map(d => d.daily_pings), type: "scatter", mode: "markers", marker: { size: 3, color: "rgba(245,158,11,0.42)" }, name: "V1 Daily" },
            { x: ts1.map(d => d.date), y: ts1.map(d => d.avg_30d_pings), type: "scatter", mode: "lines", line: { color: COLOR_V1, width: 2.4 }, name: "V1 30d Avg" }
          );
          if (ts2.length) dailyPingTraces.push(
            { x: ts2.map(d => d.date), y: ts2.map(d => d.daily_pings), type: "scatter", mode: "markers", marker: { size: 3.5, color: "rgba(34,211,238,0.52)" }, name: "V2 Daily" },
            { x: ts2.map(d => d.date), y: ts2.map(d => d.avg_30d_pings), type: "scatter", mode: "lines", line: { color: COLOR_V2, width: 2.8 }, name: "V2 30d Avg" }
          );
          if (showTotalOverlay && tsCombined.length) dailyPingTraces.push(
            { x: tsCombined.map(d => d.date), y: tsCombined.map(d => d.avg_30d_pings), type: "scatter", mode: "lines", line: { color: COLOR_TOTAL_PINGS, width: 2.4, dash: "dot" }, name: "Total 30d Avg" }
          );
        } else {
          const ts = primary.time_series || [];
          const dates = ts.map(d => d.date);
          if (ts.length) dailyPingTraces.push(...buildRollingTraces(
            dates, ts.map(d => d.daily_pings), ts.map(d => d.avg_7d_pings), ts.map(d => d.sd_7d_pings),
            ts.map(d => d.avg_30d_pings), ts.map(d => d.sd_30d_pings),
            currentEra === "v1" ? COLOR_V1 : COLOR_TOTAL_PINGS,
            "rgba(251, 191, 36, 0.26)",
            "rgba(167, 139, 250, 0.22)",
            "rgba(226, 232, 240, 0.35)"
          ));
        }
        plotOrEmpty("chart-daily-pings", dailyPingTraces, { yaxis: { title: "Sessions / Day", rangemode: "tozero", gridcolor: "rgba(255,255,255,0.06)" } }, dailyPingTraces.length === 0);

        // 5. Return frequency scatter
        renderReturnScatter(primary, v1, v2, isCompare);

        // 6. User Tiers (2-line stacked labels + exact user counts & percentages)
        const stackTierLabel = lbl => lbl.replace(" (", "<br>(");
        if (isCompare && v1 && v2) {
          plotOrEmpty("chart-user-tiers", [
            {
              x: v1.user_tiers.map(t => stackTierLabel(t.label)), y: v1.user_tiers.map(t => t.users),
              text: v1.user_tiers.map(t => `${fmtCompact(t.users)} (${t.pct.toFixed(0)}%)`),
              textposition: "outside", cliponaxis: false,
              hovertemplate: "V1 %{x}: %{y:,} users<extra></extra>",
              type: "bar", name: "V1", marker: { color: COLOR_V1 }
            },
            {
              x: v2.user_tiers.map(t => stackTierLabel(t.label)), y: v2.user_tiers.map(t => t.users),
              text: v2.user_tiers.map(t => `${fmtCompact(t.users)} (${t.pct.toFixed(0)}%)`),
              textposition: "outside", cliponaxis: false,
              hovertemplate: "V2 %{x}: %{y:,} users<extra></extra>",
              type: "bar", name: "V2", marker: { color: COLOR_V2 }
            }
          ], { barmode: "group", margin: { l: 52, r: 20, t: 24, b: 56 }, xaxis: { automargin: true }, yaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" } }, false);
        } else {
          const tiers = (primary.user_tiers || []).slice().reverse();
          const hasTiers = tiers.some(t => t.users > 0);
          plotOrEmpty("chart-user-tiers", [{
            y: tiers.map(t => stackTierLabel(t.label)),
            x: tiers.map(t => t.users),
            text: tiers.map(t => `${fmtInt(t.users)} (${t.pct.toFixed(1)}%)`),
            textposition: "outside",
            cliponaxis: false,
            type: "bar",
            orientation: "h",
            marker: { color: tiers.map(t => t.color) },
            hovertemplate: "%{y}: %{x:,} users<extra></extra>"
          }], {
            margin: { l: 105, r: 96, t: 12, b: 40 },
            xaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" },
            yaxis: { dtick: 1, automargin: true }
          }, !hasTiers);
        }

        // 7. Lifespan
        if (isCompare && v1 && v2) {
          const ls1 = v1.lifespan_stats || { histogram: [] };
          const ls2 = v2.lifespan_stats || { histogram: [] };
          document.getElementById("lifespan-subtitle").textContent =
            `V1 Mean ${ls1.mean_days}d · V2 Mean ${ls2.mean_days}d`;
          const labels = (ls2.histogram.length ? ls2.histogram : ls1.histogram).map(b => b.label);
          const m1 = new Map(ls1.histogram.map(b => [b.label, b.count]));
          const m2 = new Map(ls2.histogram.map(b => [b.label, b.count]));
          plotOrEmpty("chart-lifespan", [
            { x: labels, y: labels.map(l => m1.get(l) || 0), type: "bar", name: "V1", marker: { color: COLOR_V1 } },
            { x: labels, y: labels.map(l => m2.get(l) || 0), type: "bar", name: "V2", marker: { color: COLOR_V2 } }
          ], {
            barmode: "group",
            margin: { l: 52, r: 20, t: 22, b: 74 },
            xaxis: { automargin: true, tickangle: -30 },
            yaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" }
          }, labels.length === 0);
        } else {
          const ls = primary.lifespan_stats || { histogram: [] };
          document.getElementById("lifespan-subtitle").textContent =
            `${fmtInt(ls.multi_session_users)} returning · Mean ${ls.mean_days}d · Max ${ls.max_days}d`;
          plotOrEmpty("chart-lifespan", [{
            x: ls.histogram.map(b => b.label),
            y: ls.histogram.map(b => b.count),
            text: ls.histogram.map(b => b.count ? fmtInt(b.count) : ""),
            textposition: "outside",
            cliponaxis: false,
            type: "bar",
            marker: { color: COLOR_V2 }
          }], {
            margin: { l: 52, r: 20, t: 24, b: 74 },
            xaxis: { automargin: true, tickangle: -30 },
            yaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" }
          }, primary.stats.unique_users === 0);
        }

        // 8. Hourly UTC
        const hourlyTraces = [];
        if (isCombined) {
          hourlyTraces.push({ x: primary.hourly_data.map(h => h.hour), y: primary.hourly_data.map(h => h.count), type: "bar", name: "All", marker: { color: COLOR_V2 } });
        } else {
          if (v1) hourlyTraces.push({ x: v1.hourly_data.map(h => h.hour), y: v1.hourly_data.map(h => h.count), type: "bar", name: "V1", marker: { color: COLOR_V1 } });
          if (v2) hourlyTraces.push({ x: v2.hourly_data.map(h => h.hour), y: v2.hourly_data.map(h => h.count), type: "bar", name: "V2", marker: { color: COLOR_V2 } });
        }
        plotOrEmpty("chart-hourly", hourlyTraces, {
          barmode: "group",
          xaxis: { title: "Hour (UTC)", dtick: 2, gridcolor: "rgba(255,255,255,0.06)" },
          yaxis: { title: "Sessions", gridcolor: "rgba(255,255,255,0.06)" }
        }, primary.stats.total_pings === 0 && (!v1 || v1.stats.total_pings === 0));

        // 9. Weekday
        const weekTraces = [];
        if (isCombined) {
          weekTraces.push({ x: primary.weekday_data.map(w => w.day), y: primary.weekday_data.map(w => w.count), type: "bar", name: "All", marker: { color: COLOR_TOTAL_PINGS } });
        } else {
          if (v1) weekTraces.push({ x: v1.weekday_data.map(w => w.day), y: v1.weekday_data.map(w => w.count), type: "bar", name: "V1", marker: { color: COLOR_V1 } });
          if (v2) weekTraces.push({ x: v2.weekday_data.map(w => w.day), y: v2.weekday_data.map(w => w.count), type: "bar", name: "V2", marker: { color: COLOR_V2 } });
        }
        plotOrEmpty("chart-weekday", weekTraces, {
          barmode: "group",
          yaxis: { title: "Sessions", gridcolor: "rgba(255,255,255,0.06)" }
        }, primary.stats.total_pings === 0 && (!v1 || v1.stats.total_pings === 0));

        // 9b. Countries
        renderCountryChart();

        const slice = primary;

        // 10. Version Adoption Over Time
        const vts = slice.version_time_series || { dates: [], versions: [], series: {} };
        const verTraces = vts.versions.map((ver, idx) => {
          const color = VERSION_PALETTE[idx % VERSION_PALETTE.length];
          return {
            x: vts.dates,
            y: vts.series[ver] || [],
            type: "scatter",
            mode: "lines",
            stackgroup: "versions",
            name: ver,
            // No edge lines: the top layer's line follows the running total, so it would outline the whole chart.
            line: { width: 0, color },
            fillcolor: `${color}cc`
          };
        });
        plotOrEmpty("chart-version-time", verTraces, {
          yaxis: { title: "Daily Sessions", gridcolor: "rgba(255,255,255,0.06)" }
        }, vts.dates.length === 0);

        // 11. Top Versions (two side-by-side charts: Users & Sessions)
        const byVerUsers = (slice.by_version || []).slice().sort((a, b) => b.users - a.users).slice(0, 12).reverse();
        const byVerPings = (slice.by_version || []).slice().sort((a, b) => b.pings - a.pings).slice(0, 12).reverse();
        plotOrEmpty("chart-by-version-users", [{
          y: byVerUsers.map(v => v.version),
          x: byVerUsers.map(v => v.users),
          text: byVerUsers.map(v => fmtInt(v.users)),
          textposition: "outside",
          cliponaxis: false,
          type: "bar",
          orientation: "h",
          marker: { color: "#a78bfa" },
          hovertemplate: "%{y}: %{x:,} users<extra></extra>"
        }], {
          margin: { l: 115, r: 54, t: 12, b: 36 },
          xaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" },
          yaxis: { dtick: 1, automargin: true }
        }, byVerUsers.length === 0);
        plotOrEmpty("chart-by-version-pings", [{
          y: byVerPings.map(v => v.version),
          x: byVerPings.map(v => v.pings),
          text: byVerPings.map(v => fmtInt(v.pings)),
          textposition: "outside",
          cliponaxis: false,
          type: "bar",
          orientation: "h",
          marker: { color: COLOR_TOTAL_PINGS },
          hovertemplate: "%{y}: %{x:,} sessions<extra></extra>"
        }], {
          margin: { l: 115, r: 54, t: 12, b: 36 },
          xaxis: { title: "Sessions", gridcolor: "rgba(255,255,255,0.06)" },
          yaxis: { dtick: 1, automargin: true }
        }, byVerPings.length === 0);

        // 13. OS Distribution (direct labels on bars, no legend)
        const byOs = (slice.by_os || []).slice().reverse();
        const osTotal = byOs.reduce((acc, o) => acc + (o.users || 0), 0) || 1;
        const osColorMap = { Windows: "#22d3ee", macOS: "#f59e0b", Linux: "#34d399", Unknown: "#94a3b8" };
        plotOrEmpty("chart-by-os", [{
          y: byOs.map(o => o.os),
          x: byOs.map(o => o.users),
          text: byOs.map(o => `${o.os} · ${fmtInt(o.users)} (${((o.users / osTotal) * 100).toFixed(1)}%)`),
          textposition: "auto",
          insidetextanchor: "middle",
          cliponaxis: false,
          type: "bar",
          orientation: "h",
          marker: { color: byOs.map(o => osColorMap[o.os] || "#c084fc") },
          hovertemplate: "%{y}: %{x:,} users<extra></extra>"
        }], {
          showlegend: false,
          margin: { l: 16, r: 96, t: 12, b: 36 },
          xaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" },
          yaxis: { showticklabels: false }
        }, byOs.length === 0);

        // 14. Arch & Python
        const byArch = slice.by_arch || [];
        const byPy = slice.by_python_version || [];
        const combinedLabels = [
          ...byArch.map(a => `Arch: ${a.arch}`),
          ...byPy.map(p => `Py ${p.version}`)
        ].reverse();
        const combinedVals = [
          ...byArch.map(a => a.users),
          ...byPy.map(p => p.users)
        ].reverse();
        const combinedColors = [
          ...byArch.map(() => COLOR_V2),
          ...byPy.map(() => "#c084fc")
        ].reverse();
        plotOrEmpty("chart-arch-py", [{
          y: combinedLabels,
          x: combinedVals,
          type: "bar",
          orientation: "h",
          marker: { color: combinedColors }
        }], {
          margin: { l: 120, r: 20, t: 12, b: 36 },
          xaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" },
          yaxis: { dtick: 1, automargin: true }
        }, combinedLabels.length === 0, "No architecture or Python data.");

        // 15. Hardware RAM
        const hw = slice.hardware || { users_with_specs: 0, ram_buckets: [], cpu_physical: [] };
        const hwSubtitle = hw.users_with_specs ? `${fmtInt(hw.users_with_specs)} users` : "";
        document.getElementById("ram-subtitle").textContent = hwSubtitle;
        document.getElementById("cpu-subtitle").textContent = hwSubtitle;

        const cpuP = (hw.cpu_physical || []).slice().reverse();
        const cpuHeight = Math.max(270, cpuP.length * 20 + 66);
        // Set before RAM draws: the RAM card stretches to match the CPU card, and Plotly reads its height when it draws.
        document.getElementById("chart-cpu").style.minHeight = `${cpuHeight}px`;

        const hasRam = (hw.ram_buckets || []).some(b => b.users > 0);
        const ramTotal = sumUsers(hw.ram_buckets);
        plotOrEmpty("chart-ram", [{
          x: hw.ram_buckets.map(b => b.label),
          y: hw.ram_buckets.map(b => b.users),
          text: hw.ram_buckets.map(b => b.users ? `${fmtInt(b.users)}<br>${fmtShare(b.users, ramTotal)}` : ""),
          textposition: "outside",
          cliponaxis: false,
          type: "bar",
          marker: { color: COLOR_TOTAL_PINGS },
          customdata: hw.ram_buckets.map(b => fmtShare(b.users, ramTotal)),
          hovertemplate: "%{x}: %{y:,} users (%{customdata})<extra></extra>"
        }], {
          margin: { l: 52, r: 20, t: TOOLBAR_HEIGHT + 26, b: 42 },
          yaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" }
        }, !hasRam, "No RAM data.");

        // 16. Hardware CPU Physical
        const cpuTotal = sumUsers(cpuP);
        plotOrEmpty("chart-cpu", [{
          y: cpuP.map(c => `${c.cores} cores`),
          x: cpuP.map(c => c.users),
          text: cpuP.map(c => fmtCountShare(c.users, cpuTotal)),
          textposition: "outside",
          cliponaxis: false,
          type: "bar",
          orientation: "h",
          marker: { color: COLOR_V1 },
          customdata: cpuP.map(c => fmtShare(c.users, cpuTotal)),
          hovertemplate: "%{y}: %{x:,} users (%{customdata})<extra></extra>"
        }], {
          height: cpuHeight,
          margin: { l: 70, r: 96, t: TOOLBAR_HEIGHT, b: 40 },
          xaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" },
          yaxis: { dtick: 1, automargin: true }
        }, cpuP.length === 0, "No CPU core data.");

        flushChartQueue();
      }

      function renderReturnScatter(primary, v1, v2, isCompare) {
        const tierColor = p => p <= 3 ? "#10b981" : p <= 10 ? "#3b82f6" : p <= 50 ? "#f59e0b" : "#ef4444";
        const scatterTraces = [];
        if (isCompare && v1 && v2) {
          const d1 = (v1.pings_distribution || []).filter(d => d.pings >= 2);
          const d2 = (v2.pings_distribution || []).filter(d => d.pings >= 2);
          if (d1.length) scatterTraces.push({
            x: d1.map(d => d.pings), y: d1.map(d => d.users), type: "scatter", mode: "markers",
            marker: { size: 7, color: COLOR_V1, opacity: 0.72 }, name: "V1",
            hovertemplate: "V1: %{y:,} users (%{x}x)<extra></extra>"
          });
          if (d2.length) scatterTraces.push({
            x: d2.map(d => d.pings), y: d2.map(d => d.users), type: "scatter", mode: "markers",
            marker: { size: 8.5, color: COLOR_V2, opacity: 0.95, line: { width: 1, color: "#0f172a" } }, name: "V2",
            hovertemplate: "V2: %{y:,} users (%{x}x)<extra></extra>"
          });
        } else if (primary) {
          const dist = (primary.pings_distribution || []).filter(d => d.pings >= 2);
          if (dist.length) scatterTraces.push({
            x: dist.map(d => d.pings), y: dist.map(d => d.users), type: "scatter", mode: "markers",
            marker: { size: 9, color: dist.map(d => tierColor(d.pings)), opacity: 0.88, line: { width: 1, color: "#0f172a" } },
            hovertemplate: "%{y:,} users (%{x}x)<extra></extra>"
          });
        }
        const axisType = currentReturnScale === "linear" ? "linear" : "log";
        plotOrEmpty("chart-return-scatter", scatterTraces, {
          xaxis: { title: "Sessions per User", type: axisType, gridcolor: "rgba(255,255,255,0.06)" },
          yaxis: { title: "Users", type: axisType, gridcolor: "rgba(255,255,255,0.06)" }
        }, scatterTraces.length === 0, "No returning users.");
      }

      function buildRollingTraces(dates, daily, avg7, sd7, avg30, sd30, lineColor, band7Color, band30Color, dotColor) {
        const up30 = avg30.map((v, i) => v + sd30[i]);
        const lo30 = avg30.map((v, i) => Math.max(0, v - sd30[i]));
        const up7 = avg7.map((v, i) => v + sd7[i]);
        const lo7 = avg7.map((v, i) => Math.max(0, v - sd7[i]));

        return [
          {
            x: dates, y: up30, type: "scatter", mode: "lines",
            line: { width: 0 }, showlegend: false, hoverinfo: "skip"
          },
          {
            x: dates, y: lo30, type: "scatter", mode: "lines",
            fill: "tonexty", fillcolor: band30Color, line: { width: 0 },
            name: "30d ±1 SD", hoverinfo: "skip"
          },
          {
            x: dates, y: up7, type: "scatter", mode: "lines",
            line: { width: 0 }, showlegend: false, hoverinfo: "skip"
          },
          {
            x: dates, y: lo7, type: "scatter", mode: "lines",
            fill: "tonexty", fillcolor: band7Color, line: { width: 0 },
            name: "7d ±1 SD", hoverinfo: "skip"
          },
          {
            x: dates, y: daily, type: "scatter", mode: "markers",
            marker: { size: 2.5, color: dotColor || "rgba(226,232,240,0.35)" },
            name: "Daily"
          },
          {
            x: dates, y: avg7, type: "scatter", mode: "lines",
            line: { color: "#fbbf24", width: 1.8, dash: "dot" },
            name: "7d Avg"
          },
          {
            x: dates, y: avg30, type: "scatter", mode: "lines",
            line: { color: lineColor, width: 2.8 },
            name: "30d Avg"
          }
        ];
      }

      function renderCountryChart() {
        const isCompare = currentEra === "compare" && !!getV1Slice();
        const query = (document.getElementById("country-search").value || "").trim().toLowerCase();

        if (isCompare) {
          const v1Countries = getV1Slice().by_country || [];
          const v2Countries = (getV2Slice() && getV2Slice().by_country) || [];
          const v1Total = sumUsers(v1Countries);
          const v2Total = sumUsers(v2Countries);
          const v1Map = new Map(v1Countries.map(c => [c.country, c.users]));
          const v2Map = new Map(v2Countries.map(c => [c.country, c.users]));
          const allNames = Array.from(new Set([...v1Map.keys(), ...v2Map.keys()]));
          allNames.sort((a, b) => ((v1Map.get(b) || 0) + (v2Map.get(b) || 0)) - ((v1Map.get(a) || 0) + (v2Map.get(a) || 0)));
          const filtered = query ? allNames.filter(n => n.toLowerCase().includes(query)) : allNames;
          const ordered = filtered.slice().reverse();

          document.getElementById("country-chart-title").textContent =
            `Countries (${fmtInt(v1Map.size)} V1 | ${fmtInt(v2Map.size)} V2)`;
          document.getElementById("country-subtitle").textContent =
            `Percent of users with a known country (${fmtInt(v1Total)} V1 | ${fmtInt(v2Total)} V2)`;

          const countryHeight = Math.max(280, ordered.length * 28 + 80);
          const countryEl = document.getElementById("chart-by-country");
          if (countryEl) countryEl.style.minHeight = `${countryHeight}px`;
          plotOrEmpty("chart-by-country", [
            {
              y: ordered, x: ordered.map(n => v1Map.get(n) || 0),
              text: ordered.map(n => v1Map.get(n) ? fmtCountShare(v1Map.get(n), v1Total) : ""),
              textposition: "outside", cliponaxis: false, textfont: { size: 10 }, constraintext: "none",
              customdata: ordered.map(n => fmtShare(v1Map.get(n) || 0, v1Total)),
              hovertemplate: "V1 %{y}: %{x:,} users (%{customdata})<extra></extra>",
              type: "bar", orientation: "h", name: "V1", marker: { color: COLOR_V1 }
            },
            {
              y: ordered, x: ordered.map(n => v2Map.get(n) || 0),
              text: ordered.map(n => v2Map.get(n) ? fmtCountShare(v2Map.get(n), v2Total) : ""),
              textposition: "outside", cliponaxis: false, textfont: { size: 10 }, constraintext: "none",
              customdata: ordered.map(n => fmtShare(v2Map.get(n) || 0, v2Total)),
              hovertemplate: "V2 %{y}: %{x:,} users (%{customdata})<extra></extra>",
              type: "bar", orientation: "h", name: "V2", marker: { color: COLOR_V2 }
            }
          ], {
            barmode: "group",
            height: countryHeight,
            margin: { l: 140, r: 96, t: 16, b: 40 },
            xaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" },
            yaxis: { dtick: 1, automargin: true, gridcolor: "rgba(255,255,255,0.04)" }
          }, ordered.length === 0, query ? `No countries matching "${query}".` : "No geographic data.");
          return;
        }

        const slice = getSlice();
        if (!slice) return;
        const st = slice.stats || {};
        const allCountries = slice.by_country || [];
        const filtered = query
          ? allCountries.filter(c => c.country.toLowerCase().includes(query))
          : allCountries;
        const byCountry = filtered.slice().reverse();
        const countryTotal = sumUsers(allCountries);

        document.getElementById("country-chart-title").textContent =
          `Countries (${fmtInt(st.countries || 0)})`;
        document.getElementById("country-subtitle").textContent = countryTotal
          ? `Percent of the ${fmtInt(countryTotal)} users with a known country`
          : "";

        const countryHeight = Math.max(260, byCountry.length * 24 + 70);
        const countryEl = document.getElementById("chart-by-country");
        if (countryEl) countryEl.style.minHeight = `${countryHeight}px`;
        plotOrEmpty("chart-by-country", [{
          y: byCountry.map(c => c.country),
          x: byCountry.map(c => c.users),
          text: byCountry.map(c => fmtCountShare(c.users, countryTotal)),
          textposition: "outside",
          cliponaxis: false,
          type: "bar",
          orientation: "h",
          marker: { color: currentEra === "v1" ? COLOR_V1 : COLOR_V2 },
          customdata: byCountry.map(c => fmtShare(c.users, countryTotal)),
          hovertemplate: "%{y}: %{x:,} users (%{customdata})<extra></extra>"
        }], {
          height: countryHeight,
          margin: { l: 140, r: 96, t: TOOLBAR_HEIGHT, b: 40 },
          xaxis: { title: "Users", gridcolor: "rgba(255,255,255,0.06)" },
          yaxis: { dtick: 1, automargin: true, gridcolor: "rgba(255,255,255,0.04)" }
        }, byCountry.length === 0, query ? `No countries matching "${query}".` : "No geographic data.");
      }

      function setBasemap(map, currentLayer, style) {
        if (!window.L || !map) return null;
        if (currentLayer) map.removeLayer(currentLayer);
        const spec = BASEMAPS[style];
        if (!spec) return null;
        return window.L.tileLayer(spec.url, {
          attribution: spec.attr,
          maxZoom: 16
        }).addTo(map);
      }

      function ensureLeafletMap(containerId, existingMap, basemapStyle) {
        if (!window.L) return { map: null, tileLayer: null };
        if (existingMap) return { map: existingMap, tileLayer: null };
        const el = document.getElementById(containerId);
        if (!el) return { map: null, tileLayer: null };
        const map = window.L.map(el, {
          center: [20, 10],
          zoom: 2,
          minZoom: 1,
          maxZoom: 12,
          worldCopyJump: true,
          preferCanvas: true
        });
        const tileLayer = setBasemap(map, null, basemapStyle || "dark");
        return { map, tileLayer };
      }

      function renderWorldMap(slice) {
        const allPts = getMapPoints();
        const isCompare = (currentEra === "compare" || currentEra === "combined") && !!getV1Slice();
        const showV1 = !isCompare || document.getElementById("map-show-v1").checked;
        const showV2 = !isCompare || document.getElementById("map-show-v2").checked;
        const cutoff = getWindowCutoffDate(slice, currentMapWindow);
        const pts = allPts.filter(p => {
          if (p.era === "v1" ? !showV1 : !showV2) return false;
          if (cutoff) {
            const seenDate = p.last_date || p.first_date || "";
            if (seenDate < cutoff) return false;
          }
          return true;
        });

        if (!window.L) return;
        if (pts.length === 0) {
          if (worldMarkerLayer) worldMarkerLayer.setData([], { visible: false });
          if (worldHeatLayer) worldHeatLayer.setData([], { visible: false });
          return;
        }

        if (!worldMap) {
          const style = document.getElementById("map-basemap").value || "dark";
          const created = ensureLeafletMap("world-map", null, style);
          worldMap = created.map;
          worldTileLayer = created.tileLayer;
          if (worldMap) {
            worldHeatLayer = createHeatmapOverlay(worldMap);
            worldMarkerLayer = createWorldMarkerOverlay(worldMap);
            const mapEl = document.getElementById("world-map");
            if (mapEl && !worldHoverTip) {
              worldHoverTip = document.createElement("div");
              worldHoverTip.className = "map-hover-tip";
              mapEl.appendChild(worldHoverTip);
            }
          }
        }
        if (!worldMap) return;

        const showHeat = document.getElementById("map-show-heat").checked;
        const showMarkers = document.getElementById("map-show-markers").checked;
        const scaleByCount = document.getElementById("map-scale-markers").checked;
        const colormap = document.getElementById("map-colormap").value || "plasma";
        const heatOpacity = Number(document.getElementById("map-heat-opacity").value || 0.72);

        const heatKey = `${isCompare ? "dual" : currentEra}:${currentVer}:${currentApp}:${currentMapWindow}:${showV1}:${showV2}:${colormap}:${showHeat}`;
        if (worldHeatLayer) {
          worldHeatLayer.setData(pts, { visible: showHeat, colormap, opacity: heatOpacity, key: heatKey });
        }
        if (worldMarkerLayer) {
          worldMarkerLayer.setData(pts, {
            visible: showMarkers,
            scaleByCount,
            isDual: isCompare,
            animate: true
          });
        }
      }

      function lerpColorRgb(t) {
        const stops = [
          [251, 191, 36],
          [249, 115, 22],
          [236, 72, 153],
          [34, 211, 238]
        ];
        const clamped = Math.max(0, Math.min(1, t));
        const scaled = clamped * (stops.length - 1);
        const i = Math.min(stops.length - 2, Math.floor(scaled));
        const f = scaled - i;
        const c0 = stops[i];
        const c1 = stops[i + 1];
        return [
          Math.round(c0[0] + (c1[0] - c0[0]) * f),
          Math.round(c0[1] + (c1[1] - c0[1]) * f),
          Math.round(c0[2] + (c1[2] - c0[2]) * f)
        ];
      }

      function createAnimCanvasOverlay(map) {
        if (!window.L || !map) return null;
        const Overlay = window.L.Layer.extend({
          onAdd(m) {
            this._map = m;
            this._canvas = window.L.DomUtil.create("canvas", "leaflet-zoom-animated");
            this._canvas.style.pointerEvents = "none";
            this._canvas.style.position = "absolute";
            this._canvas.style.top = "0";
            this._canvas.style.left = "0";
            this._state = { pts: [], visibleCount: 0, currentMs: 0, pulse: false, isCompare: false };
            m.getPanes().overlayPane.appendChild(this._canvas);
            m.on("move zoom resize viewreset", this._redraw, this);
            this._redraw();
          },
          onRemove(m) {
            m.off("move zoom resize viewreset", this._redraw, this);
            if (this._canvas && this._canvas.parentNode) this._canvas.parentNode.removeChild(this._canvas);
          },
          setFrame(state) {
            this._state = state;
            this._redraw();
          },
          _redraw() {
            if (!this._map || !this._canvas) return;
            const size = this._map.getSize();
            const topLeft = this._map.containerPointToLayerPoint([0, 0]);
            window.L.DomUtil.setPosition(this._canvas, topLeft);
            const dpr = window.devicePixelRatio || 1;
            const w = Math.max(1, size.x);
            const h = Math.max(1, size.y);
            if (this._canvas.width !== Math.floor(w * dpr) || this._canvas.height !== Math.floor(h * dpr)) {
              this._canvas.width = Math.floor(w * dpr);
              this._canvas.height = Math.floor(h * dpr);
              this._canvas.style.width = `${w}px`;
              this._canvas.style.height = `${h}px`;
            }
            const ctx = this._canvas.getContext("2d");
            ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
            ctx.clearRect(0, 0, w, h);

            const { pts, visibleCount, currentMs, pulse, isCompare } = this._state;
            if (!pts || visibleCount <= 0) return;

            // Fresh pings pulse at 6.5px and shrink over 21 days to crisp 2.0px resting dots.
            // When playback is stopped/paused (pulse === false), all dots settle to resting size.
            const FADE_MS = 21 * 86400 * 1000;
            const restingR = 2.0;
            const freshR = 6.5;

            const batches = new Map();
            const freshList = [];

            for (let i = 0; i < visibleCount; i++) {
              const m = pts[i];
              const p = this._map.latLngToContainerPoint([m.lat, m.lon]);
              const x = p.x;
              const y = p.y;
              if (x < -16 || x > w + 16 || y < -16 || y > h + 16) continue;

              const ageMs = currentMs - m.firstMs;
              if (pulse && ageMs >= 0 && ageMs < FADE_MS) {
                freshList.push({ m, x, y, freshness: 1 - ageMs / FADE_MS });
              } else {
                const key = m.batchKey;
                let arr = batches.get(key);
                if (!arr) {
                  arr = { color: m.color, r: isCompare ? (m.era === "v2" ? 2.4 : 1.9) : restingR, alpha: isCompare ? (m.era === "v2" ? 0.92 : 0.72) : 0.80, coords: [] };
                  batches.set(key, arr);
                }
                arr.coords.push(x, y);
              }
            }

            // Draw resting dots (V1 batches first in compare mode so V2 always sits on top).
            const orderedBatches = Array.from(batches.entries()).sort((a, b) => a[0].localeCompare(b[0]));
            for (const [, batch] of orderedBatches) {
              ctx.globalAlpha = batch.alpha;
              ctx.fillStyle = batch.color;
              ctx.beginPath();
              const r = batch.r;
              const coords = batch.coords;
              for (let j = 0; j < coords.length; j += 2) {
                const x = coords[j];
                const y = coords[j + 1];
                ctx.moveTo(x + r, y);
                ctx.arc(x, y, r, 0, Math.PI * 2);
              }
              ctx.fill();
            }

            // Draw fresh shrinking pulses on top during active playback.
            ctx.globalAlpha = 1.0;
            for (const item of freshList) {
              const { m, x, y, freshness } = item;
              const r = restingR + (freshR - restingR) * freshness;
              if (freshness > 0.25) {
                ctx.beginPath();
                ctx.arc(x, y, r + 3.5, 0, Math.PI * 2);
                ctx.fillStyle = `rgba(${m.rgb[0]},${m.rgb[1]},${m.rgb[2]},${0.28 * freshness})`;
                ctx.fill();
              }
              ctx.beginPath();
              ctx.arc(x, y, r, 0, Math.PI * 2);
              ctx.fillStyle = `rgba(${m.rgb[0]},${m.rgb[1]},${m.rgb[2]},${0.55 + 0.45 * freshness})`;
              ctx.fill();
              if (freshness > 0.2) {
                ctx.strokeStyle = `rgba(255,255,255,${0.55 * freshness})`;
                ctx.lineWidth = 0.6 + freshness * 0.6;
                ctx.stroke();
              }
            }
          }
        });
        return new Overlay().addTo(map);
      }

      function rebuildAnimPointData(poolKey, firstDate, lastDate, isCompare) {
        if (animPointCache[poolKey]) {
          animPointData = animPointCache[poolKey];
          return;
        }
        const pts = getMapPoints();
        const t0 = firstDate ? Date.parse(firstDate) : 0;
        const t1 = lastDate ? Date.parse(lastDate) : 1;
        const span = Math.max(1, t1 - t0);
        animPointData = pts.map((pt, idx) => {
          const firstMs = Date.parse(pt.first_date) || t0;
          const t = (firstMs - t0) / span;
          let rgb;
          let batchKey;
          if (isCompare) {
            rgb = pt.era === "v2" ? [34, 211, 238] : [245, 158, 11];
            batchKey = pt.era === "v2" ? "1_v2" : "0_v1";
          } else {
            // Quantize into 24 color buckets for fast batched Canvas draws.
            const bucket = Math.min(23, Math.max(0, Math.floor(t * 24)));
            rgb = lerpColorRgb(bucket / 23);
            batchKey = String(bucket).padStart(2, "0");
          }
          return {
            lat: pt._jLat !== undefined ? pt._jLat : pt.lat,
            lon: pt._jLon !== undefined ? pt._jLon : pt.lon,
            first_date: pt.first_date,
            firstMs,
            country: pt.country,
            era: pt.era,
            rgb,
            color: `rgb(${rgb[0]},${rgb[1]},${rgb[2]})`,
            batchKey
          };
        });
        animPointCache[poolKey] = animPointData;
      }

      function renderAnimatedMap(slice, currentDate, firstDate, lastDate, isCompare) {
        const pts = getMapPoints();
        let targetCount = 0;
        const countriesAll = new Set();
        const countriesV1 = new Set();
        const countriesV2 = new Set();
        while (targetCount < pts.length && pts[targetCount].first_date <= currentDate) {
          const p = pts[targetCount];
          countriesAll.add(p.country);
          if (p.era === "v1") countriesV1.add(p.country);
          else countriesV2.add(p.country);
          targetCount++;
        }
        document.getElementById("anim-stat-countries").textContent = isCompare
          ? `${countriesV1.size} / ${countriesV2.size}`
          : String(countriesAll.size);

        if (currentTab !== "animation" || !window.L) return;

        if (!animMap) {
          const created = ensureLeafletMap("anim-world-map", null, "dark");
          animMap = created.map;
          animTileLayer = created.tileLayer;
          if (animMap) {
            animCanvasLayer = createAnimCanvasOverlay(animMap);
            animMap.invalidateSize();
            animMap.setView([18, 8], 1);
          }
        }
        if (!animMap || !animCanvasLayer) return;

        const poolKey = `${currentEra}::${currentVer}::${currentApp}::${pts.length}`;
        if (poolKey !== animPoolKey) {
          animPoolKey = poolKey;
          rebuildAnimPointData(poolKey, firstDate, lastDate, isCompare);
        }

        animCanvasLayer.setFrame({
          pts: animPointData,
          visibleCount: targetCount,
          currentMs: Date.parse(currentDate) || 0,
          pulse: animPlaying,
          isCompare
        });
      }

      // --- TAB 2: GROWTH ANIMATION (Canvas 2D) ---

      function resetAnimationSlider() {
        const slice = getSlice();
        const ts = (slice && slice.time_series) || [];
        const slider = document.getElementById("date-slider");
        slider.min = "0";
        slider.max = String(Math.max(0, ts.length - 1));
        animIdx = Math.max(0, ts.length - 1);
        slider.value = String(animIdx);
        stopPlayback(false);
        renderAnimationFrame();
      }

      const PLAY_ICON = '<svg viewBox="0 0 16 16"><polygon points="3,2 14,8 3,14"/></svg><span>Play</span>';
      const PAUSE_ICON = '<svg viewBox="0 0 16 16"><rect x="3" y="2" width="4" height="12" rx="1"/><rect x="9" y="2" width="4" height="12" rx="1"/></svg><span>Pause</span>';

      function stopPlayback(shouldRedraw = true) {
        const wasPlaying = animPlaying;
        animPlaying = false;
        if (animRaf !== null) {
          cancelAnimationFrame(animRaf);
          animRaf = null;
        }
        document.getElementById("play-btn").innerHTML = PLAY_ICON;
        if (shouldRedraw && wasPlaying) {
          renderAnimationFrame();
        }
      }

      function togglePlayback() {
        const slice = getSlice();
        const ts = (slice && slice.time_series) || [];
        if (ts.length <= 1) return;

        if (animPlaying) {
          stopPlayback();
          return;
        }
        if (animIdx >= ts.length - 1) {
          animIdx = 0;
          document.getElementById("date-slider").value = "0";
        }
        animPlaying = true;
        animLastTick = performance.now();
        animAccum = 0;
        document.getElementById("play-btn").innerHTML = PAUSE_ICON;
        animRaf = requestAnimationFrame(stepPlayback);
      }

      function stepPlayback(now) {
        if (!animPlaying) return;
        const slice = getSlice();
        const ts = (slice && slice.time_series) || [];
        if (ts.length <= 1) {
          stopPlayback();
          return;
        }

        const dt = (now - animLastTick) / 1000;
        animLastTick = now;
        const speed = Number(document.getElementById("anim-speed").value || 2);
        const daysPerSec = speed * 40;
        animAccum += dt * daysPerSec;

        if (animAccum >= 1) {
          const advance = Math.floor(animAccum);
          animAccum -= advance;
          animIdx += advance;
          if (animIdx >= ts.length - 1) {
            if (document.getElementById("anim-loop").checked) {
              animIdx = 0;
            } else {
              animIdx = ts.length - 1;
              document.getElementById("date-slider").value = String(animIdx);
              renderAnimationFrame();
              stopPlayback();
              return;
            }
          }
          document.getElementById("date-slider").value = String(animIdx);
          renderAnimationFrame();
        }
        animRaf = requestAnimationFrame(stepPlayback);
      }

      function prepareCanvas(canvasId) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return null;
        const rect = canvas.getBoundingClientRect();
        const dpr = window.devicePixelRatio || 1;
        const w = Math.max(10, Math.floor(rect.width));
        const h = Math.max(10, Math.floor(rect.height));
        if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {
          canvas.width = Math.floor(w * dpr);
          canvas.height = Math.floor(h * dpr);
        }
        const ctx = canvas.getContext("2d");
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, w, h);
        return { ctx, w, h };
      }

      function smoothSeries(values, windowSize) {
        if (windowSize <= 1) return values;
        const out = [];
        let sum = 0;
        for (let i = 0; i < values.length; i++) {
          sum += values[i];
          if (i >= windowSize) sum -= values[i - windowSize];
          out.push(sum / Math.min(i + 1, windowSize));
        }
        return out;
      }

      function lerpColor(t) {
        // Warm amber (#fbbf24) -> purple (#a78bfa) -> cyan (#22d3ee)
        const stops = [
          [251, 191, 36],
          [167, 139, 250],
          [34, 211, 238]
        ];
        const clamped = Math.max(0, Math.min(1, t));
        const scaled = clamped * (stops.length - 1);
        const i = Math.min(stops.length - 2, Math.floor(scaled));
        const f = scaled - i;
        const c0 = stops[i];
        const c1 = stops[i + 1];
        const r = Math.round(c0[0] + (c1[0] - c0[0]) * f);
        const g = Math.round(c0[1] + (c1[1] - c0[1]) * f);
        const b = Math.round(c0[2] + (c1[2] - c0[2]) * f);
        return `rgb(${r},${g},${b})`;
      }

      function lookupSeriesAtDate(ts, dateStr) {
        if (!ts || ts.length === 0) return null;
        if (dateStr < ts[0].date) return null;
        let lo = 0;
        let hi = ts.length - 1;
        while (lo < hi) {
          const mid = (lo + hi + 1) >> 1;
          if (ts[mid].date <= dateStr) lo = mid; else hi = mid - 1;
        }
        return ts[lo];
      }

      function renderAnimationFrame() {
        const slice = getSlice();
        const ts = (slice && slice.time_series) || [];
        const vts = (slice && slice.version_time_series) || { dates: [], versions: [], series: {} };
        const isCompare = currentEra === "compare" && !!getV1Slice() && !!getV2Slice();
        const isCombined = currentEra === "combined" && !!getCombinedSlice();

        if (ts.length === 0) {
          document.getElementById("anim-date").textContent = "--";
          document.getElementById("anim-stat-users").textContent = "0";
          document.getElementById("anim-stat-pings").textContent = "0";
          document.getElementById("anim-stat-versions").textContent = "0";
          document.getElementById("anim-stat-day-pings").textContent = "0";
          for (const cid of ["canvas-version-wave", "canvas-spiral-users", "canvas-spiral-pings", "canvas-cumulative"]) {
            const prep = prepareCanvas(cid);
            if (prep) {
              prep.ctx.fillStyle = "#64748b";
              prep.ctx.font = "14px sans-serif";
              prep.ctx.textAlign = "center";
              prep.ctx.fillText("No data in selected filter", prep.w / 2, prep.h / 2);
            }
          }
          document.getElementById("wave-legend").innerHTML = "";
          return;
        }

        const idx = Math.max(0, Math.min(animIdx, ts.length - 1));
        const cur = ts[idx];
        const smoothWin = Number(document.getElementById("anim-smooth").value || 30);

        let activeVersions = 0;
        for (const ver of vts.versions) {
          const arr = vts.series[ver] || [];
          for (let j = 0; j <= idx; j++) {
            if (arr[j] > 0) { activeVersions++; break; }
          }
        }

        document.getElementById("anim-date").textContent = cur.date;
        document.getElementById("anim-stat-versions").textContent = String(activeVersions);

        if (isCompare) {
          const v1Ts = getV1Slice().time_series || [];
          const v2Ts = getV2Slice().time_series || [];
          const r1 = lookupSeriesAtDate(v1Ts, cur.date);
          const r2 = lookupSeriesAtDate(v2Ts, cur.date);
          const d1Pings = r1 && r1.date === cur.date ? r1.daily_pings : 0;
          const d2Pings = r2 && r2.date === cur.date ? r2.daily_pings : 0;
          document.getElementById("anim-stat-users").textContent =
            `${fmtCompact(r1 ? r1.cumulative_users : 0)} / ${fmtCompact(r2 ? r2.cumulative_users : 0)}`;
          document.getElementById("anim-stat-pings").textContent =
            `${fmtCompact(r1 ? r1.cumulative_pings : 0)} / ${fmtCompact(r2 ? r2.cumulative_pings : 0)}`;
          document.getElementById("anim-stat-day-pings").textContent =
            `${fmtInt(d1Pings)} / ${fmtInt(d2Pings)}`;

          renderAnimatedMap(slice, cur.date, ts[0].date, ts[ts.length - 1].date, true);
          drawVersionWave(vts, idx, smoothWin);
          drawCompareDualSpirals("canvas-spiral-users", v1Ts, v2Ts, cur.date, "new_users", smoothWin);
          drawCompareDualSpirals("canvas-spiral-pings", v1Ts, v2Ts, cur.date, "daily_pings", smoothWin);
          drawCompareCumulativeCanvas(ts, v1Ts, v2Ts, idx);
        } else {
          document.getElementById("anim-stat-users").textContent = fmtCompact(cur.cumulative_users);
          document.getElementById("anim-stat-pings").textContent = fmtCompact(cur.cumulative_pings);
          document.getElementById("anim-stat-day-pings").textContent = fmtInt(cur.daily_pings);

          const hasDualMap = isCombined && !!getV1Slice() && !!getV2Slice();
          renderAnimatedMap(slice, cur.date, ts[0].date, ts[ts.length - 1].date, hasDualMap);
          drawVersionWave(vts, idx, smoothWin);
          drawDualSpirals("canvas-spiral-users", ts, idx, smoothSeries(ts.map(d => d.new_users), smoothWin), "New Users");
          drawDualSpirals("canvas-spiral-pings", ts, idx, smoothSeries(ts.map(d => d.daily_pings), smoothWin), "Daily Sessions");
          if (hasDualMap) {
            drawCombinedCumulativeCanvas(ts, getV1Slice().time_series || [], getV2Slice().time_series || [], idx);
          } else {
            drawCumulativeCanvas(ts, idx);
          }
        }
      }

      function drawVersionWave(vts, idx, smoothWin) {
        const prep = prepareCanvas("canvas-version-wave");
        if (!prep) return;
        const { ctx, w, h } = prep;
        const pad = { l: 48, r: 20, t: 18, b: 32 };
        const plotW = w - pad.l - pad.r;
        const plotH = h - pad.t - pad.b;
        const n = vts.dates.length;
        const versions = vts.versions;

        const smoothed = {};
        for (const ver of versions) {
          smoothed[ver] = smoothSeries(vts.series[ver] || [], smoothWin);
        }

        let maxTotal = 1;
        for (let i = 0; i < n; i++) {
          let sum = 0;
          for (const ver of versions) sum += smoothed[ver][i] || 0;
          if (sum > maxTotal) maxTotal = sum;
        }

        // Gridlines
        ctx.strokeStyle = "rgba(255,255,255,0.07)";
        ctx.lineWidth = 1;
        ctx.fillStyle = "#94a3b8";
        ctx.font = "11px sans-serif";
        ctx.textAlign = "right";
        for (let g = 0; g <= 4; g++) {
          const y = pad.t + plotH * (1 - g / 4);
          ctx.beginPath();
          ctx.moveTo(pad.l, y);
          ctx.lineTo(w - pad.r, y);
          ctx.stroke();
          ctx.fillText(fmtCompact(Math.round((maxTotal * g) / 4)), pad.l - 8, y + 4);
        }

        const xFor = i => n <= 1 ? pad.l + plotW / 2 : pad.l + (i / (n - 1)) * plotW;
        const yFor = val => pad.t + plotH * (1 - val / maxTotal);

        const baseCum = new Array(idx + 1).fill(0);
        for (let vIdx = 0; vIdx < versions.length; vIdx++) {
          const ver = versions[vIdx];
          const vals = smoothed[ver];
          const nextCum = baseCum.map((b, i) => b + (vals[i] || 0));
          const color = VERSION_PALETTE[vIdx % VERSION_PALETTE.length];

          ctx.beginPath();
          for (let i = 0; i <= idx; i++) {
            const x = xFor(i);
            const y = yFor(nextCum[i]);
            if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
          }
          for (let i = idx; i >= 0; i--) {
            ctx.lineTo(xFor(i), yFor(baseCum[i]));
          }
          ctx.closePath();
          ctx.fillStyle = color + "cc";
          ctx.fill();

          for (let i = 0; i <= idx; i++) baseCum[i] = nextCum[i];
        }

        // Playhead line
        const playX = xFor(idx);
        ctx.strokeStyle = "#fbbf24";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(playX, pad.t);
        ctx.lineTo(playX, pad.t + plotH);
        ctx.stroke();

        // X labels
        ctx.fillStyle = "#94a3b8";
        ctx.textAlign = "center";
        const ticks = Math.min(6, n);
        for (let t = 0; t < ticks; t++) {
          const ti = ticks <= 1 ? 0 : Math.round((t / (ticks - 1)) * (n - 1));
          ctx.fillText(vts.dates[ti], xFor(ti), h - 10);
        }

        // Legend
        const legendEl = document.getElementById("wave-legend");
        legendEl.innerHTML = versions.map((ver, i) =>
          `<span class="legend-swatch"><span class="legend-dot" style="background:${VERSION_PALETTE[i % VERSION_PALETTE.length]}"></span>${ver}</span>`
        ).join("");
      }

      function drawDualSpirals(canvasId, ts, idx, values, label) {
        const prep = prepareCanvas(canvasId);
        if (!prep) return;
        const { ctx, w, h } = prep;
        const maxVal = Math.max(1, ...values);

        const halfW = w / 2;
        const radius = Math.min(halfW * 0.42, h * 0.38);
        const cy = h * 0.54;

        drawSpiralClock(ctx, halfW * 0.5, cy, radius, ts, idx, values, maxVal, "yearly");
        drawSpiralClock(ctx, halfW * 1.5, cy, radius, ts, idx, values, maxVal, "monthly");

        ctx.fillStyle = "#cbd5e1";
        ctx.font = "600 12px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("Yearly (Jan–Dec)", halfW * 0.5, 18);
        ctx.fillText("Monthly (Day 1–30)", halfW * 1.5, 18);
      }

      function drawSpiralClock(ctx, cx, cy, maxR, ts, idx, values, maxVal, mode) {
        // Concentric rings
        ctx.strokeStyle = "rgba(255,255,255,0.12)";
        ctx.lineWidth = 1;
        for (let r = 1; r <= 3; r++) {
          ctx.beginPath();
          ctx.arc(cx, cy, (maxR * r) / 3, 0, Math.PI * 2);
          ctx.stroke();
        }

        // Clock labels
        const labels = mode === "yearly"
          ? ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
          : ["1", "6", "11", "16", "21", "26"];
        ctx.fillStyle = "#94a3b8";
        ctx.font = "10px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        for (let i = 0; i < labels.length; i++) {
          const angle = -Math.PI / 2 + (i / labels.length) * Math.PI * 2;
          const lx = cx + Math.cos(angle) * (maxR + 13);
          const ly = cy + Math.sin(angle) * (maxR + 13);
          ctx.fillText(labels[i], lx, ly);
        }

        // Color each calendar year distinctly so overlapping loops stay readable.
        const firstYear = Number(ts[0].date.slice(0, 4)) || 2022;
        let prevX = null;
        let prevY = null;
        for (let i = 0; i <= idx; i++) {
          const parts = ts[i].date.split("-").map(Number);
          const yrIdx = Math.max(0, parts[0] - firstYear);
          const month = parts[1] - 1;
          const day = parts[2] - 1;
          const frac = mode === "yearly"
            ? (month + day / 31) / 12
            : Math.min(0.999, day / 30);
          const angle = -Math.PI / 2 + frac * Math.PI * 2;
          const r = 8 + (values[i] / maxVal) * (maxR - 8);
          const x = cx + Math.cos(angle) * r;
          const y = cy + Math.sin(angle) * r;

          if (prevX !== null) {
            ctx.strokeStyle = YEAR_SPIRAL_COLORS[yrIdx % YEAR_SPIRAL_COLORS.length];
            ctx.lineWidth = 2.1;
            ctx.beginPath();
            ctx.moveTo(prevX, prevY);
            ctx.lineTo(x, y);
            ctx.stroke();
          }
          prevX = x;
          prevY = y;
        }

        if (prevX !== null) {
          ctx.fillStyle = "#ffffff";
          ctx.beginPath();
          ctx.arc(prevX, prevY, 4.5, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      function drawCompareDualSpirals(canvasId, v1Ts, v2Ts, currentDate, field, smoothWin) {
        const prep = prepareCanvas(canvasId);
        if (!prep) return;
        const { ctx, w, h } = prep;
        const vals1 = smoothSeries(v1Ts.map(d => d[field] || 0), smoothWin);
        const vals2 = smoothSeries(v2Ts.map(d => d[field] || 0), smoothWin);
        const maxVal = Math.max(1, ...vals1, ...vals2);

        const idx1 = v1Ts.findLastIndex ? v1Ts.findLastIndex(d => d.date <= currentDate) : -1;
        let i1 = -1;
        for (let i = v1Ts.length - 1; i >= 0; i--) { if (v1Ts[i].date <= currentDate) { i1 = i; break; } }
        let i2 = -1;
        for (let i = v2Ts.length - 1; i >= 0; i--) { if (v2Ts[i].date <= currentDate) { i2 = i; break; } }

        const halfW = w / 2;
        const radius = Math.min(halfW * 0.42, h * 0.38);
        const cy = h * 0.54;

        for (const [cx, mode] of [[halfW * 0.5, "yearly"], [halfW * 1.5, "monthly"]]) {
          drawSpiralAxes(ctx, cx, cy, radius, mode);
          if (i1 >= 0) drawSpiralSeries(ctx, cx, cy, radius, v1Ts, i1, vals1, maxVal, mode, COLOR_V1, 2.0);
          if (i2 >= 0) drawSpiralSeries(ctx, cx, cy, radius, v2Ts, i2, vals2, maxVal, mode, COLOR_V2, 2.6);
        }

        ctx.fillStyle = "#cbd5e1";
        ctx.font = "600 12px sans-serif";
        ctx.textAlign = "center";
        ctx.fillText("Yearly (Jan–Dec) · V1 vs V2", halfW * 0.5, 18);
        ctx.fillText("Monthly (Day 1–30) · V1 vs V2", halfW * 1.5, 18);
      }

      function drawSpiralAxes(ctx, cx, cy, maxR, mode) {
        ctx.strokeStyle = "rgba(255,255,255,0.08)";
        ctx.lineWidth = 1;
        for (let r = 1; r <= 3; r++) {
          ctx.beginPath();
          ctx.arc(cx, cy, (maxR * r) / 3, 0, Math.PI * 2);
          ctx.stroke();
        }
        const labels = mode === "yearly"
          ? ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]
          : ["1", "6", "11", "16", "21", "26"];
        ctx.fillStyle = "#64748b";
        ctx.font = "10px sans-serif";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        for (let i = 0; i < labels.length; i++) {
          const angle = -Math.PI / 2 + (i / labels.length) * Math.PI * 2;
          ctx.fillText(labels[i], cx + Math.cos(angle) * (maxR + 13), cy + Math.sin(angle) * (maxR + 13));
        }
      }

      function drawSpiralSeries(ctx, cx, cy, maxR, ts, idx, values, maxVal, mode, color, lineWidth) {
        let prevX = null;
        let prevY = null;
        ctx.strokeStyle = color;
        ctx.lineWidth = lineWidth;
        ctx.beginPath();
        for (let i = 0; i <= idx; i++) {
          const parts = ts[i].date.split("-").map(Number);
          const frac = mode === "yearly"
            ? ((parts[1] - 1) + (parts[2] - 1) / 31) / 12
            : Math.min(0.999, (parts[2] - 1) / 30);
          const angle = -Math.PI / 2 + frac * Math.PI * 2;
          const r = 8 + (values[i] / maxVal) * (maxR - 8);
          const x = cx + Math.cos(angle) * r;
          const y = cy + Math.sin(angle) * r;
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
          prevX = x;
          prevY = y;
        }
        ctx.stroke();
        if (prevX !== null) {
          ctx.fillStyle = color;
          ctx.beginPath();
          ctx.arc(prevX, prevY, 3.8, 0, Math.PI * 2);
          ctx.fill();
        }
      }

      function drawCompareCumulativeCanvas(allTs, v1Ts, v2Ts, idx) {
        const prep = prepareCanvas("canvas-cumulative");
        if (!prep) return;
        const { ctx, w, h } = prep;
        const halfH = h / 2;
        drawCompareMiniArea(ctx, 0, 0, w, halfH - 4, allTs, v1Ts, v2Ts, idx, "cumulative_users", "Users (V1 / V2)", COLOR_V1, COLOR_V2, null);
        drawCompareMiniArea(ctx, 0, halfH + 4, w, halfH - 4, allTs, v1Ts, v2Ts, idx, "cumulative_pings", "Sessions (V1 / V2)", COLOR_V1, COLOR_V2, null);
      }

      function drawCombinedCumulativeCanvas(allTs, v1Ts, v2Ts, idx) {
        const prep = prepareCanvas("canvas-cumulative");
        if (!prep) return;
        const { ctx, w, h } = prep;
        const halfH = h / 2;
        drawCompareMiniArea(ctx, 0, 0, w, halfH - 4, allTs, v1Ts, v2Ts, idx, "cumulative_users", "Users", COLOR_V1, COLOR_V2, COLOR_TOTAL_USERS);
        drawCompareMiniArea(ctx, 0, halfH + 4, w, halfH - 4, allTs, v1Ts, v2Ts, idx, "cumulative_pings", "Sessions", COLOR_V1, COLOR_V2, COLOR_TOTAL_PINGS);
      }

      function drawCompareMiniArea(ctx, ox, oy, w, h, allTs, v1Ts, v2Ts, idx, key, title, v1Color, v2Color, totalColor) {
        const pad = { l: 52, r: 20, t: 22, b: 22 };
        const plotW = w - pad.l - pad.r;
        const plotH = h - pad.t - pad.b;
        const n = allTs.length;
        const dateIndex = new Map();
        for (let i = 0; i < n; i++) dateIndex.set(allTs[i].date, i);

        const curDate = allTs[idx].date;
        const r1 = lookupSeriesAtDate(v1Ts, curDate);
        const r2 = lookupSeriesAtDate(v2Ts, curDate);
        const maxVal = Math.max(
          1,
          totalColor ? (allTs.length ? allTs[allTs.length - 1][key] : 0) : 0,
          v1Ts.length ? v1Ts[v1Ts.length - 1][key] : 0,
          v2Ts.length ? v2Ts[v2Ts.length - 1][key] : 0
        );

        ctx.fillStyle = "#cbd5e1";
        ctx.font = "600 12px sans-serif";
        ctx.textAlign = "left";
        const heading = totalColor
          ? `${title} (${fmtInt(allTs[idx][key])})`
          : `${title} (${fmtInt(r1 ? r1[key] : 0)} / ${fmtInt(r2 ? r2[key] : 0)})`;
        ctx.fillText(heading, ox + pad.l, oy + 14);

        ctx.strokeStyle = "rgba(255,255,255,0.07)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(ox + pad.l, oy + pad.t + plotH);
        ctx.lineTo(ox + w - pad.r, oy + pad.t + plotH);
        ctx.stroke();

        const xFor = i => ox + (n <= 1 ? pad.l + plotW / 2 : pad.l + (i / (n - 1)) * plotW);
        const yFor = val => oy + pad.t + plotH * (1 - val / maxVal);

        const drawTrace = (series, color, lw) => {
          let lastX = null, lastY = null;
          ctx.beginPath();
          let started = false;
          for (const row of series) {
            if (row.date > curDate) break;
            const di = dateIndex.get(row.date);
            if (di === undefined) continue;
            const x = xFor(di);
            const y = yFor(row[key]);
            if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
            lastX = x; lastY = y;
          }
          if (started) {
            ctx.strokeStyle = color;
            ctx.lineWidth = lw;
            ctx.stroke();
            ctx.fillStyle = color;
            ctx.beginPath();
            ctx.arc(lastX, lastY, 3.6, 0, Math.PI * 2);
            ctx.fill();
          }
        };

        if (totalColor) drawTrace(allTs, totalColor, 2.6);
        drawTrace(v1Ts, v1Color, 2.0);
        drawTrace(v2Ts, v2Color, 2.4);
      }

      function drawCumulativeCanvas(ts, idx) {
        const prep = prepareCanvas("canvas-cumulative");
        if (!prep) return;
        const { ctx, w, h } = prep;
        const halfH = h / 2;

        drawMiniArea(ctx, 0, 0, w, halfH - 4, ts, idx, "cumulative_users", "Users", "#a78bfa", "rgba(167,139,250,0.22)");
        drawMiniArea(ctx, 0, halfH + 4, w, halfH - 4, ts, idx, "cumulative_pings", "Sessions", "#34d399", "rgba(52,211,153,0.22)");
      }

      function drawMiniArea(ctx, ox, oy, w, h, ts, idx, key, title, strokeColor, fillColor) {
        const pad = { l: 52, r: 20, t: 22, b: 22 };
        const plotW = w - pad.l - pad.r;
        const plotH = h - pad.t - pad.b;
        const n = ts.length;
        const maxVal = Math.max(1, ts[n - 1][key]);

        ctx.fillStyle = "#cbd5e1";
        ctx.font = "600 12px sans-serif";
        ctx.textAlign = "left";
        ctx.fillText(`${title} (${fmtInt(ts[idx][key])})`, ox + pad.l, oy + 14);

        ctx.strokeStyle = "rgba(255,255,255,0.07)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(ox + pad.l, oy + pad.t + plotH);
        ctx.lineTo(ox + w - pad.r, oy + pad.t + plotH);
        ctx.stroke();

        const xFor = i => ox + (n <= 1 ? pad.l + plotW / 2 : pad.l + (i / (n - 1)) * plotW);
        const yFor = val => oy + pad.t + plotH * (1 - val / maxVal);

        ctx.beginPath();
        ctx.moveTo(xFor(0), oy + pad.t + plotH);
        for (let i = 0; i <= idx; i++) ctx.lineTo(xFor(i), yFor(ts[i][key]));
        ctx.lineTo(xFor(idx), oy + pad.t + plotH);
        ctx.closePath();
        ctx.fillStyle = fillColor;
        ctx.fill();

        ctx.beginPath();
        for (let i = 0; i <= idx; i++) {
          const x = xFor(i);
          const y = yFor(ts[i][key]);
          if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.strokeStyle = strokeColor;
        ctx.lineWidth = 2.4;
        ctx.stroke();

        ctx.fillStyle = "#fbbf24";
        ctx.beginPath();
        ctx.arc(xFor(idx), yFor(ts[idx][key]), 4, 0, Math.PI * 2);
        ctx.fill();
      }

      // --- BOOTSTRAP ---

      function syncAnimationSlider(preserveDate = true) {
        animationDirty = false;
        const prevDate = preserveDate ? document.getElementById("anim-date").textContent : "";
        const slice = getSlice();
        const ts = (slice && slice.time_series) || [];
        const slider = document.getElementById("date-slider");
        slider.min = "0";
        slider.max = String(Math.max(0, ts.length - 1));
        let nextIdx = Math.max(0, ts.length - 1);
        if (preserveDate && prevDate && prevDate !== "--" && ts.length > 0) {
          if (prevDate <= ts[0].date) nextIdx = 0;
          else if (prevDate >= ts[ts.length - 1].date) nextIdx = ts.length - 1;
          else {
            let lo = 0, hi = ts.length - 1;
            while (lo < hi) {
              const mid = (lo + hi + 1) >> 1;
              if (ts[mid].date <= prevDate) lo = mid; else hi = mid - 1;
            }
            nextIdx = lo;
          }
        }
        animIdx = nextIdx;
        slider.value = String(animIdx);
        stopPlayback(false);
        renderAnimationFrame();
        document.querySelectorAll("#tab-animation .canvas-card, #tab-animation .anim-stats-bar").forEach(triggerSwapAnim);
      }

      function onFilterChanged() {
        updateBadges();
        if (currentTab === "analytics") {
          renderAnalytics();
          animationDirty = true;
        } else {
          syncAnimationSlider(true);
          analyticsDirty = true;
        }
      }

      function wireControls() {
        document.querySelectorAll("#era-toggle .seg-btn").forEach(btn => {
          btn.addEventListener("click", () => {
            if (currentEra === btn.dataset.era) return;
            document.querySelectorAll("#era-toggle .seg-btn").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            currentEra = btn.dataset.era;
            onFilterChanged();
          });
        });

        document.querySelectorAll("#verification-toggle .seg-btn").forEach(btn => {
          btn.addEventListener("click", () => {
            if (currentVer === btn.dataset.ver) return;
            document.querySelectorAll("#verification-toggle .seg-btn").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            currentVer = btn.dataset.ver;
            onFilterChanged();
          });
        });

        document.querySelectorAll(".tab-btn").forEach(btn => {
          btn.addEventListener("click", () => {
            document.querySelectorAll(".tab-btn").forEach(b => {
              b.classList.remove("active");
              b.setAttribute("aria-selected", "false");
            });
            btn.classList.add("active");
            btn.setAttribute("aria-selected", "true");
            currentTab = btn.dataset.tab;
            document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
            document.getElementById(`tab-${currentTab}`).classList.add("active");
            if (currentTab === "analytics") {
              if (analyticsDirty) {
                renderAnalytics();
              } else if (window.Plotly) {
                document.querySelectorAll("#tab-analytics .chart-plot").forEach(el => {
                  if (el._fullLayout) { try { window.Plotly.Plots.resize(el); } catch (_) {} }
                });
              }
              if (worldMap) setTimeout(() => worldMap.invalidateSize(), 60);
            } else if (currentTab === "animation") {
              requestAnimationFrame(() => {
                if (animationDirty) syncAnimationSlider(false);
                else renderAnimationFrame();
                if (animMap) animMap.invalidateSize();
              });
            }
          });
        });

        document.getElementById("map-basemap").addEventListener("change", e => {
          if (worldMap) worldTileLayer = setBasemap(worldMap, worldTileLayer, e.target.value);
        });
        for (const id of ["map-show-heat", "map-show-markers", "map-scale-markers", "map-show-v1", "map-show-v2", "map-colormap", "map-heat-opacity"]) {
          const el = document.getElementById(id);
          if (el) el.addEventListener(el.type === "range" ? "input" : "change", () => {
            const slice = getSlice();
            if (slice) renderWorldMap(slice);
          });
        }
        document.getElementById("country-search").addEventListener("input", () => {
          renderCountryChart();
        });
        document.querySelectorAll("#window-strip .window-card").forEach(btn => {
          btn.addEventListener("click", () => {
            const win = btn.dataset.window || "all";
            if (currentMapWindow === win) return;
            document.querySelectorAll("#window-strip .window-card").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            currentMapWindow = win;
            const slice = getSlice();
            if (slice) renderWorldMap(slice);
          });
        });

        const growthTotalEl = document.getElementById("growth-show-total");
        if (growthTotalEl) {
          growthTotalEl.addEventListener("change", () => renderAnalytics());
        }
        document.querySelectorAll("#return-scale-toggle .seg-btn").forEach(btn => {
          btn.addEventListener("click", () => {
            if (currentReturnScale === btn.dataset.scale) return;
            document.querySelectorAll("#return-scale-toggle .seg-btn").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            currentReturnScale = btn.dataset.scale;
            const isCompare = currentEra === "compare" && !!getV1Slice();
            const isCombined = currentEra === "combined" && !!getCombinedSlice();
            const v1 = (isCompare || isCombined || currentEra === "v1") ? getV1Slice() : null;
            const v2 = (isCompare || isCombined || currentEra === "v2") ? getV2Slice() : null;
            const primary = isCombined ? getCombinedSlice() : (currentEra === "v1" ? v1 : (v2 || v1));
            renderReturnScatter(primary, v1, v2, isCompare);
          });
        });
        document.querySelectorAll("[data-scroll-target]").forEach(btn => {
          btn.addEventListener("click", () => {
            const target = document.getElementById(btn.dataset.scrollTarget);
            if (!target) return;
            const card = target.closest(".chart-card") || target;
            const toolbar = document.querySelector(".toolbar");
            const toolbarH = toolbar ? toolbar.getBoundingClientRect().height : 0;
            try {
              if (window.parent && window.parent !== window && window.frameElement) {
                void window.parent.document.documentElement;
                const header = window.parent.document.querySelector("header, nav.navbar, .site-header");
                const headerH = header ? header.getBoundingClientRect().height : 0;
                const frameTop = window.frameElement.getBoundingClientRect().top + window.parent.scrollY;
                const cardTop = card.getBoundingClientRect().top + window.scrollY;
                window.parent.scrollTo({
                  top: Math.max(0, frameTop + cardTop - headerH - toolbarH - 18),
                  behavior: "smooth"
                });
                return;
              }
            } catch (_) {}
            const topY = card.getBoundingClientRect().top + window.scrollY - toolbarH - 18;
            window.scrollTo({ top: Math.max(0, topY), behavior: "smooth" });
          });
        });

        document.getElementById("play-btn").addEventListener("click", togglePlayback);
        document.getElementById("date-slider").addEventListener("input", e => {
          animIdx = Number(e.target.value);
          renderAnimationFrame();
        });
        document.getElementById("anim-smooth").addEventListener("change", renderAnimationFrame);
        window.addEventListener("resize", () => {
          if (currentTab === "animation") renderAnimationFrame();
        });
      }

      function wireParentStickyToolbar() {
        const toolbar = document.querySelector(".toolbar");
        if (!toolbar) return;
        let parentWin = null;
        let frameEl = null;
        try {
          if (window.parent && window.parent !== window && window.frameElement) {
            // Verify same-origin access to parent document.
            void window.parent.document.documentElement;
            parentWin = window.parent;
            frameEl = window.frameElement;
          }
        } catch (_) {
          return;
        }
        if (!parentWin || !frameEl) return;

        // Inside a full-height same-origin iframe, CSS position:sticky cannot track parent scroll.
        // Translate the toolbar smoothly to stay pinned just below the parent site's sticky header.
        toolbar.style.position = "relative";
        toolbar.style.top = "auto";
        toolbar.style.willChange = "transform";

        let rafId = null;
        const syncPos = () => {
          rafId = null;
          const header = parentWin.document.querySelector("header, nav.navbar, .site-header");
          const headerBottom = header ? Math.max(0, header.getBoundingClientRect().bottom) : 0;
          const frameTop = frameEl.getBoundingClientRect().top;
          const naturalTop = toolbar.offsetTop;
          const maxShift = Math.max(0, document.documentElement.scrollHeight - naturalTop - toolbar.offsetHeight - 16);
          const desired = Math.max(0, Math.min(maxShift, (headerBottom + 8) - (frameTop + naturalTop)));
          toolbar.style.transform = desired > 0.5 ? `translateY(${Math.round(desired)}px)` : "";
        };
        const scheduleSync = () => {
          if (rafId === null) rafId = parentWin.requestAnimationFrame(syncPos);
        };
        parentWin.addEventListener("scroll", scheduleSync, { passive: true });
        parentWin.addEventListener("resize", scheduleSync, { passive: true });
        window.addEventListener("resize", scheduleSync, { passive: true });
        scheduleSync();
      }

      function populateMetadata() {
        const gen = DATA.generated_at ? new Date(DATA.generated_at).toLocaleString() : "unknown";
        document.getElementById("meta-subtitle").innerHTML =
          `Updated ${gen} &middot; Telemetry via <a href="https://github.com/freemocap/skellypings" target="_blank" rel="noopener">SkellyPings</a>`;

        document.getElementById("methodology-note").innerHTML =
          `<strong>Notes:</strong> V1 (2022 to 2026) counts unique anonymized IPs, V2 (2026 to present) counts random anonymous IDs via <a href="https://github.com/freemocap/skellypings" target="_blank" rel="noopener" style="color:var(--accent-cyan);">SkellyPings</a> with raw IPs discarded. ` +
          `<strong>Official</strong> sessions come from signed release builds, <strong>Local / Dev</strong> from source builds.`;
      }

      async function init() {
        if (!window.Plotly) {
          document.getElementById("plotly-warning").style.display = "block";
        }

        const inlineEl = document.getElementById("skellypings-data");
        if (inlineEl && inlineEl.textContent.trim()) {
          DATA = JSON.parse(inlineEl.textContent);
        } else {
          const resp = await fetch(EXTERNAL_JSON_URL);
          DATA = await resp.json();
        }

        if (DATA.has_v1) {
          currentEra = "combined";
          document.getElementById("era-group").style.display = "flex";
        } else {
          currentEra = "v2";
        }
        populateMetadata();
        wireControls();
        wireParentStickyToolbar();
        updateBadges();
        renderAnalytics();
        animationDirty = true;
      }

      init().catch(err => {
        document.getElementById("meta-subtitle").textContent = `Failed to load dashboard data: ${err}`;
      });
    })();
  </script>
</body>
</html>
"""
