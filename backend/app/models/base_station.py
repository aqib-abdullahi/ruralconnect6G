
import uuid

from geoalchemy2 import Geography
from geoalchemy2.shape import to_shape
# from geoalchemy2.elements import WKTElement

from app.extensions import db


class BaseStation(db.Model):
    """Represent a candidate or deployed wireless base station."""

    __tablename__ = "base_stations"
    

    id = db.Column(db.Uuid, primary_key=True, default=uuid.uuid4)
    name = db.Column(db.String(120), nullable=False)
    location = db.Column(
        Geography(geometry_type="POINT", srid=4326),
        nullable=False
    )
    technology = db.Column(db.String(30), nullable=False)
    transmission_power_dbm = db.Column(db.Float, nullable=False)
    frequency_mhz = db.Column(db.Float, nullable=False)
    antenna_height_m = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="candidate")

    def to_dict(self):
        """Convert base-station record into a JSON-compatible dictionary."""

        point = to_shape(self.location)

        return {
            "id": str(self.id),
            "name": self.name,
            "location": {
                "latitude": point.y,
                "longitude": point.x
            },
            "technology": self.technology,
            "transmission_power_dbm": self.transmission_power_dbm,
            "frequency_mhz": self.frequency_mhz,
            "antenna_height_m": self.antenna_height_m,
            "status": self.status
        }