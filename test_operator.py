import ddddocr
from PIL import Image

det = ddddocr.DdddOcr(det=True, show_ad=False)
with open("real_captcha.png", 'rb') as f:
    img_bytes = f.read()

poses = det.detection(img_bytes)
print("Boxes:", poses)

# Sort boxes by x coordinate
poses = sorted(poses, key=lambda b: b[0])
# Filter out tiny boxes (noise)
poses = [b for b in poses if b[2]-b[0] > 15 and b[3]-b[1] > 15]
print("Filtered boxes:", poses)

if len(poses) >= 2:
    box1 = poses[0]
    box2 = poses[1]
    
    img = Image.open("real_captcha.png").convert('L')
    pixels = img.load()
    width, height = img.size
    for x in range(width):
        for y in range(height):
            pixels[x, y] = 255 if pixels[x, y] > 160 else 0
            
    # Cropping the space between the two boxes
    x_start = box1[2]
    x_end = box2[0]
    
    y_start = min(box1[1], box2[1])
    y_end = max(box1[3], box2[3])
    
    op_img = img.crop((x_start, y_start, x_end, y_end))
    op_img.save("operator.png")
    
    # Count black pixels
    op_pixels = op_img.load()
    black_pixels = []
    for x in range(op_img.width):
        for y in range(op_img.height):
            if op_pixels[x, y] == 0:
                black_pixels.append((x, y))
                
    if black_pixels:
        xs = [p[0] for p in black_pixels]
        ys = [p[1] for p in black_pixels]
        w = max(xs) - min(xs)
        h = max(ys) - min(ys)
        print(f"Operator bounding box: width={w}, height={h}")
        if w > h * 2:
            print("Guessed Operator: -")
        elif h > w * 0.5:
            print("Guessed Operator: +")
    else:
        print("No black pixels in operator area.")

