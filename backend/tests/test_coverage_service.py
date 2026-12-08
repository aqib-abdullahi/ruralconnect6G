from types import SimpleNamespace
from unittest.mock import patch

import pytest

from app.services.wireless.coverage_service import CoverageService

@pytest.fixture
def mock_base_station():
    return SimpleNamespace(
        id="test-station-id",
        name="Test Base Station",
        status="candidate",
        frequency_mhz=700,
        antenna_height_m=35,
        location=SimpleNamespace(),
        to_dict=lambda: {
            "id": "test-station-id",
            "name": "Test Base Station",
        },
    )

@patch("app.services.wireless.coverage_service.evaluate_coverage_grid")
@patch("app.services.wireless.coverage_service.generate_coverage_grid")
@patch("app.services.wireless.coverage_service.to_shape")
@patch("app.services.wireless.coverage_service.BaseStationService.get_base_station")
def test_successful_coverage_simulation(
    mock_get_station,
    mock_to_shape,
    mock_generate_grid,
    mock_evaluate,
    mock_base_station,
):
    mock_get_station.return_value = mock_base_station
    mock_to_shape.return_value = SimpleNamespace(
        x=12.48,
        y=9.20,
    )
    mock_generate_grid.return_value = [[0, 100], [100, 0]]

    expected_simulation = {
        "condition": "los",
        "evaluated_points": 2,
        "points": [],
    }
    mock_evaluate.return_value = expected_simulation

    result = CoverageService.simulate_base_station_coverage(
        base_station_id="test-station-id",
        reference_signal_power_dbm=20,
        seed=42,
    )

    assert result["base_station"]["name"] == "Test Base Station"
    assert result["simulation"] == expected_simulation

    mock_generate_grid.assert_called_once_with(
        radius_m=1000,
        resolution_m=250,
    )

    mock_evaluate.assert_called_once()

    simulation_args = mock_evaluate.call_args.kwargs

    assert simulation_args["frequency_mhz"] == 700
    assert simulation_args["base_station_height_m"] == 35
    assert simulation_args["reference_signal_power_dbm"] == 20
    assert simulation_args["origin_latitude"] == 9.20
    assert simulation_args["origin_longitude"] == 12.48
    assert simulation_args["seed"] == 42

@patch("app.services.wireless.coverage_service.BaseStationService.get_base_station")
def test_missing_base_station_is_rejected(mock_get_station):
    mock_get_station.return_value = None

    with pytest.raises(ValueError, match="Base station not found"):
        CoverageService.simulate_base_station_coverage(
            base_station_id="missing-id",
            reference_signal_power_dbm=20,
        )

@patch("app.services.wireless.coverage_service.BaseStationService.get_base_station")
def test_rejected_base_station_is_not_simulated(
    mock_get_station,
    mock_base_station,
):
    mock_base_station.status = "rejected"
    mock_get_station.return_value = mock_base_station

    with patch(
        "app.services.wireless.coverage_service.evaluate_coverage_grid"
    ) as mock_evaluate:
        with pytest.raises(ValueError, match="rejected base station"):
            CoverageService.simulate_base_station_coverage(
                base_station_id="test-station-id",
                reference_signal_power_dbm=20,
            )

        mock_evaluate.assert_not_called()

@patch("app.services.wireless.coverage_service.evaluate_coverage_grid")
@patch("app.services.wireless.coverage_service.generate_coverage_grid")
@patch("app.services.wireless.coverage_service.to_shape")
@patch("app.services.wireless.coverage_service.BaseStationService.get_base_station")
def test_nlos_parameters_are_forwarded(
    mock_get_station,
    mock_to_shape,
    mock_generate_grid,
    mock_evaluate,
    mock_base_station,
):
    mock_get_station.return_value = mock_base_station
    mock_to_shape.return_value = SimpleNamespace(
        x=12.48,
        y=9.20,
    )
    mock_generate_grid.return_value = [[0, 100]]
    mock_evaluate.return_value = {"condition": "nlos"}

    CoverageService.simulate_base_station_coverage(
        base_station_id="test-station-id",
        reference_signal_power_dbm=20,
        radius_m=2000,
        resolution_m=500,
        condition="nlos",
        seed=42,
    )

    mock_generate_grid.assert_called_once_with(
        radius_m=2000,
        resolution_m=500,
    )

    assert mock_evaluate.call_args.kwargs["condition"] == "nlos"
    assert mock_evaluate.call_args.kwargs["seed"] == 42
