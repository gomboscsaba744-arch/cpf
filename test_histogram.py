import ddddocr
from PIL import Image
import io

with open("real_captcha.png", 'rb') as f:
    image_bytes = f.read()

det = ddddocr.DdddOcr(det=True, show_ad=False)
poses = det.detection(image_bytes)
poses = sorted(poses, key=lambda b: b[0])
poses = [b for b in poses if b[2]-b[0] > 15 and b[3]-b[1] > 15]

if len(poses) >= 2:
    box1, box2 = poses[0], poses[1]
    img = Image.open(io.BytesIO(image_bytes)).convert('L')
    pixels = img.load()
    for x in range(img.width):
        for y in range(img.height):
            pixels[x, y] = 255 if pixels[x, y] > 160 else 0
            
    x_start, x_end = box1[2], box2[0]
    y_start, y_end = min(box1[1], box2[1]), max(box1[3], box2[3])
    
    op_img = img.crop((x_start, y_start, x_end, y_end))
    op_pixels = op_img.load()
    
    text_pixels = [(x, y) for x in range(op_img.width) for y in range(op_img.height) if op_pixels[x, y] == 255]
    
    if text_pixels:
        ys = [p[1] for p in text_pixels]
        import statistics
        median_y = statistics.median(ys)
        
        # Count how many pixels are within +/- 3 of the median Y
        band_pixels = [y for y in ys if abs(y - median_y) <= 3]
        ratio = len(band_pixels) / len(ys)
        print(f"Total white pixels: {len(ys)}")
        print(f"Pixels in median band: {len(band_pixels)}")
        print(f"Ratio: {ratio:.2f}")
