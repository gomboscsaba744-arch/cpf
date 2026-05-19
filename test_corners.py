def check_corners(grid):
    w = len(grid[0])
    h = len(grid)
    
    tl = sum(grid[y][x] for y in range(h//4) for x in range(w//4))
    tr = sum(grid[y][x] for y in range(h//4) for x in range(w - w//4, w))
    bl = sum(grid[y][x] for y in range(h - h//4, h) for x in range(w//4))
    br = sum(grid[y][x] for y in range(h - h//4, h) for x in range(w - w//4, w))
    
    print(f"Corners: TL={tl}, TR={tr}, BL={bl}, BR={br}")
    print(f"Total corner pixels: {tl+tr+bl+br}")

print("=== PLUS ===")
plus = [[0]*10 for _ in range(10)]
for i in range(10): plus[4][i] = 1; plus[i][4] = 1
check_corners(plus)

print("\n=== CROSS (x) ===")
cross = [[0]*10 for _ in range(10)]
for i in range(10): cross[i][i] = 1; cross[i][9-i] = 1
check_corners(cross)

print("\n=== STAR (*) ===")
star = [[0]*10 for _ in range(10)]
for i in range(10): star[i][i] = 1; star[i][9-i] = 1; star[4][i] = 1; star[i][4] = 1
check_corners(star)
