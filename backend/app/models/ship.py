from app import db
from datetime import datetime

class Ship(db.Model):
    __tablename__ = 'ships'
    
    mmsi = db.Column(db.String(15), primary_key=True)
    name = db.Column(db.String(100))
    imo = db.Column(db.String(15))
    callsign = db.Column(db.String(20))
    first_seen = db.Column(db.DateTime)
    last_update = db.Column(db.DateTime)
    anomaly_score = db.Column(db.Float, default=0.0)  # Cached anomaly score (0-100 scale)
    anomaly_last_calculated = db.Column(db.DateTime)   # When score was last calculated

    positions = db.relationship('ShipPosition', backref='ship', lazy=True)

    def to_dict(self):
        return {
            'mmsi': self.mmsi,
            'name': self.name,
            'imo': self.imo,
            'callsign': self.callsign,
            'first_seen': self.first_seen.isoformat() if self.first_seen else None,
            'last_update': self.last_update.isoformat() if self.last_update else None,
            'anomaly_score': self.anomaly_score or 0.0,
            'anomaly_last_calculated': self.anomaly_last_calculated.isoformat() if self.anomaly_last_calculated else None
        }

class ShipPosition(db.Model):
    __tablename__ = 'ship_positions'
    
    id = db.Column(db.Integer, primary_key=True)
    mmsi = db.Column(db.String(15), db.ForeignKey('ships.mmsi'), index=True)
    timestamp = db.Column(db.DateTime, index=True)
    latitude = db.Column(db.Numeric(10, 6))
    longitude = db.Column(db.Numeric(10, 6))
    speed = db.Column(db.Numeric(5, 2))
    course = db.Column(db.Numeric(5, 2))
    heading = db.Column(db.Numeric(5, 2))
    status = db.Column(db.String(50))
    destination = db.Column(db.String(100), index=True)
    eta = db.Column(db.String(50))

    __table_args__ = (
        db.UniqueConstraint('mmsi', 'timestamp', name='uix_ship_positions_mmsi_timestamp'),
        db.Index('idx_ship_positions_mmsi_timestamp', 'mmsi', 'timestamp'),
    )

    def to_dict(self):
        return {
            'id': self.id,
            'mmsi': self.mmsi,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'latitude': float(self.latitude) if self.latitude else None,
            'longitude': float(self.longitude) if self.longitude else None,
            'speed': float(self.speed) if self.speed else None,
            'course': float(self.course) if self.course else None,
            'heading': float(self.heading) if self.heading else None,
            'status': self.status,
            'destination': self.destination,
            'eta': self.eta
        } 