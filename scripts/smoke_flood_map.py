"""Exercise both prepared flood observations in Chrome with all non-local requests blocked."""

import argparse
from base64 import b64decode
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

TILE_REQUESTS = "https://tile.openstreetmap.org/**"
TILE_PNG = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aK/sAAAAASUVORK5CYII=")


def flood_pixels(page):
    return page.locator(".leaflet-flood-pane").evaluate("""
        async pane => {
          await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
          return Array.from(pane.querySelectorAll('canvas')).reduce((count, canvas) => {
            const pixels = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
            for (let i = 3; i < pixels.length; i += 4) if (pixels[i]) count++;
            return count;
          }, 0);
        }
    """)


def check_viewport(browser, url, width, height, screenshots):
    context = browser.new_context(viewport={"width": width, "height": height}, locale="th-TH")
    blocked = []
    errors = []
    local_origin = urlsplit(url).netloc

    def local_only(route):
        if urlsplit(route.request.url).netloc == local_origin:
            route.continue_()
        else:
            blocked.append(route.request.url)
            route.abort()

    context.route("**/*", local_only)
    page = context.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    separator = "&" if "?" in url else "?"
    page.goto(url + separator + "basemap=offline")

    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(page.get_by_role("heading", name="Thailand Flood Atlas")).to_be_visible()
    expect(page.get_by_text("Historical replay", exact=True)).to_be_visible()
    expect(page.get_by_text("Analysis extent", exact=True)).to_be_visible()
    expect(page.get_by_role("link", name="© OpenStreetMap contributors")).to_be_visible()
    expect(page.get_by_role("checkbox", name="Online basemap")).not_to_be_checked()
    expect(page.locator("time")).to_have_text("23 November 2025")
    expect(page.locator("#area-value")).to_have_text("143.2 km²")
    expect(page.locator("#unassigned-area")).to_be_visible()
    expect(page.locator("#source-link")).to_have_attribute("href", "https://sentinel-asia.org/EO/2025/article20251119TH.html")
    expect(page.locator(".hat-yai-point")).to_be_visible()
    expect(page.locator(".leaflet-context-pane canvas")).to_be_visible()
    assert page.locator(".leaflet-districts-pane path").count() >= 10
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    assert flood_pixels(page) > 1_000

    if screenshots:
        page.screenshot(path=screenshots / f"atlas-{width}.png", full_page=True)

    world = page.get_by_role("button", name="World view")
    world.click()
    expect(page.locator("time")).to_have_text("23 November 2025")
    expect(page.locator("#area-value")).to_have_text("143.2 km²")
    assert int(page.locator(".leaflet-control-scale-line").inner_text().split()[0]) >= 1000
    expect(page.locator(".place-label")).to_have_count(1)
    if screenshots:
        page.screenshot(path=screenshots / f"world-{width}.png", full_page=True)
    page.get_by_role("button", name="Reset map").click()
    assert flood_pixels(page) > 1_000

    observation = page.get_by_label("Satellite observation")
    district = page.get_by_label("District", exact=True)
    expect(observation.locator("option")).to_have_count(2)
    hat_yai = "78962969B23143470212652"
    rank = page.get_by_role("button", name="Hat Yai, 73.0 square kilometres")
    rank.focus()
    expect(rank).to_be_focused()
    page.keyboard.press("Enter")
    expect(district).to_have_value(hat_yai)
    expect(rank).to_have_attribute("aria-pressed", "true")
    expect(page.locator("#area-value")).to_have_text("73.0 km²")

    page.get_by_role("button", name="Reset map").click()
    expect(district).to_have_value("")
    expect(page.locator("#area-value")).to_have_text("143.2 km²")
    page.locator(".hat-yai-point").scroll_into_view_if_needed()
    point = page.locator(".hat-yai-point").bounding_box()
    page.mouse.click(point["x"] + point["width"] / 2, point["y"] + point["height"] / 2)
    expect(district).to_have_value(hat_yai)
    expect(rank).to_have_attribute("aria-pressed", "true")

    observation.focus()
    expect(observation).to_be_focused()
    observation.select_option("hat-yai-2024-12-04")
    expect(page.locator("time")).to_have_text("4 December 2024")
    expect(district).to_have_value(hat_yai)
    expect(page.locator("#source-link")).to_have_attribute("href", "https://sentinel-asia.org/EO/2024/article20241126TH.html")
    expect(page.locator("#area-value")).not_to_have_text("73.0 km²")

    district.select_option("")
    expect(page.locator("#area-value")).to_have_text("66.6 km²")
    page.get_by_text("Source and method", exact=True).click()
    expect(page.get_by_text("Source product: Sentinel-1 · Songkhla and Satun provinces")).to_be_visible()
    expect(page.locator("#rank-list li")).to_have_count(5)
    page.get_by_role("button", name="Show all 12 districts").click()
    expect(page.locator("#rank-list li")).to_have_count(12)
    assert flood_pixels(page) > 1_000
    toggle = page.get_by_role("checkbox", name="Flood extent")
    toggle.focus()
    page.keyboard.press("Space")
    expect(toggle).not_to_be_checked()
    assert flood_pixels(page) == 0
    page.keyboard.press("Space")
    expect(toggle).to_be_checked()
    assert flood_pixels(page) > 1_000

    scale = page.locator(".leaflet-control-scale-line")
    initial_scale = scale.inner_text()
    page.get_by_role("button", name="Zoom in").click()
    expect(scale).not_to_have_text(initial_scale)
    context.route("**/api/flood/observations/hat-yai-2025-11-23", lambda route: route.fulfill(status=503))
    observation.select_option("hat-yai-2025-11-23")
    expect(page.locator("#map-status")).to_contain_text("The previous replay is still displayed")
    expect(observation).to_have_value("hat-yai-2024-12-04")
    expect(page.locator("time")).to_have_text("4 December 2024")
    expect(page.locator("#area-value")).to_have_text("66.6 km²")
    assert not errors, errors
    assert not blocked, blocked
    context.close()
    print(f"Both replays, linked district selection, and layer controls passed at {width}×{height} offline.")


