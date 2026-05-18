from collections import deque
from io import BytesIO

import numpy as np
from PIL import Image


MAX_IMAGE_SIZE = 900
COLOR_NAMES = {
    "red": np.array([220, 55, 55]),
    "orange": np.array([230, 140, 45]),
    "yellow": np.array([220, 205, 55]),
    "green": np.array([65, 160, 90]),
    "cyan": np.array([55, 180, 190]),
    "blue": np.array([70, 105, 210]),
    "purple": np.array([140, 85, 185]),
    "pink": np.array([215, 105, 165]),
    "white": np.array([235, 235, 235]),
    "gray": np.array([130, 130, 130]),
    "black": np.array([35, 35, 35]),
    "brown": np.array([130, 85, 45]),
}


def load_rgb(file_bytes):
    image = Image.open(BytesIO(file_bytes)).convert("RGB")
    image.thumbnail((MAX_IMAGE_SIZE, MAX_IMAGE_SIZE))
    return image, np.asarray(image).astype(np.float32)


def grayscale(rgb):
    return (0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]).astype(np.float32)


def sobel(gray):
    padded = np.pad(gray, 1, mode="edge")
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


def build_object_mask(rgb):
    gray = grayscale(rgb)
    edges = sobel(gray)
    max_channel = np.max(rgb, axis=2)
    min_channel = np.min(rgb, axis=2)
    saturation = np.divide(
        max_channel - min_channel,
        max_channel,
        out=np.zeros_like(max_channel),
        where=max_channel != 0,
    )

    edge_mask = edges >= max(42.0, float(np.percentile(edges, 86)))
    color_mask = saturation >= 0.18
    dark_light_mask = np.abs(gray - float(np.median(gray))) >= max(22.0, float(np.std(gray) * 0.55))
    mask = edge_mask | (color_mask & dark_light_mask)
    return smooth_mask(mask)


def smooth_mask(mask):
    padded = np.pad(mask.astype(np.uint8), 1, mode="constant")
    neighbor_count = (
        padded[:-2, :-2]
        + padded[:-2, 1:-1]
        + padded[:-2, 2:]
        + padded[1:-1, :-2]
        + padded[1:-1, 1:-1]
        + padded[1:-1, 2:]
        + padded[2:, :-2]
        + padded[2:, 1:-1]
        + padded[2:, 2:]
    )
    return neighbor_count >= 3


def connected_components(mask):
    height, width = mask.shape
    visited = np.zeros(mask.shape, dtype=bool)
    min_area = max(80, int(width * height * 0.002))
    components = []

    for start_y in range(height):
        for start_x in range(width):
            if visited[start_y, start_x] or not mask[start_y, start_x]:
                continue

            queue = deque([(start_x, start_y)])
            visited[start_y, start_x] = True
            pixels = []
            min_x = max_x = start_x
            min_y = max_y = start_y

            while queue:
                x, y = queue.popleft()
                pixels.append((x, y))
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

            box_width = max_x - min_x + 1
            box_height = max_y - min_y + 1
            area = len(pixels)
            if area >= min_area and box_width >= 12 and box_height >= 12:
                components.append(
                    {
                        "x": min_x,
                        "y": min_y,
                        "width": box_width,
                        "height": box_height,
                        "area": area,
                        "pixels": pixels,
                    }
                )

    components.sort(key=lambda item: item["area"], reverse=True)
    return components[:15]


def closest_color_name(rgb_values):
    color = np.mean(rgb_values, axis=0)
    distances = {
        name: float(np.linalg.norm(color - reference))
        for name, reference in COLOR_NAMES.items()
    }
    return min(distances, key=distances.get)


def classify_shape(component):
    width = component["width"]
    height = component["height"]
    area = component["area"]
    fill_ratio = area / max(1, width * height)
    aspect_ratio = width / max(1, height)

    if fill_ratio > 0.72 and 0.72 <= aspect_ratio <= 1.3:
        return "solid object"
    if fill_ratio > 0.54 and (aspect_ratio > 1.65 or aspect_ratio < 0.6):
        return "long object"
    if 0.35 <= fill_ratio <= 0.72 and 0.75 <= aspect_ratio <= 1.35:
        return "round object"
    if fill_ratio < 0.38 and area > 180:
        return "outlined object"
    return "object"


def score_detection(component, image_area):
    size_score = min(1.0, component["area"] / max(1, image_area * 0.08))
    box_score = min(1.0, (component["width"] * component["height"]) / max(1, image_area * 0.18))
    return round(max(0.25, min(0.99, 0.45 + size_score * 0.35 + box_score * 0.2)), 2)


def detect_objects(file_bytes):
    image, rgb = load_rgb(file_bytes)
    mask = build_object_mask(rgb)
    components = connected_components(mask)
    image_area = image.width * image.height
    detections = []

    for component in components:
        xs = [pixel[0] for pixel in component["pixels"]]
        ys = [pixel[1] for pixel in component["pixels"]]
        component_colors = rgb[ys, xs]
        color_name = closest_color_name(component_colors)
        shape = classify_shape(component)

        detections.append(
            {
                "label": f"{color_name} {shape}",
                "confidence": score_detection(component, image_area),
                "x": component["x"],
                "y": component["y"],
                "width": component["width"],
                "height": component["height"],
                "area": component["area"],
            }
        )

    return {
        "width": image.width,
        "height": image.height,
        "count": len(detections),
        "detections": detections,
    }
