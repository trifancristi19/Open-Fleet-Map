from flask import Blueprint, jsonify, request
from app.models.ship import Ship, ShipPosition
from app import db
from datetime import datetime, timedelta
from sqlalchemy import func, desc
from sqlalchemy.orm import aliased
from math import radians, cos, sin, asin, sqrt, atan2
from app.utils.anomaly_calculator import update_anomaly_scores, get_anomaly_stats
import json

ship_bp = Blueprint('ship', __name__)

@ship_bp.route('/ships', methods=['GET'])
def get_ships():
    page = int(request.args.get('page', 0))
    limit = int(request.args.get('limit', 20))
    
    ships = Ship.query.paginate(page=page + 1, per_page=limit, error_out=False)
    
    return jsonify({
        'ships': [ship.to_dict() for ship in ships.items],
        'total': ships.total,
        'pages': ships.pages,
        'current_page': page
    })

@ship_bp.route('/ships/destinations', methods=['GET'])
def get_ship_destinations():
    page = int(request.args.get('page', 0))
    limit = int(request.args.get('limit', 20))
    
    positions = ShipPosition.query.paginate(page=page + 1, per_page=limit, error_out=False)
    
    return jsonify({
        'positions': [pos.to_dict() for pos in positions.items],
        'total': positions.total,
        'pages': positions.pages,
        'current_page': page
    })

@ship_bp.route('/destinations/<ship_id>', methods=['GET'])
def get_ship_destinations_by_id(ship_id):
    positions = ShipPosition.query.filter_by(mmsi=ship_id).order_by(ShipPosition.timestamp.desc()).all()
    return jsonify([pos.to_dict() for pos in positions])

@ship_bp.route('/destinations/time', methods=['GET'])
def get_destinations_by_time():
    data = request.get_json()
    start_date = datetime.fromisoformat(data['date_start'])
    end_date = datetime.fromisoformat(data['date_end'])
    
    positions = ShipPosition.query.filter(
        ShipPosition.timestamp.between(start_date, end_date)
    ).order_by(ShipPosition.timestamp.desc()).all()
    
    return jsonify([pos.to_dict() for pos in positions])

@ship_bp.route('/destinations/map', methods=['GET'])
def get_map_positions():
    data = request.get_json()
    target_time = datetime.fromisoformat(data['time'])
    
    # Get the closest position for each ship to the target time
    subquery = db.session.query(
        ShipPosition.mmsi,
        func.min(func.abs(func.extract('epoch', ShipPosition.timestamp - target_time))).label('time_diff')
    ).group_by(ShipPosition.mmsi).subquery()
    
    positions = db.session.query(ShipPosition).join(
        subquery,
        (ShipPosition.mmsi == subquery.c.mmsi) &
        (func.abs(func.extract('epoch', ShipPosition.timestamp - target_time)) == subquery.c.time_diff)
    ).all()
    
    return jsonify([pos.to_dict() for pos in positions])

@ship_bp.route('/destinations/time/<ship_id>', methods=['GET'])
def get_ship_destinations_by_time(ship_id):
    data = request.get_json()
    start_date = datetime.fromisoformat(data['date_start'])
    end_date = datetime.fromisoformat(data['date_end'])
    
    positions = ShipPosition.query.filter(
        ShipPosition.mmsi == ship_id,
        ShipPosition.timestamp.between(start_date, end_date)
    ).order_by(ShipPosition.timestamp.desc()).all()
    
    return jsonify([pos.to_dict() for pos in positions])

@ship_bp.route('/destinations/special/radius', methods=['GET'])
def get_ships_in_radius():
    data = request.get_json()
    center_lat = data['boundingBox']['southWest']['lat']
    center_lng = data['boundingBox']['southWest']['lng']
    radius_meters = data['radius']
    
    return jsonify({
        'message': f'Spatial data for radius search around point ({center_lat}, {center_lng}) with radius {radius_meters}m'
    })

