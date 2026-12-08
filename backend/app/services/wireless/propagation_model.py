import math
import random
import numpy as np

def validate_finite_inputs(**values):
    """Reject NaN and infinite numerical inputs."""
    for name, value in values.items():
        if not math.isfinite(value):
            raise ValueError(f"{name} must be a finite number.")

def calculate_fspl(distance_km, frequency_mhz):
    """
    calculate free-space path loss

    Args:
        distance_km: distance btw transmitter and receiver
        frequency_mhz: transmission frequency
    
    Returns:
        free-space path loss in dB
    """
    if distance_km <= 0:
        raise ValueError("distance must be greater than zero")
    
    if frequency_mhz <= 0:
        raise ValueError("frequency must be greater than zero")
    
    fspl = (
        32.44
        + 20 * math.log10(distance_km)
        + 20 * math.log10(frequency_mhz)
    )
    
    return round(fspl, 2)

def calculate_received_power(transmission_power_dbm,
                             path_loss_db,
                             transmitter_gain_dbi=0,
                             receiver_gain_dbi=0,
                             additional_losses_db=0
                             ):
    """
    Estimate received signal power using a simplified link budget.
    """

    return round(
        transmission_power_dbm
        + transmitter_gain_dbi
        + receiver_gain_dbi
        - path_loss_db
        - additional_losses_db,
        2
    )
    
def check_receiver_sensitivity(received_power_dbm,
                               receiver_sensitivity_dbm
                               ):
    """
    Check whether received power meets receiver sensitivity.
    """

    return received_power_dbm >= receiver_sensitivity_dbm


def calculate_link_budget(distance_km,
                            frequency_mhz,
                            transmission_power_dbm,
                            transmitter_gain_dbi=0,
                            receiver_gain_dbi=0,
                            additional_losses_db=0,
                            receiver_sensitivity_dbm=-100
                        ):
    """
    Calculate a simplified wireless link budget.
    """

    path_loss_db = calculate_fspl(
        distance_km,
        frequency_mhz
    )

    received_power_dbm = calculate_received_power(
        transmission_power_dbm,
        path_loss_db,
        transmitter_gain_dbi,
        receiver_gain_dbi,
        additional_losses_db
    )

    meets_sensitivity = check_receiver_sensitivity(
        received_power_dbm,
        receiver_sensitivity_dbm
    )

    return {
        "distance_km": distance_km,
        "frequency_mhz": frequency_mhz,
        "path_loss_db": path_loss_db,
        "received_power_dbm": received_power_dbm,
        "receiver_sensitivity_dbm": receiver_sensitivity_dbm,
        "link_margin_db": round(
            received_power_dbm - receiver_sensitivity_dbm, 2
        ),
        "meets_sensitivity": meets_sensitivity
    }


def calculate_3d_distance(distance_2d_m,
                          base_station_height_m,
                          user_terminal_height_m
                          ):
    """
    Calculate 3D distance between transmitter and receiver.
    """
    
    validate_finite_inputs(
        distance_2d_m=distance_2d_m,
        base_station_height_m=base_station_height_m,
        user_terminal_height_m=user_terminal_height_m,
    )

    if distance_2d_m < 0:
        raise ValueError("Horizontal distance cannot be negative.")

    if base_station_height_m < 0 or user_terminal_height_m < 0:
        raise ValueError("Antenna heights cannot be negative.")

    height_difference = (
        base_station_height_m - user_terminal_height_m
    )

    distance_3d = math.sqrt(
        distance_2d_m ** 2 + height_difference ** 2
    )

    return round(distance_3d, 2)


