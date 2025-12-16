from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError


DEMO_NAME = "Automotive Enterprise Concierge"


def run():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1400, "height": 900})
        page = context.new_page()

        page.goto("http://localhost:8501", wait_until="domcontentloaded")

        # Navigate to Installed Demos
        try:
            page.get_by_role("button", name="Installed Demos").click(timeout=5000)
        except PlaywrightTimeoutError:
            page.locator("text=Installed Demos").first.click()

        # If no demos installed, capture screenshot and exit gracefully
        if page.locator("text=No demos installed yet").first.is_visible():
            page.screenshot(path="/Users/rgoldin/Downloads/demo_deployment/demo-manager/tests/ui_uninstall_result.png", full_page=True)
            browser.close()
            return

        # Try to find the demo; if not present within timeout, capture and exit
        try:
            demo_header = page.locator(f"text={DEMO_NAME}").first
            demo_header.wait_for(timeout=10000)
        except PlaywrightTimeoutError:
            page.screenshot(path="/Users/rgoldin/Downloads/demo_deployment/demo-manager/tests/ui_uninstall_result.png", full_page=True)
            browser.close()
            return

        # Uninstall button inside same container
        container = demo_header.locator("xpath=ancestor::*[contains(@class,'stContainer')][1]")
        try:
            container.get_by_role("button", name="Uninstall").click(timeout=5000)
        except PlaywrightTimeoutError:
            # Alternate label with emoji
            container.locator("text=Uninstall").first.click()

        # Confirm uninstall flow
        page.get_by_role("button", name="Confirm Uninstall").click()

        # Wait for completion and capture screenshot
        page.wait_for_selector("text=Demo uninstalled!", timeout=180000)
        page.screenshot(path="/Users/rgoldin/Downloads/demo_deployment/demo-manager/tests/ui_uninstall_result.png", full_page=True)

        browser.close()


if __name__ == "__main__":
    run()