@ship_bp.route('/destinations/special/bounding-box', methods=['GET'])
def get_ships_in_bounding_box():
    data = request.get_json()
    sw = data['boundingBox']['southWest']
    ne = data['boundingBox']['northEast']
    
    return jsonify({
        'message': f'Spatial data for bounding box from ({sw["lat"]}, {sw["lng"]}) to ({ne["lat"]}, {ne["lng"]})'
    })

@ship_bp.route('/destinations/special/polygon', methods=['GET'])
def get_ships_in_polygon():
    data = request.get_json()
    polygon_points = data['polygon']
    
    points_str = ', '.join([f'({p["lat"]}, {p["lng"]})' for p in polygon_points])
    return jsonify({
        'message': f'Spatial data for polygon with points: {points_str}'
    })

@ship_bp.route('/latest_positions', methods=['GET'])
def get_latest_positions():
    # Get pagination params
    limit = int(request.args.get('limit', 20))  # Default to 20 if not specified
    page = int(request.args.get('page', 0))

    # Get optional time range params
    start = request.args.get('start')
    end = request.args.get('end')

    # Get filter params
    search_query = request.args.get('search', '').strip()
    destination_filter = request.args.get('destination', '').strip()
    anomaly_filter = request.args.get('anomaly', '').strip()  # 'low', 'medium', 'high'

    # Parse times if provided
    start_dt = datetime.min
    end_dt = datetime.max
    if start and end:
        try:
            start_dt = datetime.fromisoformat(start)
            end_dt = datetime.fromisoformat(end)
        except ValueError:
            return jsonify({'error': 'Invalid start or end datetime format. Use ISO format.'}), 400

    # Base filtered positions query
    filtered_positions = ShipPosition.query.filter(
        ShipPosition.timestamp >= start_dt,
        ShipPosition.timestamp <= end_dt
    ).subquery()

    # Subquery to get the latest timestamp for each MMSI
    subq = db.session.query(
        filtered_positions.c.mmsi,
        func.max(filtered_positions.c.timestamp).label('max_timestamp')
    ).group_by(filtered_positions.c.mmsi).subquery()

    # Base query for latest positions with ship info joined
    latest_positions_query = db.session.query(
        ShipPosition.mmsi,
        ShipPosition.timestamp,
        ShipPosition.latitude,
        ShipPosition.longitude,
        ShipPosition.speed,
        ShipPosition.course,
        ShipPosition.heading,
        ShipPosition.status,
        ShipPosition.destination,
        ShipPosition.eta,
        Ship.name,
        Ship.imo,
        Ship.callsign,
        Ship.first_seen,
        Ship.last_update,
        Ship.anomaly_score
    ).join(
        subq,
        (ShipPosition.mmsi == subq.c.mmsi) & (ShipPosition.timestamp == subq.c.max_timestamp)
    ).outerjoin(
        Ship, ShipPosition.mmsi == Ship.mmsi
    )

    # Apply filters at database level
    has_filters = bool(search_query or destination_filter or anomaly_filter)
    
    # Apply search filter at database level
    if search_query:
        search_lower = f"%{search_query.lower()}%"
        latest_positions_query = latest_positions_query.filter(
            db.or_(
                Ship.name.ilike(search_lower),
                ShipPosition.mmsi.like(search_lower),
                Ship.callsign.ilike(search_lower)
            )
        )
    
    # Apply destination filter at database level
    if destination_filter:
        destinations = [d.strip() for d in destination_filter.split(',') if d.strip()]
        if destinations:
            # Use database-level filtering with ILIKE for case-insensitive partial matching
            destination_conditions = []
            for dest in destinations:
                destination_conditions.append(ShipPosition.destination.ilike(f"%{dest}%"))
            latest_positions_query = latest_positions_query.filter(db.or_(*destination_conditions))
    
    # Apply anomaly filter at database level
    if anomaly_filter:
        if anomaly_filter == 'low':
            latest_positions_query = latest_positions_query.filter(
                db.or_(Ship.anomaly_score < 50, Ship.anomaly_score.is_(None))
            )
        elif anomaly_filter == 'medium':
            latest_positions_query = latest_positions_query.filter(
                Ship.anomaly_score >= 50, Ship.anomaly_score <= 60
            )
        elif anomaly_filter == 'high':
            latest_positions_query = latest_positions_query.filter(Ship.anomaly_score > 60)

    # Order by MMSI for consistent results
    latest_positions_query = latest_positions_query.order_by(ShipPosition.mmsi)

    # Get total count efficiently
    total_count = latest_positions_query.count()

    # Apply pagination at database level
    paginated_positions = latest_positions_query.offset(page * limit).limit(limit).all()
    
    # Convert results to dictionaries
    paginated_result = []
    for row in paginated_positions:
        result_dict = {
            'mmsi': row.mmsi,
            'timestamp': row.timestamp.isoformat() if row.timestamp else None,
            'latitude': float(row.latitude) if row.latitude is not None else None,
            'longitude': float(row.longitude) if row.longitude is not None else None,
            'speed': float(row.speed) if row.speed is not None else None,
            'course': float(row.course) if row.course is not None else None,
            'heading': float(row.heading) if row.heading is not None else None,
            'status': row.status,
            'destination': row.destination,
            'eta': row.eta,
            'name': row.name,
            'imo': row.imo,
            'callsign': row.callsign,
            'first_seen': row.first_seen.isoformat() if row.first_seen else None,
            'last_update': row.last_update.isoformat() if row.last_update else None,
            'anomaly_score': row.anomaly_score or 0.0
        }
        paginated_result.append(result_dict)

    # Calculate pagination info
    total_pages = (total_count + limit - 1) // limit  # Ceiling division

    return jsonify({
        'ships': paginated_result, 
        'page': page, 
        'limit': limit,
        'total': total_count,
        'total_pages': total_pages,
        'has_next': page < total_pages - 1,
        'has_prev': page > 0,
        'filters_applied': has_filters
    })

