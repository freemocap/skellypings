"""
Standalone HTML renderer for the SkellyPings interactive dashboard.

Generates a single self-contained HTML page: headline numbers and a map that a timeline can replay,
then growth, engagement, time-of-day, version, hardware and country charts.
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
      padding: 16px 24px 56px;
    }

    .toolbar {
      position: sticky;
      top: 0;
      z-index: 1200;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px 18px;
      padding: 12px 18px;
      background: rgba(20, 22, 34, 0.96);
      backdrop-filter: blur(10px);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      margin-bottom: 14px;
      box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35);
    }

    .brand-block {
      display: flex;
      flex-direction: column;
      gap: 2px;
      min-width: 0;
    }

    .brand-block h1 {
      margin: 0;
      font-size: 1.45rem;
      font-weight: 700;
      letter-spacing: -0.02em;
      line-height: 1.2;
    }

    .toolbar-controls {
      flex: none;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
    }

    .kpi-primary {
      position: relative;
      z-index: 1100;
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }

    .kpi-headline {
      position: relative;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-top: 3px solid var(--accent-cyan);
      border-radius: var(--radius-md);
      padding: 14px 16px 12px;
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
      font-size: 1.78rem;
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
      font-size: 1rem;
      font-weight: 600;
      color: var(--text-secondary);
      letter-spacing: -0.01em;
    }
    .kpi-headline.countries .kpi-val { color: var(--accent-amber); }

    .kpi-headline .kpi-lbl {
      font-size: 0.71rem;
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

    .info-dot {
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

    .loss-layer {
      position: absolute;
      pointer-events: none;
    }

    .loss-dot {
      position: absolute;
      bottom: 5px;
      margin-left: -7px;
      background: var(--bg-surface);
      cursor: help;
      pointer-events: auto;
    }

    .loss-dot::after {
      content: attr(aria-label);
      position: absolute;
      bottom: calc(100% + 6px);
      left: 0;
      padding: 5px 9px;
      border-radius: 6px;
      background: rgba(15, 18, 30, 0.97);
      border: 1px solid var(--border-strong);
      color: var(--text-primary);
      font-size: 0.76rem;
      font-weight: 500;
      white-space: nowrap;
      visibility: hidden;
    }

    .loss-dot.to-left::after {
      left: auto;
      right: 0;
    }

    .loss-dot:hover::after,
    .loss-dot:focus::after {
      visibility: visible;
    }

    .track .loss-layer {
      inset: 0 0 auto;
      height: 44px;
    }

    .track .loss-dot {
      pointer-events: none;
    }

    .track-hover {
      position: absolute;
      top: 0;
      height: 44px;
      background: rgba(255, 255, 255, 0.16);
      pointer-events: none;
      visibility: hidden;
    }

    .value-tip {
      position: absolute;
      z-index: 1100;
      padding: 7px 11px;
      border-radius: 6px;
      background: rgba(15, 18, 30, 0.97);
      border: 1px solid var(--border-strong);
      color: var(--text-secondary);
      font-size: 0.78rem;
      line-height: 1.45;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
      pointer-events: none;
      visibility: hidden;
    }

    .value-tip b {
      color: var(--text-primary);
    }

    .track .value-tip {
      top: 50px;
    }

    .value-tip div {
      display: flex;
      align-items: center;
      gap: 7px;
    }

    .value-tip div b {
      margin-left: auto;
      padding-left: 14px;
    }

    .value-tip i {
      width: 9px;
      height: 9px;
      border-radius: 2px;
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

    .window-section {
      margin-bottom: 16px;
    }

    .window-strip {
      display: grid;
      grid-template-columns: repeat(6, minmax(0, 1fr));
      gap: 10px;
    }

    .window-card {
      appearance: none;
      background: var(--bg-surface);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      padding: 11px 13px 10px;
      text-align: left;
      cursor: pointer;
      color: inherit;
      font-family: inherit;
      display: flex;
      flex-direction: column;
      gap: 4px;
      transition: transform 0.15s ease, background 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease;
    }

    .window-card:hover {
      transform: translateY(-2px);
      background: var(--bg-card);
      border-color: var(--border-strong);
    }

    .window-card.active {
      background: linear-gradient(160deg, rgba(34, 211, 238, 0.12), var(--bg-card));
      border-color: var(--accent-cyan);
      box-shadow: 0 0 0 1px rgba(34, 211, 238, 0.28), 0 6px 18px rgba(0, 0, 0, 0.25);
    }

    .window-lbl {
      font-size: 0.72rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--text-secondary);
      padding-bottom: 5px;
      margin-bottom: 2px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    }

    .window-card.active .window-lbl {
      color: var(--accent-cyan);
      border-bottom-color: rgba(34, 211, 238, 0.25);
    }

    .window-row {
      display: flex;
      align-items: baseline;
      justify-content: space-between;
      gap: 8px;
      font-variant-numeric: tabular-nums;
      line-height: 1.35;
    }

    .window-key {
      font-size: 0.72rem;
      color: var(--text-muted);
      font-weight: 500;
    }

    .window-val {
      font-size: 0.86rem;
      font-weight: 700;
      color: var(--text-primary);
    }

    .window-val.new-u { color: #c4b5fd; }
    .window-val.sess { color: #6ee7b7; }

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
      padding: 5px 11px;
      border-radius: 6px;
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 5px;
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

    :focus-visible {
      outline: 2px solid var(--accent-cyan);
      outline-offset: 2px;
    }

    .play-btn {
      flex: none;
      display: grid;
      place-items: center;
      width: 44px;
      height: 44px;
      padding: 0;
      border: 0;
      border-radius: 50%;
      background: var(--text-primary);
      color: var(--bg-page);
      cursor: pointer;
      transition: transform 0.15s ease, background 0.15s ease;
    }

    .play-btn:hover {
      background: #ffffff;
      transform: scale(1.06);
    }

    .play-btn svg {
      width: 18px;
      height: 18px;
      fill: currentColor;
    }

    .play-btn .icon-pause,
    .is-playing .play-btn .icon-play {
      display: none;
    }

    .is-playing .play-btn .icon-pause {
      display: block;
    }

    .icon-btn {
      flex: none;
      display: grid;
      place-items: center;
      width: 34px;
      height: 34px;
      padding: 0;
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-sm);
      background: transparent;
      color: var(--text-primary);
      cursor: pointer;
      transition: background 0.15s ease, border-color 0.15s ease, color 0.15s ease;
    }

    .icon-btn:hover:not(:disabled) {
      background: rgba(255, 255, 255, 0.07);
    }

    .icon-btn:disabled {
      opacity: 0.35;
      cursor: default;
    }

    .icon-btn[aria-pressed="true"] {
      color: var(--accent-cyan);
      border-color: var(--accent-cyan);
    }

    .icon-btn svg {
      width: 16px;
      height: 16px;
      fill: none;
      stroke: currentColor;
      stroke-width: 1.7;
      stroke-linecap: round;
      stroke-linejoin: round;
    }

    .timeline {
      display: grid;
      grid-template-columns: auto minmax(0, 1fr) 106px auto;
      align-items: center;
      gap: 18px;
      padding: 12px 18px 8px;
      border-bottom: 1px solid var(--border-subtle);
    }

    .track {
      position: relative;
      height: 64px;
    }

    .track canvas {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
    }

    .track-future {
      position: absolute;
      top: 0;
      left: 10px;
      right: 10px;
      height: 44px;
      overflow: hidden;
      pointer-events: none;
    }

    .track-future i {
      position: absolute;
      inset: 0;
      background: rgba(28, 28, 40, 0.74);
      transform: translateX(100%);
    }

    .track input {
      position: absolute;
      top: 0;
      left: 0;
      width: 100%;
      height: 44px;
      margin: 0;
      -webkit-appearance: none;
      appearance: none;
      background: transparent;
      border-radius: 6px;
      cursor: pointer;
    }

    .track input::-webkit-slider-runnable-track {
      height: 44px;
      background: transparent;
    }

    .track input::-webkit-slider-thumb {
      -webkit-appearance: none;
      width: 20px;
      height: 44px;
      border: 0;
      cursor: ew-resize;
      background:
        radial-gradient(circle at 50% 6px, var(--text-primary) 5.5px, transparent 6px),
        linear-gradient(90deg, transparent 9px, var(--text-primary) 9px, var(--text-primary) 11px, transparent 11px);
    }

    .track input::-moz-range-track {
      height: 44px;
      background: transparent;
    }

    .track input::-moz-range-thumb {
      width: 20px;
      height: 44px;
      border: 0;
      border-radius: 0;
      cursor: ew-resize;
      background:
        radial-gradient(circle at 50% 6px, var(--text-primary) 5.5px, transparent 6px),
        linear-gradient(90deg, transparent 9px, var(--text-primary) 9px, var(--text-primary) 11px, transparent 11px);
    }

    .readout {
      font-variant-numeric: tabular-nums;
    }

    .readout-date {
      font-size: 1.05rem;
      font-weight: 700;
      line-height: 1.25;
      white-space: nowrap;
    }

    .timeline-tools {
      display: flex;
      align-items: center;
      gap: 6px;
    }

    .timeline-tools select.anim-select {
      height: 34px;
      padding: 0 8px;
      font-size: 0.82rem;
    }

    .text-btn {
      align-self: center;
      margin: 4px 0 8px;
      padding: 8px 16px;
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-sm);
      background: transparent;
      color: var(--text-primary);
      font: inherit;
      font-size: 0.84rem;
      font-weight: 600;
      cursor: pointer;
    }

    .text-btn:hover {
      background: rgba(255, 255, 255, 0.07);
    }

    .is-replaying .kpi-headline.returning {
      opacity: 0.45;
    }

    @keyframes eraSwapFade {
      0% { opacity: 0.45; transform: translateY(4px); }
      100% { opacity: 1; transform: translateY(0); }
    }

    .era-animating {
      animation: eraSwapFade 220ms cubic-bezier(0.22, 1, 0.36, 1) backwards;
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
      position: relative;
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
      height: clamp(260px, 33vw, 440px);
      overflow: hidden;
      background: #111520;
    }

    .map-stage {
      position: relative;
    }

    .map-box .leaflet-control-attribution {
      background: none;
      color: var(--text-muted);
      font-size: 0.65rem;
    }

    .search-box {
      width: 190px;
      padding: 6px 11px;
      border: 1px solid var(--border-strong);
      border-radius: var(--radius-sm);
      background: var(--bg-page);
      color: var(--text-primary);
      font: inherit;
      font-size: 0.82rem;
    }

    .page-foot {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 0 2px;
      font-size: 0.82rem;
    }

    .page-foot a {
      color: var(--text-secondary);
    }

    .v1 { color: #4f86e0; }
    .v2 { color: #22d3ee; }

    .pair-bar {
      color: var(--text-muted);
      font-weight: 400;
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
    }

    @media (max-width: 860px) {
      .timeline {
        grid-template-columns: auto minmax(0, 1fr) auto;
        gap: 10px 12px;
        padding: 12px 12px 6px;
      }
      .track { grid-column: 1 / -1; grid-row: 2; }
      #loop-btn { display: none; }
      .toolbar { position: static; }
    }

    @media (max-width: 480px) {
      #anim-speed { display: none; }
    }

    @media (max-width: 680px) {
      .container { padding: 12px 12px 40px; }
      .kpi-popover { min-width: 0; }
      .segmented { flex-wrap: wrap; }
      .kpi-primary { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .window-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
  </style>
</head>
<body>
  <div class="container">
    <div class="plotly-warning" id="plotly-warning">
      Plotly.js unavailable offline. The headline numbers and timeline still work offline.
    </div>

    <header class="toolbar" aria-label="Dashboard header and filters">
      <div class="brand-block">
        <h1>__TITLE__</h1>
      </div>

      <div class="toolbar-controls">
        <div class="filter-group" id="era-group" style="display:none;">
          <div class="segmented" id="era-toggle" role="group" aria-label="Dataset filter">
            <button class="seg-btn active" data-era="combined" type="button">All</button>
            <button class="seg-btn" data-era="v1" type="button"><span class="v1">V1</span></button>
            <button class="seg-btn" data-era="v2" type="button"><span class="v2">V2</span></button>
            <button class="seg-btn" data-era="compare" type="button">Compare</button>
          </div>
        </div>
      </div>
    </header>

    <main>
      <section class="kpi-primary">
        <button class="kpi-headline users" type="button" data-scroll-target="chart-cum-users">
          <div class="kpi-val" id="stat-unique-users">0</div>
          <div class="kpi-lbl">Unique Users <span class="info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <p class="kpi-pop-note">Distinct users counted by random anonymous IDs in V2 (2026+) and anonymized IPs in V1 (2022 to 2026). Raw IPs are never stored.</p>
          </div>
        </button>
        <button class="kpi-headline pings" type="button" data-scroll-target="chart-cum-pings">
          <div class="kpi-val" id="stat-total-pings">0</div>
          <div class="kpi-lbl">Total Sessions <span class="info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <p class="kpi-pop-note">Total FreeMoCap app launches (app_opened events) across all users. Other telemetry hooks are excluded from session counts.</p>
          </div>
        </button>
        <button class="kpi-headline returning" type="button" data-scroll-target="chart-user-tiers">
          <div class="kpi-val" id="stat-repeat-rate">0%</div>
          <div class="kpi-lbl">Returning Users (2+) <span class="info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <p class="kpi-pop-note">Share of unique users who launched FreeMoCap at least twice.</p>
          </div>
        </button>
        <button class="kpi-headline per-user" type="button" data-scroll-target="chart-return-scatter">
          <div class="kpi-val"><span id="stat-mean-val">0</span><span class="kpi-sd-inline" id="stat-sd-inline">&plusmn; 0</span></div>
          <div class="kpi-lbl">Sessions per User <span class="info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <div class="kpi-pop-row"><span class="kpi-pop-key">Mean</span><span class="kpi-pop-val" id="stat-pop-mean">0</span></div>
            <div class="kpi-pop-row"><span class="kpi-pop-key">Standard Deviation</span><span class="kpi-pop-val" id="stat-sd-val">0</span></div>
            <div class="kpi-pop-row"><span class="kpi-pop-key">Maximum</span><span class="kpi-pop-val" id="stat-max-val">0</span></div>
          </div>
        </button>
        <button class="kpi-headline countries" type="button" data-scroll-target="chart-by-country">
          <div class="kpi-val" id="stat-countries">0</div>
          <div class="kpi-lbl">Countries <span class="info-dot" aria-hidden="true">i</span></div>
          <div class="kpi-popover" role="tooltip">
            <p class="kpi-pop-note">Distinct countries resolved via approximate IP geolocation at ingest. Raw IP addresses are discarded immediately.</p>
          </div>
        </button>
      </section>

      <div class="grid-1" id="geo-map-section">
        <div class="chart-card map-card">
          <div class="timeline" id="timeline" role="group" aria-label="Growth timeline">
            <button class="play-btn" id="play-btn" type="button" aria-label="Play growth"><svg class="icon-play" viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2.2v11.6L14 8z"/></svg><svg class="icon-pause" viewBox="0 0 16 16" aria-hidden="true"><path d="M3.5 2h3v12h-3zM9.5 2h3v12h-3z"/></svg></button>
            <div class="track" id="track">
              <canvas id="track-canvas" aria-hidden="true"></canvas>
              <div class="track-future" aria-hidden="true"><i id="track-future"></i></div>
              <div class="loss-layer" id="track-loss"></div>
              <div class="track-hover" id="track-hover"></div>
              <input id="scrub" type="range" min="0" max="0" value="0" aria-label="Timeline date" />
              <div class="value-tip" id="track-tip"></div>
            </div>
            <div class="readout readout-date" id="play-date">--</div>
            <div class="timeline-tools">
              <button class="icon-btn" id="today-btn" type="button" aria-label="Back to today" title="Back to today" disabled><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3l7 5-7 5zM13 3v10"/></svg></button>
              <button class="icon-btn" type="button" id="loop-btn" aria-label="Loop" title="Loop" aria-pressed="false"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 7V6a2 2 0 0 1 2-2h8M10.500 1.500L13 4l-2.500 2.500M13 9v1a2 2 0 0 1-2 2H3M5.500 14.500L3 12l2.500-2.500"/></svg></button>
              <select id="anim-speed" class="anim-select" aria-label="Playback speed">
                <option value="0.5">&frac12;&times;</option>
                <option value="1" selected>1&times;</option>
                <option value="2">2&times;</option>
                <option value="4">4&times;</option>
              </select>
              <select id="bar-size" class="anim-select" aria-label="Bar size"></select>
            </div>
          </div>
          <div class="map-stage">
          <details class="map-options">
            <summary>Map Options</summary>
            <div class="map-toolbar">
              <label class="check-row"><input id="map-show-heat" type="checkbox" /> Heatmap</label>
              <label class="check-row"><input id="map-show-markers" type="checkbox" checked /> Markers</label>
              <label class="check-row"><input id="map-scale-markers" type="checkbox" checked /> Scale by sessions</label>
              <label class="check-row" id="map-v1-toggle-wrap" style="display:none;"><input id="map-show-v1" type="checkbox" checked /> <span class="v1">V1</span></label>
              <label class="check-row" id="map-v2-toggle-wrap" style="display:none;"><input id="map-show-v2" type="checkbox" checked /> <span class="v2">V2</span></label>
              <label>Colormap
                <select id="map-colormap" class="anim-select">
                  <option value="plasma" selected>Plasma</option>
                  <option value="viridis">Viridis</option>
                  <option value="inferno">Inferno</option>
                  <option value="magma">Magma</option>
                </select>
              </label>
              <label>Opacity <input id="map-heat-opacity" type="range" min="0.15" max="1" step="0.05" value="0.55" /></label>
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
      </div>

      <section class="window-section" aria-label="Activity by time period">
        <div class="window-strip" id="window-strip" role="group" aria-label="Choose a time period">
          <button class="window-card active" type="button" data-window="all">
            <div class="window-lbl">All Time</div>
            <div class="window-row"><span class="window-key">Active Users</span><span class="window-val" id="win-all-active">0</span></div>
            <div class="window-row"><span class="window-key">New Users</span><span class="window-val new-u" id="win-all-new">0</span></div>
            <div class="window-row"><span class="window-key">Total Sessions</span><span class="window-val sess" id="win-all-pings">0</span></div>
          </button>
          <button class="window-card" type="button" data-window="1y">
            <div class="window-lbl">Last Year</div>
            <div class="window-row"><span class="window-key">Active Users</span><span class="window-val" id="win-1y-active">0</span></div>
            <div class="window-row"><span class="window-key">New Users</span><span class="window-val new-u" id="win-1y-new">0</span></div>
            <div class="window-row"><span class="window-key">Total Sessions</span><span class="window-val sess" id="win-1y-pings">0</span></div>
          </button>
          <button class="window-card" type="button" data-window="6m">
            <div class="window-lbl">Last 6 Months</div>
            <div class="window-row"><span class="window-key">Active Users</span><span class="window-val" id="win-6m-active">0</span></div>
            <div class="window-row"><span class="window-key">New Users</span><span class="window-val new-u" id="win-6m-new">0</span></div>
            <div class="window-row"><span class="window-key">Total Sessions</span><span class="window-val sess" id="win-6m-pings">0</span></div>
          </button>
          <button class="window-card" type="button" data-window="30d">
            <div class="window-lbl">Last 30 Days</div>
            <div class="window-row"><span class="window-key">Active Users</span><span class="window-val" id="win-30d-active">0</span></div>
            <div class="window-row"><span class="window-key">New Users</span><span class="window-val new-u" id="win-30d-new">0</span></div>
            <div class="window-row"><span class="window-key">Total Sessions</span><span class="window-val sess" id="win-30d-pings">0</span></div>
          </button>
          <button class="window-card" type="button" data-window="7d">
            <div class="window-lbl">Last 7 Days</div>
            <div class="window-row"><span class="window-key">Active Users</span><span class="window-val" id="win-7d-active">0</span></div>
            <div class="window-row"><span class="window-key">New Users</span><span class="window-val new-u" id="win-7d-new">0</span></div>
            <div class="window-row"><span class="window-key">Total Sessions</span><span class="window-val sess" id="win-7d-pings">0</span></div>
          </button>
          <button class="window-card" type="button" data-window="24h">
            <div class="window-lbl">Last 24 Hours</div>
            <div class="window-row"><span class="window-key">Active Users</span><span class="window-val" id="win-24h-active">0</span></div>
            <div class="window-row"><span class="window-key">New Users</span><span class="window-val new-u" id="win-24h-new">0</span></div>
            <div class="window-row"><span class="window-key">Total Sessions</span><span class="window-val sess" id="win-24h-pings">0</span></div>
          </button>
        </div>
      </section>

      <div class="grid-2">
        <div class="chart-card">
          <h3 class="chart-title" id="title-cum-users">Total Users</h3>
          <div class="chart-plot" id="chart-cum-users"></div>
        </div>
        <div class="chart-card">
          <h3 class="chart-title">New Users per Day</h3>
          <div class="chart-plot" id="chart-new-users"></div>
        </div>
        <div class="chart-card">
          <h3 class="chart-title" id="title-cum-pings">Total Sessions</h3>
          <div class="chart-plot" id="chart-cum-pings"></div>
        </div>
        <div class="chart-card">
          <h3 class="chart-title">Sessions per Day</h3>
          <div class="chart-plot" id="chart-daily-pings"></div>
        </div>
      </div>
      <div class="grid-1">
        <div class="chart-card">
          <h3 class="chart-title">Sessions per Day by Version</h3>
          <div class="chart-plot" id="chart-version-time"></div>
          <div class="value-tip" id="version-tip"></div>
        </div>
      </div>

      <div class="grid-2">
        <div class="chart-card compact">
          <h3 class="chart-title">Users by Activity Tier</h3>
          <div class="chart-plot" id="chart-user-tiers"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">User Lifespan</h3>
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

      <div class="grid-2">
        <div class="chart-card compact">
          <h3 class="chart-title">Sessions by Hour (UTC)</h3>
          <div class="chart-plot" id="chart-hourly"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">Sessions by Weekday</h3>
          <div class="chart-plot" id="chart-weekday"></div>
        </div>
      </div>

      <div class="grid-2">
        <div class="chart-card compact">
          <h3 class="chart-title">Users by Version</h3>
          <div class="chart-plot" id="chart-by-version-users"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">Sessions by Version</h3>
          <div class="chart-plot" id="chart-by-version-pings"></div>
        </div>
      </div>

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
          <div class="chart-plot" id="chart-ram"></div>
        </div>
        <div class="chart-card compact">
          <h3 class="chart-title">Physical CPU Cores</h3>
          <div class="chart-plot" id="chart-cpu"></div>
        </div>
      </div>

      <div class="grid-1">
        <div class="chart-card">
          <div class="map-header-row">
            <h3 class="chart-title">Countries</h3>
            <div class="map-controls-inline">
              <div class="segmented" id="country-sort" role="group" aria-label="Sort countries">
                <button class="seg-btn active" data-sort="users" type="button">Most users</button>
                <button class="seg-btn" data-sort="sessions" type="button">Most sessions</button>
                <button class="seg-btn" data-sort="newest" type="button">Newest</button>
                <button class="seg-btn" data-sort="oldest" type="button">Oldest</button>
              </div>
              <input id="country-search" class="search-box" type="search" placeholder="Search" aria-label="Search countries" />
            </div>
          </div>
          <div class="chart-plot" id="chart-by-country"></div>
          <button class="text-btn" id="country-more" type="button" aria-expanded="false" hidden></button>
        </div>
      </div>

      <footer class="page-foot">
        <a href="https://github.com/freemocap/skellypings" target="_blank" rel="noopener">SkellyPings</a>
        <div class="filter-group" id="ver-group">
          <span class="filter-label">V2 builds</span>
          <div class="segmented" id="verification-toggle" role="group" aria-label="V2 build filter">
            <button class="seg-btn active" data-ver="all" type="button">
              All <span class="seg-badge" id="badge-all">0</span>
            </button>
            <button class="seg-btn" data-ver="verified" type="button">
              Signed <span class="seg-badge" id="badge-verified">0</span>
            </button>
            <button class="seg-btn" data-ver="unverified" type="button">
              Unsigned <span class="seg-badge" id="badge-unverified">0</span>
            </button>
          </div>
        </div>
      </footer>
    </main>

  </div>

  __EMBEDDED_DATA__

  <script>
    (function () {
      const EXTERNAL_JSON_URL = __EXTERNAL_JSON_URL__;
      const COLOR_V1 = "#4f86e0";
      const COLOR_V2 = "#22d3ee";
      const COLOR_TOTAL_USERS = "#c084fc";
      const COLOR_TOTAL_PINGS = "#34d399";
      // Oldest to newest V2 release in one hue stepping lighter, so the stack reads as time and amber stays V1's.
      const LOSS_SHADE = "rgba(255,255,255,0.03)";
      const COUNTRY_COLORS = { users: "#a78bfa", sessions: COLOR_TOTAL_PINGS };
      const V2_VERSION_RAMP = ["#045c72", "#036f89", "#0082a1", "#0996b8", "#05aad1", "#29bfe8", "#47d3fc", "#8fe2ff"];
      const TOP_COUNTRIES = 25;
      const TIME_CHARTS = ["chart-cum-users", "chart-new-users", "chart-cum-pings", "chart-daily-pings", "chart-version-time"];
      const HOUR_MS = 3600000;
      const DAY_MS = 86400000;

      // Bar sizes offered for each period. `size` starts as the default and then remembers what the visitor picked.
      const BAR_SIZES = {
        all: { options: ["week", "month"], size: "month" },
        "1y": { options: ["day", "week", "month"], size: "week" },
        "6m": { options: ["day", "week", "month"], size: "week" },
        "30d": { options: ["day", "week"], size: "day" },
        "7d": { options: ["hour", "day"], size: "day" },
        "24h": { options: ["hour"], size: "hour" }
      };
      const BAR_SIZE_NAMES = { hour: "Hourly", day: "Daily", week: "Weekly", month: "Monthly" };

      const dayFmt = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
      const shortDayFmt = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
      const monthFmt = new Intl.DateTimeFormat("en-US", { month: "short", timeZone: "UTC" });
      const monthYearFmt = new Intl.DateTimeFormat("en-US", { month: "long", year: "numeric", timeZone: "UTC" });
      const weekdayFmt = new Intl.DateTimeFormat("en-US", { weekday: "short", month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
      const hourFmt = new Intl.DateTimeFormat("en-US", { hour: "numeric", timeZone: "UTC" });
      const dayHourFmt = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", hour: "numeric", timeZone: "UTC" });

      let DATA = null;
      let currentEra = "v2";
      let currentVer = "all";
      let currentApp = "all";
      let currentReturnScale = "log";
      let currentPeriod = "all";
      let countrySort = "users";
      let showAllCountries = false;
      const hiddenSeries = new Set();
      let mergedMapCache = {};
      let countryCache = {};

      // pos counts rows, which are days or, for the last week, hours. null means "now": nothing on the page is hidden.
      const timeline = { rows: [], stepMs: DAY_MS, bars: [], losses: [], pos: null, playing: false, raf: null, lastTick: 0 };

      let worldMap = null;
      let worldTileLayer = null;
      let worldHeatLayer = null;
      let worldMarkerLayer = null;
      let worldPulseLayer = null;
      let worldHoverTip = null;
      let mapPts = [];
      let chartQueueToken = 0;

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
            this._count = null;
            this._stamped = 0;
            this._lastPaint = 0;
            this._density = document.createElement("canvas");
            this._colormap = "plasma";
            this._opacity = 0.55;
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
            this._count = opts.count !== undefined ? opts.count : null;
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
            window.L.DomUtil.setPosition(this._canvas, this._map.containerPointToLayerPoint([0, 0]));
            for (const canvas of [this._canvas, this._density]) {
              canvas.width = size.x;
              canvas.height = size.y;
            }
            this._canvas.style.opacity = String(this._opacity);
            this._stamped = 0;
            this._paint();
          },
          _target() {
            return this._count === null ? this._pts.length : this._count;
          },
          _paint() {
            const w = this._density.width;
            const h = this._density.height;
            const out = this._canvas.getContext("2d");
            if (!this._visible || !this._pts.length || w === 0 || h === 0) {
              out.clearRect(0, 0, w, h);
              return;
            }
            const ctx = this._density.getContext("2d", { willReadFrequently: true });
            const target = this._target();
            if (target < this._stamped) {
              ctx.clearRect(0, 0, w, h);
              this._stamped = 0;
            }

            const zoom = this._map.getZoom();
            const radius = Math.max(10, Math.min(28, Math.round(12 + zoom * 2.5)));
            const kernel = this._getKernel(radius);
            ctx.globalAlpha = this._pts.length > 5000 ? 0.08 : this._pts.length > 1000 ? 0.14 : 0.25;
            for (let i = this._stamped; i < target; i++) {
              const p = this._map.latLngToContainerPoint([this._pts[i].lat, this._pts[i].lon]);
              if (p.x < -radius || p.y < -radius || p.x > w + radius || p.y > h + radius) continue;
              ctx.drawImage(kernel, p.x - radius, p.y - radius);
            }
            this._stamped = target;

            const img = ctx.getImageData(0, 0, w, h);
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
            out.putImageData(img, 0, 0);
          },
          reveal(count, now) {
            this._count = count;
            if (this._target() === this._stamped) return;
            // Recolouring reads the whole canvas back, and heat is too soft to need 60 updates a second.
            if (now !== undefined && now - this._lastPaint < 60) return;
            this._lastPaint = now || 0;
            this._paint();
          }
        });
        return new Overlay().addTo(map);
      }

      function fitOverlayCanvas(map, canvas) {
        const size = map.getSize();
        const dpr = window.devicePixelRatio || 1;
        const w = Math.max(1, size.x);
        const h = Math.max(1, size.y);
        window.L.DomUtil.setPosition(canvas, map.containerPointToLayerPoint([0, 0]));
        if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {
          canvas.width = Math.floor(w * dpr);
          canvas.height = Math.floor(h * dpr);
          canvas.style.width = `${w}px`;
          canvas.style.height = `${h}px`;
        }
        const ctx = canvas.getContext("2d");
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, w, h);
        return { ctx, w, h };
      }

      function createPulseOverlay(map) {
        const Overlay = window.L.Layer.extend({
          onAdd(m) {
            this._map = m;
            this._canvas = window.L.DomUtil.create("canvas", "leaflet-zoom-animated");
            this._canvas.style.pointerEvents = "none";
            this._canvas.style.position = "absolute";
            m.getPanes().overlayPane.appendChild(this._canvas);
          },
          clear() {
            if (!this._live) return;
            this._live = false;
            fitOverlayCanvas(this._map, this._canvas);
          },
          show(pts, count, nowMs, fadeMs) {
            this._live = true;
            const { ctx, w, h } = fitOverlayCanvas(this._map, this._canvas);
            // Points are sorted by first date, so everything still fading sits at the end of the revealed range.
            for (let i = count - 1; i >= 0; i--) {
              const age = nowMs - pts[i]._firstMs;
              if (age >= fadeMs) break;
              const p = this._map.latLngToContainerPoint([pts[i]._jLat, pts[i]._jLon]);
              if (p.x < -16 || p.x > w + 16 || p.y < -16 || p.y > h + 16) continue;
              const fresh = 1 - Math.max(0, age) / fadeMs;
              ctx.beginPath();
              ctx.arc(p.x, p.y, 2 + 2.5 * fresh, 0, Math.PI * 2);
              ctx.fillStyle = pts[i].era === "v1" ? COLOR_V1 : COLOR_V2;
              ctx.globalAlpha = fresh;
              ctx.fill();
            }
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
            this._count = null;
            this._drawn = 0;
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
            this._onHeat = !!opts.onHeat;
            this._count = opts.count !== undefined ? opts.count : null;
            if (this._canvas && opts.animate) {
              this._canvas.style.opacity = "0.25";
              requestAnimationFrame(() => { if (this._canvas) this._canvas.style.opacity = "1"; });
            }
            this._redraw();
          },
          _redraw() {
            if (!this._map || !this._canvas) return;
            this._surface = fitOverlayCanvas(this._map, this._canvas);
            this._projected = [];
            this._drawn = 0;
            if (!this._visible || !this._pts.length) return;
            this._drawRange(0, this._count === null ? this._pts.length : this._count);
          },
          _drawRange(from, to) {
            this._drawn = to;
            const { ctx, w, h } = this._surface;
            const scaleByCount = this._scaleByCount;
            const shrink = Math.max(0.6, Math.min(1, w / 900));
            for (const [era, color, edge, alpha] of [
              ["v1", COLOR_V1, "rgba(15,23,42,0.7)", 0.9],
              ["v2", COLOR_V2, "rgba(15,23,42,0.85)", 0.92]
            ]) {
              const isV2 = era === "v2";
              ctx.globalAlpha = alpha;
              ctx.fillStyle = color;
              // Bright heat swallows a bare dot, so there each one gets a dark ring.
              ctx.strokeStyle = this._onHeat ? "#0b0d16" : edge;
              ctx.lineWidth = this._onHeat ? 2 : isV2 ? 0.6 : 0.4;
              ctx.beginPath();
              for (let i = from; i < to; i++) {
                const pt = this._pts[i];
                if (pt.era !== era) continue;
                const p = this._map.latLngToContainerPoint([pt._jLat, pt._jLon]);
                if (p.x < -8 || p.x > w + 8 || p.y < -8 || p.y > h + 8) continue;
                const r = shrink * (scaleByCount
                  ? Math.min(isV2 ? 4.2 : 3.0, (isV2 ? 1.5 : 1.1) + Math.log2(Math.max(1, pt.count)) * (isV2 ? 0.55 : 0.4))
                  : (isV2 ? 1.9 : 1.3));
                ctx.moveTo(p.x + r, p.y);
                ctx.arc(p.x, p.y, r, 0, Math.PI * 2);
                this._projected.push(p.x, p.y, i);
              }
              // Outlines go under the dots. On top, thousands of them overlap and paint the busiest places black.
              ctx.stroke();
              ctx.fill();
            }
            ctx.globalAlpha = 1;
          },
          reveal(count) {
            if (count === this._count) return;
            const canExtend = this._count !== null && count !== null && count >= this._drawn;
            this._count = count;
            if (!canExtend) this._redraw();
            else if (this._visible) this._drawRange(this._drawn, count);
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

      function eraContext() {
        const isCompare = currentEra === "compare" && !!getV1Slice();
        const isCombined = currentEra === "combined" && !!getCombinedSlice();
        const v1 = (isCompare || isCombined || currentEra === "v1") ? getV1Slice() : null;
        const v2 = (isCompare || isCombined || currentEra === "v2") ? getV2Slice() : null;
        const primary = isCombined ? getCombinedSlice() : (currentEra === "v1" ? v1 : (v2 || v1));
        return { isCompare, isCombined, v1, v2, primary };
      }

      function getMapPoints(ver = currentVer, app = currentApp, era = currentEra) {
        const key = `${era}::${ver}::${app}`;
        if (mergedMapCache[key]) return mergedMapCache[key];
        const byFirstSeen = (a, b) => a._firstMs - b._firstMs;
        const decorate = (arr, eraTag) => arr.map((p, idx) => ({
          ...p,
          era: eraTag,
          _firstMs: Date.parse(p.first_date),
          _jLat: p.lat + (((idx * 2654435761 % 1000) / 1000) - 0.5) * 0.14,
          _jLon: p.lon + (((idx * 1597334677 % 1000) / 1000) - 0.5) * 0.14
        })).sort(byFirstSeen);
        let pts = [];
        if (era === "v1") {
          pts = decorate((getV1Slice() && getV1Slice().map_data) || [], "v1");
        } else if ((era === "compare" || era === "combined") && getV1Slice()) {
          const dualKey = `dual::${ver}::${app}`;
          if (!mergedMapCache[dualKey]) {
            const v1Pts = decorate(getV1Slice().map_data || [], "v1");
            const v2Pts = decorate((getV2Slice(ver, app) && getV2Slice(ver, app).map_data) || [], "v2");
            mergedMapCache[dualKey] = v1Pts.concat(v2Pts).sort(byFirstSeen);
          }
          pts = mergedMapCache[dualKey];
        } else {
          pts = decorate((getV2Slice(ver, app) && getV2Slice(ver, app).map_data) || [], "v2");
        }
        mergedMapCache[key] = pts;
        return pts;
      }

      // On the left, because Plotly's own toolbar pops up over the right-hand corner.
      const LEGEND = { orientation: "h", yanchor: "bottom", y: 1.02, xanchor: "left", x: 0, font: { size: 11 } };

      function basePlotlyLayout(overrides = {}) {
        return Object.assign({
          // The card's own colour. Left transparent, Plotly assumes a white page and outlines its hover line in white.
          paper_bgcolor: "#1c1c28",
          plot_bgcolor: "#1c1c28",
          font: { color: "#cbd5e1", family: "-apple-system, BlinkMacSystemFont, Segoe UI, sans-serif", size: 12 },
          margin: { l: 46, r: 16, t: 12, b: 28 },
          xaxis: { gridcolor: "rgba(255,255,255,0.06)", zerolinecolor: "rgba(255,255,255,0.12)" },
          yaxis: { gridcolor: "rgba(255,255,255,0.06)", zerolinecolor: "rgba(255,255,255,0.12)" },
          legend: LEGEND,
          hoverlabel: { bgcolor: "#1e293b", bordercolor: "#475569", font: { color: "#f8fafc" }, namelength: -1 }
        }, overrides);
      }

      // Without a mouse Plotly's toolbar never goes away and sits on top of the legend.
      const PLOTLY_CONFIG = { responsive: true, displaylogo: false, displayModeBar: window.matchMedia("(hover: none)").matches ? false : "hover" };
      const GRID = { gridcolor: "rgba(255,255,255,0.06)" };
      // For bars that carry their own numbers.
      const NO_AXIS = { visible: false };
      const BAR_NAMES = { automargin: true, ticks: "outside", ticklen: 5, tickcolor: "rgba(0,0,0,0)" };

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

      const drawCount = {};

      function plotOrEmpty(elId, traces, layout, isEmpty, emptyMsg) {
        const turn = drawCount[elId] = (drawCount[elId] || 0) + 1;
        const run = () => {
          // Charts off screen wait their turn, and a quick second click can overtake them.
          if (drawCount[elId] !== turn) return;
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
          // Plotly writes ranges and axis types back into the layout it is given, so pieces shared between charts must be copied.
          window.Plotly.react(el, traces, structuredClone(basePlotlyLayout(layout)), PLOTLY_CONFIG);
          if (TIME_CHARTS.includes(elId)) {
            el.removeAllListeners("plotly_afterplot");
            el.on("plotly_afterplot", () => markLosses(el));
            el.removeAllListeners("plotly_legendclick");
            el.on("plotly_legendclick", toggleSeries);
            el.removeAllListeners("plotly_hover");
            el.removeAllListeners("plotly_unhover");
            if (elId === "chart-version-time") {
              el.on("plotly_hover", showVersions);
              el.on("plotly_unhover", hideVersions);
            }
            markLosses(el);
          }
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

      // Compare shows a pair of numbers, coloured like the V1 and V2 buttons.
      function eraPair(values) {
        return values.length === 1 ? values[0] : `<span class="v1">${values[0]}</span><span class="pair-bar"> | </span><span class="v2">${values[1]}</span>`;
      }

      function renderWindowStrip(primary, v1, v2, isCompare) {
        const keys = ["all", "1y", "6m", "30d", "7d", "24h"];
        const show = (id, html) => { document.getElementById(id).innerHTML = html; };
        if (isCompare && v1 && v2) {
          const w1 = v1.windows || computeWindowsFallback(v1);
          const w2 = v2.windows || computeWindowsFallback(v2);
          for (const k of keys) {
            const a = w1[k] || { pings: 0, new_users: 0, active_users: 0 };
            const b = w2[k] || { pings: 0, new_users: 0, active_users: 0 };
            show(`win-${k}-active`, eraPair([fmtCompact(a.active_users), fmtCompact(b.active_users)]));
            show(`win-${k}-new`, eraPair([fmtCompact(a.new_users), fmtCompact(b.new_users)]));
            show(`win-${k}-pings`, eraPair([fmtCompact(a.pings), fmtCompact(b.pings)]));
          }
          return;
        }
        const w = (primary && primary.windows) || computeWindowsFallback(primary);
        for (const k of keys) {
          const item = w[k] || { pings: 0, new_users: 0, active_users: 0 };
          show(`win-${k}-active`, fmtInt(item.active_users));
          show(`win-${k}-new`, fmtInt(item.new_users));
          show(`win-${k}-pings`, fmtInt(item.pings));
        }
      }

      function renderAnalytics() {
        resetChartQueue();
        const { isCompare, isCombined, v1, v2, primary } = eraContext();
        if (!primary) return;

        document.querySelectorAll(".kpi-headline, .window-card").forEach(card => {
          if (isNearViewport(card)) triggerSwapAnim(card);
        });

        const hasBothEras = (isCompare || isCombined) && !!getV1Slice();
        document.getElementById("map-v1-toggle-wrap").style.display = hasBothEras ? "inline-flex" : "none";
        document.getElementById("map-v2-toggle-wrap").style.display = hasBothEras ? "inline-flex" : "none";
        renderWindowStrip(primary, v1, v2, isCompare);

        enqueueOrRunChart("world-map", () => renderWorldMap(primary));
        renderGrowthCharts();

        renderReturnScatter(primary, v1, v2, isCompare);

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
          ], { barmode: "group", margin: { l: 16, r: 16, t: 24, b: 44 }, xaxis: { automargin: true }, yaxis: NO_AXIS }, false);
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
            margin: { l: 105, r: 96, t: 12, b: 12 },
            xaxis: NO_AXIS,
            yaxis: { dtick: 1, ...BAR_NAMES }
          }, !hasTiers);
        }

        if (isCompare && v1 && v2) {
          const ls1 = v1.lifespan_stats || { histogram: [] };
          const ls2 = v2.lifespan_stats || { histogram: [] };
          const labels = (ls2.histogram.length ? ls2.histogram : ls1.histogram).map(b => b.label);
          const m1 = new Map(ls1.histogram.map(b => [b.label, b.count]));
          const m2 = new Map(ls2.histogram.map(b => [b.label, b.count]));
          plotOrEmpty("chart-lifespan", [
            { x: labels, y: labels.map(l => m1.get(l) || 0), type: "bar", name: "V1", marker: { color: COLOR_V1 } },
            { x: labels, y: labels.map(l => m2.get(l) || 0), type: "bar", name: "V2", marker: { color: COLOR_V2 } }
          ], {
            barmode: "group",
            margin: { l: 46, r: 16, t: 22, b: 60 },
            xaxis: { automargin: true, tickangle: -30, showgrid: false },
            yaxis: GRID
          }, labels.length === 0);
        } else {
          const ls = primary.lifespan_stats || { histogram: [] };
          plotOrEmpty("chart-lifespan", [{
            x: ls.histogram.map(b => b.label),
            y: ls.histogram.map(b => b.count),
            text: ls.histogram.map(b => b.count ? fmtInt(b.count) : ""),
            textposition: "outside",
            cliponaxis: false,
            type: "bar",
            marker: { color: COLOR_V2 }
          }], {
            margin: { l: 16, r: 16, t: 24, b: 60 },
            xaxis: { automargin: true, tickangle: -30, showgrid: false },
            yaxis: NO_AXIS
          }, primary.stats.unique_users === 0);
        }

        const hourlyTraces = [];
        if (isCombined) {
          hourlyTraces.push({ x: primary.hourly_data.map(h => h.hour), y: primary.hourly_data.map(h => h.count), type: "bar", name: "All", marker: { color: COLOR_V2 } });
        } else {
          if (v1) hourlyTraces.push({ x: v1.hourly_data.map(h => h.hour), y: v1.hourly_data.map(h => h.count), type: "bar", name: "V1", marker: { color: COLOR_V1 } });
          if (v2) hourlyTraces.push({ x: v2.hourly_data.map(h => h.hour), y: v2.hourly_data.map(h => h.count), type: "bar", name: "V2", marker: { color: COLOR_V2 } });
        }
        plotOrEmpty("chart-hourly", hourlyTraces, {
          barmode: "group",
          xaxis: { dtick: 2, showgrid: false },
          yaxis: GRID
        }, primary.stats.total_pings === 0 && (!v1 || v1.stats.total_pings === 0));

        const weekTraces = [];
        if (isCombined) {
          weekTraces.push({ x: primary.weekday_data.map(w => w.day), y: primary.weekday_data.map(w => w.count), type: "bar", name: "All", marker: { color: COLOR_TOTAL_PINGS } });
        } else {
          if (v1) weekTraces.push({ x: v1.weekday_data.map(w => w.day), y: v1.weekday_data.map(w => w.count), type: "bar", name: "V1", marker: { color: COLOR_V1 } });
          if (v2) weekTraces.push({ x: v2.weekday_data.map(w => w.day), y: v2.weekday_data.map(w => w.count), type: "bar", name: "V2", marker: { color: COLOR_V2 } });
        }
        plotOrEmpty("chart-weekday", weekTraces, {
          barmode: "group",
          xaxis: { showgrid: false },
          yaxis: GRID
        }, primary.stats.total_pings === 0 && (!v1 || v1.stats.total_pings === 0));

        renderCountryChart();

        const slice = primary;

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
          margin: { l: 115, r: 54, t: 12, b: 12 },
          xaxis: NO_AXIS,
          yaxis: { dtick: 1, ...BAR_NAMES }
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
          margin: { l: 115, r: 54, t: 12, b: 12 },
          xaxis: NO_AXIS,
          yaxis: { dtick: 1, ...BAR_NAMES }
        }, byVerPings.length === 0);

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
          margin: { l: 16, r: 96, t: 12, b: 12 },
          xaxis: NO_AXIS,
          yaxis: { showticklabels: false }
        }, byOs.length === 0);

        const byArch = slice.by_arch || [];
        const byPy = slice.by_python_version || [];
        const combinedLabels = [
          ...byArch.map(a => a.arch),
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
          margin: { l: 80, r: 16, t: 12, b: 28 },
          xaxis: GRID,
          yaxis: { dtick: 1, ...BAR_NAMES }
        }, combinedLabels.length === 0, "No architecture or Python data.");

        const hw = slice.hardware || { users_with_specs: 0, ram_buckets: [], cpu_physical: [] };

        const cpuP = (hw.cpu_physical || []).slice().reverse();
        const cpuHeight = Math.max(270, cpuP.length * 20 + 38);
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
          margin: { l: 16, r: 16, t: TOOLBAR_HEIGHT + 26, b: 28 },
          xaxis: { showgrid: false },
          yaxis: NO_AXIS
        }, !hasRam, "No RAM data.");

        const cpuTotal = sumUsers(cpuP);
        plotOrEmpty("chart-cpu", [{
          y: cpuP.map(c => String(c.cores)),
          x: cpuP.map(c => c.users),
          text: cpuP.map(c => fmtCountShare(c.users, cpuTotal)),
          textposition: "outside",
          cliponaxis: false,
          type: "bar",
          orientation: "h",
          marker: { color: "#f59e0b" },
          customdata: cpuP.map(c => fmtShare(c.users, cpuTotal)),
          hovertemplate: "%{y} cores: %{x:,} users (%{customdata})<extra></extra>"
        }], {
          height: cpuHeight,
          margin: { l: 40, r: 96, t: TOOLBAR_HEIGHT, b: 12 },
          xaxis: NO_AXIS,
          yaxis: { type: "category", dtick: 1, ...BAR_NAMES }
        }, cpuP.length === 0, "No CPU core data.");

        flushChartQueue();
        syncTimeline();
      }

      // One day is not a trend: "Last 24 Hours" filters the map, but the time charts show the week around it.
      function inPeriod(rows) {
        const start = getWindowCutoffDate(getSlice(), currentPeriod === "24h" ? "7d" : currentPeriod);
        return start ? rows.filter(r => r.date >= start) : rows;
      }

      const inGap = (date, gaps) => gaps.some(g => date >= g.start && date <= g.end);
      const datesOf = rows => rows.map(r => r.date);
      const recorded = (rows, key, gaps) => rows.map(r => (inGap(r.date, gaps) ? null : r[key]));

      // Adds a dotted stretch wherever a line has nothing recorded, so the eye can follow it across an outage.
      function bridged(trace) {
        const x = [];
        const y = [];
        let last = -1;
        trace.y.forEach((value, i) => {
          if (value === null) return;
          if (last >= 0 && i - last > 1) {
            x.push(trace.x[last], trace.x[i], trace.x[i]);
            y.push(trace.y[last], value, null);
          }
          last = i;
        });
        if (!x.length) return [trace];
        const { type, mode, legendgroup, visible, line } = trace;
        return [trace, { type, mode, legendgroup, visible, x, y, showlegend: false, hoverinfo: "skip", opacity: 0.65, line: { color: line.color, width: 1.6, dash: "dot" } }];
      }

      function timeLayout() {
        const rows = inPeriod(getSlice().time_series || []);
        if (!rows.length) return {};
        const first = Date.parse(rows[0].date);
        const last = Date.parse(rows[rows.length - 1].date);
        const pad = Math.max(DAY_MS * 0.4, (last - first) * 0.004);
        // Anything thinner than this is a speck rather than a stretch of time.
        const wideEnough = g => Math.min(last, Date.parse(g.end)) - Math.max(first, Date.parse(g.start)) > (last - first) * 0.02;
        return {
          hovermode: "x unified",
          xaxis: {
            type: "date", range: [first - pad, last + pad], hoverformat: "%b %-d, %Y", ...GRID,
            showspikes: true, spikemode: "across", spikethickness: 1, spikedash: "solid", spikecolor: "rgba(255,255,255,0.4)"
          },
          yaxis: { rangemode: "tozero", hoverformat: ",.0f", ...GRID },
          legend: { ...LEGEND, itemdoubleclick: false },
          shapes: outagesInView().filter(wideEnough).map(g => ({
            type: "rect", layer: "below", xref: "x", yref: "paper", x0: g.start, x1: Date.parse(g.end) + DAY_MS, y0: 0, y1: 1,
            fillcolor: LOSS_SHADE, line: { width: 0 }
          }))
        };
      }

      // Hiding V1, V2 or Total in one growth chart hides it in all of them.
      function toggleSeries(e) {
        const name = e.data[e.curveNumber].legendgroup;
        if (!name) return true;
        if (!hiddenSeries.delete(name)) hiddenSeries.add(name);
        renderGrowthCharts();
        return false;
      }

      function renderGrowthCharts() {
        const { isCompare, isCombined, v1, v2, primary } = eraContext();
        const zoomed = currentPeriod !== "all";
        document.getElementById("title-cum-users").textContent = zoomed ? "Users Added" : "Total Users";
        document.getElementById("title-cum-pings").textContent = zoomed ? "Sessions Added" : "Total Sessions";
        const series = name => ({ name, legendgroup: name, visible: hiddenSeries.has(name) ? "legendonly" : true });

        const layers = [];
        if (v1) layers.push({ name: "V1", slice: v1, rows: inPeriod(v1.time_series), color: COLOR_V1, fill: "rgba(79,134,224,0.18)", dot: "rgba(79,134,224,0.55)", width: 2.3 });
        if (v2) layers.push({ name: "V2", slice: v2, rows: inPeriod(v2.time_series), color: COLOR_V2, fill: "rgba(34,211,238,0.18)", dot: "rgba(34,211,238,0.52)", width: 2.6 });
        const total = isCombined ? inPeriod(primary.time_series) : [];

        const line = trace => bridged({ type: "scatter", mode: "lines", ...trace });

        const cumulative = (key, dayKey, totalColor) => {
          // Zoomed in, running totals restart from zero so their right-hand end equals the number on the period card.
          const gained = (rows, gaps) => {
            const base = zoomed && rows.length ? rows[0][key] - rows[0][dayKey] : 0;
            return recorded(rows, key, gaps).map((value, i) => (value === null && i > 0 ? null : rows[i][key] - base));
          };
          const traces = layers.filter(l => l.rows.length).flatMap(l => line({
            ...series(l.name), x: datesOf(l.rows), y: gained(l.rows, l.slice.gaps),
            fill: "tozeroy", fillcolor: l.fill, line: { color: l.color, width: l.width }
          }));
          if (total.length) traces.push(...line({
            ...series("Total"), x: datesOf(total), y: gained(total, outagesInView()), line: { color: totalColor, width: 2.8 }
          }));
          return traces;
        };

        const dotSize = inPeriod(getSlice().time_series || []).length <= 31 ? 6 : 3;
        const daily = (key, avgKey, totalColor) => {
          const traces = layers.filter(l => l.rows.length).flatMap(l => [
            {
              ...series(l.name), showlegend: false, x: datesOf(l.rows), y: recorded(l.rows, key, l.slice.gaps), type: "scatter", mode: "markers",
              marker: { size: dotSize, color: l.dot }, hovertemplate: `${l.name}: %{y:,}<extra></extra>`
            },
            ...line({
              ...series(l.name), x: datesOf(l.rows), y: recorded(l.rows, avgKey, l.slice.gaps),
              line: { color: l.color, width: l.width }, hovertemplate: `${l.name} 30d avg: %{y:,.0f}<extra></extra>`
            })
          ]);
          if (total.length) traces.push(...line({
            ...series("Total"), x: datesOf(total), y: recorded(total, avgKey, outagesInView()),
            line: { color: totalColor, width: 2.4 }, hovertemplate: "Total 30d avg: %{y:,.0f}<extra></extra>"
          }));
          return traces;
        };

        // One dataset on its own: daily dots, both averages, and how widely the days spread around them.
        const rolling = (key, stem, color) => {
          const rows = inPeriod(primary.time_series || []);
          if (!rows.length) return [];
          const x = datesOf(rows);
          const col = k => recorded(rows, k, primary.gaps);
          const spread = (days, fillcolor) => {
            const avg = col(`avg_${days}d_${stem}`);
            const sd = col(`sd_${days}d_${stem}`);
            const outline = { x: [], y: [] };
            let run = [];
            // Each stretch between outages is its own closed shape: along the top, then back along the bottom.
            const close = () => {
              const back = run.slice().reverse();
              outline.x.push(...run.map(i => x[i]), ...back.map(i => x[i]), x[0]);
              outline.y.push(...run.map(i => avg[i] + sd[i]), ...back.map(i => Math.max(0, avg[i] - sd[i])), null);
              run = [];
            };
            avg.forEach((value, i) => { if (value !== null) run.push(i); else if (run.length) close(); });
            if (run.length) close();
            return { ...series(`${days}d ±1 SD`), ...outline, type: "scatter", mode: "lines", fill: "toself", fillcolor, line: { width: 0 }, hoverinfo: "skip" };
          };
          return [
            spread(30, "rgba(167, 139, 250, 0.22)"),
            spread(7, v1 ? "rgba(185, 205, 245, 0.2)" : "rgba(251, 191, 36, 0.26)"),
            { ...series("Daily"), x, y: col(key), type: "scatter", mode: "markers", marker: { size: 2.5, color: "rgba(226, 232, 240, 0.35)" } },
            ...line({ ...series("7d Avg"), x, y: col(`avg_7d_${stem}`), line: { color: v1 ? "#b9cdf5" : "#fbbf24", width: 1.4 } }),
            ...line({ ...series("30d Avg"), x, y: col(`avg_30d_${stem}`), line: { color, width: 2.8 } })
          ];
        };
        const oneEra = !isCompare && !isCombined;

        const cumUsers = cumulative("cumulative_users", "new_users", COLOR_TOTAL_USERS);
        const newUsers = oneEra ? rolling("new_users", "new_users", v1 ? COLOR_V1 : COLOR_V2) : daily("new_users", "avg_30d_new_users", COLOR_TOTAL_USERS);
        const cumPings = cumulative("cumulative_pings", "daily_pings", COLOR_TOTAL_PINGS);
        const dailyPings = oneEra ? rolling("daily_pings", "pings", v1 ? COLOR_V1 : COLOR_V2) : daily("daily_pings", "avg_30d_pings", COLOR_TOTAL_PINGS);
        plotOrEmpty("chart-cum-users", cumUsers, { ...timeLayout(), showlegend: !oneEra }, cumUsers.length === 0);
        plotOrEmpty("chart-new-users", newUsers, timeLayout(), newUsers.length === 0);
        plotOrEmpty("chart-cum-pings", cumPings, { ...timeLayout(), showlegend: !oneEra }, cumPings.length === 0);
        plotOrEmpty("chart-daily-pings", dailyPings, timeLayout(), dailyPings.length === 0);

        const versions = versionsByRelease(getSlice());
        const vts = getSlice().version_time_series || { dates: [], series: {} };
        const kept = new Set(datesOf(inPeriod(vts.dates.map(date => ({ date })))));
        const from = vts.dates.findIndex(d => kept.has(d));
        // Logging comes back partway through a day, so the first day after an outage is too low to average.
        const lostIn = gaps => {
          const out = vts.dates.map(d => inGap(d, gaps));
          return out.map((lost, i) => lost || !!out[i - 1]);
        };
        const dates = vts.dates.slice(from);
        const traces = [];
        if (from >= 0 && versions.length) {
          for (const v of versions) {
            const isV1 = v.name.startsWith("v1");
            const smooth = smoothSeries(vts.series[v.name], 7, lostIn((isV1 ? v1 : v2).gaps)).slice(from);
            traces.push({
              x: dates, y: smooth.map(n => n || 0), type: "scatter", mode: "lines", stackgroup: "versions", name: v.name,
              line: { width: 0.8, color: "#1c1c28" }, fillcolor: v.color, hoverinfo: "none"
            });
            if (isV1) traces.push(...line({ x: dates, y: smooth, line: { color: v.color } }).slice(1));
          }
        }
        plotOrEmpty("chart-version-time", traces, { ...timeLayout(), hovermode: "x", hoverdistance: -1 }, traces.length === 0);
      }

      // Plotly's own hover box always lists every version. This one leaves out those nobody ran that day.
      function showVersions(e) {
        const tip = document.getElementById("version-tip");
        const rows = e.points
          .map(p => ({ order: p.curveNumber, name: p.data.name, color: p.data.fillcolor, sessions: Math.round(p.data.y[p.pointIndex]) }))
          .filter(r => r.sessions > 0)
          .sort((a, b) => b.order - a.order);
        if (!rows.length) return hideVersions();
        tip.innerHTML = `<b>${dayFmt.format(Date.parse(e.points[0].x))}</b>`
          + rows.map(r => `<div><i style="background:${r.color}"></i>${r.name}<b>${fmtInt(r.sessions)}</b></div>`).join("");
        const card = tip.parentElement.getBoundingClientRect();
        const x = e.event.clientX - card.left;
        tip.style.left = `${x > card.width / 2 ? x - tip.offsetWidth - 14 : x + 14}px`;
        tip.style.top = `${Math.max(8, Math.min(card.height - tip.offsetHeight - 8, e.event.clientY - card.top - tip.offsetHeight / 2))}px`;
        tip.style.visibility = "visible";
      }

      function hideVersions() {
        document.getElementById("version-tip").style.visibility = "hidden";
      }

      function versionsByRelease(slice) {
        const vts = (slice && slice.version_time_series) || { dates: [], versions: [], series: {} };
        const seen = vts.versions
          .map(name => ({ name, first: vts.dates[(vts.series[name] || []).findIndex(n => n > 0)] || "" }))
          .filter(v => v.first)
          .sort((a, b) => (a.first < b.first ? -1 : a.first > b.first ? 1 : 0));
        const v2 = seen.filter(v => !v.name.startsWith("v1"));
        v2.forEach((v, i) => { v.color = V2_VERSION_RAMP[Math.max(0, V2_VERSION_RAMP.length - v2.length + i)]; });
        seen.filter(v => v.name.startsWith("v1")).forEach(v => { v.color = COLOR_V1; });
        return seen;
      }

      const scrub = document.getElementById("scrub");

      function countUpTo(list, date, dateOf = x => x) {
        let lo = 0;
        let hi = list.length;
        while (lo < hi) {
          const mid = (lo + hi) >> 1;
          if (dateOf(list[mid]) <= date) lo = mid + 1; else hi = mid;
        }
        return lo;
      }

      // Map points come sorted by date, so the first point of each country is the day it was first seen.
      function countryStats(era = currentEra) {
        const key = `${era}::${currentVer}::${currentApp}`;
        if (!countryCache[key]) {
          const stats = new Map();
          for (const p of getMapPoints(currentVer, currentApp, era)) {
            if (!stats.has(p.country)) stats.set(p.country, { users: 0, sessions: 0, first: p._firstMs });
            stats.get(p.country).users += 1;
            stats.get(p.country).sessions += p.count;
          }
          countryCache[key] = stats;
        }
        return countryCache[key];
      }

      // Gives every slice plain rows for the timeline, by day and, where the data has them, by hour.
      function prepareRows() {
        for (const s of [DATA.v1_slice, ...Object.values(DATA.slices), ...Object.values(DATA.combined_slices || {})].filter(Boolean)) {
          s.days = s.time_series.map(r => ({ ms: Date.parse(r.date), date: r.date, sessions: r.daily_pings, newUsers: r.new_users, users: r.cumulative_users, pings: r.cumulative_pings }));
          s.hours = (s.hourly_series || []).map(r => ({ ms: Date.parse(r.hour), sessions: r.pings, newUsers: r.new_users }));
          let users = s.stats.unique_users;
          let pings = s.stats.total_pings;
          for (const r of s.hours.slice().reverse()) {
            Object.assign(r, { users, pings });
            users -= r.newUsers;
            pings -= r.sessions;
          }
        }
      }

      function rowsOf(slice) {
        return timeline.stepMs === HOUR_MS && slice.hours.length ? slice.hours : slice.days;
      }

      function rowAt(rows, ms) {
        const n = countUpTo(rows, ms, r => r.ms);
        return n > 0 ? rows[n - 1] : null;
      }

      function renderKpis() {
        const { isCompare, v1, v2, primary } = eraContext();
        const text = (id, value) => { document.getElementById(id).innerHTML = value; };
        const slices = isCompare && v1 && v2 ? [v1, v2] : [primary];
        const each = fn => eraPair(slices.map(s => fn(s.stats)));
        const big = slices.length > 1 ? fmtCompact : fmtInt;
        text("stat-unique-users", each(s => big(s.unique_users)));
        text("stat-total-pings", each(s => big(s.total_pings)));
        text("stat-countries", each(s => fmtInt(s.countries || 0)));
        text("stat-repeat-rate", each(s => `${s.repeat_rate.toFixed(1)}%`));
        text("stat-mean-val", each(s => s.mean_per_user.toFixed(2)));
        text("stat-sd-inline", slices.length > 1 ? "" : `± ${(primary.stats.sd_per_user || 0).toFixed(1)}`);
        text("stat-pop-mean", each(s => s.mean_per_user.toFixed(2)));
        text("stat-sd-val", each(s => (s.sd_per_user || 0).toFixed(1)));
        text("stat-max-val", each(s => fmtInt(s.max_per_user || 0)));
      }

      function renderKpisAt(until) {
        const { isCompare, v1, v2, primary } = eraContext();
        const split = isCompare && v1 && v2;
        const slices = split ? [["v1", v1], ["v2", v2]] : [[currentEra, primary]];
        const big = split ? fmtCompact : fmtInt;
        const text = (id, fn) => { document.getElementById(id).innerHTML = eraPair(slices.map(([era, s]) => fn(rowAt(rowsOf(s), until), era))); };
        text("stat-unique-users", r => big(r ? r.users : 0));
        text("stat-total-pings", r => big(r ? r.pings : 0));
        text("stat-mean-val", r => (r && r.users ? r.pings / r.users : 0).toFixed(2));
        text("stat-countries", (_, era) => fmtInt(Array.from(countryStats(era).values()).filter(c => c.first <= until).length));
        document.getElementById("stat-sd-inline").textContent = "";
      }

      // A version's outages are marked wherever that version is shown, even where the other was still recording.
      function outagesInView() {
        const { v1, v2 } = eraContext();
        return [v1, v2].filter(Boolean).flatMap(s => s.gaps);
      }

      // Outages as pixel ranges, leaving out any too thin to see.
      function lossSpans(gaps, xOf, width) {
        return gaps.map(g => ({
          from: Math.max(0, xOf(Date.parse(g.start))),
          to: Math.min(width, xOf(Date.parse(g.end) + DAY_MS)),
          label: `Data loss, ${shortDayFmt.format(Date.parse(g.start))} to ${shortDayFmt.format(Date.parse(g.end))}`
        })).filter(s => s.to - s.from >= 10);
      }

      function lossDots(spans, width) {
        return spans.map(s => {
          const middle = (s.from + s.to) / 2;
          return `<span class="info-dot loss-dot${middle > width / 2 ? " to-left" : ""}" style="left:${middle.toFixed(1)}px" tabindex="0" role="note" aria-label="${s.label}">i</span>`;
        }).join("");
      }

      function markLosses(el) {
        const { xaxis, yaxis } = el._fullLayout || {};
        if (!xaxis || !yaxis) return;
        let layer = el.parentElement.querySelector(".loss-layer");
        if (!layer) {
          layer = document.createElement("div");
          layer.className = "loss-layer";
          el.after(layer);
        }
        layer.style.left = `${el.offsetLeft + xaxis._offset}px`;
        layer.style.top = `${el.offsetTop + yaxis._offset}px`;
        layer.style.width = `${xaxis._length}px`;
        layer.style.height = `${yaxis._length}px`;
        layer.innerHTML = lossDots(lossSpans(outagesInView(), ms => xaxis.d2p(ms), xaxis._length), xaxis._length);
      }

      function dateTicks(startMs, endMs, maxTicks) {
        const days = (endMs - startMs) / DAY_MS;
        const start = new Date(startMs);
        const ticks = [];
        if (days < 2) {
          const step = [1, 3, 6].find(h => days * 24 / h <= maxTicks) || 12;
          for (let ms = Math.ceil(startMs / (step * HOUR_MS)) * step * HOUR_MS; ms <= endMs; ms += step * HOUR_MS) ticks.push([ms, hourFmt.format(ms)]);
        } else if (days > 550) {
          for (let y = start.getUTCFullYear() + 1; Date.UTC(y, 0, 1) <= endMs; y++) ticks.push([Date.UTC(y, 0, 1), String(y)]);
        } else if (days > 45) {
          const step = Math.ceil(days / 30.4 / maxTicks);
          for (let m = start.getUTCMonth() + 1; Date.UTC(start.getUTCFullYear(), m, 1) <= endMs; m += step) {
            const ms = Date.UTC(start.getUTCFullYear(), m, 1);
            ticks.push([ms, monthFmt.format(ms)]);
          }
        } else {
          const step = Math.max(1, Math.ceil(days / maxTicks));
          for (let ms = startMs; ms <= endMs; ms += step * DAY_MS) ticks.push([ms, shortDayFmt.format(ms)]);
        }
        return ticks;
      }

      // Weeks are counted back from the newest day, so the last bar is always a full week.
      function makeBars(size) {
        const { v1, v2 } = eraContext();
        const rows = timeline.rows;
        const end = rows[rows.length - 1].ms + timeline.stepMs;
        const groupOf = {
          hour: ms => ms,
          day: ms => Math.floor(ms / DAY_MS),
          week: ms => Math.floor((end - 1 - ms) / (7 * DAY_MS)),
          month: ms => new Date(ms).toISOString().slice(0, 7)
        }[size];
        const bars = [];
        const barAt = new Map();
        for (const r of rows) {
          const group = groupOf(r.ms);
          let bar = bars[bars.length - 1];
          if (!bar || bar.group !== group) bars.push(bar = { size, group, from: r.ms, sessions: [0, 0], newUsers: 0 });
          bar.to = r.ms + timeline.stepMs;
          bar.newUsers += r.newUsers;
          barAt.set(r.ms, bar);
        }
        [v1, v2].forEach((slice, era) => {
          for (const r of slice ? rowsOf(slice) : []) if (barAt.has(r.ms)) barAt.get(r.ms).sessions[era] += r.sessions;
        });
        return bars;
      }

      function barTitle(bar) {
        const next = new Date(bar.to);
        const wholeMonth = new Date(bar.from).getUTCDate() === 1 && next.getUTCDate() === 1;
        if (bar.size === "hour") return `${dayHourFmt.format(bar.from)} UTC`;
        if (bar.size === "month" && wholeMonth) return monthYearFmt.format(bar.from);
        if (bar.to - bar.from <= DAY_MS) return weekdayFmt.format(bar.from);
        return `${shortDayFmt.format(bar.from)} to ${dayFmt.format(bar.to - HOUR_MS)}`;
      }

      // Offers only sizes this data has and this screen has room for, and falls back to the coarsest.
      function chooseBarSize(plotW) {
        const choice = BAR_SIZES[currentPeriod];
        const barMs = { hour: HOUR_MS, day: DAY_MS, week: 7 * DAY_MS, month: 30 * DAY_MS };
        const spanMs = timeline.rows.length * timeline.stepMs;
        const fits = choice.options.filter(o => barMs[o] >= timeline.stepMs && (plotW * barMs[o]) / spanMs >= 2);
        const options = fits.length ? fits : ["day"];
        const size = options.includes(choice.size) ? choice.size : options[options.length - 1];
        const select = document.getElementById("bar-size");
        select.innerHTML = options.map(o => `<option value="${o}"${o === size ? " selected" : ""}>${BAR_SIZE_NAMES[o]}</option>`).join("");
        select.disabled = options.length < 2;
        return size;
      }

      function drawTrack() {
        const n = timeline.rows.length;
        hideBar();
        if (!n) return;
        // The slider thumb is 20px wide, so its centre travels from 10px to w - 10px.
        const inset = 10;
        // Filling the size menu can change how much room is left for the bars, so it has to come before measuring them.
        const size = chooseBarSize(document.getElementById("track").clientWidth - inset * 2);
        const { ctx, w } = prepareCanvas("track-canvas");
        const plotW = w - inset * 2;
        const plotH = 44;
        const startMs = timeline.rows[0].ms;
        const xFor = ms => inset + ((ms - startMs) / (n * timeline.stepMs)) * plotW;

        const losses = timeline.losses = lossSpans(getSlice().gaps, xFor, w - inset);
        ctx.fillStyle = LOSS_SHADE;
        for (const s of losses) ctx.fillRect(s.from, 0, s.to - s.from, plotH);
        document.getElementById("track-loss").innerHTML = lossDots(losses, w);

        timeline.bars = makeBars(size);
        const peak = Math.max(1, ...timeline.bars.map(b => b.sessions[0] + b.sessions[1]));
        for (const bar of timeline.bars) {
          bar.x = xFor(bar.from);
          let end = xFor(bar.to);
          // A bar that runs into an outage stops where the data does.
          for (const s of losses) {
            if (s.from > bar.x && s.from < end) end = s.from;
            else if (s.from <= bar.x && s.to > bar.x) bar.x = Math.min(s.to, end);
          }
          bar.w = end - bar.x;
          let y = plotH;
          bar.sessions.forEach((value, era) => {
            if (!value) return;
            const barH = Math.max(1, (value / peak) * (plotH - 2));
            ctx.fillStyle = era === 0 ? COLOR_V1 : COLOR_V2;
            ctx.fillRect(bar.x, y - barH, Math.max(1, bar.w - (bar.w >= 8 ? 2 : bar.w >= 3 ? 1 : 0)), barH);
            y -= barH;
          });
        }

        ctx.font = "11px -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif";
        ctx.textBaseline = "alphabetic";
        ctx.strokeStyle = "rgba(255,255,255,0.18)";
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(inset, plotH + 0.5);
        ctx.lineTo(w - inset, plotH + 0.5);
        ctx.stroke();
        ctx.fillStyle = "#94a3b8";
        let clearOf = -Infinity;
        for (const [ms, label] of dateTicks(startMs, startMs + (n - 1) * timeline.stepMs, Math.floor(plotW / 64))) {
          const x = xFor(ms);
          const half = ctx.measureText(label).width / 2;
          const cx = Math.max(half, Math.min(w - half, x));
          if (cx - half < clearOf + 8) continue;
          ctx.fillRect(Math.round(x), plotH, 1, 4);
          ctx.textAlign = "center";
          ctx.fillText(label, cx, plotH + 16);
          clearOf = cx + half;
        }

      }

      function showBar(e) {
        const track = document.getElementById("track");
        const x = Math.max(10, Math.min(track.clientWidth - 10.01, e.clientX - track.getBoundingClientRect().left));
        const loss = timeline.losses.find(s => x >= s.from && x < s.to);
        const bar = timeline.bars.find(b => x >= b.x && x < b.x + b.w);
        if (!loss && !bar) return hideBar();
        const tip = document.getElementById("track-tip");
        const hover = document.getElementById("track-hover");
        if (loss) {
          tip.innerHTML = `<b>${loss.label}</b>`;
        } else {
          const [a, b] = bar.sessions;
          const split = a && b ? ` (${eraPair([fmtInt(a), fmtInt(b)])})` : "";
          tip.innerHTML = `<b>${barTitle(bar)}</b><br><b>${fmtInt(a + b)}</b> session${a + b === 1 ? "" : "s"}${split}<br><b>${fmtInt(bar.newUsers)}</b> new user${bar.newUsers === 1 ? "" : "s"}`;
          hover.style.left = `${bar.x}px`;
          hover.style.width = `${Math.max(2, bar.w)}px`;
        }
        const middle = loss ? (loss.from + loss.to) / 2 : bar.x + bar.w / 2;
        tip.style.left = `${Math.max(0, Math.min(track.clientWidth - tip.offsetWidth, middle - tip.offsetWidth / 2))}px`;
        tip.style.visibility = "visible";
        hover.style.visibility = loss ? "hidden" : "visible";
      }

      function hideBar() {
        for (const id of ["track-tip", "track-hover"]) document.getElementById(id).style.visibility = "hidden";
      }

      function playheadRow() {
        return timeline.rows[timeline.pos === null ? timeline.rows.length - 1 : Math.floor(timeline.pos)];
      }

      // The last moment the playhead's row covers, so a day counts everyone who arrived during it.
      function playheadEnd() {
        return timeline.pos === null || !playheadRow() ? null : playheadRow().ms + timeline.stepMs - 1;
      }

      function rowsPerSecond() {
        const n = timeline.rows.length;
        const seconds = Math.min(20, Math.max(8, n / 40));
        return (n / seconds) * Number(document.getElementById("anim-speed").value || 1);
      }

      const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

      function renderPlayhead(now) {
        const row = playheadRow();
        const live = timeline.pos === null;
        const last = timeline.rows.length - 1;
        const shell = document.querySelector(".container");
        shell.classList.toggle("is-replaying", !live);
        shell.classList.toggle("is-playing", timeline.playing);
        document.getElementById("play-btn").setAttribute("aria-label", timeline.playing ? "Pause" : "Play growth");
        document.getElementById("today-btn").disabled = live;
        const dateEl = document.getElementById("play-date");
        if (!row) {
          dateEl.textContent = "--";
          return;
        }
        const pos = live ? last : timeline.pos;
        const ms = timeline.rows[0].ms + pos * timeline.stepMs;
        dateEl.textContent = (timeline.stepMs === HOUR_MS ? dayHourFmt : dayFmt).format(ms);
        scrub.value = String(pos);
        if (!timeline.playing) scrub.setAttribute("aria-valuetext", dateEl.textContent);
        document.getElementById("track-future").style.transform = `translateX(${last ? (pos / last) * 100 : 100}%)`;

        const until = playheadEnd();
        if (live) renderKpis(); else renderKpisAt(until);

        const count = live ? null : countUpTo(mapPts, until, p => p._firstMs);
        if (worldMarkerLayer) worldMarkerLayer.reveal(count);
        if (worldHeatLayer) worldHeatLayer.reveal(count, timeline.playing ? now : undefined);
        if (worldPulseLayer) {
          if (timeline.playing && !reducedMotion.matches) worldPulseLayer.show(mapPts, count, ms, 0.5 * rowsPerSecond() * timeline.stepMs);
          else worldPulseLayer.clear();
        }
      }

      function syncTimeline() {
        const heldUntil = playheadEnd();
        const { days, hours } = getSlice();
        stopTicking();
        const recentHours = currentPeriod === "24h" ? hours.slice(-24) : currentPeriod === "7d" ? hours : [];
        timeline.stepMs = recentHours.length ? HOUR_MS : DAY_MS;
        timeline.rows = recentHours.length ? recentHours : inPeriod(days);
        const last = Math.max(0, timeline.rows.length - 1);
        const held = heldUntil === null ? -1 : countUpTo(timeline.rows, heldUntil, r => r.ms) - 1;
        timeline.pos = held >= 0 && held < last ? held : null;
        scrub.max = String(last);
        drawTrack();
        renderPlayhead();
      }

      function stopTicking() {
        timeline.playing = false;
        if (timeline.raf !== null) cancelAnimationFrame(timeline.raf);
        timeline.raf = null;
        scrub.step = "1";
        if (timeline.pos !== null) timeline.pos = Math.floor(timeline.pos);
      }

      function movePlayhead(pos) {
        stopTicking();
        timeline.pos = pos === null || pos >= timeline.rows.length - 1 ? null : pos;
        renderPlayhead();
      }

      function togglePlayback() {
        if (timeline.playing) {
          movePlayhead(timeline.pos);
          return;
        }
        if (timeline.rows.length < 2) return;
        if (timeline.pos === null) timeline.pos = 0;
        timeline.playing = true;
        timeline.lastTick = performance.now();
        scrub.step = "any";
        timeline.raf = requestAnimationFrame(tick);
      }

      function tick(now) {
        if (!timeline.playing) return;
        // A tab coming back from the background delivers one huge frame, so cap it to carry on rather than jump.
        timeline.pos += Math.min(0.1, (now - timeline.lastTick) / 1000) * rowsPerSecond();
        timeline.lastTick = now;
        if (timeline.pos >= timeline.rows.length - 1) {
          if (document.getElementById("loop-btn").getAttribute("aria-pressed") !== "true") {
            movePlayhead(null);
            return;
          }
          timeline.pos = 0;
        }
        renderPlayhead(now);
        timeline.raf = requestAnimationFrame(tick);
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
          margin: { l: 58, r: 16, t: 12, b: 48 },
          xaxis: { title: "Sessions per User", type: axisType, gridcolor: "rgba(255,255,255,0.06)" },
          yaxis: { title: "Users", type: axisType, gridcolor: "rgba(255,255,255,0.06)" }
        }, scatterTraces.length === 0, "No returning users.");
      }

      // Searching always looks through every country, so the button only matters for the plain list.
      function topCountries(list, query) {
        const more = document.getElementById("country-more");
        more.hidden = !!query || list.length <= TOP_COUNTRIES;
        more.textContent = showAllCountries ? `Show top ${TOP_COUNTRIES}` : `Show all ${fmtInt(list.length)}`;
        more.setAttribute("aria-expanded", String(showAllCountries));
        return query || showAllCountries ? list : list.slice(0, TOP_COUNTRIES);
      }

      function renderCountryChart() {
        const { isCompare, v1, v2 } = eraContext();
        const eras = isCompare && v1 && v2 ? ["v1", "v2"] : [currentEra];
        const all = countryStats();
        const byDate = countrySort === "newest" || countrySort === "oldest";
        const el = document.getElementById("chart-by-country");
        const narrow = el.clientWidth < 560;
        const measures = narrow ? [countrySort === "sessions" ? "sessions" : "users"] : ["users", "sessions"];

        const age = name => all.get(name).first * (countrySort === "newest" ? -1 : 1);
        const size = name => -all.get(name)[byDate ? "users" : countrySort];
        const query = document.getElementById("country-search").value.trim().toLowerCase();
        const names = Array.from(all.keys())
          .filter(name => name.toLowerCase().includes(query))
          .sort((a, b) => (byDate ? age(a) - age(b) : 0) || size(a) - size(b));
        const shown = topCountries(names, query).slice().reverse();
        const label = name => (byDate ? `${name}${narrow ? "<br>" : "  "}<span style="color:#94a3b8">${dayFmt.format(all.get(name).first)}</span>` : name);

        const traces = eras.flatMap(era => measures.map((measure, i) => {
          const stats = countryStats(era);
          const total = Array.from(stats.values()).reduce((sum, c) => sum + c[measure], 0);
          const counts = shown.map(name => (stats.has(name) ? stats.get(name)[measure] : 0));
          return {
            type: "bar", orientation: "h", xaxis: i ? "x2" : "x",
            marker: { color: isCompare ? (era === "v1" ? COLOR_V1 : COLOR_V2) : COUNTRY_COLORS[measure] },
            y: shown, x: counts,
            text: counts.map(n => (!n ? "" : byDate ? fmtInt(n) : fmtCountShare(n, total))),
            textposition: "outside", cliponaxis: false, constraintext: "none", textfont: { size: eras.length > 1 ? 10 : 12 },
            customdata: shown.map((name, k) => [name, fmtShare(counts[k], total)]),
            hovertemplate: `${isCompare ? `${era.toUpperCase()} ` : ""}%{customdata[0]}: %{x:,} ${measure} (%{customdata[1]})<extra></extra>`
          };
        }));

        const height = Math.max(260, shown.length * (byDate && narrow ? 38 : eras.length > 1 ? 28 : 24) + 48);
        el.style.minHeight = `${height}px`;
        plotOrEmpty("chart-by-country", traces, {
          barmode: "group",
          showlegend: false,
          height,
          margin: { l: 140, r: 96, t: TOOLBAR_HEIGHT + 6, b: 12 },
          xaxis: { ...NO_AXIS, domain: narrow ? [0, 1] : [0, 0.42] },
          xaxis2: { ...NO_AXIS, domain: [0.58, 1], anchor: "y" },
          yaxis: { tickvals: shown, ticktext: shown.map(label), ...BAR_NAMES },
          annotations: measures.map((measure, i) => ({
            text: measure === "users" ? "Users" : "Sessions", showarrow: false, font: { size: 12, color: "#94a3b8" },
            xref: i ? "x2 domain" : "x domain", x: 0, xanchor: "left", yref: "paper", y: 1, yanchor: "bottom"
          }))
        }, shown.length === 0, query ? `No countries matching "${query}".` : "No geographic data.");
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
        const fitZoom = Math.round(Math.log2(Math.max(1, el.clientWidth) / 256) * 2) / 2;
        const map = window.L.map(el, {
          center: [20, 10],
          zoom: Math.max(0.5, Math.min(2, fitZoom)),
          minZoom: 0.5,
          maxZoom: 12,
          zoomSnap: 0.5,
          worldCopyJump: true,
          preferCanvas: true,
          scrollWheelZoom: false
        });
        map.attributionControl.setPrefix(false);
        // The map spans the page, so it may only take the wheel after a click. Otherwise it traps anyone scrolling past.
        map.on("click", () => map.scrollWheelZoom.enable());
        map.on("mouseout", () => map.scrollWheelZoom.disable());
        const tileLayer = setBasemap(map, null, basemapStyle || "dark");
        return { map, tileLayer };
      }

      function renderWorldMap(slice) {
        const allPts = getMapPoints();
        const isCompare = (currentEra === "compare" || currentEra === "combined") && !!getV1Slice();
        const showV1 = !isCompare || document.getElementById("map-show-v1").checked;
        const showV2 = !isCompare || document.getElementById("map-show-v2").checked;
        const cutoff = getWindowCutoffDate(slice, currentPeriod);
        const pts = allPts.filter(p => {
          if (p.era === "v1" ? !showV1 : !showV2) return false;
          if (cutoff) {
            const seenDate = p.last_date || p.first_date || "";
            if (seenDate < cutoff) return false;
          }
          return true;
        });

        mapPts = pts;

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
            worldPulseLayer = createPulseOverlay(worldMap);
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
        const heatOpacity = Number(document.getElementById("map-heat-opacity").value);

        const count = timeline.pos === null ? null : countUpTo(pts, playheadEnd(), p => p._firstMs);
        const heatKey = `${isCompare ? "dual" : currentEra}:${currentVer}:${currentApp}:${currentPeriod}:${showV1}:${showV2}:${colormap}:${showHeat}`;
        if (worldHeatLayer) {
          worldHeatLayer.setData(pts, { visible: showHeat, colormap, opacity: heatOpacity, key: heatKey, count });
        }
        if (worldMarkerLayer) {
          worldMarkerLayer.setData(pts, {
            visible: showMarkers,
            onHeat: showHeat,
            scaleByCount,
            count,
            animate: true
          });
        }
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

      // Each day is the average of the week up to it. After an outage the first days share their first full week,
      // so the line restarts at a typical level instead of on one odd day.
      function smoothSeries(values, windowSize, lost) {
        let start = 0;
        return values.map((_, i) => {
          if (lost[i]) {
            start = i + 1;
            return null;
          }
          const firstWeekEnd = Math.min(values.length, start + windowSize);
          const week = values.slice(Math.max(start, i - windowSize + 1), Math.max(i + 1, firstWeekEnd));
          return week.reduce((sum, n) => sum + n, 0) / week.length;
        });
      }

      function onFilterChanged() {
        updateBadges();
        renderAnalytics();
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

        document.getElementById("map-basemap").addEventListener("change", e => {
          if (worldMap) worldTileLayer = setBasemap(worldMap, worldTileLayer, e.target.value);
        });
        for (const id of ["map-show-heat", "map-show-markers", "map-scale-markers", "map-show-v1", "map-show-v2", "map-colormap", "map-heat-opacity"]) {
          const el = document.getElementById(id);
          if (el) el.addEventListener(el.type === "range" ? "input" : "change", () => {
            const slice = getSlice();
            if (slice) renderWorldMap(slice);
            renderPlayhead();
          });
        }
        document.getElementById("country-search").addEventListener("input", renderCountryChart);
        document.querySelectorAll("#country-sort .seg-btn").forEach(btn => {
          btn.addEventListener("click", () => {
            document.querySelectorAll("#country-sort .seg-btn").forEach(b => b.classList.toggle("active", b === btn));
            countrySort = btn.dataset.sort;
            renderCountryChart();
          });
        });
        document.getElementById("country-more").addEventListener("click", () => {
          showAllCountries = !showAllCountries;
          renderCountryChart();
        });
        document.querySelectorAll("#window-strip .window-card").forEach(btn => {
          btn.addEventListener("click", () => {
            const period = btn.dataset.window || "all";
            if (currentPeriod === period) return;
            document.querySelectorAll("#window-strip .window-card").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            currentPeriod = period;
            const slice = getSlice();
            if (!slice) return;
            renderWorldMap(slice);
            renderGrowthCharts();
            syncTimeline();
          });
        });

        document.querySelectorAll("#return-scale-toggle .seg-btn").forEach(btn => {
          btn.addEventListener("click", () => {
            if (currentReturnScale === btn.dataset.scale) return;
            document.querySelectorAll("#return-scale-toggle .seg-btn").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            currentReturnScale = btn.dataset.scale;
            const { primary, v1, v2, isCompare } = eraContext();
            renderReturnScatter(primary, v1, v2, isCompare);
          });
        });
        document.querySelectorAll("[data-scroll-target]").forEach(btn => {
          btn.addEventListener("click", () => {
            const target = document.getElementById(btn.dataset.scrollTarget);
            if (!target) return;
            const card = target.closest(".chart-card") || target;
            const toolbar = document.querySelector(".toolbar");
            const toolbarH = pinnedHeader.matches ? toolbar.getBoundingClientRect().height : 0;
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
        document.getElementById("today-btn").addEventListener("click", () => movePlayhead(null));
        scrub.addEventListener("input", () => movePlayhead(Number(scrub.value)));
        document.getElementById("track").addEventListener("pointermove", showBar);
        document.getElementById("track").addEventListener("pointerleave", hideBar);
        document.getElementById("bar-size").addEventListener("change", e => {
          BAR_SIZES[currentPeriod].size = e.target.value;
          drawTrack();
        });
        document.getElementById("loop-btn").addEventListener("click", e => {
          const btn = e.currentTarget;
          btn.setAttribute("aria-pressed", String(btn.getAttribute("aria-pressed") !== "true"));
        });
        new ResizeObserver(drawTrack).observe(document.getElementById("track"));
      }

      // On a phone the header would cover too much of the screen, so it scrolls away with the page.
      const pinnedHeader = window.matchMedia("(min-width: 861px)");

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
          const desired = pinnedHeader.matches ? Math.max(0, Math.min(maxShift, (headerBottom + 8) - (frameTop + naturalTop))) : 0;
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
        prepareRows();
        wireControls();
        wireParentStickyToolbar();
        updateBadges();
        renderAnalytics();
      }

      init().catch(err => {
        const box = document.getElementById("plotly-warning");
        box.textContent = `Failed to load dashboard data: ${err}`;
        box.style.display = "block";
      });
    })();
  </script>
</body>
</html>
"""