def calculate_rma_los_path_loss(distance_2d_m,
                                frequency_mhz,
                                base_station_height_m,
                                user_terminal_height_m,
                                average_building_height_m=5
                                ):
    """
    Calculate Rural Macro LOS path loss using 3GPP TR 38.901.
    """
    
    validate_finite_inputs(
        distance_2d_m=distance_2d_m,
        frequency_mhz=frequency_mhz,
        base_station_height_m=base_station_height_m,
        user_terminal_height_m=user_terminal_height_m,
        average_building_height_m=average_building_height_m,
    )

    # if distance_2d_m < 10 or distance_2d_m > 10000:
    #     raise ValueError("RMa LOS distance must be between 10 and 10000 metres.")

    # if frequency_mhz < 500 or frequency_mhz > 30000:
    #     raise ValueError("RMa frequency must be between 500 and 30000 MHz.")
    

    # if min(
    #     base_station_height_m,
    #     user_terminal_height_m,
    #     average_building_height_m
    # ) <= 0:
    #     raise ValueError("Heights must be greater than zero.")
    
    
    if not 10 <= distance_2d_m <= 10000:
        raise ValueError(
            "RMa LOS distance must be between 10 and 10000 metres."
        )

    if not 500 < frequency_mhz < 30000:
        raise ValueError(
            "RMa frequency must be greater than 500 "
            "and less than 30000 MHz."
        )

    if not 5 <= average_building_height_m <= 50:
        raise ValueError(
            "Average building height must be between 5 and 50 metres."
        )

    if not 10 <= base_station_height_m <= 150:
        raise ValueError(
            "Base-station height must be between 10 and 150 metres."
        )

    if not 1 <= user_terminal_height_m <= 10:
        raise ValueError(
            "User-terminal height must be between 1 and 10 metres."
        )

    

    frequency_ghz = frequency_mhz / 1000

    distance_3d_m = calculate_3d_distance(
        distance_2d_m,
        base_station_height_m,
        user_terminal_height_m
    )

    # breakpoint_distance = (
    #     2 * math.pi
    #     * base_station_height_m
    #     * user_terminal_height_m
    #     * frequency_mhz * 1_000_000
    #     / 300_000_000
    # )
    breakpoint_distance = calculate_rma_breakpoint_distance(
        frequency_mhz,
        base_station_height_m,
        user_terminal_height_m,
    )
    
    # breakpoint_distance_3d_m = math.sqrt(
    #     breakpoint_distance ** 2
    #     + (base_station_height_m - user_terminal_height_m) ** 2
    # )

    def calculate_pl1(distance):
        return (
            20 * math.log10(40 * math.pi * distance * frequency_ghz / 3)
            + min(0.03 * average_building_height_m ** 1.72, 10)
            * math.log10(distance)
            - min(0.044 * average_building_height_m ** 1.72, 14.77)
            + 0.002 * math.log10(average_building_height_m)
            * distance
        )

    if distance_2d_m <= breakpoint_distance:
        path_loss = calculate_pl1(distance_3d_m)
    else:
        path_loss = (
            calculate_pl1(breakpoint_distance)
            + 40 * math.log10(distance_3d_m / breakpoint_distance)
        )

    return round(path_loss, 2)

def calculate_rma_nlos_path_loss(distance_2d_m,
                                 frequency_mhz,
                                 base_station_height_m,
                                 user_terminal_height_m,
                                 average_building_height_m=5,
                                 average_street_width_m=20
                                 ):
    """
    Calculate Rural Macro NLOS path loss using 3GPP TR 38.901.
    """
    
    validate_finite_inputs(
        distance_2d_m=distance_2d_m,
        frequency_mhz=frequency_mhz,
        base_station_height_m=base_station_height_m,
        user_terminal_height_m=user_terminal_height_m,
        average_building_height_m=average_building_height_m,
        average_street_width_m=average_street_width_m,
    )

    if not 10 <= distance_2d_m <= 5000:
        raise ValueError(
            "RMa NLOS distance must be between 10 and 5000 metres."
        )

    # if not 500 <= frequency_mhz <= 30000:
    #     raise ValueError(
    #         "RMa frequency must be between 500 and 30000 MHz."
    #     )
    if not 500 < frequency_mhz < 30000:
        raise ValueError(
            "RMa frequency must be greater than 500 "
            "and less than 30000 MHz."
        )

    if not 5 <= average_building_height_m <= 50:
        raise ValueError("Average building height must be 5-50 metres.")

    if not 5 <= average_street_width_m <= 50:
        raise ValueError("Average street width must be 5-50 metres.")

    if not 10 <= base_station_height_m <= 150:
        raise ValueError("Base-station height must be 10-150 metres.")

    if not 1 <= user_terminal_height_m <= 10:
        raise ValueError("User-terminal height must be 1-10 metres.")

    frequency_ghz = frequency_mhz / 1000

    distance_3d_m = calculate_3d_distance(
        distance_2d_m,
        base_station_height_m,
        user_terminal_height_m
    )

    # Calculate preliminary NLOS path loss.
    preliminary_nlos = (
        161.04
        - 7.1 * math.log10(average_street_width_m)
        + 7.5 * math.log10(average_building_height_m)
        - (
            24.37
            - 3.7 * (
                average_building_height_m / base_station_height_m
            ) ** 2
        ) * math.log10(base_station_height_m)
        + (
            43.42
            - 3.1 * math.log10(base_station_height_m)
        ) * (math.log10(distance_3d_m) - 3)
        + 20 * math.log10(frequency_ghz)
        - (
            3.2 * (
                math.log10(11.75 * user_terminal_height_m)
            ) ** 2
            - 4.97
        )
    )

    # Calculate LOS path loss using our existing function.
    los_path_loss = calculate_rma_los_path_loss(
        distance_2d_m,
        frequency_mhz,
        base_station_height_m,
        user_terminal_height_m,
        average_building_height_m
    )

    # NLOS path loss cannot be lower than LOS path loss.
    final_nlos = max(los_path_loss, preliminary_nlos)

    return round(final_nlos, 2)

