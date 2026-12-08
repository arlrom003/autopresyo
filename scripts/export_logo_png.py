"""Export the existing CSS wordmark as transparent PNG assets."""

import base64
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web/public"
OUT.mkdir(parents=True, exist_ok=True)
BRAVE = Path.home() / "AppData/Local/BraveSoftware/Brave-Browser/Application/brave.exe"


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=str(BRAVE), headless=True)
    page = browser.new_page()
    for filename, ink in (("auto-presyo-logo.png", "#102c46"),
                          ("auto-presyo-logo-on-dark.png", "#ffffff")):
        data_url = page.evaluate("""(ink) => {
            const canvas = document.createElement('canvas');
            const context = canvas.getContext('2d');
            const font = '800 120px "Segoe UI", Aptos, sans-serif';
            context.font = font;
            context.letterSpacing = '-6px';
            const autoWidth = context.measureText('auto').width;
            const presyoWidth = context.measureText('presyo').width;
            const scale = 2;
            const width = Math.ceil(autoWidth + presyoWidth + 64);
            const height = 180;
            canvas.width = width * scale;
            canvas.height = height * scale;
            context.scale(scale, scale);
            context.font = font;
            context.letterSpacing = '-6px';
            context.textBaseline = 'alphabetic';
            context.fillStyle = ink;
            context.fillText('auto', 32, 126);
            context.fillStyle = '#f38a55';
            context.fillText('presyo', 32 + autoWidth, 126);
            return canvas.toDataURL('image/png');
        }""", ink)
        (OUT / filename).write_bytes(base64.b64decode(data_url.split(",", 1)[1]))
        print(OUT / filename)
    browser.close()
