"""Smoke check the local React → API → PostgreSQL flow and save real screenshots."""

from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
BRAVE = Path.home() / "AppData/Local/BraveSoftware/Brave-Browser/Application/brave.exe"
CAPTURES = ROOT / "docs/screenshots"
CAPTURES.mkdir(parents=True, exist_ok=True)

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=str(BRAVE), headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
    page.get_by_text("51 listings found").wait_for()
    page.get_by_role("button", name="Sign in", exact=True).click()
    account = page.get_by_role("dialog", name="Sign in")
    account.get_by_role("textbox", name="Email").wait_for()
    account.get_by_role("button", name="Need an account? Create one").click()
    page.get_by_role("dialog", name="Create an account").get_by_role("heading", name="Create an account").wait_for()
    page.get_by_role("dialog", name="Create an account").get_by_role("button", name="Close").click()
    page.screenshot(path=str(CAPTURES / "01-react-dashboard.png"))
    page.get_by_role("combobox", name="Seller-reported tag").select_option("aircon_cold")
    page.get_by_role("button", name="Search listings").click()
    page.get_by_text("12 listings found").wait_for()
    page.get_by_role("combobox", name="Seller-reported tag").select_option("")
    page.get_by_role("searchbox", name="Search cars").fill("Fortuner")
    page.get_by_role("button", name="Search listings").click()
    page.get_by_text("15 listings found").wait_for()
    page.get_by_role("button", name="View car").first.click()
    page.get_by_role("dialog").get_by_role("heading", name="2016 Toyota Fortuner V").wait_for()
    assert page.locator("dialog img").evaluate("img => img.naturalWidth > 0")
    page.screenshot(path=str(CAPTURES / "02-react-fortuner-detail.png"))
    page.get_by_role("dialog").get_by_role("button", name="Close").click()
    assert not page.get_by_role("dialog").is_visible()
    page.get_by_role("button", name="Buy & sell").click()
    page.get_by_role("heading", name="Cars for sale").wait_for()
    page.get_by_text("No seller listings yet.", exact=False).wait_for()
    page.screenshot(path=str(CAPTURES / "03-react-marketplace.png"))
    assert page.get_by_role("button", name="Sign in to contact seller").count() == 0
    page.get_by_role("button", name="Sign in", exact=True).click()
    page.get_by_role("dialog", name="Sign in").get_by_role("button", name="Need an account? Create one").click()
    signup = page.get_by_role("dialog", name="Create an account")
    signup.get_by_role("radio", name="Seller").check()
    assert signup.get_by_role("radio", name="Seller").is_checked()
    signup.get_by_role("textbox", name="Display name").wait_for()
    signup.get_by_role("button", name="Close").click()
    page.get_by_role("button", name="Price estimate").click()
    page.get_by_role("combobox", name="Vehicle family").select_option("Toyota Vios")
    page.get_by_role("combobox", name="Model year").select_option("2019")
    page.get_by_role("button", name="Estimate asking price").click()
    page.get_by_text("Past leave-one-out mean absolute error for this family:", exact=False).wait_for()
    page.screenshot(path=str(CAPTURES / "04-react-prediction.png"))
    browser.close()
print("React/API/PostgreSQL listing, filter, detail and photo flow passed")
