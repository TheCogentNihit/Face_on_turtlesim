"""
image_processor.py
------------------
Pure OpenCV utility that converts an image into a list of drawable paths
for the Turtlesim workspace (0.0 – 11.0 on both axes).

Pipeline:
  1. Load → grayscale → bilateral filter
  2. Canny edge detection
  3. findContours
  4. Ramer-Douglas-Peucker simplification
  5. Coordinate transform  (pixel → turtlesim, Y-flip)
"""

import cv2
import numpy as np
from typing import List, Tuple

# Turtlesim drawable area with a small margin so the turtle stays in bounds
TURTLESIM_MIN = 0.5
TURTLESIM_MAX = 10.5
TURTLESIM_RANGE = TURTLESIM_MAX - TURTLESIM_MIN


def load_and_process(
    image_path: str,
    canny_low: int = 50,
    canny_high: int = 150,
    epsilon_factor: float = 0.005,
    min_contour_len: int = 15,
) -> List[List[Tuple[float, float]]]:
    """
    Load an image and return simplified contour paths in Turtlesim coordinates.

    Parameters
    ----------
    image_path : str
        Absolute path to the input image.
    canny_low, canny_high : int
        Thresholds for the Canny edge detector.
    epsilon_factor : float
        Controls how aggressively contours are simplified.
        Smaller = more detail, larger = fewer points.
    min_contour_len : int
        Minimum pixel-length of a contour to keep (filters noise).

    Returns
    -------
    List of paths, where each path is a list of (x, y) tuples in
    Turtlesim coordinates.
    """
    # --- 1. Load & pre-process -------------------------------------------
    img = cv2.imread(image_path)
    if img is None:
        raise FileNotFoundError(f"Cannot open image: {image_path}")

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # Bilateral filter: smooths flat regions while keeping edges
    gray = cv2.bilateralFilter(gray, d=9, sigmaColor=75, sigmaSpace=75)

    h, w = gray.shape[:2]

    # --- 2. Edge detection -----------------------------------------------
    edges = cv2.Canny(gray, canny_low, canny_high)

    # Optional: dilate edges slightly so nearby edges merge
    kernel = np.ones((2, 2), np.uint8)
    edges = cv2.dilate(edges, kernel, iterations=1)

    # --- 3. Find contours ------------------------------------------------
    contours, _ = cv2.findContours(
        edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE
    )

    # --- 4. Simplify & filter --------------------------------------------
    paths: List[List[Tuple[float, float]]] = []

    for cnt in contours:
        # Skip tiny contours (noise)
        if cv2.arcLength(cnt, closed=False) < min_contour_len:
            continue

        # Ramer-Douglas-Peucker simplification
        epsilon = epsilon_factor * cv2.arcLength(cnt, closed=True)
        approx = cv2.approxPolyDP(cnt, epsilon, closed=False)

        # Need at least 2 points to draw a line
        if len(approx) < 2:
            continue

        # Convert to a list of (x_pixel, y_pixel)
        pixel_pts = [(int(pt[0][0]), int(pt[0][1])) for pt in approx]

        # --- 5. Transform to Turtlesim coordinates -----------------------
        turtlesim_pts = _pixel_to_turtlesim(pixel_pts, w, h)
        paths.append(turtlesim_pts)

    # Sort paths by starting x then y so the drawing is somewhat orderly
    paths.sort(key=lambda p: (p[0][0], p[0][1]))

    return paths


def _pixel_to_turtlesim(
    pixel_pts: List[Tuple[int, int]],
    img_w: int,
    img_h: int,
) -> List[Tuple[float, float]]:
    """
    Map pixel coordinates to the Turtlesim workspace while preserving
    the aspect ratio of the original image.

    Turtlesim coordinate system:
      - x ∈ [0.5, 10.5]   (left → right)
      - y ∈ [0.5, 10.5]   (bottom → top)  ← Y is flipped vs. pixels
    """
    aspect = img_w / img_h

    if aspect >= 1.0:
        # Landscape or square: fill width, center vertically
        scale_x = TURTLESIM_RANGE
        scale_y = TURTLESIM_RANGE / aspect
        offset_x = TURTLESIM_MIN
        offset_y = TURTLESIM_MIN + (TURTLESIM_RANGE - scale_y) / 2.0
    else:
        # Portrait: fill height, center horizontally
        scale_x = TURTLESIM_RANGE * aspect
        scale_y = TURTLESIM_RANGE
        offset_x = TURTLESIM_MIN + (TURTLESIM_RANGE - scale_x) / 2.0
        offset_y = TURTLESIM_MIN

    result = []
    for px, py in pixel_pts:
        x = offset_x + (px / img_w) * scale_x
        y = offset_y + (1.0 - py / img_h) * scale_y  # flip Y
        result.append((x, y))

    return result
