import math

from flask import Blueprint, jsonify, request

from app.services.geospatial.community_service import CommunityService
from app.services.wireless.base_station_service import BaseStationService
from app.services.wireless.coverage_service import CoverageService

api = Blueprint('api', __name__)

community_service = CommunityService()



@api.route('/health', methods=['GET'])
def health_check():
    """check whether api is operational"""
    return jsonify({
        "status": "healthy",
        "application": "ruralconnect6G",
        "version": "0.1.0",
        "message": "API is operational"
    })
    
@api.route('/communities', methods=['GET'])
def get_communities():
    """list communities"""
    communities = community_service.list_communities()
    
    return jsonify({
            "count": len(communities),
            "communities": [community.to_dict() for community in communities]        
     }), 200
    
@api.route('/communities', methods=['POST'])
def create_community():
    data = request.get_json(silent=True)
    
    if not isinstance(data, dict):
        return jsonify({"error": "Valid JSON object required"}), 400
    
    required_fields = ["name", "state", "lga", "latitude", "longitude"]
    
    missing = [
        field for field in required_fields if field not in data
    ]
    
    if missing:
        return jsonify({
            "error": "Missing required fields",
            "fields": missing
        }), 400
    
    try:
        community = community_service.create_community(data)
    
    except (TypeError, ValueError) as e:
        return jsonify({
            "error": str(e),
        }), 400
    
    return jsonify({
        "message": "Community created successfully",
        "community": community.to_dict()
    }), 201
    
@api.route('/communities/<community_id>', methods=['GET'])
def get_community(community_id):
    """get community by id"""
    community = community_service.get_community(community_id)
    
    if community is None:
        return jsonify({
            "error": "Community not found"
        }), 404
    
    return jsonify({
        "community": community.to_dict()
    }), 200

@api.route('/communities/statistics', methods=['GET'])
def get_community_statistics():
    """Return aggregate statistics for all or nearby communities."""

    latitude = request.args.get("latitude")
    longitude = request.args.get("longitude")
    radius = request.args.get("radius")

    # either all three parameters must be supplied or none.
    supplied = [latitude, longitude, radius]

    if any(value is not None for value in supplied):
        if any(value is None for value in supplied):
            return jsonify({
                "error": "latitude, longitude and radius must be supplied together."
            }), 400

        try:
            latitude = float(latitude)
            longitude = float(longitude)
            radius = float(radius)
        except ValueError:
            return jsonify({
                "error": "Coordinates and radius must be numbers."
            }), 400

        import math

        if not all(math.isfinite(value) for value in (
            latitude, longitude, radius
        )):
            return jsonify({
                "error": "Coordinates and radius must be finite numbers."
            }), 400

        if not -90 <= latitude <= 90:
            return jsonify({"error": "Invalid latitude."}), 400

        if not -180 <= longitude <= 180:
            return jsonify({"error": "Invalid longitude."}), 400

        if not 0 < radius <= 100000:
            return jsonify({
                "error": "Radius must be greater than 0 and at most 100000 metres."
            }), 400

    statistics = community_service.get_community_statistics(
        latitude=latitude,
        longitude=longitude,
        radius=radius
    )

    if radius is not None:
        statistics["radius_meters"] = radius

    return jsonify(statistics), 200


@api.route('/communities/nearby', methods=['GET'])
def get_nearby_communities():
    """Find communities within a specified radius."""

    latitude = request.args.get("latitude")
    longitude = request.args.get("longitude")
    radius = request.args.get("radius")

    if latitude is None or longitude is None or radius is None:
        return jsonify({
            "error": "latitude, longitude and radius are required."
        }), 400

    try:
        latitude = float(latitude)
        longitude = float(longitude)
        radius = float(radius)

    except (TypeError, ValueError):
        return jsonify({
            "error": "Coordinates and radius must be numbers."
        }), 400

    import math

    if not all(math.isfinite(value) for value in (
        latitude, longitude, radius
    )):
        return jsonify({
            "error": "Coordinates and radius must be finite numbers."
        }), 400

    if not -90 <= latitude <= 90:
        return jsonify({"error": "Invalid latitude."}), 400

    if not -180 <= longitude <= 180:
        return jsonify({"error": "Invalid longitude."}), 400

    if not 0 < radius <= 100000:
        return jsonify({
            "error": "Radius must be greater than 0 and at most 100000 metres."
        }), 400

    communities = community_service.find_nearby_communities(
        latitude,
        longitude,
        radius
    )

    return jsonify({
        "count": len(communities),
        "radius_meters": radius,
        "communities": [
            community.to_dict() for community in communities
        ]
    }), 200


