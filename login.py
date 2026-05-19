import asyncio
from playwright.async_api import async_playwright
import os

async def main():
    print("正在启动浏览器，请在弹出的窗口中扫码或输入验证码登录 Telegram Web...")
    print("登录成功并看到聊天列表后，你可以直接关闭浏览器窗口。")
    
    # 获取当前脚本所在目录，用来存放浏览器数据（保持登录状态）
    user_data_dir = os.path.join(os.getcwd(), "telegram_session")
    
    async with async_playwright() as p:
        # 使用 persistent context 启动浏览器
        context = await p.chromium.launch_persistent_context(
            user_data_dir=user_data_dir,
            headless=False, # 设置为 False，这样你会看到浏览器窗口
            viewport={'width': 1280, 'height': 800}
        )
        
        page = await context.new_page()
        # 打开 Telegram 网页版 (K版，对自动化相对更友好)
        await page.goto('https://web.telegram.org/k/')
        
        # 等待页面关闭
        try:
            await page.wait_for_event('close', timeout=0)
        except Exception:
            pass
            
        print("浏览器已关闭，登录状态已保存到 telegram_session 文件夹中。")

if __name__ == '__main__':
    asyncio.run(main())
