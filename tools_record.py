
import asyncio, time, json
from playwright.async_api import async_playwright

BASE = "/workspace/earning-system/hackathons/beyondtomorrow/"
marks = {}

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width": 1440, "height": 900},
                                  record_video_dir=BASE + "video_raw", record_video_size={"width": 1440, "height": 900})
        t0 = time.time()
        pg = await ctx.new_page()
        await pg.goto("http://localhost:8599", wait_until="networkidle")
        await pg.wait_for_timeout(5000)
        marks["overview"] = time.time() - t0
        await pg.wait_for_timeout(14000)
        await pg.mouse.wheel(0, 500); await pg.wait_for_timeout(5000)
        await pg.mouse.wheel(0, -500); await pg.wait_for_timeout(2000)

        marks["queue"] = time.time() - t0
        await pg.get_by_role("tab", name="Alert queue").click()
        await pg.wait_for_timeout(16000)

        marks["account"] = time.time() - t0
        await pg.get_by_role("tab", name="Account investigation").click()
        await pg.wait_for_timeout(9000)
        await pg.mouse.wheel(0, 550); await pg.wait_for_timeout(8000)
        await pg.mouse.wheel(0, 500); await pg.wait_for_timeout(6000)

        marks["network"] = time.time() - t0
        await pg.mouse.wheel(0, -1200)
        await pg.get_by_role("tab", name="Network").click()
        await pg.wait_for_timeout(8000)
        await pg.mouse.wheel(0, 400); await pg.wait_for_timeout(6000)
        await pg.get_by_text("All alerted accounts").click()
        await pg.wait_for_timeout(8000)

        marks["evaluation"] = time.time() - t0
        await pg.mouse.wheel(0, -600)
        await pg.get_by_role("tab", name="Evaluation").click()
        await pg.wait_for_timeout(16000)

        marks["scoring"] = time.time() - t0
        await pg.get_by_role("tab", name="How scoring works").click()
        await pg.wait_for_timeout(14000)
        marks["end"] = time.time() - t0
        path = await pg.video.path()
        await ctx.close()
        await b.close()
        marks["file"] = path
        json.dump(marks, open(BASE + "video_raw/marks.json", "w"), indent=1)
        print(marks)

asyncio.run(main())
