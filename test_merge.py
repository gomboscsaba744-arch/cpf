from PIL import Image
import io

with open("real_captcha.png", 'rb') as f:
    image_bytes = f.read()

img = Image.open(io.BytesIO(image_bytes)).convert('L')
pixels = img.load()
w, h = img.size

binary = [[0]*h for _ in range(w)]
for x in range(w):
    for y in range(h):
        if pixels[x, y] > 160:
            binary[x][y] = 1

visited = [[False]*h for _ in range(w)]
components = []

for x in range(w):
    for y in range(h):
        if binary[x][y] == 1 and not visited[x][y]:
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
                        if 0 <= nx < w and 0 <= ny < h:
                            if binary[nx][ny] == 1 and not visited[nx][ny]:
                                visited[nx][ny] = True
                                q.append((nx, ny))
            
            if len(comp_pixels) > 0:
                xs = [p[0] for p in comp_pixels]
                ys = [p[1] for p in comp_pixels]
                box = (min(xs), min(ys), max(xs), max(ys))
                components.append({'box': box, 'pixels': comp_pixels, 'area': len(comp_pixels)})

# Find candidate digits
digits = [c for c in components if c['area'] > 40 and c['box'][3] - c['box'][1] > 15]
digits = sorted(digits, key=lambda c: c['box'][0])

if len(digits) >= 2:
    d1 = digits[0]['box']
    d2 = digits[1]['box']
    
    op_xmin = d1[2] + 2
    op_xmax = d2[0] - 2
    
    op_comps = []
    for c in components:
        cx = (c['box'][0] + c['box'][2]) / 2
        if op_xmin <= cx <= op_xmax and c['area'] > 3:
            op_comps.append(c)
            
    if op_comps:
        all_xs = []
        all_ys = []
        for c in op_comps:
            all_xs.extend([p[0] for p in c['pixels']])
            all_ys.extend([p[1] for p in c['pixels']])
            
        op_w = max(all_xs) - min(all_xs) + 1
        op_h = max(all_ys) - min(all_ys) + 1
        
        print(f"Operator bounds: w={op_w}, h={op_h}")
        if op_h <= 8 or op_w > op_h * 1.5:
            print("Detected: -")
        else:
            print("Detected: +")
    else:
        print("No operator components found")
else:
    print("Not enough digits found")

