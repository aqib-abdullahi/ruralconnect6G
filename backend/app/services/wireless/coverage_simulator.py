
import math
from collections import Counter

import numpy as np

from app.services.wireless.propagation_model import (
    calculate_rma_los_path_loss,
    calculate_rma_nlos_path_loss,
    calculate_rma_shadow_fading_std,
    calculate_rma_breakpoint_distance,
    generate_correlated_shadow_fading,
    calculate_received_power_from_path_loss,
    classify_rsrp,
)
from app.services.wireless.geographic import local_to_geographic


def evaluate_coverage_grid(coordinates,
                           frequency_mhz,
                           base_station_height_m,
                           user_terminal_height_m,
                           reference_signal_power_dbm,
                           condition="los",
                           average_building_height_m=5,
                           average_street_width_m=20,
                           seed=None,
                           origin_latitude=None,
                           origin_longitude=None,
                           ):
    """Evaluate received signal power across a spatial grid.

    Coordinates are local (x, y) offsets in metres relative
    to the base station.

    Shadow fading is spatially correlated across the grid.
    Points less than 10 metres from the base station are
    excluded because the RMa model has a 10-metre minimum.
    """

    coordinates = np.asarray(coordinates, dtype=float)

    if coordinates.ndim != 2 or coordinates.shape[1] != 2:
        raise ValueError("Coordinates must have shape (n, 2).")

    if len(coordinates) == 0:
        raise ValueError("At least one coordinate is required.")

    if not np.all(np.isfinite(coordinates)):
        raise ValueError("Coordinates must contain finite values.")

    if not isinstance(condition, str):
        raise ValueError("Condition must be 'LOS' or 'NLOS'.")
    condition = condition.upper()

    if condition not in ("LOS", "NLOS"):
        raise ValueError("Condition must be 'LOS' or 'NLOS'.")
    
    if (origin_latitude is None) != (origin_longitude is None):
        raise ValueError(
            "Both origin_latitude and origin_longitude must be provided together."
        )

    distances = np.linalg.norm(coordinates, axis=1)

    # The RMa path-loss model is valid from 10 metres.
    valid_mask = distances >= 10

    valid_coordinates = coordinates[valid_mask]
    valid_distances = distances[valid_mask]

    excluded_points = int(np.sum(~valid_mask))

    if len(valid_coordinates) == 0:
        raise ValueError(
            "No valid grid points. Points must be at least "
            "10 metres from the base station."
        )

    median_path_losses = []
    shadow_fading_stds = []

    breakpoint_distance = None

    if condition == "LOS":
        breakpoint_distance = calculate_rma_breakpoint_distance(
            frequency_mhz,
            base_station_height_m,
            user_terminal_height_m,
        )

    for distance in valid_distances:

        if condition == "LOS":
            median_path_loss = calculate_rma_los_path_loss(
                distance,
                frequency_mhz,
                base_station_height_m,
                user_terminal_height_m,
                average_building_height_m,
            )

            shadow_std = calculate_rma_shadow_fading_std(
                condition,
                distance,
                breakpoint_distance,
            )

        else:
            median_path_loss = calculate_rma_nlos_path_loss(
                distance,
                frequency_mhz,
                base_station_height_m,
                user_terminal_height_m,
                average_building_height_m,
                average_street_width_m,
            )

            shadow_std = calculate_rma_shadow_fading_std(
                condition,
                distance,
            )

        median_path_losses.append(median_path_loss)
        shadow_fading_stds.append(shadow_std)

    median_path_losses = np.asarray(median_path_losses)
    shadow_fading_stds = np.asarray(shadow_fading_stds)

    # Generate a unit-standard-deviation correlated field.
    # Scale each point by its own shadow-fading standard deviation.
    unit_shadow_fading = generate_correlated_shadow_fading(
        valid_coordinates,
        condition,
        shadow_fading_std_db=1.0,
        seed=seed,
    )

    shadow_fading = unit_shadow_fading * shadow_fading_stds

    actual_path_losses = median_path_losses + shadow_fading

    received_powers = [
        calculate_received_power_from_path_loss(
            reference_signal_power_dbm,
            path_loss,
        )
        for path_loss in actual_path_losses
    ]

    coverage_qualities = [
        classify_rsrp(power)
        for power in received_powers
    ]

    results = []

    for index, coordinate in enumerate(valid_coordinates):
        geographic_location = None
        received_power = float(received_powers[index])
        if origin_latitude is not None:
            geographic_location = local_to_geographic(
                x_m=coordinate[0],
                y_m=coordinate[1],
                origin_latitude=origin_latitude,
                origin_longitude=origin_longitude,
            )
        results.append({
            "x_m": float(coordinate[0]),
            "y_m": float(coordinate[1]),
            "latitude": (
                round(geographic_location["latitude"], 7)
                if geographic_location else None
            ),
            "longitude": (
                round(geographic_location["longitude"], 7)
                if geographic_location else None
            ),
            "distance_2d_m": round(float(valid_distances[index]), 2),
            "median_path_loss_db": round(
                float(median_path_losses[index]), 2
            ),
            "shadow_fading_db": round(
                float(shadow_fading[index]), 2
            ),
            "path_loss_db": round(
                float(actual_path_losses[index]), 2
            ),
            "received_power_dbm": received_power,
            "rsrp_dbm": received_power,
            "coverage_quality": coverage_qualities[index],
        })

    quality_counts = Counter(coverage_qualities)

    total_points = len(results)

    quality_percentages = {
        quality: round(
            count / total_points * 100, 2
        )
        for quality, count in quality_counts.items()
    }

    return {
        "condition": condition.lower(),
        "frequency_mhz": frequency_mhz,
        "reference_signal_power_dbm": reference_signal_power_dbm,
        "total_grid_points": len(coordinates),
        "evaluated_points": total_points,
        "excluded_points": excluded_points,
        "coverage_summary": {
            "quality_counts": dict(quality_counts),
            "quality_percentages": quality_percentages,
        },
        "points": results,
    }