from PIL import Image, ImageOps
import io
import ddddocr

det = ddddocr.DdddOcr(det=True, show_ad=False)
ocr = ddddocr.DdddOcr(show_ad=False)

with open("real_captcha.png", 'rb') as f:
    image_bytes = f.read()

img = Image.open(io.BytesIO(image_bytes)).convert('L')
pixels = img.load()
for x in range(img.width):
    for y in range(img.height):
        pixels[x, y] = 255 if pixels[x, y] > 160 else 0

poses = det.detection(image_bytes)
digit_boxes = [b for b in poses if b[3] - b[1] > 20]
digit_boxes = sorted(digit_boxes, key=lambda b: b[0])

for i, box in enumerate(digit_boxes[:2]):
    x1, y1, x2, y2 = box
    # pad by 10 pixels
    x1 = max(0, x1 - 10)
    y1 = max(0, y1 - 10)
    x2 = min(img.width, x2 + 10)
    y2 = min(img.height, y2 + 10)
    
    crop = img.crop((x1, y1, x2, y2))
    
    byte_arr = io.BytesIO()
    crop.save(byte_arr, format='PNG')
    res = ocr.classification(byte_arr.getvalue())
    print(f"Digit {i+1} OCR result: {res}")