@ship_bp.route('/vessels/box', methods=['GET'])
def get_vessels_in_box():
    try:
        min_lat = float(request.args.get('minLat'))
        max_lat = float(request.args.get('maxLat'))
        min_lon = float(request.args.get('minLon'))
        max_lon = float(request.args.get('maxLon'))
    except (TypeError, ValueError):
        return jsonify({'error': 'Invalid or missing bounding box parameters (minLat, maxLat, minLon, maxLon)'}), 400

    positions = ShipPosition.query.filter(
        ShipPosition.latitude >= min_lat,
        ShipPosition.latitude <= max_lat,
        ShipPosition.longitude >= min_lon,
        ShipPosition.longitude <= max_lon
    ).all()

    return jsonify([pos.to_dict() for pos in positions])

@ship_bp.route('/vessels', methods=['GET'])
def get_vessels_by_radius_or_id():
    ship_id = request.args.get('shipId')
    if ship_id:
        # Find by MMSI, IMO, or CallSign
        ship = Ship.query.filter(
            (Ship.mmsi == ship_id) | (Ship.imo == ship_id) | (Ship.callsign == ship_id)
        ).first()
        if not ship:
            return jsonify({'error': 'Ship not found'}), 404
        positions = ShipPosition.query.filter_by(mmsi=ship.mmsi).order_by(ShipPosition.timestamp.desc()).all()
        return jsonify([pos.to_dict() for pos in positions])

    # Existing radius filter logic
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    radius = request.args.get('radius', type=float)  # in kilometers

    if lat is None or lon is None or radius is None:
        return jsonify({'error': 'Missing lat, lon, or radius parameter'}), 400

    def haversine(lat1, lon1, lat2, lon2):
        # Calculate the great circle distance between two points on the earth (specified in decimal degrees)
        # Returns distance in kilometers
        lat1, lon1, lat2, lon2 = map(float, [lat1, lon1, lat2, lon2])
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlon = lon2 - lon1
        dlat = lat2 - lat1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * asin(sqrt(a))
        r = 6371  # Radius of earth in kilometers
        return c * r

    positions = ShipPosition.query.all()
    result = []
    for pos in positions:
        if pos.latitude is not None and pos.longitude is not None:
            dist = haversine(lat, lon, float(pos.latitude), float(pos.longitude))
            if dist <= radius:
                result.append(pos.to_dict())

    return jsonify(result)

