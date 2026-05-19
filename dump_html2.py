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
        
        input_selector = 'div.input-message-input'
        await page.wait_for_selector(input_selector, timeout=30000)
        
        message_elements = await page.query_selector_all('div.message')
        with open("messages_html.txt", "w") as f:
            for i, el in enumerate(message_elements[-5:]):
                html = await el.inner_html()
                f.write(f"--- MESSAGE {i} ---\n{html}\n\n")
            
        print("[*] HTML saved.")
        await context.close()

asyncio.run(main())
