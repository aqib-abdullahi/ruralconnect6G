
import uuid
from datetime import datetime, timezone

from geoalchemy2 import Geography
from geoalchemy2.shape import to_shape
from sqlalchemy.dialects.postgresql import UUID

from app.extensions import db


class Community(db.Model):
    __tablename__ = "communities"

    id = db.Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )
    created_at = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )
    name = db.Column(db.String(150), nullable=False)
    state = db.Column(db.String(100), nullable=False)
    lga = db.Column(db.String(100), nullable=False)
    location = db.Column(
        Geography(geometry_type="POINT", srid=4326),
        nullable=False
    )
    population = db.Column(db.Integer, nullable=True)
    area_km2 = db.Column(db.Float, nullable=True)
    description = db.Column(db.Text, nullable=True) 
    
    def to_dict(self):
        point = to_shape(self.location)
        
        return {
            "id": str(self.id),
            "created_at": (
                self.created_at.isoformat()
                if self.created_at
                else None
            ),
            "name": self.name,
            "state": self.state,
            "lga": self.lga,
            "location": {
                "latitude": point.y,
                "longitude": point.x
            },
            "population": self.population,
            "area_km2": self.area_km2,
            "description": self.description
        }

    @property
    def latitude(self):
        from geoalchemy2.functions import ST_Y
        return db.session.scalar(ST_Y(self.location))

    @property
    def longitude(self):
        from geoalchemy2.functions import ST_X
        return db.session.scalar(ST_X(self.location))
