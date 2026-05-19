from PIL import Image
import io

with open("real_captcha.png", 'rb') as f:
    image_bytes = f.read()

img = Image.open(io.BytesIO(image_bytes)).convert('L')
pixels = img.load()
w, h = img.size

# 二值化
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
            # BFS
            comp_pixels = []
            q = [(x, y)]
            visited[x][y] = True
            while q:
                cx, cy = q.pop(0)
                comp_pixels.append((cx, cy))
                # 8-way connectivity
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        if dx == 0 and dy == 0: continue
                        nx, ny = cx + dx, cy + dy
                        if 0 <= nx < w and 0 <= ny < h:
                            if binary[nx][ny] == 1 and not visited[nx][ny]:
                                visited[nx][ny] = True
                                q.append((nx, ny))
            
            if len(comp_pixels) > 5: # Filter tiny noise
                xs = [p[0] for p in comp_pixels]
                ys = [p[1] for p in comp_pixels]
                box = (min(xs), min(ys), max(xs), max(ys))
                components.append({'box': box, 'pixels': comp_pixels})

components = sorted(components, key=lambda c: c['box'][0])
print(f"Found {len(components)} components")
for i, c in enumerate(components):
    box = c['box']
    bw = box[2] - box[0] + 1
    bh = box[3] - box[1] + 1
    print(f"Comp {i}: x={box[0]}, y={box[1]}, w={bw}, h={bh}, area={len(c['pixels'])}")
