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
            
            if len(comp_pixels) >= 5: # Filter noise
                xs = [p[0] for p in comp_pixels]
                ys = [p[1] for p in comp_pixels]
                box = (min(xs), min(ys), max(xs), max(ys))
                # cx is center of bounding box
                cx = (box[0] + box[2]) / 2
                components.append({'box': box, 'cx': cx, 'area': len(comp_pixels)})

# Assume ddddocr gives us centers of digits
# From previous test: 6 is around x=84..100 -> c1 = 92
# 5 is around x=152..167 -> c2 = 160
c1 = 92
c2 = 160
gap_center = (c1 + c2) / 2

# Find component closest to gap_center
best_comp = None
min_dist = 9999
for c in components:
    dist = abs(c['cx'] - gap_center)
    if dist < min_dist:
        min_dist = dist
        best_comp = c

box = best_comp['box']
op_w = box[2] - box[0] + 1
op_h = box[3] - box[1] + 1

print(f"Closest component has cx={best_comp['cx']}, dist={min_dist}")
print(f"Operator bounds: w={op_w}, h={op_h}")
if op_h <= 8 or op_w > op_h * 1.5:
    print("Detected: -")
else:
    print("Detected: +")
