import math
import numpy as np


MAX_GRID_POINTS = 500

def generate_coverage_grid(radius_m, resolution_m):
    """Generate a circular grid of points around a base station.

    Coordinates are local x/y offsets in metres relative
    to the base station.
    """

    try:
        if not math.isfinite(radius_m) or not math.isfinite(resolution_m):
            raise ValueError("Radius and resolution must be finite.")
    except TypeError:
        raise ValueError("Radius and resolution must be numeric.") from None

    if radius_m <= 0:
        raise ValueError("Radius must be greater than zero.")

    if resolution_m <= 0:
        raise ValueError("Resolution must be greater than zero.")

    steps = int(radius_m // resolution_m)
    
    # preventing large grids that could cause performance issues
    side_length = 2 * steps + 1
    
    if side_length ** 2 > MAX_GRID_POINTS:
        raise ValueError(
            f"Grid configuration is too large. "
            f"Maximum evaluated points: {MAX_GRID_POINTS}."
        )

    coordinates = np.arange(-steps, steps + 1) * resolution_m

    x_grid, y_grid = np.meshgrid(coordinates, coordinates)

    points = np.column_stack((
        x_grid.ravel(),
        y_grid.ravel(),
    ))

    distances = np.linalg.norm(points, axis=1)

    coverage_grid = points[distances <= radius_m]
    
    if len(coverage_grid) > MAX_GRID_POINTS:
        raise ValueError(
            f"Grid contains too many points. "
            f"Maximum allowed: {MAX_GRID_POINTS}."
        )

    return coverage_grid