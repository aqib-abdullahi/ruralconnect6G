from geoalchemy2.shape import to_shape

from app.services.wireless.base_station_service import BaseStationService
from app.services.wireless.coverage_grid import generate_coverage_grid
from app.services.wireless.coverage_simulator import evaluate_coverage_grid

class CoverageService:
    """Run coverage simulations using persisted base-station data."""

    @staticmethod
    def simulate_base_station_coverage(base_station_id,
                                       reference_signal_power_dbm,
                                       radius_m=1000,
                                       resolution_m=250,
                                       user_terminal_height_m=1.5,
                                       condition="los",
                                       average_building_height_m=5,
                                       average_street_width_m=20,
                                       seed=None,
                                       ):
        """Simulate coverage around a stored base station."""

        base_station = BaseStationService.get_base_station(base_station_id)

        if base_station is None:
            raise ValueError("Base station not found.")

        if base_station.status == "rejected":
            raise ValueError(
                "Cannot simulate coverage for a rejected base station."
            )

        point = to_shape(base_station.location)

        grid = generate_coverage_grid(
            radius_m=radius_m,
            resolution_m=resolution_m,
        )

        simulation = evaluate_coverage_grid(
            coordinates=grid,
            frequency_mhz=base_station.frequency_mhz,
            base_station_height_m=base_station.antenna_height_m,
            user_terminal_height_m=user_terminal_height_m,
            reference_signal_power_dbm=reference_signal_power_dbm,
            condition=condition,
            average_building_height_m=average_building_height_m,
            average_street_width_m=average_street_width_m,
            seed=seed,
            origin_latitude=point.y,
            origin_longitude=point.x,
        )

        return {
            "base_station": base_station.to_dict(),
            "simulation": simulation,
        }