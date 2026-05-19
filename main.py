import asyncio
import re
import os
import io
from PIL import Image
import ddddocr
from openpyxl import load_workbook
from playwright.async_api import async_playwright

# 初始化 OCR，关闭广告输出
ocr = ddddocr.DdddOcr(show_ad=False)

EXCEL_PATH = "/Users/a171325./Desktop/副本订单导出数据20260513132019-637596-588719301112885248.xlsx"
USER_DATA_DIR = os.path.join(os.getcwd(), "telegram_session")
CHAT_NAME = "Skynet Robot (Privado)"

def solve_math_captcha(image_bytes):
    """处理并识别数学验证码截图"""
    try:
        # 0. 借助目标检测找运算符 (加号高度大，减号高度极小)
        detected_op = None
        try:
            det = ddddocr.DdddOcr(det=True, show_ad=False)
            poses = det.detection(image_bytes)
            
            # 首先检查 ddddocr 是否直接框出了减号 (宽远大于高)
            for b in poses:
                bw, bh = b[2] - b[0], b[3] - b[1]
                if bw > 10 and bh > 0 and bw > bh * 2.5:
                    detected_op = '-'
                    break
            
            # 如果没直接检测到减号，就去数字中间的缝隙里找
            if not detected_op:
                # 过滤出高度大于 20 的框，这些才是数字！(减号高度很小)
                digit_boxes = [b for b in poses if b[3] - b[1] > 20]
                digit_boxes = sorted(digit_boxes, key=lambda b: b[0])
                
                if len(digit_boxes) >= 2:
                    # 有时候识别出了加号（也是个大框），为了保险，我们只看最左边和最右边的两个数字框
                    box1, box2 = digit_boxes[0], digit_boxes[-1]
                    img = Image.open(io.BytesIO(image_bytes)).convert('L')
                    pixels = img.load()
                    for x in range(img.width):
                        for y in range(img.height):
                            pixels[x, y] = 255 if pixels[x, y] > 160 else 0
                            
                    # 通过两个数字的中心点来定位符号中心
                    c1 = (box1[0] + box1[2]) / 2
                    c2 = (box2[0] + box2[2]) / 2
                    gap_center = (c1 + c2) / 2
                    
                    # 使用连通域分析（BFS）来寻找运算符，彻底解决数字靠得太近导致的裁剪重叠问题
                    D = c2 - c1
                    w_img, h_img = img.size
                    
                    visited = [[False]*h_img for _ in range(w_img)]
                    components = []
                    
                    for x in range(w_img):
                        for y in range(h_img):
                            if pixels[x, y] == 255 and not visited[x][y]:
                                comp_pixels = []
                                q = [(x, y)]
                                visited[x][y] = True
                                while q:
                                    cx, cy = q.pop(0)
                                    comp_pixels.append((cx, cy))
                                    for dx in [-1, 0, 1]:
                                        for dy in [-1, 0, 1]:
                                            if dx == 0 and dy == 0: continue
                                            nx, ny = cx + dx, cy + dy
                                            if 0 <= nx < w_img and 0 <= ny < h_img:
                                                if pixels[nx, ny] == 255 and not visited[nx][ny]:
                                                    visited[nx][ny] = True
                                                    q.append((nx, ny))
                                
                                if len(comp_pixels) >= 4: # 过滤极小噪点
                                    xs = [p[0] for p in comp_pixels]
                                    ys = [p[1] for p in comp_pixels]
                                    cx_comp = (min(xs) + max(xs)) / 2
                                    components.append({
                                        'min_x': min(xs), 'max_x': max(xs),
                                        'min_y': min(ys), 'max_y': max(ys),
                                        'cx': cx_comp
                                    })
                                    
                    # 找到所有落在 gap_center 附近（安全区）的连通域
                    safe_dist = max(5, D / 3.5)
                    op_comps = [c for c in components if abs(c['cx'] - gap_center) <= safe_dist]
                    
                    if op_comps:
                        # 合并这些连通域的边界（以防加号或等号断裂成几块）
                        min_x = min([c['min_x'] for c in op_comps])
                        max_x = max([c['max_x'] for c in op_comps])
                        min_y = min([c['min_y'] for c in op_comps])
                        max_y = max([c['max_y'] for c in op_comps])
                        
                        op_w = max_x - min_x + 1
                        op_h = max_y - min_y + 1
                        
                        # 如果高度极低，毫无疑问是一根横杠（减号）
                        if op_h <= 8 or op_w > op_h * 1.5:
                            detected_op = '-'
                        else:
                            # 区分加号(+)和乘号(x或*)：
                            # 加号只有横竖两笔，所以左上、右上、左下、右下四个“角落”绝对是空无一物的。
                            # 乘号带有交叉斜线，它的四个“角落”一定会扫到像素。
                            corner_pixels = 0
                            cw = max(1, op_w // 4)
                            ch = max(1, op_h // 4)
                            
                            for y in range(min_y, min_y + ch):
                                for x in range(min_x, min_x + cw):
                                    if pixels[x, y] == 255: corner_pixels += 1
                                for x in range(max_x - cw + 1, max_x + 1):
                                    if pixels[x, y] == 255: corner_pixels += 1
                            for y in range(max_y - ch + 1, max_y + 1):
                                for x in range(min_x, min_x + cw):
                                    if pixels[x, y] == 255: corner_pixels += 1
                                for x in range(max_x - cw + 1, max_x + 1):
                                    if pixels[x, y] == 255: corner_pixels += 1
                                    
                            if corner_pixels >= 4:
                                detected_op = '*'
                            else:
                                detected_op = '+'
        except Exception as e:
            print(f"[!] 物理分析运算符出错: {e}")
            
        # 1. 加载并转为灰度图
        image = Image.open(io.BytesIO(image_bytes))
        image = image.convert('L') 
        
        # 2. 二值化：过滤掉较暗的干扰线，保留高亮文字
        pixels = image.load()
        width, height = image.size
        for x in range(width):
            for y in range(height):
                # 稍微降低阈值，避免把稍暗的字也给过滤掉
                if pixels[x, y] > 160:
                    pixels[x, y] = 255
                else:
                    pixels[x, y] = 0
                    
        # 3. 将净化后的图片转换为 bytes
        img_byte_arr = io.BytesIO()
        image.save(img_byte_arr, format='PNG')
        clean_bytes = img_byte_arr.getvalue()
        
        # 4. OCR 识别
        res = ocr.classification(clean_bytes)
        print(f"[*] OCR 原始识别结果: {res}")
        
        # 尝试提取明确的运算符
        res_raw = res.lower().replace('x', '*').replace(' ', '')
        
        operator = None
        # 1. 物理测量出的减号最准
        if detected_op == '-':
            operator = '-'
        # 2. 物理测量出的乘号极准（因为加号角落必定为空）
        elif detected_op == '*':
            operator = '*'
        # 3. 物理测量出的加号很准
        elif detected_op == '+':
            operator = '+'
        # 4. 如果物理测量完全没生效（比如数字贴得太近被识别成了一个框），则完全信任 OCR
        else:
            if '*' in res_raw:
                operator = '*'
            elif '+' in res_raw:
                operator = '+'
            elif '-' in res_raw:
                operator = '-'
            
        if operator:
            print(f"[*] 确认运算符为: {operator}")
            
        
        # 5. 解析操作数
        n1, n2 = None, None
        try:
            if 'digit_boxes' in locals() and len(digit_boxes) >= 2:
                def get_digit(box):
                    x1, y1, x2, y2 = box
                    x1, y1 = max(0, x1-10), max(0, y1-10)
                    x2, y2 = min(width, x2+10), min(height, y2+10)
                    crop = image.crop((x1, y1, x2, y2))
                    arr = io.BytesIO()
                    crop.save(arr, format='PNG')
                    txt = ocr.classification(arr.getvalue())
                    d = re.sub(r'[^\d]', '', txt)
                    return int(d[0]) if d else None
                    
                n1 = get_digit(digit_boxes[0])
                n2 = get_digit(digit_boxes[1])
                if n1 is not None and n2 is not None:
                    print(f"[*] 物理裁剪提取操作数成功: n1={n1}, n2={n2}")
        except Exception as e:
            print(f"[!] 物理裁剪提取数字出错: {e}")
            
        # 如果物理裁剪失败，退回到全局字符串解析
        if n1 is None or n2 is None:
            res_clean = re.sub(r'[^\d]', '', res)
            if len(res_clean) >= 2:
                digits = [int(d) for d in res_clean]
                # 修复致死 Bug: 以前用 digits[-1]，导致把等号(=)错认成的2抓来当做操作数！
                # 真正的第二个操作数必定紧跟在第一个操作数之后，所以是 digits[1]
                n1, n2 = digits[0], digits[1]
                print(f"[*] 全局字符串提取操作数: n1={n1}, n2={n2}")
        
        ordered_ans = []
        if n1 is not None and n2 is not None:
            if operator == '+':
                ordered_ans.append(n1 + n2)
            elif operator == '-':
                ordered_ans.append(max(n1, n2) - min(n1, n2))
            elif operator == '*':
                ordered_ans.append(n1 * n2)
            else:
                # 盲猜优先级：加 > 减 > 乘
                ordered_ans.extend([n1 + n2, max(n1, n2) - min(n1, n2), n1 * n2])
            
            # 为了最大化容错，如果提取出来的数字不止两个，全部两两组合
            res_clean = re.sub(r'[^\d]', '', res)
            if len(res_clean) > 2:
                digits = [int(d) for d in res_clean]
                for i in range(len(digits)):
                    for j in range(i+1, len(digits)):
                        d1, d2 = digits[i], digits[j]
                        ordered_ans.extend([d1+d2, max(d1, d2)-min(d1, d2), d1*d2])
                    
        # 去重并保持优先级顺序
        seen = set()
        possible_ans_str = []
        for a in ordered_ans:
            if str(a) not in seen:
                seen.add(str(a))
                possible_ans_str.append(str(a))
                
        print(f"[*] 从OCR结果 '{res}' 猜测的可能答案 (按优先级): {possible_ans_str}")
        return possible_ans_str
    except Exception as e:
        print(f"[!] 验证码处理出错: {e}")
        return []

async def main():
    print(f"[*] 加载 Excel 文件: {EXCEL_PATH}")
    wb = load_workbook(EXCEL_PATH, data_only=True)
    ws = wb.active

    async with async_playwright() as p:
        print("[*] 启动浏览器...")
        context = await p.chromium.launch_persistent_context(
            user_data_dir=USER_DATA_DIR,
            channel="chrome", # 使用您电脑上自带的 Google Chrome
            headless=False,
            viewport={'width': 1280, 'height': 800}
        )
        
        page = await context.new_page()
        print(f"[*] 正在打开 Telegram Web...")
        await page.goto('https://web.telegram.org/k/', wait_until='domcontentloaded', timeout=120000)
        
        print(f"[*] 正在左侧聊天列表中寻找 '{CHAT_NAME}' ...")
        try:
            chat_locator = page.locator(f'text="{CHAT_NAME}"').first
            await chat_locator.wait_for(state='visible', timeout=60000)
            await chat_locator.click()
        except Exception as e:
            print(f"[!] 找不到对应的聊天对象，请检查是否在左侧列表中。错误信息: {e}")
            await context.close()
            return
            
        input_selector = 'div.input-message-input'
        await page.wait_for_selector(input_selector, timeout=30000)
        print("[*] 聊天界面加载完毕！开始处理表格数据...")
        
        row = 2
        while True:
            cpf_cell = ws.cell(row=row, column=4).value # D列
            
            if not cpf_cell:
                print(f"[*] 第 {row} 行遇到空号码，处理完成！")
                break
                
            # 增加：读取从E列空白的那一行开始 (如果有值则跳过)
            status_cell = ws.cell(row=row, column=5).value # E列
            if status_cell and str(status_cell).strip() != "":
                print(f"[*] 第 {row} 行已有结果 ({status_cell})，跳过...")
                row += 1
                continue
                
            cpf_text = str(cpf_cell).strip()
            print(f"\n[{row}] 正在查询 CPF: {cpf_text}")
            
            # 获取发之前的最后一条消息状态，用来辨别新回复
            last_in_msgs = await page.query_selector_all('div.bubble.is-in .message')
            pre_query_msg_id = None
            if last_in_msgs:
                pre_bubble = await last_in_msgs[-1].evaluate_handle('el => el.closest(".bubble")')
                pre_query_msg_id = await pre_bubble.get_attribute('data-mid') if pre_bubble else None
            
            # 发送消息的内置函数，方便在触发验证码后重试
            async def send_query():
                msg_count = len(await page.query_selector_all('div.message'))
                await page.fill(input_selector, cpf_text)
                await page.press(input_selector, 'Enter')
                # 等待消息实际上屏
                for _ in range(10):
                    await asyncio.sleep(0.5)
                    if len(await page.query_selector_all('div.message')) > msg_count:
                        break

            await send_query()
            
            # 等待回复循环，包含验证码处理逻辑
            reply_text = ""
            attempts = 0
            last_handled_captcha = None
            verification_failed_id = None  # 记录已判定为「验证失败」的消息ID，防止重复触发
            
            while True: # 无限循环，直到收到含 nome 的回复或遇到超时
                if attempts >= 40:
                    # 超时：尚未收到任何有效回复，直接退出等待
                    break
                await asyncio.sleep(0.5)
                # 仅获取机器人的回复（过滤掉我们自己发送的 /cpf 查询）
                # is-in 表示接收到的消息（机器人的），is-out 表示发送出的消息
                message_elements = await page.query_selector_all('div.bubble.is-in .message')
                if not message_elements:
                    attempts += 1
                    continue
                    
                last_message = message_elements[-1]
                reply_text = await last_message.inner_text()
                
                # 获取消息的唯一 ID，避免两张验证码文字完全一样被忽略
                bubble_el = await last_message.evaluate_handle('el => el.closest(".bubble")')
                msg_id = await bubble_el.get_attribute('data-mid') if bubble_el else None
                captcha_id = msg_id if msg_id else reply_text
                
                # 情况1：收到正常的带 nome 的回复
                if "nome" in reply_text.lower():
                    if msg_id == pre_query_msg_id:
                        # 这是一条发查询之前的旧 nome 回复，直接忽略，继续等新消息
                        attempts += 1
                        continue
                        
                    # 验证收到的回复是否是针对当前这个 CPF 的
                    reply_numbers_only = re.sub(r'[^\d]', '', reply_text)
                    # 修复 Bug: cpf_text 包含 /cpf1，提取数字会把 1 算进去！
                    clean_cpf = cpf_text.replace('/cpf1', '').replace('/cpf2', '').strip()
                    cpf_numbers_only = re.sub(r'[^\d]', '', clean_cpf)
                    
                    if cpf_numbers_only in reply_numbers_only:
                        break # 确认匹配，跳出等待循环去写入 Excel
                    else:
                        print(f"[!] 收到的回复(含 nome) 与当前查询的 CPF({clean_cpf}) 不匹配！可能是上一个单号的延迟回复。")
                        print("[*] 重新发送当前单号并继续等待...")
                        await send_query()
                        attempts = 0 # 重置超时计数
                        await asyncio.sleep(2)
                        continue
                        
                # 情况2：遇到验证码警告
                if "Muitas requisições" in reply_text or "Seu acesso está suspenso" in reply_text or "captcha" in reply_text.lower() or "errado" in reply_text.lower():
                    # 获取该消息所在的 bubble 容器，因为图片和按钮可能和文本不在同一个 div 里
                    bubble = await last_message.evaluate_handle('el => el.closest(".bubble")')
                    
                    # 尝试找到图片元素，并获取 src
                    img_el = None
                    img_src = ""
                    if bubble:
                        img_el = await bubble.query_selector('.media-photo')
                        if not img_el:
                            img_el = await bubble.query_selector('img')
                        if img_el:
                            img_src = await img_el.get_attribute('src') or ""
                            
                    # 将图片 src 结合到 captcha_id 中。因为点击换一张时，bot是直接编辑原消息更换图片，
                    # 导致 msg_id 没变。如果不加上 src，就会误以为还是旧验证码从而无限跳过！
                    captcha_id = f"{msg_id}_{img_src}" if msg_id else f"{reply_text}_{img_src}"
                    
                    if captcha_id == last_handled_captcha:
                        attempts += 1
                        continue
                        
                    print(f"[!] 检测到验证码！等待高清图片渲染...")
                    wait_time = 0
                    # 轮询等待图片变成真实的 blob 或 http URL (去除模糊的 data:image 占位图)
                    while wait_time < 5.0:
                        if bubble:
                            img_el = await bubble.query_selector('.media-photo')
                            if not img_el:
                                img_el = await bubble.query_selector('img')
                            if img_el:
                                img_src = await img_el.get_attribute('src') or ""
                                if img_src and "data:image" not in img_src:
                                    break # 高清图已出
                        await asyncio.sleep(0.5)
                        wait_time += 0.5
                    
                    # 再稍微等一下，确保图片渲染到 DOM 上
                    await asyncio.sleep(0.5)
                    
                    # 更新真正的 captcha_id，以防加载前后 src 变化
                    captcha_id = f"{msg_id}_{img_src}" if msg_id else f"{reply_text}_{img_src}"

                    # ★ 关键修复：等待渲染后仍然没有图片 → 检查是否有按钮
                    # 如果既无图片也无按钮，说明这只是纯文本的"验证失败，请等待重试"消息，
                    # 不是真正的图片验证码，应走5分钟等待逻辑而非验证码处理。
                    if not img_el:
                        buttons_check = await bubble.query_selector_all('button') if bubble else []
                        if not buttons_check:
                            if captcha_id != verification_failed_id:
                                verification_failed_id = captcha_id
                                print(f"[!] 消息含关键词但无图片无按钮，判定为纯文本失败提示: {reply_text[:80]!r}")
                                print(f"[*] 5 分钟后重新发送 CPF: {cpf_text} ...")
                                await asyncio.sleep(300)
                                await send_query()
                                attempts = 0
                                print(f"[*] 已重新发送，继续等待回复...")
                            else:
                                attempts += 1
                            continue

                    if not bubble:
                        print("[!] 找不到验证码的 bubble 容器")
                        break
                        
                    if not img_el:
                        # 如果找不到特定图片元素，截取整个消息体
                        img_el = last_message
                        
                    image_bytes = await img_el.screenshot()
                    possible_answers = solve_math_captcha(image_bytes)
                    
                    buttons = await bubble.query_selector_all('button')
                    clicked = False
                    
                    if possible_answers:
                        # 先获取所有按钮的文本，避免在双层循环中频繁调用 await
                        btn_texts = []
                        for btn in buttons:
                            btn_text = await btn.inner_text()
                            btn_texts.append((btn, btn_text.strip()))
                            
                        # 按照我们的优先级顺序 (加>减>乘) 去按钮里找
                        for ans in possible_answers:
                            for btn, txt in btn_texts:
                                if txt == ans:
                                    print(f"[*] 按照优先级，找到正确答案按钮 '{txt}'，正在点击...")
                                    await btn.click()
                                    clicked = True
                                    break
                            if clicked:
                                break
                    else:
                        print("[!] OCR 识别不出有效数字，转入后备处理...")
                        
                    if clicked:
                        print("[*] 验证码已解答，重新发送查询...")
                        last_handled_captcha = captcha_id
                        await asyncio.sleep(2) # 等待验证码通过的缓冲时间
                        await send_query() # 重新发送当前的 CPF
                        attempts = 0 # 重置超时计数，继续等待新回复
                        continue
                    else:
                        if possible_answers:
                            print(f"[!] 算出的可能答案 {possible_answers} 都不在按钮中！")
                            
                        # 尝试找出非纯数字的按钮 (通常是 'Trocar captcha' 换一张)
                        change_btn = None
                        for btn in buttons:
                            btn_text = await btn.inner_text()
                            if not btn_text.strip().isdigit():
                                change_btn = btn
                                break
                                
                        if change_btn:
                            print("[*] 点击更换验证码按钮...")
                            last_handled_captcha = captcha_id
                            await change_btn.click()
                            await asyncio.sleep(3)
                            attempts = 0
                            continue
                        else:
                            print("[!] 找不到'换一张'按钮，随机选择第一个答案盲猜...")
                            last_handled_captcha = captcha_id
                            if buttons:
                                await buttons[0].click()
                                await asyncio.sleep(3)
                            attempts = 0
                            continue
                            
                    # 只有在非常极端的情况（没有按钮等）才会跳出循环
                    break

                # 情况3：收到了新消息，但既不含 nome（成功），也不是验证码提示——
                # 这意味着是「查询失败/验证失败」的通用错误回复。
                # 策略：等待 5 分钟后重新发送当前 CPF，持续重试直到成功。
                is_new_msg = (msg_id != pre_query_msg_id)
                is_captcha_msg = (
                    "Muitas requisições" in reply_text
                    or "Seu acesso está suspenso" in reply_text
                    or "captcha" in reply_text.lower()
                    or "errado" in reply_text.lower()
                )
                if is_new_msg and not is_captcha_msg and reply_text.strip() and captcha_id != verification_failed_id:
                    verification_failed_id = captcha_id
                    print(f"[!] 收到验证失败回复（无 nome、无验证码）: {reply_text[:80]!r}")
                    print(f"[*] 5 分钟后重新发送 CPF: {cpf_text} ...")
                    await asyncio.sleep(300)  # 等待 5 分钟
                    await send_query()
                    attempts = 0  # 重置超时计数
                    print(f"[*] 已重新发送，继续等待回复...")
                    continue

                attempts += 1
                
            if "nome" in reply_text.lower():
                # 正常提取
                match = re.search(r'(?i)nome[\s:]+([^\n]+)', reply_text)
                if match:
                    extracted_name = match.group(1).strip()
                    print(f"    -> 成功提取到名字: {extracted_name}")
                    ws.cell(row=row, column=5, value=extracted_name)
                else:
                    print(f"    -> 无法用正则提取出名字。原始回复: {reply_text[:50]}...")
                    ws.cell(row=row, column=5, value="提取失败")
            else:
                if "Muitas requisições em pouco tempo" in reply_text:
                    print(f"    -> 验证码处理未能成功通过。")
                    ws.cell(row=row, column=5, value="遇到验证码且未能通过")
                else:
                    print(f"    -> 等待回复超时或未收到包含 nome 的回复。")
                    ws.cell(row=row, column=5, value="查询超时")
                
            try:
                wb.save(EXCEL_PATH)
            except PermissionError:
                print(f"[!] 保存失败：请不要在 Excel 软件中打开此表格文件！会导致文件被锁定。")
                
            await asyncio.sleep(2)
            row += 1

        print("[*] 所有任务执行完毕！")
        await context.close()

if __name__ == '__main__':
    asyncio.run(main())
