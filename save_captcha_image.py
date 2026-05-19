import asyncio
from playwright.async_api import async_playwright
import os

USER_DATA_DIR = os.path.join(os.getcwd(), "telegram_session")
CHAT_NAME = "Skynet Robot (Privado)"

async def main():
    async with async_playwright() as p:
        context = await p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR, headless=False, viewport={'width': 1280, 'height': 800}
        )
        page = await context.new_page()
        await page.goto('https://web.telegram.org/k/', wait_until='domcontentloaded', timeout=60000)
        
        chat_locator = page.locator(f'text="{CHAT_NAME}"').first
        await chat_locator.wait_for(state='visible', timeout=60000)
        await chat_locator.click()
        
        await asyncio.sleep(2)
        
        img_el = await page.query_selector('.bubble-content-wrapper .media-photo')
        if img_el:
            await img_el.screenshot(path="real_captcha.png")
            print("[*] Captured!")
        else:
            print("[!] Not found")
        await context.close()

asyncio.run(main())
