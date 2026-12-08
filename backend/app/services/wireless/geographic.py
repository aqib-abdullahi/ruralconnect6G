import math

EARTH_RADIUS_M = 6_371_000

def local_to_geographic(x_m, y_m, origin_latitude, origin_longitude):
    """
    Convert local Cartesian coordinates (metres) to geographic coordinates.

    x_m: East-West displacement in metres.
    y_m: North-South displacement in metres.
    origin_latitude: Base-station latitude in degrees.
    origin_longitude: Base-station longitude in degrees.

    Returns:
        Dictionary containing latitude and longitude.
    """

    values = (x_m, y_m, origin_latitude, origin_longitude)

    try:
        x_m, y_m, origin_latitude, origin_longitude = (
            float(value) for value in values
        )
    except (TypeError, ValueError):
        raise ValueError("All coordinates must be numeric.")

    if not all(math.isfinite(value) for value in (
        x_m, y_m, origin_latitude, origin_longitude
    )):
        raise ValueError("All coordinates must be finite.")

    if not -90 <= origin_latitude <= 90:
        raise ValueError("Invalid origin latitude.")

    if not -180 <= origin_longitude <= 180:
        raise ValueError("Invalid origin longitude.")

    latitude_rad = math.radians(origin_latitude)
    longitude_rad = math.radians(origin_longitude)

    angular_distance = math.hypot(x_m, y_m) / EARTH_RADIUS_M
    bearing = math.atan2(x_m, y_m)

    destination_latitude = math.asin(
        math.sin(latitude_rad) * math.cos(angular_distance)
        + math.cos(latitude_rad)
        * math.sin(angular_distance)
        * math.cos(bearing)
    )

    destination_longitude = longitude_rad + math.atan2(
        math.sin(bearing)
        * math.sin(angular_distance)
        * math.cos(latitude_rad),
        math.cos(angular_distance)
        - math.sin(latitude_rad) * math.sin(destination_latitude)
    )

    return {
        "latitude": math.degrees(destination_latitude),
        "longitude": (
            math.degrees(destination_longitude) + 540
        ) % 360 - 180
    }