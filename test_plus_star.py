# Simulate a + and an x in a grid
def print_grid(grid):
    for row in grid:
        print(''.join(['#' if c else '.' for c in row]))

print("=== PLUS ===")
plus = [[0]*10 for _ in range(10)]
for i in range(10):
    plus[4][i] = 1 # horizontal
    plus[i][4] = 1 # vertical

print_grid(plus)
col_4_sum = sum(plus[r][4] for r in range(10))
print(f"Center column sum for PLUS: {col_4_sum} (Height is 10)")

print("\n=== CROSS (x) ===")
cross = [[0]*10 for _ in range(10)]
for i in range(10):
    cross[i][i] = 1
    cross[i][9-i] = 1

print_grid(cross)
col_4_sum = sum(cross[r][4] for r in range(10))
print(f"Center column sum for CROSS: {col_4_sum} (Height is 10)")

print("\n=== STAR (*) ===")
star = [[0]*10 for _ in range(10)]
for i in range(10):
    star[i][i] = 1
    star[i][9-i] = 1
    star[4][i] = 1 # horizontal
    star[i][4] = 1 # vertical

print_grid(star)
col_4_sum = sum(star[r][4] for r in range(10))
print(f"Center column sum for STAR: {col_4_sum} (Height is 10)")
