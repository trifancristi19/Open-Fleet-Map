import pytest
from datetime import datetime, timedelta
from app import create_app, db
from app.models.ship import Ship, ShipPosition

@pytest.fixture
def app():
    app = create_app()
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:postgres@localhost:5432/test_db'
    
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

@pytest.fixture
def sample_data(app):
    # Create a test ship
    ship = Ship(
        mmsi='123456789',
        name='Test Ship',
        imo='IMO1234567',
        callsign='TEST1',
        first_seen=datetime.utcnow(),
        last_update=datetime.utcnow(),
        current_latitude=34.0522,
        current_longitude=-118.2437,
        current_speed=10.0,
        current_course=90.0,
        current_heading=90.0,
        current_status='Underway',
        current_destination='Test Port',
        current_eta=datetime.utcnow() + timedelta(days=1)
    )
    db.session.add(ship)
    
    # Create some test positions
    positions = [
        ShipPosition(
            mmsi='123456789',
            timestamp=datetime.utcnow() - timedelta(hours=i),
            latitude=34.0522 + (i * 0.01),
            longitude=-118.2437 + (i * 0.01),
            speed=10.0,
            course=90.0,
            heading=90.0,
            status='Underway',
            destination='Test Port',
            eta=datetime.utcnow() + timedelta(days=1)
        ) for i in range(5)
    ]
    db.session.add_all(positions)
    db.session.commit()

def test_get_ships(client, sample_data):
    response = client.get('/api/ships?page=0&limit=20')
    assert response.status_code == 200
    data = response.get_json()
    assert 'ships' in data
    assert len(data['ships']) > 0
    assert data['ships'][0]['mmsi'] == '123456789'

def test_get_ship_destinations(client, sample_data):
    response = client.get('/api/ships/destinations?page=0&limit=20')
    assert response.status_code == 200
    data = response.get_json()
    assert 'positions' in data
    assert len(data['positions']) > 0

def test_get_ship_destinations_by_id(client, sample_data):
    response = client.get('/api/destinations/123456789')
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) > 0
    assert all(pos['mmsi'] == '123456789' for pos in data)

def test_get_destinations_by_time(client, sample_data):
    now = datetime.utcnow()
    data = {
        'date_start': (now - timedelta(hours=24)).isoformat(),
        'date_end': now.isoformat()
    }
    response = client.get('/api/destinations/time', json=data)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) > 0

def test_get_map_positions(client, sample_data):
    data = {
        'time': datetime.utcnow().isoformat()
    }
    response = client.get('/api/destinations/map', json=data)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) > 0

def test_get_ship_destinations_by_time(client, sample_data):
    now = datetime.utcnow()
    data = {
        'date_start': (now - timedelta(hours=24)).isoformat(),
        'date_end': now.isoformat()
    }
    response = client.get('/api/destinations/time/123456789', json=data)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) > 0
    assert all(pos['mmsi'] == '123456789' for pos in data)

def test_get_ships_in_radius(client, sample_data):
    data = {
        'center': {'lat': 34.0522, 'lng': -118.2437},
        'radius': 5000  # 5km
    }
    response = client.get('/api/destinations/special/radius', json=data)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) > 0

def test_get_ships_in_bounding_box(client, sample_data):
    data = {
        'boundingBox': {
            'southWest': {'lat': 34.0, 'lng': -118.3},
            'northEast': {'lat': 34.1, 'lng': -118.2}
        }
    }
    response = client.get('/api/destinations/special/bounding-box', json=data)
    assert response.status_code == 200
    data = response.get_json()
    assert len(data) > 0

def test_get_ships_in_polygon(client, sample_data):
    data = {
        'polygon': [
            {'lat': 34.0, 'lng': -118.3},
            {'lat': 34.1, 'lng': -118.3},
            {'lat': 34.1, 'lng': -118.2},
            {'lat': 34.0, 'lng': -118.2},
            {'lat': 34.0, 'lng': -118.3}
        ]
    }
    response = client.get('/api/destinations/special/polygon', json=data)
    assert response.status_code == 200
    data = response.get_json()
 