
import asyncio, sys
from playwright.async_api import async_playwright

OUT = "/workspace/earning-system/hackathons/beyondtomorrow/screenshots/"

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
        errors = []
        pg.on("pageerror", lambda e: errors.append(str(e)))
        await pg.goto("http://localhost:8599", wait_until="networkidle")
        await pg.wait_for_timeout(6000)
        await pg.screenshot(path=OUT + "01_overview.png")
        for name, fn in [("02_alert_queue", "Alert queue"), ("03_account", "Account investigation"),
                         ("04_network", "Network"), ("05_evaluation", "Evaluation"), ("06_scoring", "How scoring works")]:
            await pg.get_by_role("tab", name=fn).click()
            await pg.wait_for_timeout(3500)
            await pg.screenshot(path=OUT + name + ".png")
        body = await pg.inner_text("body")
        print("exceptions:", await pg.locator('[data-testid="stException"]').count())
        print("pageerrors:", errors)
        await b.close()

asyncio.run(main())
