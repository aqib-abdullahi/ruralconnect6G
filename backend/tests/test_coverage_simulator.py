import numpy as np
import pytest

from app.services.wireless.coverage_grid import generate_coverage_grid
from app.services.wireless.coverage_simulator import evaluate_coverage_grid
from app.services.wireless.geographic import local_to_geographic


reference_signal_power = 20

@pytest.fixture
def grid():
    return generate_coverage_grid(
        radius_m=1000,
        resolution_m=250,
    )

def test_evaluator_returns_expected_structure(grid):
    result = evaluate_coverage_grid(
        grid, 700, 35, 1.5, reference_signal_power, seed=42
    )

    assert result["condition"] == "los"
    assert result["total_grid_points"] == 49
    assert result["evaluated_points"] == 48
    assert result["excluded_points"] == 1
    assert len(result["points"]) == 48

def test_all_evaluated_points_are_at_least_10m_away(grid):
    result = evaluate_coverage_grid(
        grid, 700, 35, 1.5, reference_signal_power, seed=42
    )

    assert all(
        point["distance_2d_m"] >= 10
        for point in result["points"]
    )

def test_received_power_matches_path_loss(grid):
    # transmit_power = 43
    reference_signal_power = 20

    result = evaluate_coverage_grid(
        grid, 700, 35, 1.5, reference_signal_power, seed=42
    )

    for point in result["points"]:
        expected = round(
            reference_signal_power - point["path_loss_db"], 2
        )

        assert point["received_power_dbm"] == expected

def test_simulation_is_reproducible(grid):
    first = evaluate_coverage_grid(
        grid, 700, 35, 1.5, reference_signal_power, seed=42
    )

    second = evaluate_coverage_grid(
        grid, 700, 35, 1.5, reference_signal_power, seed=42
    )

    assert first == second

def test_nlos_scenario(grid):
    result = evaluate_coverage_grid(
        grid,
        700,
        35,
        1.5,
        reference_signal_power,
        condition="nlos",
        seed=42,
    )

    assert result["condition"] == "nlos"
    assert len(result["points"]) == 48

def test_invalid_condition_is_rejected(grid):
    with pytest.raises(ValueError):
        evaluate_coverage_grid(
            grid, 700, 35, 1.5, reference_signal_power,
            condition="invalid",
        )

def test_invalid_coordinate_shape_is_rejected():
    with pytest.raises(ValueError):
        evaluate_coverage_grid(
            [1, 2, 3], 700, 35, 1.5, reference_signal_power,
        )

def test_grid_with_no_valid_points_is_rejected():
    coordinates = np.array([
        [0, 0],
        [5, 0],
        [0, 5],
    ])

    with pytest.raises(ValueError):
        evaluate_coverage_grid(
            coordinates, 700, 35, 1.5, reference_signal_power
        )


def test_simulation_includes_geographic_coordinates(grid):
    origin_latitude = 9.20
    origin_longitude = 12.48

    result = evaluate_coverage_grid(
        grid,
        700,
        35,
        1.5,
        reference_signal_power,
        seed=42,
        origin_latitude=origin_latitude,
        origin_longitude=origin_longitude,
    )

    assert all(
        point["latitude"] is not None
        and point["longitude"] is not None
        for point in result["points"]
    )

def test_geographic_coordinates_match_local_coordinates(grid):
    origin_latitude = 9.20
    origin_longitude = 12.48

    result = evaluate_coverage_grid(
        grid,
        700,
        35,
        1.5,
        reference_signal_power,
        seed=42,
        origin_latitude=origin_latitude,
        origin_longitude=origin_longitude,
    )

    first_point = result["points"][0]

    expected = local_to_geographic(
        first_point["x_m"],
        first_point["y_m"],
        origin_latitude,
        origin_longitude,
    )

    assert first_point["latitude"] == pytest.approx(
        round(expected["latitude"], 7)
    )
    assert first_point["longitude"] == pytest.approx(
        round(expected["longitude"], 7)
    )

def test_geographic_coordinates_are_none_without_origin(grid):
    result = evaluate_coverage_grid(
        grid, 700, 35, 1.5, reference_signal_power, seed=42
    )

    assert all(
        point["latitude"] is None
        and point["longitude"] is None
        for point in result["points"]
    )

def test_origin_coordinates_must_be_provided_together(grid):
    with pytest.raises(ValueError):
        evaluate_coverage_grid(
            grid,
            700,
            35,
            1.5,
            reference_signal_power,
            origin_latitude=9.20,
        )