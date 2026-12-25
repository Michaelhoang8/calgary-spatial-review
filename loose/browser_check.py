"""Plays the loose ends page on a desktop and a phone. FILM=file.webp also saves a short film of it."""

import io
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

PAGE = (Path(__file__).parent / "index.html").resolve().as_uri()
WHERE = """i => { const c = document.querySelector('#map').getBoundingClientRect(), [x, y] = spot(i);
return [c.left + x / 1000 * c.width, c.top + y / 1140 * c.height] }"""


def main():
    film = os.environ.get("FILM")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for width, height in ((1280, 960), (390, 844)):
            page = browser.new_page(viewport={"width": width, "height": height}, accept_downloads=True)
            errors, frames = [], []
            page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
            page.goto(PAGE)
            page.evaluate("document.fonts.ready")

            def shot(ms, page=page, frames=frames, on=film and width == 1280):
                if on:
                    frames.append((page.screenshot(), ms))

            shot(1700)
            page.evaluate("scrollTo(0, document.querySelector('section').offsetTop - 14)")
            shot(900)
            order = page.evaluate("best(MAP.sizes, GAPS, PINS, 5).order")
            for i in [page.evaluate("PINS[3]"), *order[:4]]:
                page.evaluate("i => scrollTo(0, scrollY + spot(i)[1] / 1140 * document.querySelector('#map').clientHeight - 400)", i) if width < 800 else None
                page.mouse.click(*page.evaluate(WHERE, i))
                assert "metre gap" in page.locator("#say").inner_text()
                shot(1100)
                page.locator("#tie").click()
                shot(1100)
            assert "best five" in page.locator("#say").inner_text()
            shot(2400)
            page.evaluate("scrollTo(0, document.querySelectorAll('section')[1].offsetTop - 14)")
            shot(3000)
            page.locator("#list select").first.select_option("A bridge or tunnel")
            for button, count, sample in (("#csv", 2534, "A bridge or tunnel"), ("#gpx", 103, "<wpt")):
                with page.expect_download() as event:
                    page.locator(button).click()
                saved = Path(event.value.path()).read_text(encoding="utf-8-sig")
                assert sample in saved
                assert len(saved.strip().splitlines()) == count, len(saved.strip().splitlines())
            page.locator("#again").click()
            page.locator("#map").focus()
            page.keyboard.press("ArrowRight")
            page.keyboard.press("Enter")
            assert "That added" in page.locator("#say").inner_text()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
            assert not errors, errors
            if frames:
                from PIL import Image

                pictures = [Image.open(io.BytesIO(f)).convert("RGB").resize((960, 720), Image.LANCZOS) for f, _ in frames]
                pictures[0].save(film, save_all=True, append_images=pictures[1:], duration=[ms for _, ms in frames], loop=0, quality=72, method=6)
            page.close()
        browser.close()
    print("loose ends page works on a desktop and a phone")


if __name__ == "__main__":
    main()