# @api.route('/communities/<community_id>', methods=['PUT'])
# def update_community(community_id):
#     """update community by id"""
#     data = request.get_json(silent=True)
    
#     if not isinstance(data, dict):
#         return jsonify({"error": "A non empty JSON object required"}), 400
    
#     community = community_service.update_community(community_id, data)
    
#     if community is None:
#         return jsonify({
#             "error": "Community not found"
#         }), 404
    
#     return jsonify({
#         "message": "Community updated successfully",
#         "community": community.to_dict()
#     }), 200
@api.route("/communities/<community_id>", methods=["PUT"])
def update_community(community_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({
            "error": "A non-empty JSON object is required."
        }), 400

    try:
        community = community_service.update_community(
            community_id,
            data
        )

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    if community is None:
        return jsonify({"error": "Community not found."}), 404

    return jsonify({
        "message": "Community updated successfully.",
        "community": community.to_dict()
    }), 200

@api.route('/communities/<community_id>', methods=['DELETE'])
def delete_community(community_id):
    """delete community by id"""
    community = community_service.delete_community(community_id)
    
    if community is None:
        return jsonify({
            "error": "Community not found"
        }), 404
    
    return jsonify({
        "message": "Community deleted successfully",
        "community": community.to_dict()
    }), 200

@api.route("/base-stations", methods=["POST"])
def create_base_station():
    data = request.get_json()

    if not isinstance(data, dict):
        return jsonify({"message": "Request body must be a JSON object."}), 400

    try:
        base_station = BaseStationService.create_base_station(data)
    except ValueError as error:
        return jsonify({"message": str(error)}), 400

    return jsonify({
        "message": "Base station created successfully.",
        "base_station": base_station.to_dict()
    }), 201


@api.route("/base-stations", methods=["GET"])
def list_base_stations():
    base_stations = BaseStationService.list_base_stations()

    return jsonify({
        "count": len(base_stations),
        "base_stations": [
            station.to_dict() for station in base_stations
        ]
    }), 200


@api.route("/base-stations/<base_station_id>", methods=["GET"])
def get_base_station(base_station_id):
    base_station = BaseStationService.get_base_station(base_station_id)

    if base_station is None:
        return jsonify({"message": "Base station not found."}), 404

    return jsonify({
        "base_station": base_station.to_dict()
    }), 200

@api.route("/base-stations/<base_station_id>/coverage", methods=["POST"])
def simulate_base_station_coverage(base_station_id):
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "message": "Request body must be a JSON object."
        }), 400

    if "reference_signal_power_dbm" not in data:
        return jsonify({
            "message": "reference_signal_power_dbm is required."
        }), 400

    numeric_fields = {
        "reference_signal_power_dbm": 20,
        "radius_m": 1000,
        "resolution_m": 250,
        "user_terminal_height_m": 1.5,
        "average_building_height_m": 5,
        "average_street_width_m": 20,
    }

    parameters = {}

    for field, default in numeric_fields.items():
        value = data.get(field, default)

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
        ):
            return jsonify({
                "message": f"{field} must be a number."
            }), 400

        try:
            if not math.isfinite(value):
                return jsonify({
                    "message": f"{field} must be finite."
                }), 400
        except OverflowError:
            return jsonify({
                "message": f"{field} must be finite."
            }), 400

        parameters[field] = float(value)

    positive_fields = [
        "radius_m",
        "resolution_m",
        "user_terminal_height_m",
        "average_building_height_m",
        "average_street_width_m",
    ]

    for field in positive_fields:
        if parameters[field] <= 0:
            return jsonify({
                "message": f"{field} must be greater than zero."
            }), 400

    condition = data.get("condition", "los")

    if not isinstance(condition, str) or condition.lower() not in (
        "los", "nlos"
    ):
        return jsonify({
            "message": "Condition must be either 'los' or 'nlos'."
        }), 400

    seed = data.get("seed")

    if seed is not None:
        if isinstance(seed, bool) or not isinstance(seed, int):
            return jsonify({
                "message": "seed must be an integer or null."
            }), 400

        if seed < 0:
            return jsonify({
                "message": "seed must be a non-negative integer."
            }), 400

    try:
        result = CoverageService.simulate_base_station_coverage(
            base_station_id=base_station_id,
            reference_signal_power_dbm=parameters[
                "reference_signal_power_dbm"
            ],
            radius_m=parameters["radius_m"],
            resolution_m=parameters["resolution_m"],
            user_terminal_height_m=parameters[
                "user_terminal_height_m"
            ],
            condition=condition.lower(),
            average_building_height_m=parameters[
                "average_building_height_m"
            ],
            average_street_width_m=parameters[
                "average_street_width_m"
            ],
            seed=seed,
        )

    except ValueError as error:
        message = str(error)
        status_code = (
            404 if message == "Base station not found."
            else 400
        )

        return jsonify({"message": message}), status_code

    return jsonify({
        "message": "Coverage simulation completed successfully.",
        **result
    }), 200

