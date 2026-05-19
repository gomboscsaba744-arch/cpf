import ddddocr
from PIL import Image
import io

with open("real_captcha.png", 'rb') as f:
    image_bytes = f.read()
    
det = ddddocr.DdddOcr(det=True, show_ad=False)
poses = det.detection(image_bytes)
poses = [b for b in poses if b[3]-b[1] > 20]
poses = sorted(poses, key=lambda b: b[0])

if len(poses) >= 2:
    box1, box2 = poses[0], poses[1]
    img = Image.open(io.BytesIO(image_bytes)).convert('L')
    pixels = img.load()
    for x in range(img.width):
        for y in range(img.height):
            pixels[x, y] = 255 if pixels[x, y] > 160 else 0
            
    c1 = (box1[0] + box1[2]) / 2
    c2 = (box2[0] + box2[2]) / 2
    gap_center = (c1 + c2) / 2
    
    # The operator is probably located around gap_center
    x_start = int(gap_center - 20)
    x_end = int(gap_center + 20)
    y_start = 0
    y_end = img.height
    
    op_img = img.crop((x_start, y_start, x_end, y_end))
    op_pixels = op_img.load()
    
    text_pixels = [(x, y) for x in range(op_img.width) for y in range(op_img.height) if op_pixels[x, y] == 255]
    
    if text_pixels:
        xs = sorted([p[0] for p in text_pixels])
        ys = sorted([p[1] for p in text_pixels])
        
        idx_10_x, idx_90_x = int(len(xs) * 0.1), int(len(xs) * 0.9)
        idx_10_y, idx_90_y = int(len(ys) * 0.1), int(len(ys) * 0.9)
        
        w = max(1, xs[idx_90_x] - xs[idx_10_x])
        h = max(1, ys[idx_90_y] - ys[idx_10_y])
        
        print(f"w: {w}, h: {h}")
        if w > h * 2.5:
            print("Detected: -")
        elif h > w * 0.3:
            print("Detected: +")
    else:
        print("No pixels found")

