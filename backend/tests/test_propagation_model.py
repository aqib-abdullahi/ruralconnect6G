import pytest
import numpy as np

from app.services.wireless.propagation_model import (
    calculate_3d_distance,
    calculate_rma_los_path_loss,
    calculate_rma_nlos_path_loss,
    calculate_rma_los_probability,
    calculate_rma_shadow_fading_std,
    apply_shadow_fading,
    calculate_rma_breakpoint_distance,
    calculate_rma_received_path_loss,
    calculate_rma_shadow_fading_correlation,
    calculate_spatial_correlation_matrix,
    generate_correlated_shadow_fading,
    calculate_received_power_from_path_loss,
    classify_rsrp,
    evaluate_coverage_point,
)


def test_rma_los_path_loss():
    """Verify the RMa LOS calculation against our known result."""

    result = calculate_rma_los_path_loss(
        distance_2d_m=5000,
        frequency_mhz=3500,
        base_station_height_m=30,
        user_terminal_height_m=1.5,
    )

    assert result == 126.51

def test_rma_nlos_path_loss():
    result = calculate_rma_nlos_path_loss(
        distance_2d_m=5000,
        frequency_mhz=3500,
        base_station_height_m=30,
        user_terminal_height_m=1.5,
    )

    assert result == 159.23


def test_nlos_path_loss_is_never_below_los():
    distances = [500, 1000, 2000, 5000]

    for distance in distances:
        los = calculate_rma_los_path_loss(
            distance, 3500, 30, 1.5
        )

        nlos = calculate_rma_nlos_path_loss(
            distance, 3500, 30, 1.5
        )

        assert nlos >= los


def test_rma_los_rejects_invalid_frequency():
    with pytest.raises(ValueError):
        calculate_rma_los_path_loss(
            distance_2d_m=5000,
            frequency_mhz=100,
            base_station_height_m=30,
            user_terminal_height_m=1.5,
        )

def test_rma_nlos_rejects_frequency_boundaries():
    for frequency in [500, 30000]:
        with pytest.raises(ValueError):
            calculate_rma_nlos_path_loss(
                distance_2d_m=5000,
                frequency_mhz=frequency,
                base_station_height_m=30,
                user_terminal_height_m=1.5,
            )

def test_rma_nlos_rejects_invalid_distance():
    for distance in [9, 5001]:
        with pytest.raises(ValueError):
            calculate_rma_nlos_path_loss(
                distance_2d_m=distance,
                frequency_mhz=3500,
                base_station_height_m=30,
                user_terminal_height_m=1.5,
            )

def test_rma_nlos_rejects_invalid_heights():
    invalid_inputs = [
        {"base_station_height_m": 9, "user_terminal_height_m": 1.5},
        {"base_station_height_m": 151, "user_terminal_height_m": 1.5},
        {"base_station_height_m": 30, "user_terminal_height_m": 0.9},
        {"base_station_height_m": 30, "user_terminal_height_m": 11},
    ]

    for heights in invalid_inputs:
        with pytest.raises(ValueError):
            calculate_rma_nlos_path_loss(
                distance_2d_m=1000,
                frequency_mhz=3500,
                **heights,
            )

def test_rma_nlos_rejects_invalid_environment_parameters():
    invalid_inputs = [
        {"average_building_height_m": 4, "average_street_width_m": 20},
        {"average_building_height_m": 51, "average_street_width_m": 20},
        {"average_building_height_m": 5, "average_street_width_m": 4},
        {"average_building_height_m": 5, "average_street_width_m": 51},
    ]

    for environment in invalid_inputs:
        with pytest.raises(ValueError):
            calculate_rma_nlos_path_loss(
                distance_2d_m=1000,
                frequency_mhz=3500,
                base_station_height_m=30,
                user_terminal_height_m=1.5,
                **environment,
            )

def test_rma_nlos_rejects_non_finite_inputs():
    invalid_values = [float("nan"), float("inf"), float("-inf")]

    parameters = [
        "distance_2d_m",
        "frequency_mhz",
        "base_station_height_m",
        "user_terminal_height_m",
        "average_building_height_m",
        "average_street_width_m",
    ]

    valid_inputs = {
        "distance_2d_m": 1000,
        "frequency_mhz": 3500,
        "base_station_height_m": 30,
        "user_terminal_height_m": 1.5,
        "average_building_height_m": 5,
        "average_street_width_m": 20,
    }

    for parameter in parameters:
        for value in invalid_values:
            test_inputs = valid_inputs.copy()
            test_inputs[parameter] = value

            with pytest.raises(ValueError):
                calculate_rma_nlos_path_loss(**test_inputs)
                
