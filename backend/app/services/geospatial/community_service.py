from geoalchemy2 import Geography
from geoalchemy2.elements import WKTElement
from sqlalchemy import cast, func

from app.extensions import db
from app.models.community import Community


class CommunityService:
    """Manage community records in PostgreSQL."""

    @staticmethod
    def _validate_data(data):
        required_fields = {
            "name", "state", "lga", "latitude", "longitude"
        }

        allowed_fields = required_fields | {
            "population", "area_km2", "description"
        }

        missing = required_fields - data.keys()
        if missing:
            raise ValueError(
                f"Missing required fields: {', '.join(sorted(missing))}"
            )

        unknown = data.keys() - allowed_fields
        if unknown:
            raise ValueError(
                f"Unsupported fields: {', '.join(sorted(unknown))}"
            )

        validated = {}

        for field in ("name", "state", "lga"):
            value = data[field]

            if not isinstance(value, str) or not value.strip():
                raise ValueError(
                    f"{field} must be a non-empty string."
                )

            validated[field] = value.strip()

        for field, minimum, maximum in (
            ("latitude", -90, 90),
            ("longitude", -180, 180),
        ):
            value = data[field]

            if isinstance(value, bool):
                raise ValueError(f"{field} must be a number.")

            try:
                value = float(value)
            except (TypeError, ValueError):
                raise ValueError(f"{field} must be a number.")

            import math
            if not math.isfinite(value):
                raise ValueError(f"{field} must be finite.")

            if not minimum <= value <= maximum:
                raise ValueError(
                    f"{field} must be between {minimum} and {maximum}."
                )

            validated[field] = value

        population = data.get("population")

        if population is not None:
            if isinstance(population, bool) or not isinstance(population, int):
                raise ValueError("Population must be an integer.")

            if population < 0:
                raise ValueError("Population cannot be negative.")

        validated["population"] = population

        area = data.get("area_km2")

        if area is not None:
            if isinstance(area, bool):
                raise ValueError("Area must be a number.")

            try:
                area = float(area)
            except (TypeError, ValueError):
                raise ValueError("Area must be a number.")

            import math
            if not math.isfinite(area) or area < 0:
                raise ValueError("Area must be a finite, non-negative number.")

        validated["area_km2"] = area

        description = data.get("description")

        if description is not None and not isinstance(description, str):
            raise ValueError("Description must be a string.")

        validated["description"] = description

        return validated

    def create_community(self, data):
        validated = self._validate_data(data)

        location = WKTElement(
            f"POINT({validated['longitude']} {validated['latitude']})",
            srid=4326
        )

        community = Community(
            name=validated["name"],
            state=validated["state"],
            lga=validated["lga"],
            location=location,
            population=validated["population"],
            area_km2=validated["area_km2"],
            description=validated["description"]
        )

        db.session.add(community)
        db.session.commit()
        db.session.refresh(community)

        return community

    def get_community(self, community_id):
        return db.session.get(Community, community_id)

    def list_communities(self):
        return db.session.scalars(
            db.select(Community).order_by(Community.name)
        ).all()
    
    @staticmethod
    def get_community_statistics(latitude=None, longitude=None, radius=None):
        """Return aggregate statistics for all or nearby communities."""

        query = db.select(
            func.count(Community.id),
            func.coalesce(func.sum(Community.population), 0),
            func.count(Community.population),
            func.avg(Community.population)
        )

        # Applies geographic filtering when coordinates are provided.
        if (
            latitude is not None
            and longitude is not None
            and radius is not None
        ):
            search_point = cast(
                WKTElement(
                    f"POINT({longitude} {latitude})",
                    srid=4326
                ),
                Geography(geometry_type="POINT", srid=4326)
            )

            query = query.where(
                func.ST_DWithin(
                    Community.location,
                    search_point,
                    radius
                )
            )

        result = db.session.execute(query).one()

        total_communities = result[0]
        total_population = result[1]
        communities_with_population = result[2]
        average_population = result[3]

        return {
            "total_communities": total_communities,
            "total_population": int(total_population),
            "communities_with_population": communities_with_population,
            "average_population": (
                round(float(average_population), 2)
                if average_population is not None
                else 0
            )
        }

    def update_community(self, community_id, data):
        community = self.get_community(community_id)

        if community is None:
            return None

        current = {
            "name": community.name,
            "state": community.state,
            "lga": community.lga,
            "latitude": community.to_dict()["location"]["latitude"],
            "longitude": community.to_dict()["location"]["longitude"],
            "population": community.population,
            "area_km2": community.area_km2,
            "description": community.description
        }

        updated = current | data
        validated = self._validate_data(updated)

        community.name = validated["name"]
        community.state = validated["state"]
        community.lga = validated["lga"]
        community.location = WKTElement(
            f"POINT({validated['longitude']} {validated['latitude']})",
            srid=4326
        )
        community.population = validated["population"]
        community.area_km2 = validated["area_km2"]
        community.description = validated["description"]

        db.session.commit()
        db.session.refresh(community)

        return community

    def delete_community(self, community_id):
        community = self.get_community(community_id)

        if community is None:
            return None

        db.session.delete(community)
        db.session.commit()

        return community
    
    def find_nearby_communities(self, latitude, longitude, radius):
        
        search_point = cast(
            WKTElement(
                f"POINT({longitude} {latitude})",
                srid=4326
            ),
            Geography(geometry_type="POINT", srid=4326)
        )
        
        query = (
            db.select(Community)
            .where(
                func.ST_DWithin(
                    Community.location,
                    search_point,
                    radius
                )
            )
            .order_by(
                func.ST_Distance(
                    Community.location,
                    search_point
                )
            )
        )
        
        return db.session.scalars(query).all()