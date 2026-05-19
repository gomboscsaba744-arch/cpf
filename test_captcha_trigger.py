import asyncio
from playwright.async_api import async_playwright
import os
import io
from PIL import Image
import ddddocr
import re

ocr = ddddocr.DdddOcr(show_ad=False)
USER_DATA_DIR = os.path.join(os.getcwd(), "telegram_session")
CHAT_NAME = "Skynet Robot (Privado)"

def solve_math_captcha(image_bytes):
    try:
        image = Image.open(io.BytesIO(image_bytes))
        image = image.convert('L')
        pixels = image.load()
        width, height = image.size
        for x in range(width):
            for y in range(height):
                if pixels[x, y] > 200:
                    pixels[x, y] = 255
                else:
                    pixels[x, y] = 0
        img_byte_arr = io.BytesIO()
        image.save(img_byte_arr, format='PNG')
        clean_bytes = img_byte_arr.getvalue()
        
        res = ocr.classification(clean_bytes)
        print(f"[*] OCR 原始识别结果: {res}")
        res_clean = res.replace('=', '').replace('?', '').replace(' ', '')
        match = re.search(r'(\d+)([\+\-\*])(\d+)', res_clean)
        if match:
            n1, op, n2 = int(match.group(1)), match.group(2), int(match.group(3))
            ans = n1 + n2 if op == '+' else n1 - n2 if op == '-' else n1 * n2
            print(f"[*] 解析算式 {n1} {op} {n2} = {ans}")
            return str(ans)
        else:
            print("[!] 未能解析算式")
            return None
    except Exception as e:
        print(f"[!] 验证码出错: {e}")
        return None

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
        print("[*] 开始狂发消息触发验证码...")
        
        for i in range(30):
            print(f"[*] 发送第 {i+1} 次查询...")
            await page.fill(input_selector, "/cpf1 70510784100")
            await page.press(input_selector, 'Enter')
            await asyncio.sleep(1)
            
            message_elements = await page.query_selector_all('div.message')
            if message_elements:
                last_message = message_elements[-1]
                reply_text = await last_message.inner_text()
                if "Muitas requisições em pouco tempo" in reply_text:
                    print(f"[!] 遇到验证码！")
                    await asyncio.sleep(1) # wait image render
                    img_el = await last_message.query_selector('img')
                    if not img_el: img_el = await last_message.query_selector('.media-photo')
                    if not img_el: img_el = last_message
                    
                    image_bytes = await img_el.screenshot()
                    ans_str = solve_math_captcha(image_bytes)
                    if ans_str:
                        buttons = await last_message.query_selector_all('button')
                        for btn in buttons:
                            if await btn.inner_text() == ans_str:
                                print(f"[*] 点击答案 {ans_str}")
                                await btn.click()
                                break
                    break
        await asyncio.sleep(5)
        await context.close()

asyncio.run(main())