def test_rma_los_rejects_non_finite_inputs():
    invalid_values = [float("nan"), float("inf"), float("-inf")]

    parameters = [
        "distance_2d_m",
        "frequency_mhz",
        "base_station_height_m",
        "user_terminal_height_m",
        "average_building_height_m",
    ]

    valid_inputs = {
        "distance_2d_m": 1000,
        "frequency_mhz": 3500,
        "base_station_height_m": 30,
        "user_terminal_height_m": 1.5,
        "average_building_height_m": 5,
    }

    for parameter in parameters:
        for value in invalid_values:
            test_inputs = valid_inputs.copy()
            test_inputs[parameter] = value

            with pytest.raises(ValueError):
                calculate_rma_los_path_loss(**test_inputs)

def test_3d_distance_rejects_non_finite_inputs():
    invalid_values = [float("nan"), float("inf"), float("-inf")]

    valid_inputs = {
        "distance_2d_m": 1000,
        "base_station_height_m": 30,
        "user_terminal_height_m": 1.5,
    }

    for parameter in valid_inputs:
        for value in invalid_values:
            test_inputs = valid_inputs.copy()
            test_inputs[parameter] = value

            with pytest.raises(ValueError):
                calculate_3d_distance(**test_inputs)
                
def test_rma_los_path_loss_across_breakpoint():
    before_breakpoint = calculate_rma_los_path_loss(
        distance_2d_m=3000,
        frequency_mhz=3500,
        base_station_height_m=30,
        user_terminal_height_m=1.5,
    )

    after_breakpoint = calculate_rma_los_path_loss(
        distance_2d_m=3500,
        frequency_mhz=3500,
        base_station_height_m=30,
        user_terminal_height_m=1.5,
    )

    assert before_breakpoint == 118.02
    assert after_breakpoint == 120.31
    assert after_breakpoint > before_breakpoint

def test_rma_los_probability_at_minimum_distance():
    result = calculate_rma_los_probability(10)

    assert result == 1.0


def test_rma_los_probability_at_1010_metres():
    result = calculate_rma_los_probability(1010)

    assert result == 0.367879


def test_rma_los_probability_decreases_with_distance():
    distances = [10, 500, 1000, 2000, 5000]

    probabilities = [
        calculate_rma_los_probability(distance)
        for distance in distances
    ]

    for i in range(len(probabilities) - 1):
        assert probabilities[i] > probabilities[i + 1]

def test_rma_los_probability_rejects_invalid_distance():
    for distance in [9, 10001]:
        with pytest.raises(ValueError):
            calculate_rma_los_probability(distance)
            
def test_rma_los_probability_rejects_non_finite_inputs():
    invalid_values = [float("nan"), float("inf"), float("-inf")]

    for value in invalid_values:
        with pytest.raises(ValueError):
            calculate_rma_los_probability(value)

def test_rma_shadow_fading_los_before_breakpoint():
    result = calculate_rma_shadow_fading_std(
        "LOS", 3000, 3298.67
    )
    assert result == 4.0


def test_rma_shadow_fading_los_after_breakpoint():
    result = calculate_rma_shadow_fading_std(
        "LOS", 3500, 3298.67
    )
    assert result == 6.0


def test_rma_shadow_fading_los_at_breakpoint():
    result = calculate_rma_shadow_fading_std(
        "LOS", 3298.67, 3298.67
    )
    assert result == 6.0


def test_rma_shadow_fading_nlos():
    result = calculate_rma_shadow_fading_std("NLOS", 5000)
    assert result == 8.0


def test_rma_shadow_fading_rejects_invalid_condition():
    with pytest.raises(ValueError):
        calculate_rma_shadow_fading_std("INVALID", 1000)


def test_rma_shadow_fading_rejects_invalid_distance():
    with pytest.raises(ValueError):
        calculate_rma_shadow_fading_std("LOS", 9, 3298.67)


