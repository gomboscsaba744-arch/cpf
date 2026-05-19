import ddddocr
from PIL import Image

det = ddddocr.DdddOcr(det=True)
with open("real_captcha.png", 'rb') as f:
    img_bytes = f.read()
    
poses = det.detection(img_bytes)
print(poses)

ocr = ddddocr.DdddOcr()
print(ocr.classification(img_bytes))
