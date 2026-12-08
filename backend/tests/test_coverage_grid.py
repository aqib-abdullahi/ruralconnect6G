import numpy as np
import pytest

from app.services.wireless.coverage_grid import generate_coverage_grid

def test_grid_returns_two_dimensional_coordinates():
    grid = generate_coverage_grid(radius_m=1000, resolution_m=250)

    assert grid.ndim == 2
    assert grid.shape[1] == 2

def test_all_grid_points_are_within_radius():
    radius = 1000

    grid = generate_coverage_grid(
        radius_m=radius,
        resolution_m=250,
    )

    distances = np.linalg.norm(grid, axis=1)

    assert np.all(distances <= radius)

def test_grid_contains_base_station_origin():
    grid = generate_coverage_grid(
        radius_m=1000,
        resolution_m=250,
    )

    assert np.any(np.all(grid == [0, 0], axis=1))

def test_grid_is_symmetric_around_origin():
    grid = generate_coverage_grid(
        radius_m=500,
        resolution_m=250,
    )

    points = {tuple(point) for point in grid}

    for x, y in points:
        assert (-x, -y) in points

@pytest.mark.parametrize(
    "radius,resolution",
    [
        (0, 100),
        (-100, 100),
        (100, 0),
        (100, -10),
    ],
)
def test_grid_rejects_non_positive_values(radius, resolution):
    with pytest.raises(ValueError):
        generate_coverage_grid(radius, resolution)

@pytest.mark.parametrize(
    "radius,resolution",
    [
        (float("inf"), 100),
        (100, float("nan")),
        ("100", 10),
    ],
)
def test_grid_rejects_invalid_numeric_values(radius, resolution):
    with pytest.raises(ValueError):
        generate_coverage_grid(radius, resolution)
        
def test_grid_rejects_excessive_number_of_points():
    with pytest.raises(ValueError, match="Grid configuration is too large"):
        generate_coverage_grid(
            radius_m=100000,
            resolution_m=1,
        )