def test_rma_shadow_fading_rejects_missing_breakpoint():
    with pytest.raises(ValueError):
        calculate_rma_shadow_fading_std("LOS", 1000)


def test_rma_shadow_fading_rejects_non_finite_distance():
    with pytest.raises(ValueError):
        calculate_rma_shadow_fading_std("NLOS", float("nan"))
        
def test_apply_shadow_fading_returns_float():
    result = apply_shadow_fading(120.0, 4.0, seed=42)
    assert isinstance(result, float)


def test_apply_shadow_fading_is_reproducible():
    first = apply_shadow_fading(120.0, 4.0, seed=42)
    second = apply_shadow_fading(120.0, 4.0, seed=42)

    assert first == second


def test_apply_shadow_fading_changes_path_loss():
    result = apply_shadow_fading(120.0, 4.0, seed=42)

    assert result != 120.0


def test_apply_shadow_fading_rejects_negative_std():
    with pytest.raises(ValueError):
        apply_shadow_fading(120.0, -4.0)


def test_apply_shadow_fading_rejects_non_finite_inputs():
    with pytest.raises(ValueError):
        apply_shadow_fading(float("nan"), 4.0)

    with pytest.raises(ValueError):
        apply_shadow_fading(120.0, float("inf"))
        
def test_rma_breakpoint_distance():
    result = calculate_rma_breakpoint_distance(
        3500, 30, 1.5
    )
    assert result == pytest.approx(3298.67, abs=0.01)


def test_combined_rma_los_path_loss():
    result = calculate_rma_received_path_loss(
        "LOS", 5000, 3500, 30, 1.5, seed=42
    )

    median = calculate_rma_los_path_loss(
        5000, 3500, 30, 1.5
    )
    expected = apply_shadow_fading(median, 6.0, seed=42)

    assert result == expected


def test_combined_rma_nlos_path_loss():
    result = calculate_rma_received_path_loss(
        "NLOS", 5000, 3500, 30, 1.5, seed=42
    )

    median = calculate_rma_nlos_path_loss(
        5000, 3500, 30, 1.5
    )
    expected = apply_shadow_fading(median, 8.0, seed=42)

    assert result == expected


def test_combined_rma_path_loss_rejects_invalid_condition():
    with pytest.raises(ValueError):
        calculate_rma_received_path_loss(
            "INVALID", 5000, 3500, 30, 1.5
        )


def test_combined_rma_path_loss_is_reproducible():
    first = calculate_rma_received_path_loss(
        "LOS", 5000, 3500, 30, 1.5, seed=42
    )

    second = calculate_rma_received_path_loss(
        "LOS", 5000, 3500, 30, 1.5, seed=42
    )

    assert first == second

def test_rma_los_correlation_at_zero_distance():
    result = calculate_rma_shadow_fading_correlation(0, "LOS")
    assert result == 1.0


def test_rma_nlos_correlation_at_zero_distance():
    result = calculate_rma_shadow_fading_correlation(0, "NLOS")
    assert result == 1.0


def test_rma_los_correlation_at_decorrelation_distance():
    result = calculate_rma_shadow_fading_correlation(37, "LOS")
    assert result == 0.367879


def test_rma_nlos_correlation_at_decorrelation_distance():
    result = calculate_rma_shadow_fading_correlation(50, "NLOS")
    assert result == 0.367879


def test_rma_shadow_fading_correlation_decreases_with_distance():
    near = calculate_rma_shadow_fading_correlation(10, "LOS")
    far = calculate_rma_shadow_fading_correlation(100, "LOS")

    assert near > far


def test_rma_shadow_fading_correlation_rejects_negative_distance():
    with pytest.raises(ValueError):
        calculate_rma_shadow_fading_correlation(-1, "LOS")


def test_rma_shadow_fading_correlation_rejects_invalid_condition():
    with pytest.raises(ValueError):
        calculate_rma_shadow_fading_correlation(100, "INVALID")


def test_rma_shadow_fading_correlation_rejects_non_finite_distance():
    with pytest.raises(ValueError):
        calculate_rma_shadow_fading_correlation(float("inf"), "LOS")

def test_spatial_correlation_matrix_shape():
    result = calculate_spatial_correlation_matrix(
        [(0, 0), (10, 0), (50, 0)],
        "LOS",
    )

    assert result.shape == (3, 3)