@ship_bp.route('/ships/time', methods=['GET'])
def get_ships_by_time():
    start = request.args.get('start')
    end = request.args.get('end')
    if not start or not end:
        return jsonify({'error': 'Missing start or end time'}), 400

    # You can filter by first_seen or last_update. Here, we'll use first_seen by default.
    filter_field = request.args.get('field', 'first_seen')
    if filter_field not in ['first_seen', 'last_update']:
        return jsonify({'error': 'Invalid field. Use first_seen or last_update.'}), 400

    if filter_field == 'first_seen':
        ships = Ship.query.filter(
            Ship.first_seen >= start,
            Ship.first_seen <= end
        ).order_by(Ship.mmsi).all()
    else:
        ships = Ship.query.filter(
            Ship.last_update >= start,
            Ship.last_update <= end
        ).order_by(Ship.mmsi).all()

    return jsonify([ship.to_dict() for ship in ships])

@ship_bp.route('/vessels/combined', methods=['GET'])
def get_vessels_combined():
    # Ship ID filter
    ship_id = request.args.get('shipId')
    # Time range filter
    start = request.args.get('start')
    end = request.args.get('end')
    # Bounding box filter
    min_lat = request.args.get('minLat', type=float)
    max_lat = request.args.get('maxLat', type=float)
    min_lon = request.args.get('minLon', type=float)
    max_lon = request.args.get('maxLon', type=float)
    # Radius filter
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    radius = request.args.get('radius', type=float)  # in kilometers

    query = ShipPosition.query

    # Ship ID filter (by MMSI, IMO, or CallSign)
    if ship_id:
        ship = Ship.query.filter(
            (Ship.mmsi == ship_id) | (Ship.imo == ship_id) | (Ship.callsign == ship_id)
        ).first()
        if not ship:
            return jsonify({'error': 'Ship not found'}), 404
        query = query.filter(ShipPosition.mmsi == ship.mmsi)

    # Time range filter
    if start and end:
        try:
            from datetime import datetime
            start_dt = datetime.fromisoformat(start)
            end_dt = datetime.fromisoformat(end)
        except Exception:
            return jsonify({'error': 'Invalid time format. Use ISO format: YYYY-MM-DDTHH:MM:SS'}), 400
        query = query.filter(ShipPosition.timestamp >= start_dt, ShipPosition.timestamp <= end_dt)

    # Bounding box filter
    if None not in (min_lat, max_lat, min_lon, max_lon):
        query = query.filter(
            ShipPosition.latitude >= min_lat,
            ShipPosition.latitude <= max_lat,
            ShipPosition.longitude >= min_lon,
            ShipPosition.longitude <= max_lon
        )

    # Radius filter (applied last, in Python for simplicity)
    if lat is not None and lon is not None and radius is not None:
        def haversine(lat1, lon1, lat2, lon2):
            lat1, lon1, lat2, lon2 = map(float, [lat1, lon1, lat2, lon2])
            lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
            dlon = lon2 - lon1
            dlat = lat2 - lat1
            a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
            c = 2 * asin(sqrt(a))
            r = 6371  # Radius of earth in kilometers
            return c * r
        positions = query.all()
        result = []
        for pos in positions:
            if pos.latitude is not None and pos.longitude is not None:
                dist = haversine(lat, lon, float(pos.latitude), float(pos.longitude))
                if dist <= radius:
                    result.append(pos.to_dict())
        return jsonify(result)
    else:
        positions = query.all()
        return jsonify([pos.to_dict() for pos in positions])