def calculate_rma_los_probability(distance_2d_m):
    """
    Calculate Rural Macro LOS probability using 3GPP TR 38.901.
    """

    validate_finite_inputs(distance_2d_m=distance_2d_m)

    if not 10 <= distance_2d_m <= 10000:
        raise ValueError(
            "RMa LOS probability distance must be between "
            "10 and 10000 metres."
        )

    if distance_2d_m <= 10:
        return 1.0

    probability = math.exp(-(distance_2d_m - 10) / 1000)

    return round(probability, 6)

def calculate_rma_shadow_fading_std(condition,
                                    distance_2d_m,
                                    breakpoint_distance_m=None,
                                    ):
    """Return RMa shadow-fading standard deviation in dB."""

    if condition not in ("LOS", "NLOS"):
        raise ValueError("condition must be either 'LOS' or 'NLOS'.")

    values = {"distance_2d_m": distance_2d_m}

    if breakpoint_distance_m is not None:
        values["breakpoint_distance_m"] = breakpoint_distance_m

    # validate_finite_inputs(**values)
        try:
            validate_finite_inputs(**values)
        except TypeError:
            raise ValueError("Distance values must be numeric.") from None

    if condition == "LOS":
        if not 10 <= distance_2d_m < 10000:
            raise ValueError("LOS distance must be between 10 and 10000 metres.")

        if breakpoint_distance_m is None or breakpoint_distance_m <= 0:
            raise ValueError("A positive breakpoint distance is required for LOS.")

        return 4.0 if distance_2d_m < breakpoint_distance_m else 6.0

    if not 10 <= distance_2d_m <= 5000:
        raise ValueError("NLOS distance must be between 10 and 5000 metres.")

    return 8.0

def apply_shadow_fading(median_path_loss_db, shadow_fading_std_db, seed=None):
    """Apply a normally distributed shadow-fading variation."""

    validate_finite_inputs(
        median_path_loss_db=median_path_loss_db,
        shadow_fading_std_db=shadow_fading_std_db,
    )

    if shadow_fading_std_db < 0:
        raise ValueError("Shadow-fading standard deviation cannot be negative.")

    rng = random.Random(seed)

    shadow_fading_db = rng.gauss(0, shadow_fading_std_db)

    return round(median_path_loss_db + shadow_fading_db, 2)

def calculate_rma_received_path_loss(condition,
                                     distance_2d_m,
                                     frequency_mhz,
                                     base_station_height_m,
                                     user_terminal_height_m,
                                     average_building_height_m=5,
                                     street_width_m=20,
                                     seed=None,
                                     ):
    """Calculate RMa path loss with shadow fading."""

    if condition == "LOS":
        median_path_loss = calculate_rma_los_path_loss(
            distance_2d_m,
            frequency_mhz,
            base_station_height_m,
            user_terminal_height_m,
            average_building_height_m,
        )

        # breakpoint_distance = (
        #     2 * math.pi
        #     * base_station_height_m
        #     * user_terminal_height_m
        #     * frequency_mhz * 1e6
        #     / 3e8
        # )
        breakpoint_distance = calculate_rma_breakpoint_distance(
            frequency_mhz,
            base_station_height_m,
            user_terminal_height_m,
        )

    elif condition == "NLOS":
        median_path_loss = calculate_rma_nlos_path_loss(
            distance_2d_m,
            frequency_mhz,
            base_station_height_m,
            user_terminal_height_m,
            average_building_height_m,
            street_width_m,
        )

        breakpoint_distance = None

    else:
        raise ValueError("condition must be either 'LOS' or 'NLOS'.")

    shadow_fading_std = calculate_rma_shadow_fading_std(
        condition,
        distance_2d_m,
        breakpoint_distance,
    )

    return apply_shadow_fading(
        median_path_loss,
        shadow_fading_std,
        seed,
    )
    
def calculate_rma_breakpoint_distance(frequency_mhz,
                                      base_station_height_m,
                                      user_terminal_height_m,
                                      ):
    """Calculate the RMa LOS breakpoint distance in metres."""

    validate_finite_inputs(
        frequency_mhz=frequency_mhz,
        base_station_height_m=base_station_height_m,
        user_terminal_height_m=user_terminal_height_m,
    )

    if frequency_mhz <= 0:
        raise ValueError("Frequency must be positive.")

    if base_station_height_m <= 0 or user_terminal_height_m <= 0:
        raise ValueError("Antenna heights must be positive.")

    return (
        2 * math.pi
        * base_station_height_m
        * user_terminal_height_m
        * frequency_mhz * 1e6
        / 3e8
    )

