from collections import deque
from dataclasses import dataclass
from io import BytesIO

import numpy as np
from PIL import Image


MAX_IMAGE_SIZE = 900


@dataclass
class Region:
    x: int
    y: int
    width: int
    height: int
    area: int

    def as_dict(self):
        return {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "area": self.area,
        }


def load_image(file_bytes):
    image = Image.open(BytesIO(file_bytes)).convert("RGB")
    image.thumbnail((MAX_IMAGE_SIZE, MAX_IMAGE_SIZE))
    return image


def rgb_to_grayscale(rgb_array):
    red = rgb_array[:, :, 0]
    green = rgb_array[:, :, 1]
    blue = rgb_array[:, :, 2]
    return (0.299 * red + 0.587 * green + 0.114 * blue).astype(np.float32)


def sobel_edges(grayscale):
    padded = np.pad(grayscale, 1, mode="edge")
    gx = (
        -padded[:-2, :-2]
        - 2 * padded[1:-1, :-2]
        - padded[2:, :-2]
        + padded[:-2, 2:]
        + 2 * padded[1:-1, 2:]
        + padded[2:, 2:]
    )
    gy = (
        -padded[:-2, :-2]
        - 2 * padded[:-2, 1:-1]
        - padded[:-2, 2:]
        + padded[2:, :-2]
        + 2 * padded[2:, 1:-1]
        + padded[2:, 2:]
    )
    return np.sqrt((gx * gx) + (gy * gy))


def dominant_colors(rgb_array, color_count=5):
    pixels = rgb_array.reshape(-1, 3).astype(np.uint8)
    quantized = (pixels // 32) * 32
    packed = (
        quantized[:, 0].astype(np.uint32) << 16
        | quantized[:, 1].astype(np.uint32) << 8
        | quantized[:, 2].astype(np.uint32)
    )
    values, counts = np.unique(packed, return_counts=True)
    top_indexes = np.argsort(counts)[-color_count:][::-1]
    total = len(pixels)

    colors = []
    for index in top_indexes:
        value = int(values[index])
        colors.append(
            {
                "hex": f"#{(value >> 16) & 255:02x}{(value >> 8) & 255:02x}{value & 255:02x}",
                "percent": round((int(counts[index]) / total) * 100, 2),
            }
        )
    return colors


def find_regions(edge_map):
    threshold = max(45.0, float(np.percentile(edge_map, 88)))
    mask = edge_map >= threshold
    height, width = mask.shape
    visited = np.zeros(mask.shape, dtype=bool)
    min_area = max(35, int(width * height * 0.0015))
    regions = []

    for start_y in range(height):
        for start_x in range(width):
            if visited[start_y, start_x] or not mask[start_y, start_x]:
                continue

            queue = deque([(start_x, start_y)])
            visited[start_y, start_x] = True
            min_x = max_x = start_x
            min_y = max_y = start_y
            area = 0

            while queue:
                x, y = queue.popleft()
                area += 1
                min_x = min(min_x, x)
                max_x = max(max_x, x)
                min_y = min(min_y, y)
                max_y = max(max_y, y)

                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if nx < 0 or ny < 0 or nx >= width or ny >= height:
                        continue
                    if visited[ny, nx] or not mask[ny, nx]:
                        continue
                    visited[ny, nx] = True
                    queue.append((nx, ny))

            region_width = max_x - min_x + 1
            region_height = max_y - min_y + 1
            if area >= min_area and region_width >= 5 and region_height >= 5:
                regions.append(Region(min_x, min_y, region_width, region_height, area))

    regions.sort(key=lambda region: region.area, reverse=True)
    return regions[:12]


def describe_image(brightness, contrast, saturation, edge_density):
    if brightness < 75:
        lighting = "dark"
    elif brightness > 180:
        lighting = "bright"
    else:
        lighting = "balanced"

    if saturation > 70:
        color = "colorful"
    elif saturation < 28:
        color = "muted"
    else:
        color = "natural"

    if edge_density > 18:
        detail = "busy"
    elif edge_density < 6:
        detail = "minimal"
    else:
        detail = "moderately detailed"

    if contrast > 65:
        contrast_label = "high contrast"
    elif contrast < 32:
        contrast_label = "soft contrast"
    else:
        contrast_label = "medium contrast"

    return f"{lighting}, {color}, {detail}, {contrast_label}"


def analyze_image(file_bytes):
    image = load_image(file_bytes)
    rgb = np.asarray(image).astype(np.float32)
    grayscale = rgb_to_grayscale(rgb)
    edges = sobel_edges(grayscale)
    edge_threshold = max(45.0, float(np.percentile(edges, 88)))
    edge_density = float(np.mean(edges >= edge_threshold) * 100)

    max_channel = np.max(rgb, axis=2)
    min_channel = np.min(rgb, axis=2)
    saturation = np.divide(
        max_channel - min_channel,
        max_channel,
        out=np.zeros_like(max_channel),
        where=max_channel != 0,
    )
    brightness = float(np.mean(grayscale))
    contrast = float(np.std(grayscale))
    average_saturation = float(np.mean(saturation) * 100)

    return {
        "width": image.width,
        "height": image.height,
        "summary": describe_image(brightness, contrast, average_saturation, edge_density),
        "metrics": {
            "brightness": round(brightness, 2),
            "contrast": round(contrast, 2),
            "saturation": round(average_saturation, 2),
            "edge_density": round(edge_density, 2),
        },
        "dominant_colors": dominant_colors(rgb.astype(np.uint8)),
        "regions": [region.as_dict() for region in find_regions(edges)],
    }
