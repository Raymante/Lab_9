import sys
import math

def encode_point(x, y, x_min, y_min, x_max, y_max):
    """Код Сазерленда-Коэна: 4 бита — ЛВНП (Left, Top, Bottom, Right)"""
    code = 0
    if x < x_min:   code |= 1   # слева
    if x > x_max:   code |= 8   # справа
    if y < y_min:   code |= 4   # снизу
    if y > y_max:   code |= 2   # сверху
    return code

def intersect_point(x1, y1, x2, y2, edge, x_min, y_min, x_max, y_max):
    """Найти точку пересечения отрезка с заданной границей окна"""
    if edge == 'left':
        x = x_min
        y = y1 + (y2 - y1) * (x_min - x1) / (x2 - x1) if x2 != x1 else y1
    elif edge == 'right':
        x = x_max
        y = y1 + (y2 - y1) * (x_max - x1) / (x2 - x1) if x2 != x1 else y1
    elif edge == 'bottom':
        y = y_min
        x = x1 + (x2 - x1) * (y_min - y1) / (y2 - y1) if y2 != y1 else x1
    elif edge == 'top':
        y = y_max
        x = x1 + (x2 - x1) * (y_max - y1) / (y2 - y1) if y2 != y1 else x1
    else:
        raise ValueError("Unknown edge")
    return x, y

def cohen_sutherland_clip(x1, y1, x2, y2, x_min, y_min, x_max, y_max):
    """Алгоритм Сазерленда–Коэна. Возвращает (clipped, (x1', y1', x2', y2'))"""
    out_x1, out_y1, out_x2, out_y2 = x1, y1, x2, y2
    code1 = encode_point(x1, y1, x_min, y_min, x_max, y_max)
    code2 = encode_point(x2, y2, x_min, y_min, x_max, y_max)

    while True:
        if (code1 | code2) == 0:
            return True, (out_x1, out_y1, out_x2, out_y2)
        if (code1 & code2) != 0:
            return False, None

        code_out = code1 if code1 != 0 else code2
        x, y = (out_x1, out_y1) if code1 != 0 else (out_x2, out_y2)

        if code_out & 1:   edge = 'left'
        elif code_out & 8: edge = 'right'
        elif code_out & 4: edge = 'bottom'
        elif code_out & 2: edge = 'top'
        else:
            raise RuntimeError("Unexpected code")
        ix, iy = intersect_point(out_x1, out_y1, out_x2, out_y2, edge, x_min, y_min, x_max, y_max)

        if code1 != 0:
            out_x1, out_y1 = ix, iy
            code1 = encode_point(out_x1, out_y1, x_min, y_min, x_max, y_max)
        else:
            out_x2, out_y2 = ix, iy
            code2 = encode_point(out_x2, out_y2, x_min, y_min, x_max, y_max)


def midpoint_clip_recursive(x1, y1, x2, y2, x_min, y_min, x_max, y_max, eps=1e-5):
    """Рекурсивная реализация алгоритма разбиения средней точкой"""
    def inside(x, y):
        return x_min <= x <= x_max and y_min <= y <= y_max

    def trivial_reject(x1, y1, x2, y2):
        if x1 < x_min and x2 < x_min: return True
        if x1 > x_max and x2 > x_max: return True
        if y1 < y_min and y2 < y_min: return True
        if y1 > y_max and y2 > y_max: return True
        return False

    def clip_segment(a1, b1, a2, b2):
        if trivial_reject(a1, b1, a2, b2):
            return False, None
        if inside(a1, b1) and inside(a2, b2):
            return True, (a1, b1, a2, b2)
        if math.hypot(a2 - a1, b2 - b1) < eps:
            if inside((a1 + a2)/2, (b1 + b2)/2):
                return True, ((a1 + a2)/2, (b1 + b2)/2, (a1 + a2)/2, (b1 + b2)/2)
            else:
                return False, None

        mx = (a1 + a2) / 2
        my = (b1 + b2) / 2

        vis1, seg1 = clip_segment(a1, b1, mx, my)
        vis2, seg2 = clip_segment(mx, my, a2, b2)

        if vis1 and vis2:
            return True, (seg1[0], seg1[1], seg2[2], seg2[3])
        elif vis1:
            return True, seg1
        elif vis2:
            return True, seg2
        else:
            return False, None

    return clip_segment(x1, y1, x2, y2)

def draw_ppm(segments, x_min, y_min, x_max, y_max, filename="output.ppm"):
    scale = 10
    img_w = int((x_max - x_min) * scale) + 1
    img_h = int((y_max - y_min) * scale) + 1

    if img_w <= 0 or img_h <= 0:
        print("Ошибка: некорректные размеры окна")
        return

    pixels = [[[255, 255, 255] for _ in range(img_w)] for _ in range(img_h)]

    def set_pixel(px, py, color):
        if 0 <= px < img_w and 0 <= py < img_h:
            pixels[py][px] = color

    for i in range(img_w):
        set_pixel(i, 0, [0, 0, 0])
        set_pixel(i, img_h - 1, [0, 0, 0])
    for j in range(img_h):
        set_pixel(0, j, [0, 0, 0])
        set_pixel(img_w - 1, j, [0, 0, 0])

    for seg in segments:
        if seg is None:
            continue
        x1, y1, x2, y2 = seg
        def to_img(x, y):
            px = int((x - x_min) * scale)
            py = int((y_max - y) * scale)  # Y вверх
            return px, py

        px1, py1 = to_img(x1, y1)
        px2, py2 = to_img(x2, y2)
        dx = abs(px2 - px1)
        dy = abs(py2 - py1)
        sx = 1 if px1 < px2 else -1
        sy = 1 if py1 < py2 else -1
        err = dx - dy

        x, y = px1, py1
        while True:
            set_pixel(x, y, [255, 0, 0]) 
            if x == px2 and y == py2:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    with open(filename, "w") as f:
        f.write("P3\n")
        f.write(f"{img_w} {img_h}\n")
        f.write("255\n")
        for row in pixels:
            for r, g, b in row:
                f.write(f"{r} {g} {b} ")
            f.write("\n")
    print(f"Изображение сохранено в {filename}")


def main():
    print("=== Алгоритмы отсечения отрезков ===")
    print("Введите координаты окна: x_min y_min x_max y_max")
    x_min, y_min, x_max, y_max = map(float, input().split())

    if x_min > x_max:
        x_min, x_max = x_max, x_min
    if y_min > y_max:
        y_min, y_max = y_max, y_min

    print("Введите количество отрезков:")
    n = int(input())
    segments = []
    for i in range(n):
        print(f"Отрезок {i+1}: x1 y1 x2 y2")
        coords = list(map(float, input().split()))
        segments.append(coords)

    print("Выберите алгоритм:")
    print("1 — Сазерленда-Коэна")
    print("2 — Разбиение средней точкой")
    choice = input().strip()

    clipped_segments = []

    for seg in segments:
        x1, y1, x2, y2 = seg
        if choice == "1":
            visible, result = cohen_sutherland_clip(x1, y1, x2, y2, x_min, y_min, x_max, y_max)
        elif choice == "2":
            visible, result = midpoint_clip_recursive(x1, y1, x2, y2, x_min, y_min, x_max, y_max)
        else:
            print("Неверный выбор")
            return

        if visible:
            clipped_segments.append(result)
        else:
            clipped_segments.append(None)

    draw_ppm(clipped_segments, x_min, y_min, x_max, y_max, "clipped.ppm")

if __name__ == "__main__":
    main()