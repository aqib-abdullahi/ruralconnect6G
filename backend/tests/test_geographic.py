import math
import pytest

from app.services.wireless.geographic import local_to_geographic

ORIGIN_LATITUDE = 9.20
ORIGIN_LONGITUDE = 12.48

def test_origin_returns_original_coordinates():
    result = local_to_geographic(
        0, 0, ORIGIN_LATITUDE, ORIGIN_LONGITUDE
    )

    assert result["latitude"] == pytest.approx(ORIGIN_LATITUDE)
    assert result["longitude"] == pytest.approx(ORIGIN_LONGITUDE)

def test_positive_x_moves_east():
    result = local_to_geographic(
        100, 0, ORIGIN_LATITUDE, ORIGIN_LONGITUDE
    )

    assert result["longitude"] > ORIGIN_LONGITUDE
    assert result["latitude"] == pytest.approx(ORIGIN_LATITUDE)

def test_negative_x_moves_west():
    result = local_to_geographic(
        -100, 0, ORIGIN_LATITUDE, ORIGIN_LONGITUDE
    )

    assert result["longitude"] < ORIGIN_LONGITUDE

def test_positive_y_moves_north():
    result = local_to_geographic(
        0, 100, ORIGIN_LATITUDE, ORIGIN_LONGITUDE
    )

    assert result["latitude"] > ORIGIN_LATITUDE

def test_negative_y_moves_south():
    result = local_to_geographic(
        0, -100, ORIGIN_LATITUDE, ORIGIN_LONGITUDE
    )

    assert result["latitude"] < ORIGIN_LATITUDE

def test_displacement_preserves_approximate_distance():
    result = local_to_geographic(
        300, 400, ORIGIN_LATITUDE, ORIGIN_LONGITUDE
    )

    lat1 = math.radians(ORIGIN_LATITUDE)
    lon1 = math.radians(ORIGIN_LONGITUDE)
    lat2 = math.radians(result["latitude"])
    lon2 = math.radians(result["longitude"])

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    distance = 6_371_000 * 2 * math.asin(math.sqrt(a))

    assert distance == pytest.approx(500, abs=0.01)

@pytest.mark.parametrize(
    "coordinates",
    [
        (0, 0, 91, 12),
        (0, 0, 9, 181),
        (float("nan"), 0, 9, 12),
        (0, float("inf"), 9, 12),
        ("invalid", 0, 9, 12),
    ],
)
def test_invalid_coordinates_are_rejected(coordinates):
    with pytest.raises(ValueError):
        local_to_geographic(*coordinates)