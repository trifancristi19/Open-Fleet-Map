"""
Anomaly calculation utilities for vessel tracking
"""
from datetime import datetime, timedelta
from math import sin, cos, sqrt, atan2, radians
from app import db
from app.models.ship import Ship, ShipPosition
import logging

logger = logging.getLogger(__name__)

def haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance between two points 
    on the earth (specified in decimal degrees)
    Returns distance in nautical miles
    """
    # Convert decimal degrees to radians 
    lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])

    # Haversine formula 
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * atan2(sqrt(a), sqrt(1-a))
    r = 3440.065  # Radius of earth in nautical miles
    return c * r

def calculate_vessel_anomaly_score(mmsi, hours=24):
    """
    Calculate anomaly score for a vessel based on recent trajectory
    Returns score between 0-1 (will be converted to 0-100 scale)
    """
    try:
        # Get vessel's recent positions
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)
        
        positions = ShipPosition.query.filter(
            ShipPosition.mmsi == mmsi,
            ShipPosition.timestamp.between(start_time, end_time)
        ).order_by(ShipPosition.timestamp.asc()).all()
        
        if len(positions) < 2:
            return 0.0  # Not enough data for anomaly detection
        
        # Calculate trajectory metrics
        total_distance = 0  # in nautical miles
        speed_changes = []
        course_changes = []
        speeds = []
        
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
                
                # Track speeds
                if curr.speed is not None:
                    speeds.append(float(curr.speed))
                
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
        
        # Calculate metrics
        total_time = (positions[-1].timestamp - positions[0].timestamp).total_seconds() / 3600  # hours
        avg_speed = total_distance / total_time if total_time > 0 else 0
        max_speed = max(speeds) if speeds else 0
        avg_speed_change = sum(speed_changes) / len(speed_changes) if speed_changes else 0
        avg_course_change = sum(course_changes) / len(course_changes) if course_changes else 0
        
        # Calculate anomaly indicators (normalized 0-1)
        # High speed anomaly (anything over 60 knots is suspicious)
        speed_score = min(1.0, max_speed / 60) if max_speed > 30 else 0
        
        # Speed change anomaly (frequent drastic speed changes)
        speed_change_score = min(1.0, avg_speed_change / 10) if avg_speed_change > 5 else 0
        
        # Course change anomaly (erratic navigation)
        course_change_score = min(1.0, avg_course_change / 45) if avg_course_change > 15 else 0
        
        # Position consistency anomaly (check for impossible movements)
        position_score = 0
        if total_time > 0:
            # Calculate if average speed suggests GPS spoofing
            theoretical_max_distance = 60 * total_time  # 60 knots max reasonable speed
            if total_distance > theoretical_max_distance * 1.5:  # 50% tolerance
                position_score = min(1.0, total_distance / theoretical_max_distance - 1)
        
        # Weighted average of anomaly indicators
        anomaly_score = (
            speed_score * 0.4 + 
            speed_change_score * 0.2 + 
            course_change_score * 0.2 +
            position_score * 0.2
        )
        
        return min(1.0, anomaly_score)  # Ensure max is 1.0
        
    except Exception as e:
        logger.error(f"Error calculating anomaly score for MMSI {mmsi}: {str(e)}")
        return 0.0

def update_anomaly_scores(batch_size=100, force_update=False):
    """
    Update anomaly scores for all vessels in batches
    
    Args:
        batch_size: Number of vessels to process at once
        force_update: If True, update all vessels. If False, only update stale scores
    """
    try:
        # Get vessels that need score updates
        cutoff_time = datetime.utcnow() - timedelta(hours=6)  # Update every 6 hours
        
        if force_update:
            vessels_query = Ship.query
        else:
            vessels_query = Ship.query.filter(
                (Ship.anomaly_last_calculated.is_(None)) |
                (Ship.anomaly_last_calculated < cutoff_time)
            )
        
        total_vessels = vessels_query.count()
        logger.info(f"Updating anomaly scores for {total_vessels} vessels")
        
        processed = 0
        updated = 0
        
        # Process in batches
        offset = 0
        while offset < total_vessels:
            vessels = vessels_query.offset(offset).limit(batch_size).all()
            
            if not vessels:
                break
                
            for vessel in vessels:
                try:
                    # Calculate anomaly score (0-1 scale)
                    score_0_1 = calculate_vessel_anomaly_score(vessel.mmsi)
                    
                    # Convert to 0-100 scale for frontend
                    score_0_100 = score_0_1 * 100
                    
                    # Update vessel record
                    vessel.anomaly_score = score_0_100
                    vessel.anomaly_last_calculated = datetime.utcnow()
                    
                    updated += 1
                    processed += 1
                    
                    if processed % 10 == 0:
                        logger.info(f"Processed {processed}/{total_vessels} vessels")
                        
                except Exception as e:
                    logger.error(f"Error updating anomaly score for vessel {vessel.mmsi}: {str(e)}")
                    processed += 1
                    continue
            
            # Commit batch
            try:
                db.session.commit()
                logger.info(f"Committed batch of {len(vessels)} vessels")
            except Exception as e:
                logger.error(f"Error committing batch: {str(e)}")
                db.session.rollback()
            
            offset += batch_size
        
        logger.info(f"Anomaly score update complete. Updated {updated}/{processed} vessels")
        return {"updated": updated, "processed": processed, "total": total_vessels}
        
    except Exception as e:
        logger.error(f"Error in update_anomaly_scores: {str(e)}")
        db.session.rollback()
        raise

def get_anomaly_stats():
    """
    Get statistics about anomaly scores
    """
    try:
        total_vessels = Ship.query.count()
        
        # Count vessels by risk level (using 0-100 scale)
        low_risk = Ship.query.filter(Ship.anomaly_score < 50).count()
        medium_risk = Ship.query.filter(
            (Ship.anomaly_score >= 50) & (Ship.anomaly_score <= 60)
        ).count()
        high_risk = Ship.query.filter(Ship.anomaly_score > 60).count()
        
        # Find when scores were last updated
        last_update = db.session.query(
            db.func.max(Ship.anomaly_last_calculated)
        ).scalar()
        
        return {
            "total_vessels": total_vessels,
            "low_risk": low_risk,
            "medium_risk": medium_risk,
            "high_risk": high_risk,
            "last_update": last_update.isoformat() if last_update else None
        }
        
    except Exception as e:
        logger.error(f"Error getting anomaly stats: {str(e)}")
        return None 