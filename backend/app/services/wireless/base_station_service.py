
import math
import uuid

from geoalchemy2 import Geography
from geoalchemy2.elements import WKTElement
from sqlalchemy import cast

from app.extensions import db
from app.models.base_station import BaseStation


class BaseStationService:
    """Manage wireless base-station records."""

    ALLOWED_TECHNOLOGIES = {"4G", "5G", "6G"}
    ALLOWED_STATUSES = {"candidate", "active", "rejected"}

    @staticmethod
    def _validate_data(data):
        """Validate base-station input data."""

        required_fields = {
            "name",
            "latitude",
            "longitude",
            "technology",
            "transmission_power_dbm",
            "frequency_mhz",
            "antenna_height_m"
        }

        missing = required_fields - data.keys()

        if missing:
            raise ValueError(
                f"Missing required fields: {', '.join(sorted(missing))}"
            )

        if not isinstance(data["name"], str) or not data["name"].strip():
            raise ValueError("Name must be a non-empty string.")

        technology = data["technology"]

        if technology not in BaseStationService.ALLOWED_TECHNOLOGIES:
            raise ValueError("Technology must be 4G, 5G or 6G.")

        status = data.get("status", "candidate")

        if status not in BaseStationService.ALLOWED_STATUSES:
            raise ValueError("Invalid base-station status.")

        try:
            latitude = float(data["latitude"])
            longitude = float(data["longitude"])
            power = float(data["transmission_power_dbm"])
            frequency = float(data["frequency_mhz"])
            antenna_height = float(data["antenna_height_m"])
        except (TypeError, ValueError):
            raise ValueError("Coordinates and technical parameters must be numbers.")

        values = {
            "latitude": latitude,
            "longitude": longitude,
            "transmission power": power,
            "frequency": frequency,
            "antenna height": antenna_height
        }

        if not all(math.isfinite(value) for value in values.values()):
            raise ValueError("All numeric values must be finite.")

        if not -90 <= latitude <= 90:
            raise ValueError("Invalid latitude.")

        if not -180 <= longitude <= 180:
            raise ValueError("Invalid longitude.")

        if power <= 0:
            raise ValueError("Transmission power must be positive.")

        if frequency <= 0:
            raise ValueError("Frequency must be positive.")

        if antenna_height <= 0:
            raise ValueError("Antenna height must be positive.")

        return {
            "name": data["name"].strip(),
            "latitude": latitude,
            "longitude": longitude,
            "technology": technology,
            "transmission_power_dbm": power,
            "frequency_mhz": frequency,
            "antenna_height_m": antenna_height,
            "status": status
        }

    @staticmethod
    def create_base_station(data):
        """Create and persist a base-station record."""

        validated = BaseStationService._validate_data(data)

        location = WKTElement(
            f"POINT({validated['longitude']} {validated['latitude']})",
            srid=4326
        )

        base_station = BaseStation(
            name=validated["name"],
            location=location,
            technology=validated["technology"],
            transmission_power_dbm=validated["transmission_power_dbm"],
            frequency_mhz=validated["frequency_mhz"],
            antenna_height_m=validated["antenna_height_m"],
            status=validated["status"]
        )

        db.session.add(base_station)
        db.session.commit()

        return base_station

    @staticmethod
    def list_base_stations():
        """Return all base stations, ordered by name."""

        query = db.select(BaseStation).order_by(BaseStation.name)

        return db.session.scalars(query).all()

    @staticmethod
    def get_base_station(base_station_id):
        """Retrieve a base station by its UUID."""

        try:
            station_id = uuid.UUID(str(base_station_id))
        except (ValueError, TypeError, AttributeError):
            return None

        return db.session.get(BaseStation, station_id)
    
    @staticmethod
    def find_nearby_base_stations(latitude, longitude, radius):
        """Find base stations within a radius, ordered by distance."""

        search_point = cast(
            WKTElement(
                f"POINT({longitude} {latitude})",
                srid=4326
            ),
            Geography(geometry_type="POINT", srid=4326)
        )

        query = (
            db.select(BaseStation)
            .where(
                db.func.ST_DWithin(
                    BaseStation.location,
                    search_point,
                    radius
                )
            )
            .order_by(
                db.func.ST_Distance(
                    BaseStation.location,
                    search_point
                )
            )
        )

        return db.session.scalars(query).all()