import pytest
from app import create_app, db
from app.models.ship import Ship, ShipPosition
from datetime import datetime

@pytest.fixture
def client():
    app = create_app()
    app.config['TESTING'] = True
    # Use a separate test database
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:postgres@localhost:5432/test_db'
    
    with app.app_context():
        db.create_all()
        # Add a test ship and positions
        ship = Ship(
            mmsi='205144000',
            name='FORTUNA I',
            imo='9388479',
            callsign='ONLG',
            first_seen=datetime(2025, 6, 3, 10, 0, 0),
            last_update=datetime(2025, 6, 3, 12, 0, 0)
        )
        db.session.add(ship)
        pos = ShipPosition(
            mmsi='205144000',
            timestamp=datetime(2025, 6, 3, 11, 0, 0),
            latitude=51.0,
            longitude=4.0,
            speed=10.0,
            course=90.0,
            heading=90.0,
            status='Underway',
            destination='Test Port',
            eta=datetime(2025, 6, 4, 10, 0, 0)
        )
        db.session.add(pos)
        db.session.commit()
        yield app.test_client()
        db.session.remove()
        db.drop_all()  # Only drops the test database tables

def test_shipid_filter(client):
    resp = client.get('/api/vessels/combined?shipId=205144000')
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) > 0
    assert data[0]['mmsi'] == '205144000'

def test_time_filter(client):
    resp = client.get('/api/vessels/combined?start=2025-06-03T10:00:00&end=2025-06-03T12:00:00')
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) > 0

def test_spatial_box_filter(client):
    resp = client.get('/api/vessels/combined?minLat=50&maxLat=52&minLon=3&maxLon=5')
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) > 0

def test_radius_filter(client):
    resp = client.get('/api/vessels/combined?lat=51.0&lon=4.0&radius=100')
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) > 0

def test_combined_filters(client):
    resp = client.get('/api/vessels/combined?shipId=205144000&start=2025-06-03T10:00:00&end=2025-06-03T12:00:00&lat=51.0&lon=4.0&radius=100')
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) > 0

def test_invalid_shipid(client):
    resp = client.get('/api/vessels/combined?shipId=DOES_NOT_EXIST')
    assert resp.status_code == 404

def test_invalid_time_format(client):
    resp = client.get('/api/vessels/combined?start=notadate&end=alsonotadate')
    assert resp.status_code == 400 