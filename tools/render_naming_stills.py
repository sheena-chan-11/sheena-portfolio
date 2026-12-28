#!/usr/bin/env python3
"""Render native-3x terminology stills; no runtime/site dependencies.

Offline: .venv/bin/python tools/render_naming_stills.py
Refresh frozen source captures (network required): add --recapture.
Developer dependencies: Pillow, NumPy, playwright, and Playwright Chromium.
"""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "content/sources"
ASSETS = ROOT / "public/assets"
REPORT = SOURCES / "womens-wilderness-naming-stills.json"
WIDTH, HEIGHT, DPR = 440, 903, 3
EXPECTED = [
    "ADULT PROGRAMS", "All Adult Programs", "Women’s Adventures", "Trailblazers",
    "Outdoor WOMEN", "Planning & Financial Aid", "FAQ – Adult Courses",
    "YOUTH PROGRAMS", "SUPPORT US", "ABOUT",
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(browser):
    page = browser.new_page(
        viewport={"width": 395, "height": 672}, device_scale_factor=DPR,
        is_mobile=True, has_touch=True,
    )
    page.goto("https://womenswilderness.org/", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(4000)
    page.evaluate("document.fonts.ready")
    page.locator(".elementor-menu-toggle:visible").click()
    parent = page.locator("nav.elementor-nav-menu--dropdown:visible")
    parent.locator("a.elementor-item").filter(has_text="Adult Programs").click()
    page.wait_for_timeout(900)
    # Assert the entire visible menu, not merely the three changed labels.
    labels = parent.locator("a:visible").evaluate_all(
        "els => els.map(e => e.innerText.trim())"
    )
    assert labels == EXPECTED, (labels, EXPECTED)
    # The reference menu fills its viewport. The fresh live page leaves an
    # 11px empty body strip below About; extend only the matching navy canvas.
    page.add_style_tag(content="html,body{background:#00224a !important}")
    original = SOURCES / "womens-wilderness-naming-original-3x.png"
    proposed = SOURCES / "womens-wilderness-naming-proposed-3x.png"
    page.screenshot(path=str(original))
    resources = page.evaluate("""() => ({
      logo: [...document.images].find(img => /WW_Secondary_White/.test(img.src))?.currentSrc,
      fonts: performance.getEntriesByType('resource').map(x=>x.name).filter(x=>/woff/.test(x)),
      menuFont: getComputedStyle(document.querySelector('nav.elementor-nav-menu--dropdown a')).font
    })""")
    changes = parent.evaluate("""nav => {
      const changes = [];
      for (const a of nav.querySelectorAll('a')) {
        if (!a.getClientRects().length) continue;
        const node = [...a.childNodes].find(n => n.nodeType === Node.TEXT_NODE &&
          /^(Adult Programs|All Adult Programs|Youth Programs)$/.test(n.textContent.trim()));
        if (!node) continue;
        const before = node.textContent.trim();
        const range = document.createRange();
        const offset = node.textContent.indexOf('Programs');
        range.setStart(node, offset); range.setEnd(node, offset + 8);
        const old = range.getBoundingClientRect().toJSON();
        const arrow = a.querySelector('.sub-arrow')?.getBoundingClientRect().toJSON();
        const span = document.createElement('span');
        span.textContent = 'Courses';
        span.style.cssText = 'outline:3px solid #ffda00;outline-offset:2px;border-radius:1px';
        range.deleteContents(); range.insertNode(span);
        changes.push({before, after:before.replace('Programs','Courses'),
          old, arrow, highlight:span.getBoundingClientRect().toJSON()});
      }
      return changes;
    }""")
    assert len(changes) == 3
    page.screenshot(path=str(proposed))
    page.close()
    # The two pages may differ only around the three replaced words/arrows.
    a, b = np.asarray(Image.open(original)), np.asarray(Image.open(proposed))
    changed = np.any(a != b, axis=2)
    allowed = np.zeros(changed.shape, dtype=bool)
    for change in changes:
        for key in ("old", "arrow", "highlight"):
            rect = change.get(key)
            if rect:
                x0, y0 = int((rect["x"] - 7) * DPR), int((rect["y"] - 7) * DPR)
                x1 = int((rect["right"] + 7) * DPR) + 1
                y1 = int((rect["bottom"] + 7) * DPR) + 1
                allowed[max(0, y0):y1, max(0, x0):x1] = True
    assert not np.any(changed & ~allowed), "Unrelated website pixels changed."
    return {
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "url": "https://womenswilderness.org/",
        "viewport_css_px": [395, 672], "device_pixel_ratio": DPR,
        "native_source_dimensions": [1185, 2016],
        "expected_historical_menu": EXPECTED, "verified_visible_menu": labels,
        "resources": resources, "changes": changes,
        "background_normalization": "Empty body strip below the expanded menu uses the existing navy #00224a to match the reference; no content or layout changes.",
        "validation": {
            "only_three_changed_word_and_arrow_regions_differ": True,
            "faq_and_other_navigation_pixels_identical": True,
            "website_raster_upsampling": False,
        },
    }


def phone_svg(source):
    image = base64.b64encode(source.read_bytes()).decode()
    # Device/browser chrome is an editorial vector illustration, not evidence
    # of the original browser, hardware, time, or number of open tabs.
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="440" height="903" viewBox="0 0 440 903">
    <defs>
      <linearGradient id="metal" x2="1" y2=".25">
        <stop stop-color="#737677"/><stop offset=".05" stop-color="#f3f4f4"/>
        <stop offset=".12" stop-color="#7d8080"/><stop offset=".25" stop-color="#d4d6d6"/>
        <stop offset=".65" stop-color="#a3a6a6"/><stop offset=".9" stop-color="#f0f1f1"/>
        <stop offset="1" stop-color="#686b6c"/>
      </linearGradient>
      <clipPath id="screen"><rect x="22" y="23" width="395" height="858" rx="60"/></clipPath>
    </defs>
    <g fill="url(#metal)" stroke="#747778" stroke-width=".7">
      <rect x=".4" y="204" width="3" height="33" rx="1.4"/>
      <rect x=".4" y="269" width="3" height="60" rx="1.4"/>
      <rect x=".4" y="345" width="3" height="60" rx="1.4"/>
      <rect x="436.5" y="283" width="3" height="100" rx="1.4"/>
      <rect x="3" y="3" width="434" height="897" rx="84"/>
    </g>
    <rect x="6" y="6" width="428" height="891" rx="81" fill="#101112" stroke="#f4f4f4" stroke-width=".7"/>
    <rect x="9" y="9" width="422" height="885" rx="78" fill="#030303" stroke="#333637" stroke-width="1.2"/>
    <g clip-path="url(#screen)">
      <rect x="22" y="23" width="395" height="858" fill="#000"/>
      <image href="data:image/png;base64,{image}" x="22" y="127" width="395" height="672"/>
      <rect x="22" y="787.75" width="395" height="11.25" fill="#00224a"/>
      <g font-family="Arial, sans-serif" fill="#f5f5f5">
        <text x="64" y="56" font-size="17" font-weight="600">12:37</text>
        <rect x="157" y="33" width="124" height="37" rx="19" fill="#000" stroke="#17191b" stroke-width=".6"/>
        <circle cx="263" cy="51.5" r="6.5" fill="#02040a"/>
        <circle cx="263" cy="51.5" r="3.6" fill="#060c20"/>
        <circle cx="264" cy="50" r="1" fill="#153882"/>
        <g fill="#e4e4e4">
          <rect x="311" y="51" width="3" height="4" rx=".7"/><rect x="316" y="48" width="3" height="7" rx=".7"/>
          <rect x="321" y="45" width="3" height="10" rx=".7"/><rect x="326" y="42" width="3" height="13" rx=".7"/>
        </g>
        <g fill="none" stroke="#eee" stroke-width="2" stroke-linecap="round">
          <path d="M337 46q8-7 16 0M340 49q5-4 10 0M343 52q2-2 4 0"/>
        </g><circle cx="345" cy="54.5" r="1.3"/>
        <rect x="363" y="43" width="23" height="12" rx="3" fill="none" stroke="#aaa" stroke-width="1"/>
        <rect x="365" y="45" width="19" height="8" rx="1.4" fill="#ffda00"/>
        <rect x="387" y="46.5" width="2" height="5" rx="1" fill="#888"/>
        <rect x="66" y="72" width="304" height="50" rx="25" fill="#000" stroke="#282828" stroke-width="1.3"/>
        <g stroke="#e2e2e2" stroke-width="2.2" fill="none" stroke-linecap="round" stroke-linejoin="round">
          <path d="m38 91 13 13m0-13-13 13"/>
          <path d="M300 104V91h9v13l-4.5-3z"/>
          <path d="M343 95v10h-12V95m6 5V86m-4 4 4-4 4 4"/>
        </g>
        <rect x="89" y="95" width="9" height="9" rx="1.4"/>
        <path d="M91 95v-3a2.5 2.5 0 0 1 5 0v3" fill="none" stroke="#eee" stroke-width="1.5"/>
        <text x="112" y="103" font-size="14.3">womenswilderness.org</text>
        <circle cx="386" cy="97" r="1.6"/><circle cx="392" cy="97" r="1.6"/><circle cx="398" cy="97" r="1.6"/>
        <path d="M22 799h395" stroke="#333c4c" stroke-width="1"/>
        <g stroke="#e8e8e8" stroke-width="2.5" fill="none" stroke-linecap="round" stroke-linejoin="round">
          <path d="m54 812-10 10 10 10"/>
          <path d="m120 812 10 10-10 10" stroke="#555"/>
          <path d="m304 820 8-7 8 7v11h-6v-8h-5v8h-5z"/>
          <rect x="382" y="813" width="18" height="18" rx="3"/>
        </g>
        <text x="391" y="826.5" font-size="11" text-anchor="middle">3</text>
        <rect x="183" y="805" width="73" height="37" rx="18.5" fill="#000" stroke="#333"/>
        <g stroke="#ddd" stroke-width="1.5" fill="none">
          <path d="M207 819a4 4 0 1 0 0 7m-1-9 3 3-3 3m5 0 3 3m-2-8v4m-2-2h4"/>
        </g>
        <text x="221" y="827" font-size="12">Ask</text>
        <rect x="150" y="866" width="140" height="5" rx="2.5"/>
      </g>
    </g>
    <rect x="22" y="23" width="395" height="858" rx="60" fill="none" stroke="#444" stroke-width=".6"/>
    </svg>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recapture", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        report = capture(browser) if args.recapture else json.loads(REPORT.read_text())["capture"]
        outputs = []
        for kind in ("original", "proposed"):
            source = SOURCES / f"womens-wilderness-naming-{kind}-3x.png"
            output = ASSETS / f"ww-naming-{kind}-still.png"
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=DPR)
            page.set_content('<html style="background:transparent"><body style="margin:0;background:transparent">' + phone_svg(source) + "</body></html>")
            page.screenshot(path=str(output), omit_background=True)
            page.close()
            im = Image.open(output)
            assert im.size == (1320, 2709)
            assert im.getpixel((0, 0))[3] == 0
            outputs.append({
                "path": str(output.relative_to(ROOT)), "dimensions": list(im.size),
                "sha256": sha(output), "bytes": output.stat().st_size,
                "frozen_capture": str(source.relative_to(ROOT)), "capture_sha256": sha(source),
            })
        browser.close()
    REPORT.write_text(json.dumps({
        "purpose": "Static original-wording / proposed-terminology illustration, not implementation or testing evidence.",
        "capture": report,
        "method": "Fresh native-3x browser capture whose complete visible menu matches the supplied historical reference. Proposed edits only three Programs words to Courses, with yellow editorial outlines. Both get the same newly drawn vector phone/browser chrome.",
        "limitations": [
            "Not the historical recording: fresh source-site capture preserves its visible navigation content and order.",
            "Original means unchanged source-site wording, not an unmodified device screenshot.",
            "Silver hardware, browser/status bars, 12:37 clock, and tab count are decorative, not research evidence.",
            "No AI enhancement, artificial sharpening, or raster enlargement; 1185px website images are placed 1:1.",
            "Original high-resolution naming recording/lossless intermediates were unavailable locally.",
        ],
        "outputs": outputs,
        "reproduction": ".venv/bin/python tools/render_naming_stills.py",
        "refresh_warning": "--recapture reaches the live website and asserts every visible historical menu label; review any future visual changes before replacing frozen captures.",
        "renderer_sha256": sha(Path(__file__)),
    }, indent=2) + "\n")
    print(json.dumps(outputs, indent=2))


if __name__ == "__main__":
    main()
