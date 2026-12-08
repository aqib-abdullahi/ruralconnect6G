import pytest
from flask import Flask

from app.api.routes import api
from app.services.wireless.coverage_service import CoverageService

@pytest.fixture
def client():
    app = Flask(__name__)
    app.register_blueprint(api, url_prefix="/api")

    return app.test_client()

@pytest.fixture
def valid_payload():
    return {
        "reference_signal_power_dbm": 20,
        "radius_m": 1000,
        "resolution_m": 250,
        "user_terminal_height_m": 1.5,
        "condition": "los",
        "average_building_height_m": 5,
        "average_street_width_m": 20,
        "seed": 42,
    }

def test_coverage_endpoint_returns_success(client, valid_payload, monkeypatch):
    expected_result = {
        "base_station": {"id": "test-station"},
        "simulation": {"evaluated_points": 48},
    }

    def mock_simulation(**kwargs):
        return expected_result

    monkeypatch.setattr(
        CoverageService,
        "simulate_base_station_coverage",
        mock_simulation,
    )

    response = client.post(
        "/api/base-stations/test-station/coverage",
        json=valid_payload,
    )

    assert response.status_code == 200
    assert response.json["message"] == (
        "Coverage simulation completed successfully."
    )
    assert response.json["simulation"]["evaluated_points"] == 48

def test_coverage_endpoint_rejects_missing_reference_signal_power(
    client,
    valid_payload,
):
    valid_payload.pop("reference_signal_power_dbm")

    response = client.post(
        "/api/base-stations/test-station/coverage",
        json=valid_payload,
    )

    assert response.status_code == 400
    assert "required" in response.json["message"]

@pytest.mark.parametrize(
    "field,value",
    [
        ("radius_m", -100),
        ("resolution_m", 0),
        ("user_terminal_height_m", -1),
        ("average_building_height_m", 0),
        ("average_street_width_m", -5),
        ("reference_signal_power_dbm", True),
        ("radius_m", "1000"),
        ("resolution_m", float("nan")),
        ("reference_signal_power_dbm", float("inf")),
    ],
)
def test_coverage_endpoint_rejects_invalid_numeric_parameters(
    client,
    valid_payload,
    field,
    value,
):
    valid_payload[field] = value

    response = client.post(
        "/api/base-stations/test-station/coverage",
        json=valid_payload,
    )

    assert response.status_code == 400

@pytest.mark.parametrize("condition", ["invalid", 123, None])
def test_coverage_endpoint_rejects_invalid_condition(
    client,
    valid_payload,
    condition,
):
    valid_payload["condition"] = condition

    response = client.post(
        "/api/base-stations/test-station/coverage",
        json=valid_payload,
    )

    assert response.status_code == 400

@pytest.mark.parametrize("seed", [-1, 1.5, True, "42"])
def test_coverage_endpoint_rejects_invalid_seed(
    client,
    valid_payload,
    seed,
):
    valid_payload["seed"] = seed

    response = client.post(
        "/api/base-stations/test-station/coverage",
        json=valid_payload,
    )

    assert response.status_code == 400

def test_coverage_endpoint_rejects_nonexistent_base_station(
    client,
    valid_payload,
    monkeypatch,
):
    def mock_simulation(**kwargs):
        raise ValueError("Base station not found.")

    monkeypatch.setattr(
        CoverageService,
        "simulate_base_station_coverage",
        mock_simulation,
    )

    response = client.post(
        "/api/base-stations/nonexistent/coverage",
        json=valid_payload,
    )

    assert response.status_code == 404
    assert response.json["message"] == "Base station not found."