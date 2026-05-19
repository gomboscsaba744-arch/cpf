from PIL import Image
import io

with open("real_captcha.png", 'rb') as f:
    image_bytes = f.read()
    
img = Image.open(io.BytesIO(image_bytes)).convert('L')
pixels = img.load()
for x in range(img.width):
    for y in range(img.height):
        pixels[x, y] = 255 if pixels[x, y] > 160 else 0
        
profile = []
for x in range(img.width):
    col_sum = sum(1 for y in range(img.height) if pixels[x, y] == 255)
    profile.append(col_sum)

for x in range(img.width):
    print(f"{x}: {'*' * profile[x]}")