def test_spatial_correlation_matrix_diagonal():
    result = calculate_spatial_correlation_matrix(
        [(0, 0), (10, 0), (50, 0)],
        "LOS",
    )

    assert np.allclose(np.diag(result), 1.0)


def test_spatial_correlation_matrix_is_symmetric():
    result = calculate_spatial_correlation_matrix(
        [(0, 0), (10, 0), (50, 0)],
        "LOS",
    )

    assert np.allclose(result, result.T)


def test_spatial_correlation_matrix_uses_nlos_distance():
    result = calculate_spatial_correlation_matrix(
        [(0, 0), (50, 0)],
        "NLOS",
    )

    assert result[0, 1] == pytest.approx(0.367879, abs=0.000001)


def test_spatial_correlation_matrix_rejects_invalid_coordinates():
    with pytest.raises(ValueError):
        calculate_spatial_correlation_matrix(
            [(0, 0), (10,)],
            "LOS",
        )


def test_spatial_correlation_matrix_rejects_invalid_condition():
    with pytest.raises(ValueError):
        calculate_spatial_correlation_matrix(
            [(0, 0), (10, 0)],
            "INVALID",
        )


def test_spatial_correlation_matrix_rejects_non_finite_coordinates():
    with pytest.raises(ValueError):
        calculate_spatial_correlation_matrix(
            [(0, 0), (float("nan"), 10)],
            "LOS",
        )
        
def test_correlated_shadow_fading_output_shape():
    coordinates = [(0, 0), (10, 0), (50, 0)]

    result = generate_correlated_shadow_fading(
        coordinates, "LOS", 4.0, seed=42
    )

    assert result.shape == (3,)


def test_correlated_shadow_fading_is_reproducible():
    coordinates = [(0, 0), (10, 0), (50, 0)]

    first = generate_correlated_shadow_fading(
        coordinates, "LOS", 4.0, seed=42
    )
    second = generate_correlated_shadow_fading(
        coordinates, "LOS", 4.0, seed=42
    )

    assert np.allclose(first, second)


def test_correlated_shadow_fading_changes_with_seed():
    coordinates = [(0, 0), (10, 0), (50, 0)]

    first = generate_correlated_shadow_fading(
        coordinates, "LOS", 4.0, seed=42
    )
    second = generate_correlated_shadow_fading(
        coordinates, "LOS", 4.0, seed=99
    )

    assert not np.allclose(first, second)


def test_correlated_shadow_fading_scales_with_std():
    coordinates = [(0, 0), (10, 0), (50, 0)]

    result_4db = generate_correlated_shadow_fading(
        coordinates, "LOS", 4.0, seed=42
    )
    result_8db = generate_correlated_shadow_fading(
        coordinates, "LOS", 8.0, seed=42
    )

    assert np.allclose(result_8db, result_4db * 2)


def test_correlated_shadow_fading_zero_std():
    coordinates = [(0, 0), (10, 0), (50, 0)]

    result = generate_correlated_shadow_fading(
        coordinates, "LOS", 0.0, seed=42
    )

    assert np.allclose(result, 0.0)


def test_correlated_shadow_fading_rejects_negative_std():
    with pytest.raises(ValueError):
        generate_correlated_shadow_fading(
            [(0, 0), (10, 0)], "LOS", -4.0
        )


def test_correlated_shadow_fading_rejects_invalid_condition():
    with pytest.raises(ValueError):
        generate_correlated_shadow_fading(
            [(0, 0), (10, 0)], "INVALID", 4.0
        )
        
def test_correlated_shadow_fading_preserves_spatial_correlation():
    coordinates = [(0, 0), (10, 0), (50, 0)]

    samples = []

    for seed in range(1500):
        realization = generate_correlated_shadow_fading(
            coordinates,
            "LOS",
            4.0,
            seed=seed,
        )
        samples.append(realization)

    samples = np.asarray(samples)

    empirical_correlation = np.corrcoef(
        samples,
        rowvar=False,
    )

    theoretical_correlation = calculate_spatial_correlation_matrix(
        coordinates,
        "LOS",
    )

    assert np.allclose(
        empirical_correlation,
        theoretical_correlation,
        atol=0.06,
    )