# @api.route("/base-stations/<base_station_id>/coverage", methods=["POST"])
# def simulate_base_station_coverage(base_station_id):
#     data = request.get_json()

#     if not isinstance(data, dict):
#         return jsonify({
#             "message": "Request body must be a JSON object."
#         }), 400

#     if "reference_signal_power_dbm" not in data:
#         return jsonify({
#             "message": "reference_signal_power_dbm is required."
#         }), 400

#     try:
#         result = CoverageService.simulate_base_station_coverage(
#             base_station_id=base_station_id,
#             reference_signal_power_dbm=data["reference_signal_power_dbm"],
#             radius_m=data.get("radius_m", 1000),
#             resolution_m=data.get("resolution_m", 250),
#             user_terminal_height_m=data.get(
#                 "user_terminal_height_m", 1.5
#             ),
#             condition=data.get("condition", "los"),
#             average_building_height_m=data.get(
#                 "average_building_height_m", 5
#             ),
#             average_street_width_m=data.get(
#                 "average_street_width_m", 20
#             ),
#             seed=data.get("seed")
#         )

#     except ValueError as error:
#         message = str(error)

#         status_code = (
#             404 if message == "Base station not found."
#             else 400
#         )

#         return jsonify({"message": message}), status_code

#     return jsonify({
#         "message": "Coverage simulation completed successfully.",
#         **result
#     }), 200
    
@api.route("/base-stations/nearby", methods=["GET"])
def find_nearby_base_stations():
    latitude = request.args.get("latitude")
    longitude = request.args.get("longitude")
    radius = request.args.get("radius")

    if latitude is None or longitude is None or radius is None:
        return jsonify({
            "message": "Latitude, longitude and radius are required."
        }), 400

    try:
        latitude = float(latitude)
        longitude = float(longitude)
        radius = float(radius)
    except (TypeError, ValueError):
        return jsonify({
            "message": "Coordinates and radius must be numbers."
        }), 400

    if not all(map(math.isfinite, [latitude, longitude, radius])):
        return jsonify({"message": "Values must be finite numbers."}), 400

    if not -90 <= latitude <= 90:
        return jsonify({"message": "Invalid latitude."}), 400

    if not -180 <= longitude <= 180:
        return jsonify({"message": "Invalid longitude."}), 400

    if radius <= 0 or radius > 100000:
        return jsonify({
            "message": "Radius must be greater than 0 and at most 100000 metres."
        }), 400

    base_stations = BaseStationService.find_nearby_base_stations(
        latitude,
        longitude,
        radius
    )

    return jsonify({
        "count": len(base_stations),
        "radius_meters": radius,
        "base_stations": [
            station.to_dict() for station in base_stations
        ]
    }), 200