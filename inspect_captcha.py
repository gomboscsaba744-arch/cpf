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
        
        for i in range(20):
            print(f"[*] 发送第 {i+1} 次查询...")
            await page.fill(input_selector, "/cpf1 70510784100")
            await page.press(input_selector, 'Enter')
            await asyncio.sleep(1.5)
            
            message_elements = await page.query_selector_all('div.message')
            if message_elements:
                last_message = message_elements[-1]
                reply_text = await last_message.inner_text()
                
                # Check for captcha or unusual response
                if "nome" not in reply_text.lower() and len(reply_text) > 10:
                    print(f"[!] 异常回复或验证码出现！内容: \n{reply_text}")
                    await last_message.screenshot(path="captcha_msg.png")
                    with open("captcha_text.txt", "w") as f:
                        f.write(reply_text)
                    print("[*] 截图和文本已保存。停止发送。")
                    break
                    
        await asyncio.sleep(5)
        await context.close()

asyncio.run(main())
