import psycopg2
from psycopg2.extras import Json
import os
from datetime import datetime
import logging
from dotenv import load_dotenv
from config import DB_CONFIG
from dateutil.parser import parse as parse_date

# Load environment variables
load_dotenv()

class AISDatabase:
    def __init__(self, dbname=None, user=None, password=None, host=None, port=None):
        # Use provided parameters or fall back to environment variables
        self.db_params = {
            'dbname': dbname or os.getenv('DB_NAME', 'ais_data'),
            'user': user or os.getenv('DB_USER', 'postgres'),
            'password': password or os.getenv('DB_PASSWORD'),
            'host': host or os.getenv('DB_HOST', 'localhost'),
            'port': port or os.getenv('DB_PORT', '5432')
        }
        self.setup_logging()
        self.setup_database()

    def setup_logging(self):
        """Setup logging configuration"""
        log_dir = os.path.join(os.getcwd(), "logs")
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
            
        log_file = os.path.join(log_dir, f"db_operations_{datetime.now().strftime('%Y%m%d')}.log")
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(log_file),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)

    def setup_database(self):
        """Initialize the database schema"""
        conn = None
        cur = None
        try:
            conn = psycopg2.connect(**self.db_params)
            cur = conn.cursor()

            # Create ships table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS ships (
                    mmsi VARCHAR(15) PRIMARY KEY,
                    name VARCHAR(255),
                    imo VARCHAR(15),
                    callsign VARCHAR(15),
                    first_seen TIMESTAMP,
                    last_update TIMESTAMP,
                    anomaly_score FLOAT DEFAULT 0.0,
                    anomaly_last_calculated TIMESTAMP
                )
            """)
            self.logger.info("OK: Ships table created/verified with anomaly score fields")

            # Create partitioned ship_positions table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS ship_positions (
                    id SERIAL,
                    mmsi VARCHAR(15) REFERENCES ships(mmsi),
                    timestamp TIMESTAMP NOT NULL,
                    latitude DOUBLE PRECISION,
                    longitude DOUBLE PRECISION,
                    speed DOUBLE PRECISION,
                    course DOUBLE PRECISION,
                    heading DOUBLE PRECISION,
                    status VARCHAR(50),
                    destination VARCHAR(255),
                    eta VARCHAR(50),
                    PRIMARY KEY (id, timestamp),
                    UNIQUE (mmsi, timestamp)
                ) PARTITION BY RANGE (timestamp)
            """)
            self.logger.info("OK: Ship positions table created/verified (partitioned by timestamp)")

            conn.commit()
            self.logger.info("="*60)
            self.logger.info("DATABASE SETUP COMPLETED SUCCESSFULLY!")
            self.logger.info("="*60)
            self.logger.info("Tables created:")
            self.logger.info("  [OK] ships (with MMSI, name, IMO, callsign, timestamps)")
            self.logger.info("  [OK] ships.anomaly_score (FLOAT, default 0.0)")
            self.logger.info("  [OK] ships.anomaly_last_calculated (TIMESTAMP)")
            self.logger.info("  [OK] ship_positions (partitioned by month)")
            self.logger.info("="*60)
            self.logger.info("Ready for AIS data collection with anomaly calculation!")
            self.logger.info("="*60)

        except Exception as e:
            if conn:
                conn.rollback()
            self.logger.error(f"Error setting up database: {e}")
            raise
        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

    def update_ship_data(self, ship_info):
        """Update ship data in the database"""
        conn = None
        cur = None
        try:
            conn = psycopg2.connect(**self.db_params)
            cur = conn.cursor()

            # First, update or insert the ship record
            ship_query = """
                INSERT INTO ships (
                    mmsi, name, imo, callsign, first_seen, last_update
                ) VALUES (
                    %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (mmsi) DO UPDATE SET
                    name = EXCLUDED.name,
                    imo = EXCLUDED.imo,
                    callsign = EXCLUDED.callsign,
                    last_update = EXCLUDED.last_update
                RETURNING mmsi
            """
            
            # Convert speed from "X knots" to numeric value
            speed = 0.0
            if ship_info['Speed'] != 'N/A':
                try:
                    speed = float(ship_info['Speed'].split()[0])
                except (ValueError, IndexError):
                    pass

            # Convert course from "X°" to numeric value
            course = 0.0
            if ship_info['Course'] != 'N/A':
                try:
                    course = float(ship_info['Course'].strip('°'))
                except (ValueError, IndexError):
                    pass

            # Convert heading from "X°" to numeric value
            heading = 0.0
            if ship_info['Heading'] != 'N/A':
                try:
                    heading = float(ship_info['Heading'].strip('°'))
                except (ValueError, IndexError):
                    pass

            # Convert coordinates to numeric values
            latitude = 0.0
            longitude = 0.0
            try:
                latitude = float(ship_info['Latitude'])
                longitude = float(ship_info['Longitude'])
            except (ValueError, TypeError):
                pass

            # Insert ship data and get the MMSI back
            cur.execute(ship_query, (
                ship_info['MMSI'],
                ship_info['Name'],
                ship_info['IMO'] if ship_info['IMO'] != 'N/A' else None,
                ship_info['CallSign'] if ship_info['CallSign'] != 'N/A' else None,
                ship_info.get('FirstSeen', datetime.now()),
                ship_info['LastUpdate']
            ))
            updated_mmsi = cur.fetchone()[0]

            # Before inserting the position, ensure the partition for the month exists
            # Get the timestamp for the new position
            position_timestamp = ship_info['LastUpdate']
            if isinstance(position_timestamp, str):
                position_timestamp = parse_date(position_timestamp)
            year = position_timestamp.year
            month = position_timestamp.month
            first_day = position_timestamp.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            if month == 12:
                next_month = first_day.replace(year=year+1, month=1, day=1)
            else:
                next_month = first_day.replace(month=month+1, day=1)
            partition_name = f"ship_positions_{year}_{month:02d}"
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {partition_name}
                PARTITION OF ship_positions
                FOR VALUES FROM ('{first_day.isoformat()}') TO ('{next_month.isoformat()}')
            """)

            # Then, insert the position record with ON CONFLICT DO NOTHING
            position_query = """
                INSERT INTO ship_positions (
                    mmsi, timestamp, latitude, longitude, speed, course, heading,
                    status, destination, eta
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (mmsi, timestamp) DO NOTHING
                RETURNING id
            """
            
            cur.execute(position_query, (
                ship_info['MMSI'],
                ship_info['LastUpdate'],
                latitude,
                longitude,
                speed,
                course,
                heading,
                ship_info['Status'],
                ship_info['Destination'] if ship_info['Destination'] != 'N/A' else None,
                ship_info['ETA']
            ))
            position_id = cur.fetchone()
            
            if position_id:
                self.logger.info(f"Successfully updated ship {updated_mmsi} with position ID {position_id[0]}")
            else:
                self.logger.info(f"Position already exists for ship {updated_mmsi} at timestamp {ship_info['LastUpdate']}")

            conn.commit()
            return True

        except Exception as e:
            if conn:
                conn.rollback()
            self.logger.error(f"Error updating ship data for MMSI {ship_info.get('MMSI', 'unknown')}: {str(e)}")
            return False
        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

    def get_ship_positions(self, mmsi=None, start_time=None, end_time=None):
        """Retrieve ship positions with optional filters"""
        try:
            conn = psycopg2.connect(**self.db_params)
            cur = conn.cursor()

            query = "SELECT * FROM ship_positions WHERE 1=1"
            params = []

            if mmsi:
                query += " AND mmsi = %s"
                params.append(mmsi)
            if start_time:
                query += " AND timestamp >= %s"
                params.append(start_time)
            if end_time:
                query += " AND timestamp <= %s"
                params.append(end_time)

            query += " ORDER BY timestamp DESC"

            cur.execute(query, params)
            return cur.fetchall()

        except Exception as e:
            self.logger.error(f"Error retrieving ship positions: {e}")
            raise
        finally:
            if cur:
                cur.close()
            if conn:
                conn.close()

def migrate_ship_positions_to_partitions():
    """
    Migrate data from a non-partitioned ship_positions table to the new partitioned table by month.
    Call this function manually after deploying the new partitioned schema.
    """
    import psycopg2
    from datetime import datetime, timedelta
    import calendar
    import logging
    
    # Use the same DB params as the main class
    db_params = {
        'dbname': os.getenv('DB_NAME', 'ais_data'),
        'user': os.getenv('DB_USER', 'postgres'),
        'password': os.getenv('DB_PASSWORD'),
        'host': os.getenv('DB_HOST', 'localhost'),
        'port': os.getenv('DB_PORT', '5432')
    }
    
    conn = psycopg2.connect(**db_params)
    cur = conn.cursor()
    
    # Check if old table exists (not partitioned)
    cur.execute("""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.tables 
            WHERE table_name = 'ship_positions_old'
        )
    """)
    if not cur.fetchone()[0]:
        # Rename current ship_positions to ship_positions_old
        cur.execute("ALTER TABLE IF EXISTS ship_positions RENAME TO ship_positions_old")
        conn.commit()
    
    # Create new partitioned table (if not exists)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ship_positions (
            id SERIAL PRIMARY KEY,
            mmsi VARCHAR(15) REFERENCES ships(mmsi),
            timestamp TIMESTAMP NOT NULL,
            latitude NUMERIC(9,6),
            longitude NUMERIC(9,6),
            speed NUMERIC(6,2),
            course NUMERIC(6,2),
            heading NUMERIC(6,2),
            status VARCHAR(50),
            destination VARCHAR(100),
            eta TIMESTAMP
        ) PARTITION BY RANGE (timestamp)
    """)
    conn.commit()
    
    # Get all months in the old data
    cur.execute("SELECT DISTINCT DATE_TRUNC('month', timestamp) AS month FROM ship_positions_old ORDER BY month")
    months = cur.fetchall()
    for (month_start,) in months:
        year = month_start.year
        month = month_start.month
        first_day = month_start.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if month == 12:
            next_month = first_day.replace(year=year+1, month=1, day=1)
        else:
            next_month = first_day.replace(month=month+1, day=1)
        partition_name = f"ship_positions_{year}_{month:02d}"
        # Create partition if not exists
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {partition_name}
            PARTITION OF ship_positions
            FOR VALUES FROM ('{first_day.isoformat()}') TO ('{next_month.isoformat()}')
        """)
        conn.commit()
        # Move data for this month
        cur.execute(f"""
            INSERT INTO ship_positions (mmsi, timestamp, latitude, longitude, speed, course, heading, status, destination, eta)
            SELECT mmsi, timestamp, latitude, longitude, speed, course, heading, status, destination, eta
            FROM ship_positions_old
            WHERE timestamp >= '{first_day.isoformat()}' AND timestamp < '{next_month.isoformat()}'
        """)
        conn.commit()
        print(f"Migrated data for {partition_name}")
    # Drop old table
    cur.execute("DROP TABLE IF EXISTS ship_positions_old")
    conn.commit()
    print("Migration complete. All data moved to partitioned ship_positions table.")

    # Reset the sequence for id SERIAL
    cur.execute("SELECT setval('ship_positions_id_seq', (SELECT MAX(id) FROM ship_positions))")
    conn.commit()
    print("Sequence ship_positions_id_seq reset to max id.")
    cur.close()
    conn.close()

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "migrate_ship_positions_partitions":
        migrate_ship_positions_to_partitions()
    else:
        db = AISDatabase()
        # The database and tables will be created automatically 