def test_calculate_received_power_from_path_loss():
    result = calculate_received_power_from_path_loss(
        transmit_power_dbm=30,
        path_loss_db=120,
    )

    assert result == -90.0


def test_calculate_received_power_from_path_loss_with_decimal_values():
    result = calculate_received_power_from_path_loss(
        transmit_power_dbm=43.5,
        path_loss_db=117.25,
    )

    assert result == -73.75


def test_calculate_received_power_from_path_loss_rounds_to_two_decimals():
    result = calculate_received_power_from_path_loss(
        transmit_power_dbm=30.123,
        path_loss_db=100.456,
    )

    assert result == -70.33


def test_calculate_received_power_from_path_loss_rejects_non_finite_values():
    with pytest.raises(ValueError):
        calculate_received_power_from_path_loss(float("inf"), 120)

    with pytest.raises(ValueError):
        calculate_received_power_from_path_loss(30, float("nan"))


def test_calculate_received_power_from_path_loss_rejects_non_numeric_values():
    with pytest.raises(ValueError):
        calculate_received_power_from_path_loss("30", 120)
        
@pytest.mark.parametrize(
    "rsrp, expected",
    [
        (-70, "excellent"),
        (-80, "excellent"),
        (-80.01, "good"),
        (-85, "good"),
        (-90, "good"),
        (-90.01, "fair"),
        (-95, "fair"),
        (-100, "fair"),
        (-100.01, "poor"),
        (-105, "poor"),
        (-110, "poor"),
        (-110.01, "no_coverage"),
        (-120, "no_coverage"),
    ],
)
def test_classify_rsrp(rsrp, expected):
    assert classify_rsrp(rsrp) == expected


def test_classify_rsrp_rejects_non_finite_values():
    with pytest.raises(ValueError):
        classify_rsrp(float("nan"))

    with pytest.raises(ValueError):
        classify_rsrp(float("inf"))


def test_classify_rsrp_rejects_non_numeric_values():
    with pytest.raises(ValueError):
        classify_rsrp("good")

def test_evaluate_coverage_point_returns_expected_fields():
    result = evaluate_coverage_point(
        distance_2d_m=1000,
        frequency_mhz=700,
        base_station_height_m=35,
        user_terminal_height_m=1.5,
        transmit_power_dbm=46,
        condition="LOS",
        seed=42,
    )

    expected_fields = {
        "distance_2d_m",
        "distance_3d_m",
        "frequency_mhz",
        "condition",
        "path_loss_db",
        "received_power_dbm",
        "rsrp_dbm",
        "coverage_quality",
    }

    assert set(result.keys()) == expected_fields


def test_evaluate_coverage_point_returns_consistent_received_power():
    result = evaluate_coverage_point(
        distance_2d_m=1000,
        frequency_mhz=700,
        base_station_height_m=35,
        user_terminal_height_m=1.5,
        transmit_power_dbm=46,
        condition="LOS",
        seed=42,
    )

    assert result["received_power_dbm"] == round(
        46 - result["path_loss_db"], 2
    )

    assert result["rsrp_dbm"] == result["received_power_dbm"]


def test_evaluate_coverage_point_is_reproducible():
    parameters = {
        "distance_2d_m": 1000,
        "frequency_mhz": 700,
        "base_station_height_m": 35,
        "user_terminal_height_m": 1.5,
        "transmit_power_dbm": 46,
        "condition": "LOS",
        "seed": 42,
    }

    first = evaluate_coverage_point(**parameters)
    second = evaluate_coverage_point(**parameters)

    assert first == second


def test_evaluate_coverage_point_supports_nlos():
    result = evaluate_coverage_point(
        distance_2d_m=1000,
        frequency_mhz=700,
        base_station_height_m=35,
        user_terminal_height_m=1.5,
        transmit_power_dbm=46,
        condition="NLOS",
        seed=42,
    )

    assert result["condition"] == "NLOS"
    assert result["path_loss_db"] > 0


def test_evaluate_coverage_point_rejects_invalid_condition():
    with pytest.raises(ValueError):
        evaluate_coverage_point(
            distance_2d_m=1000,
            frequency_mhz=700,
            base_station_height_m=35,
            user_terminal_height_m=1.5,
            transmit_power_dbm=46,
            condition="INVALID",
        )