def check_online_basemap(browser, url):
    # Exercise tile rendering without driving automated traffic against the public tile server.
    context = browser.new_context()
    context.route(TILE_REQUESTS, lambda route: route.fulfill(body=TILE_PNG, content_type="image/png"))
    page = context.new_page()
    page.goto(url)
    expect(page.get_by_role("checkbox", name="Online basemap")).to_be_checked()
    expect(page.locator(".leaflet-world-tiles-pane .leaflet-tile-loaded").first).to_be_visible()
    expect(page.locator("#map").get_by_role("link", name="© OpenStreetMap contributors")).to_be_visible()
    expect(page.locator("#area-value")).to_have_text("143.2 km²")
    assert flood_pixels(page) > 1_000
    with page.expect_request(lambda request: "/0/" in request.url or "/1/" in request.url) as world_request:
        page.get_by_role("button", name="World view").click()
    assert world_request.value.url.startswith("https://tile.openstreetmap.org/")
    expect(page.locator("#area-value")).to_have_text("143.2 km²")
    context.close()

    context = browser.new_context()
    context.route(TILE_REQUESTS, lambda route: route.abort())
    page = context.new_page()
    page.goto(url)
    expect(page.locator("#basemap-status")).to_contain_text("The offline map fills the gaps.")
    expect(page.locator("#area-value")).to_have_text("143.2 km²")
    assert flood_pixels(page) > 1_000
    context.close()
    print("World tiles and offline fallback passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--screenshots", type=Path)
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chrome")
        for width, height in ((1440, 960), (390, 844)):
            check_viewport(browser, args.url, width, height, args.screenshots)
        check_online_basemap(browser, args.url)


if __name__ == "__main__":
    main()