def calculate_rma_shadow_fading_correlation(distance_2d_m, condition):
    """Calculate normalized RMa shadow-fading correlation."""

    if condition not in ("LOS", "NLOS"):
        raise ValueError("condition must be either 'LOS' or 'NLOS'.")

    try:
        validate_finite_inputs(distance_2d_m=distance_2d_m)
    except TypeError:
        raise ValueError("Distance must be numeric.") from None

    if distance_2d_m < 0:
        raise ValueError("Distance cannot be negative.")

    correlation_distance = {
        "LOS": 37.0,
        "NLOS": 50.0,
    }[condition]

    correlation = math.exp(
        -distance_2d_m / correlation_distance
    )

    return round(correlation, 6)

def calculate_spatial_correlation_matrix(coordinates, condition):
    """Build an RMa spatial shadow-fading correlation matrix"""
    
    coordinates = np.asarray(coordinates, dtype=float)
    
    if coordinates.ndim != 2 or coordinates.shape[1] != 2:
        raise ValueError("coordinates must have shape (n, 2).")
    
    if coordinates.shape[0] == 0:
        raise ValueError("At least one coordinate is required.")

    if not np.all(np.isfinite(coordinates)):
        raise ValueError("Coordinates must contain finite values.")

    correlation_distance = {
        "LOS": 37.0,
        "NLOS": 50.0,
    }

    if condition not in correlation_distance:
        raise ValueError("Condition must be either 'LOS' or 'NLOS'.")

    distances = np.linalg.norm(
        coordinates[:, np.newaxis, :] - coordinates[np.newaxis, :, :],
        axis=2,
    )

    matrix = np.exp(-distances / correlation_distance[condition])

    return matrix

def generate_correlated_shadow_fading(coordinates,
                                      condition,
                                      shadow_fading_std_db,
                                      seed=None,
                                      ):
    """Generate spatially correlated shadow-fading samples in dB."""

    if not math.isfinite(shadow_fading_std_db):
        raise ValueError("Standard deviation must be finite.")

    if shadow_fading_std_db < 0:
        raise ValueError("Standard deviation cannot be negative.")

    correlation_matrix = calculate_spatial_correlation_matrix(coordinates, condition)

    try:
        cholesky_factor = np.linalg.cholesky(correlation_matrix)
    except np.linalg.LinAlgError:
        raise ValueError("Correlation matrix must be positive definite.") from None

    rng = np.random.default_rng(seed)

    independent_samples = rng.standard_normal(
        len(coordinates)
    )

    correlated_samples = cholesky_factor @ independent_samples

    return correlated_samples * shadow_fading_std_db

def calculate_received_power_from_path_loss(transmit_power_dbm, path_loss_db):
    """Calculate received signal power in dBm."""

    try:
        validate_finite_inputs(
            transmit_power_dbm=transmit_power_dbm,
            path_loss_db=path_loss_db,
        )
    except TypeError:
        raise ValueError("Power and path loss must be numeric.") from None

    return round(transmit_power_dbm - path_loss_db, 2)

def classify_rsrp(rsrp_dbm):
    """Classify coverage quality based on RSRP in dBm."""

    try:
        validate_finite_inputs(rsrp_dbm=rsrp_dbm)
    except TypeError:
        raise ValueError("RSRP must be numeric.") from None

    if rsrp_dbm >= -80:
        return "excellent"
    elif rsrp_dbm >= -90:
        return "good"
    elif rsrp_dbm >= -100:
        return "fair"
    elif rsrp_dbm >= -110:
        return "poor"

    return "no_coverage"

def evaluate_coverage_point(distance_2d_m,
                            frequency_mhz,
                            base_station_height_m,
                            user_terminal_height_m,
                            transmit_power_dbm,
                            condition,
                            average_building_height_m=5,
                            street_width_m=20,
                            seed=None,
                            ):
    """Evaluate wireless coverage at a single location."""

    distance_3d_m = calculate_3d_distance(
        distance_2d_m,
        base_station_height_m,
        user_terminal_height_m,
    )

    path_loss_db = calculate_rma_received_path_loss(
        condition=condition,
        distance_2d_m=distance_2d_m,
        frequency_mhz=frequency_mhz,
        base_station_height_m=base_station_height_m,
        user_terminal_height_m=user_terminal_height_m,
        average_building_height_m=average_building_height_m,
        street_width_m=street_width_m,
        seed=seed,
    )

    received_power_dbm = calculate_received_power_from_path_loss(
        transmit_power_dbm,
        path_loss_db,
    )

    coverage_quality = classify_rsrp(received_power_dbm)

    return {
        "distance_2d_m": round(distance_2d_m, 2),
        "distance_3d_m": distance_3d_m,
        "frequency_mhz": frequency_mhz,
        "condition": condition,
        "path_loss_db": path_loss_db,
        "received_power_dbm": received_power_dbm,
        "rsrp_dbm": received_power_dbm,
        "coverage_quality": coverage_quality,
    }