@ship_bp.route('/unique_destinations', methods=['GET'])
def get_unique_destinations():
    # Get unique destinations with counts
    try:
        # Get all unique destinations and their counts
        dest_query = db.session.query(
            ShipPosition.destination,
            func.count(ShipPosition.destination).label('count')
        ).filter(
            ShipPosition.destination.isnot(None),
            ShipPosition.destination != ''
        ).group_by(
            ShipPosition.destination
        ).order_by(
            func.count(ShipPosition.destination).desc()
        )

        # Get pagination parameters
        page = int(request.args.get('page', 0))
        limit = int(request.args.get('limit', 50))
        
        # Apply pagination
        paginated_dest = dest_query.offset(page * limit).limit(limit).all()
        
        # Format the results
        destinations = [{
            'destination': dest[0],
            'count': dest[1]
        } for dest in paginated_dest]
        
        return jsonify({
            'destinations': destinations,
            'page': page,
            'limit': limit
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ship_bp.route('/vessel/trajectories', methods=['GET'])
def get_vessel_trajectories():
    """
    Get trajectory data for a specific vessel within a time range.
    Query parameters:
    - mmsi: MMSI of the vessel (required)
    - start_time: Start time in ISO format (optional)
    - end_time: End time in ISO format (optional)
    """
    try:
        # Get query parameters
        mmsi = request.args.get('mmsi')
        start_time = request.args.get('start_time')
        end_time = request.args.get('end_time')
        
        if not mmsi:
            return jsonify({'error': 'MMSI parameter is required'}), 400
            
        # Build the base query
        query = ShipPosition.query.filter_by(mmsi=mmsi)
        
        # Apply time range filters if provided
        if start_time:
            try:
                start_dt = datetime.fromisoformat(start_time.replace('Z', '+00:00'))
                query = query.filter(ShipPosition.timestamp >= start_dt)
            except ValueError:
                return jsonify({'error': 'Invalid start_time format. Use ISO format.'}), 400
                
        if end_time:
            try:
                end_dt = datetime.fromisoformat(end_time.replace('Z', '+00:00'))
                query = query.filter(ShipPosition.timestamp <= end_dt)
            except ValueError:
                return jsonify({'error': 'Invalid end_time format. Use ISO format.'}), 400
        
        # Order by timestamp to get the trajectory in chronological order
        query = query.order_by(ShipPosition.timestamp.asc())
        
        # Execute the query
        positions = query.all()
        
        # Convert to list of dictionaries
        trajectory = [{
            'timestamp': pos.timestamp.isoformat() if pos.timestamp else None,
            'latitude': float(pos.latitude) if pos.latitude is not None else None,
            'longitude': float(pos.longitude) if pos.longitude is not None else None,
            'speed': float(pos.speed) if pos.speed is not None else None,
            'course': float(pos.course) if pos.course is not None else None,
            'heading': float(pos.heading) if pos.heading is not None else None,
            'status': pos.status,
            'destination': pos.destination,
            'eta': pos.eta.isoformat() if pos.eta else None
        } for pos in positions]
        
        return jsonify({
            'mmsi': mmsi,
            'trajectory': trajectory,
            'point_count': len(trajectory)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    """
    # Convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # Haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 3440.065  # Radius of earth in nautical miles
    return c * r

@ship_bp.route('/vessel/analyze', methods=['GET'])
def analyze_vessel_trajectory():
    mmsi = request.args.get('mmsi')
    hours = int(request.args.get('hours', 1))  # Default to 1 hour
    
    try:
        # Get vessel info
        vessel = Ship.query.filter_by(mmsi=mmsi).first()
        if not vessel:
            return jsonify({'error': 'Vessel not found'}), 404
            
        # Get vessel's recent positions
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)
        
        positions = ShipPosition.query.filter(
            ShipPosition.mmsi == mmsi,
            ShipPosition.timestamp.between(start_time, end_time)
        ).order_by(ShipPosition.timestamp.asc()).all()
        
        if not positions:
            return jsonify({'error': 'No position data found'}), 404
        
        # Calculate trajectory metrics
        total_distance = 0  # in nautical miles
        speed_changes = []
        course_changes = []
        
        for i in range(1, len(positions)):
            prev = positions[i-1]
            curr = positions[i]
            
            if prev.latitude and prev.longitude and curr.latitude and curr.longitude:
                # Calculate distance
                distance = haversine(
                    float(prev.latitude), float(prev.longitude),
                    float(curr.latitude), float(curr.longitude)
                )
                total_distance += distance
                
                # Track speed changes if available
                if prev.speed and curr.speed:
                    speed_changes.append(abs(float(curr.speed) - float(prev.speed)))
                
                # Track course changes if available
                if prev.course and curr.course:
                    course_diff = abs(float(curr.course) - float(prev.course))
                    # Handle 0-360 degree wrap around
                    if course_diff > 180:
                        course_diff = 360 - course_diff
                    course_changes.append(course_diff)
        
        total_time = (positions[-1].timestamp - positions[0].timestamp).total_seconds() / 3600  # hours
        avg_speed = total_distance / total_time if total_time > 0 else 0
        avg_speed_change = sum(speed_changes) / len(speed_changes) if speed_changes else 0
        avg_course_change = sum(course_changes) / len(course_changes) if course_changes else 0
        
        # Calculate anomaly scores (0-1 where 1 is most anomalous)
        speed_score = min(1.0, avg_speed / 60)  # Normalize by 60 knots
        speed_change_score = min(1.0, avg_speed_change / 10)  # Normalize by 10 kts change
        course_change_score = min(1.0, avg_course_change / 45)  # Normalize by 45 degrees
        
        # Weighted average of anomaly indicators
        anomaly_score = (
            speed_score * 0.6 + 
            speed_change_score * 0.2 + 
            course_change_score * 0.2
        )
        
        return jsonify({
            'mmsi': mmsi,
            'vessel_name': vessel.name,
            'vessel_type': vessel.ship_type if hasattr(vessel, 'ship_type') else 'Unknown',
            'start_time': positions[0].timestamp.isoformat(),
            'end_time': positions[-1].timestamp.isoformat(),
            'total_distance_nm': total_distance,
            'duration_hours': total_time,
            'average_speed_knots': avg_speed,
            'max_speed_knots': max(float(p.speed or 0) for p in positions),
            'anomaly_score': anomaly_score * 100,  # Convert to 0-100 scale for frontend
            'is_anomalous': anomaly_score > 0.6,  # Threshold for anomaly (60 on 0-100 scale)
            'anomaly_details': {
                'speed_score': speed_score,
                'speed_change_score': speed_change_score,
                'course_change_score': course_change_score,
                'reasons': [
                    'High average speed' if speed_score > 0.7 else None,
                    'Erratic speed changes' if speed_change_score > 0.7 else None,
                    'Sharp course changes' if course_change_score > 0.7 else None
                ]
            },
            'positions': [{
                'lat': float(p.latitude),
                'lng': float(p.longitude),
                'timestamp': p.timestamp.isoformat(),
                'speed': float(p.speed) if p.speed else 0,
                'course': float(p.course) if p.course else 0
            } for p in positions]
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ship_bp.route('/anomaly/update', methods=['POST'])
def update_vessel_anomaly_scores():
    """
    Manually trigger anomaly score updates for all vessels
    """
    try:
        # Get optional parameters
        force_update = request.json.get('force_update', False) if request.is_json else False
        batch_size = request.json.get('batch_size', 100) if request.is_json else 100
        
        # Update scores
        result = update_anomaly_scores(batch_size=batch_size, force_update=force_update)
        
        return jsonify({
            'success': True,
            'message': f"Updated {result['updated']} out of {result['processed']} vessels",
            'stats': result
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ship_bp.route('/anomaly/stats', methods=['GET'])
def get_vessel_anomaly_stats():
    """
    Get statistics about vessel anomaly scores
    """
    try:
        stats = get_anomaly_stats()
        if stats is None:
            return jsonify({'error': 'Unable to retrieve anomaly statistics'}), 500
            
        return jsonify(stats)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500