import requests
import json
import time
from datetime import datetime
import threading
import os
from collections import defaultdict
import logging
import sys
from db_setup import AISDatabase
from config import API_CONFIG, DB_CONFIG
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ==============================================================================
# CONFIGURATION - Edit these values to change timing intervals
# ==============================================================================

# Data fetching interval (seconds)
DATA_FETCH_INTERVAL = 120  # Fetch new data from API every 120 seconds (2 minutes)

# Anomaly calculation interval (seconds) 
ANOMALY_UPDATE_INTERVAL = 120  # Calculate anomaly scores every 120 seconds (2 minutes)

# Anomaly batch size (number of vessels to process per batch)
ANOMALY_BATCH_SIZE = 500

# NOTE: Current configuration allows anomaly calculation to interrupt data fetching
# for real-time anomaly monitoring. Anomaly calculations run every 5 minutes while 
# data fetching also runs every 10 minutes. The system prioritizes anomaly updates.

# ==============================================================================

# Add imports for anomaly calculation integration
try:
    # Try to import Flask app and anomaly calculation functions
    sys.path.append(os.path.dirname(os.path.abspath(__file__)))
    from app import create_app
    from app.utils.anomaly_calculator import update_anomaly_scores, get_anomaly_stats
    ANOMALY_CALCULATION_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Anomaly calculation not available - {e}")
    print("Continuing without anomaly score updates...")
    ANOMALY_CALCULATION_AVAILABLE = False


def parse_timestamp(ts):
    if not ts or ts in ("N/A", "", "00-00 00:00", "00-00 24:60"):
        return datetime.now()  # Return current time instead of None for invalid timestamps
    # Remove common timezone suffixes
    for tz in [" GMT", " UTC", "Z"]:
        if ts.endswith(tz):
            ts = ts[:-len(tz)]
    # Try ISO format
    try:
        return datetime.fromisoformat(ts)
    except Exception:
        pass
    # Try common datetime string formats
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%d-%m %H:%M", "%m-%d %H:%M"):
        try:
            # If year is missing, add current year
            if fmt in ("%d-%m %H:%M", "%m-%d %H:%M"):
                now = datetime.now()
                ts_full = f"{now.year}-{ts}"
                return datetime.strptime(ts_full, f"%Y-{fmt}")
            return datetime.strptime(ts, fmt)
        except Exception:
            continue
    # If all parsing attempts fail, return current time instead of logging warning
    return datetime.now()


class AISDataFetcher:
    def __init__(self, api_key, enable_anomaly_updates=True, anomaly_update_interval=None, anomaly_batch_size=None):
        if not api_key:
            raise ValueError("API key is required")
            
        self.api_key = api_key
        self.is_running = False
        self.ships_data = {}  # Dictionary to store unique ships by MMSI
        self.ship_journeys = defaultdict(list)  # Track position history for each ship
        self.fetch_interval = DATA_FETCH_INTERVAL  # Use configuration constant
        self.start_time = datetime.now()
        self.message_count = 0
        self.should_stop = False
        self.last_fetch_time = 0
        self.last_status_time = 0  # Track when we last showed status
        
        # Debug: Add a counter to track fetch cycles
        self.fetch_cycle_count = 0
        
        # Setup logging first
        self.setup_logging()
        
        # Anomaly calculation configuration
        self.enable_anomaly_updates = enable_anomaly_updates and ANOMALY_CALCULATION_AVAILABLE
        self.anomaly_update_interval = anomaly_update_interval if anomaly_update_interval is not None else ANOMALY_UPDATE_INTERVAL
        self.anomaly_batch_size = anomaly_batch_size if anomaly_batch_size is not None else ANOMALY_BATCH_SIZE
        self.last_anomaly_update = 0
        self.anomaly_update_running = False  # Flag to prevent concurrent updates
        
        # Fetching control flags
        self.fetch_in_progress = False
        self.should_pause_fetch = False
        self.vessels_batch = []  # Store partial vessel data during interruption
        self.current_vessel_index = 0
        
        self.flask_app = None
        
        # Initialize Flask app if anomaly calculation is enabled
        if self.enable_anomaly_updates:
            try:
                self.flask_app = create_app()
                self.logger.info("[ANOMALY] Anomaly calculation enabled")
                self.logger.info(f"[ANOMALY] Update interval: {self.anomaly_update_interval} seconds")
                self.logger.info(f"[ANOMALY] Batch size: {self.anomaly_batch_size}")
                self.logger.info(f"[ANOMALY] Flask app initialized successfully: {self.flask_app is not None}")
            except Exception as e:
                self.logger.error(f"[ANOMALY] Failed to initialize Flask app: {e}")
                self.logger.error(f"[ANOMALY] Exception type: {type(e)}")
                import traceback
                self.logger.error(f"[ANOMALY] Traceback: {traceback.format_exc()}")
                self.enable_anomaly_updates = False
        else:
            self.logger.info("[ANOMALY] Anomaly calculation disabled")
        
        # Initialize database with proper configuration
        try:
            self.db = AISDatabase(**DB_CONFIG)
        except Exception as e:
            self.logger.error(f"Failed to initialize database: {e}")
            raise

    def safe_get(self, data, key, default='N/A'):
        """Safely get a value from dictionary with proper type handling"""
        value = data.get(key)
        if value is None:
            return default
        if isinstance(value, str):
            return value.strip()
        return str(value)

    def setup_logging(self):
        """Setup logging configuration"""
        log_dir = os.path.join(os.getcwd(), "logs")
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)

        log_file = os.path.join(log_dir, f"ais_data_{datetime.now().strftime('%Y%m%d')}.log")

        # Configure file logging with full details
        file_handler = logging.FileHandler(log_file)
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))

        # Configure console logging with minimal output
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(logging.Formatter('%(message)s'))

        # Setup logger
        self.logger = logging.getLogger(__name__)
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False  # Prevent duplicate logging
        self.logger.addHandler(file_handler)
        self.logger.addHandler(console_handler)

    def is_moving(self, speed):
        """Check if a ship is moving based on its speed"""
        try:
            if speed == 'N/A':
                return False
            return float(speed.split()[0]) > 0.5  # Consider moving if speed > 0.5 knots
        except (ValueError, AttributeError):
            return False

    def filter_na_fields(self, data_dict):
        """Return a new dict with only fields that are not 'N/A' or empty string"""
        return {k: v for k, v in data_dict.items() if v not in ("N/A", "", None)}

    def update_ship_journey(self, mmsi, ship_info):
        """Update the journey history for a ship"""
        current_time = datetime.now()

        # Create new position data and filter out N/A fields
        new_position = self.filter_na_fields({
            'timestamp': current_time.isoformat(),
            'latitude': ship_info['Latitude'],
            'longitude': ship_info['Longitude'],
            'speed': ship_info['Speed'],
            'course': ship_info['Course'],
            'heading': ship_info['Heading'],
            'status': ship_info['Status'],
            'destination': ship_info['Destination'],
            'eta': ship_info['ETA']
        })

        # Check if this is a new position (different from last known position)
        if not self.ship_journeys[mmsi] or self._is_position_changed(self.ship_journeys[mmsi][-1], new_position):
            self.ship_journeys[mmsi].append(new_position)
            self.logger.debug(f"New position recorded for ship {mmsi} ({ship_info['Name']})")

            # Keep last 10000 positions to ensure we have enough data for simulation
            if len(self.ship_journeys[mmsi]) > 10000:
                self.ship_journeys[mmsi] = self.ship_journeys[mmsi][-10000:]
        else:
            self.logger.debug(f"No position change for ship {mmsi} ({ship_info['Name']})")

    def _is_position_changed(self, old_position, new_position):
        """Check if the ship's position or status has significantly changed"""
        # Check if position has changed
        if (old_position['latitude'] != new_position['latitude'] or
                old_position['longitude'] != new_position['longitude']):
            return True

        # Check if speed has changed significantly (more than 0.1 knots)
        try:
            old_speed = float(old_position['speed'].split()[0])
            new_speed = float(new_position['speed'].split()[0])
            if abs(old_speed - new_speed) > 0.1:
                return True
        except (ValueError, IndexError):
            pass

        # Check if course has changed significantly (more than 1 degree)
        try:
            old_course = float(old_position['course'].strip('°'))
            new_course = float(new_position['course'].strip('°'))
            if abs(old_course - new_course) > 1.0:
                return True
        except (ValueError, IndexError):
            pass

        # Check if status has changed
        if old_position['status'] != new_position['status']:
            return True

        # Check if destination has changed
        if old_position['destination'] != new_position['destination']:
            return True

        return False

    def update_anomaly_scores(self):
        """Update anomaly scores for vessels using the integrated anomaly calculator"""
        if not self.enable_anomaly_updates:
            self.logger.info("[ANOMALY] Anomaly updates disabled - skipping")
            return
        
        if self.anomaly_update_running:
            self.logger.warning("[ANOMALY] Anomaly update already running - skipping")
            return
        
        if not self.flask_app:
            self.logger.error("[ANOMALY] Flask app not initialized - skipping anomaly update")
            return
        
        try:
            self.anomaly_update_running = True
            self.logger.info("[ANOMALY] Entering Flask app context...")
            with self.flask_app.app_context():
                self.logger.info("[ANOMALY] Starting anomaly score update...")
                
                # Get current stats before update
                self.logger.info("[ANOMALY] Getting current anomaly stats...")
                stats_before = get_anomaly_stats()
                if stats_before:
                    self.logger.info(f"[ANOMALY] Before update - Total vessels: {stats_before['total_vessels']}, "
                                   f"Low risk: {stats_before['low_risk']}, "
                                   f"Medium risk: {stats_before['medium_risk']}, "
                                   f"High risk: {stats_before['high_risk']}")
                else:
                    self.logger.warning("[ANOMALY] Could not get anomaly stats before update")
                
                # Update scores with batch processing
                self.logger.info(f"[ANOMALY] Starting batch update with batch_size={self.anomaly_batch_size}")
                result = update_anomaly_scores(
                    batch_size=self.anomaly_batch_size,
                    force_update=False  # Only update stale scores
                )
                
                self.logger.info(f"[ANOMALY] Update completed: {result['updated']} out of {result['processed']} vessels updated")
                
                # Get stats after update
                stats_after = get_anomaly_stats()
                if stats_after:
                    self.logger.info(f"[ANOMALY] After update - Total vessels: {stats_after['total_vessels']}, "
                                   f"Low risk: {stats_after['low_risk']}, "
                                   f"Medium risk: {stats_after['medium_risk']}, "
                                   f"High risk: {stats_after['high_risk']}")
                
                # Only update the timestamp if everything completed successfully
                self.last_anomaly_update = time.time()
                self.logger.info(f"[ANOMALY] Anomaly update completed successfully. Next update in {self.anomaly_update_interval} seconds")
                
        except Exception as e:
            self.logger.error(f"[ANOMALY] Error during anomaly score update: {str(e)}")
            self.logger.error(f"[ANOMALY] Error type: {type(e)}")
            import traceback
            self.logger.error(f"[ANOMALY] Traceback: {traceback.format_exc()}")
        finally:
            self.anomaly_update_running = False
            self.logger.info("[ANOMALY] Anomaly update process finished")

    def show_status(self, new_ships=0, new_updates=0):
        """Show current status in the terminal"""
        self.logger.info("\n" + "="*50)
        self.logger.info(f"[UPDATE] Status at {datetime.now().strftime('%H:%M:%S')}")
        self.logger.info(f"[STATS] Total ships tracked: {len(self.ships_data)}")
        self.logger.info(f"[NEW] New ships detected: {new_ships}")
        self.logger.info(f"[UPDATES] Updates processed: {new_updates}")
        self.logger.info(f"[NEXT] Next update in: {self.fetch_interval} seconds")
        
        # Show anomaly information if enabled
        if self.enable_anomaly_updates:
            current_time = time.time()
            time_since_last_anomaly = current_time - self.last_anomaly_update
            next_anomaly_update = int(self.anomaly_update_interval - time_since_last_anomaly)
            
            self.logger.info(f"[ANOMALY] Last update: {time_since_last_anomaly:.1f} seconds ago")
            if next_anomaly_update > 0:
                self.logger.info(f"[ANOMALY] Next anomaly update in: {next_anomaly_update} seconds")
            else:
                self.logger.info(f"[ANOMALY] Anomaly update is {abs(next_anomaly_update)} seconds overdue!")
        
        self.logger.info("="*50 + "\n")

    def start(self):
        self.is_running = True
        self.logger.info("\n" + "="*50)
        self.logger.info("[START] Starting AIS Data Collection with Interruptible Fetch")
        self.logger.info(f"[INTERVAL] Data fetch interval: {self.fetch_interval} seconds")
        self.logger.info(f"[INTERVAL] Anomaly calculation interval: {self.anomaly_update_interval} seconds")
        self.logger.info("="*50 + "\n")

        try:
            while not self.should_stop:
                current_time = time.time()
                
                # Check if anomaly calculation is due (HIGHEST PRIORITY)
                if (self.enable_anomaly_updates and 
                    current_time - self.last_anomaly_update >= self.anomaly_update_interval):
                    
                    # If data fetch is in progress, interrupt it
                    if self.fetch_in_progress:
                        self.logger.info("[ANOMALY] INTERRUPTING ongoing data fetch for anomaly calculation...")
                        self.should_pause_fetch = True
                        time.sleep(2)  # Give fetch process time to pause
                    
                    self.logger.info(f"[ANOMALY] READY: Starting anomaly calculation...")
                    self.logger.info(f"[ANOMALY] Time since last: {current_time - self.last_anomaly_update:.1f}s")
                    
                    # Run anomaly update
                    self.update_anomaly_scores()
                    
                    self.logger.info("[ANOMALY] SUCCESS: Anomaly calculation completed!")
                    
                    # Resume data fetch if it was paused
                    if self.vessels_batch:
                        self.logger.info("[FETCH] RESUMING interrupted data fetch...")
                        new_ships, new_updates, failed_updates = self.resume_fetch_data()
                        self.show_status(new_ships, new_updates)
                        self.last_fetch_time = current_time
                
                # Check if data fetch is due (NORMAL PRIORITY)
                elif current_time - self.last_fetch_time >= self.fetch_interval:
                    self.fetch_cycle_count += 1
                    self.logger.info(f"[FETCH] Starting data fetch cycle #{self.fetch_cycle_count}")
                    
                    # Show timing info
                    if self.enable_anomaly_updates:
                        time_since_anomaly = current_time - self.last_anomaly_update
                        time_until_anomaly = self.anomaly_update_interval - time_since_anomaly
                        self.logger.info(f"[FETCH] Next anomaly calculation in: {time_until_anomaly:.1f}s")
                    
                    # Start interruptible fetch
                    new_ships, new_updates, failed_updates, paused = self.interruptible_fetch_data()
                    
                    if paused:
                        self.logger.info("[FETCH] PAUSED: Data fetch was interrupted by anomaly calculation")
                        # Don't update last_fetch_time if paused - we'll resume later
                    else:
                        self.logger.info(f"[FETCH] COMPLETED: {new_updates} updates, {new_ships} new ships")
                        self.show_status(new_ships, new_updates)
                        self.last_fetch_time = current_time
                
                else:
                    # Show countdown to next event
                    time_until_fetch = int(self.fetch_interval - (current_time - self.last_fetch_time))
                    time_until_anomaly = int(self.anomaly_update_interval - (current_time - self.last_anomaly_update)) if self.enable_anomaly_updates else 999999
                    
                    next_event_time = min(time_until_fetch, time_until_anomaly)
                    if next_event_time % 20 == 0 and next_event_time > 0:  # Show every 20 seconds
                        if time_until_anomaly <= time_until_fetch:
                            self.logger.info(f"[COUNTDOWN] Next anomaly calculation in {time_until_anomaly}s")
                        else:
                            self.logger.info(f"[COUNTDOWN] Next data fetch in {time_until_fetch}s")
                            if self.enable_anomaly_updates:
                                self.logger.info(f"[COUNTDOWN] (Anomaly in {time_until_anomaly}s - may interrupt)")

                # Sleep for a short interval
                time.sleep(1)

        except KeyboardInterrupt:
            self.logger.info("\n" + "="*50)
            self.logger.info("[STOP] Stopping AIS data collection...")
            self.logger.info("="*50)
        finally:
            self.logger.info("\n" + "="*50)
            self.logger.info("[SUMMARY] Final Summary")
            self.logger.info(f"[SHIPS] Total ships tracked: {len(self.ships_data)}")
            self.logger.info(f"[UPDATES] Total updates in this session: {self.message_count}")
            self.logger.info("="*50 + "\n")

    def interruptible_fetch_data(self):
        """Fetch data from API with the ability to pause for anomaly calculation"""
        self.fetch_in_progress = True
        self.should_pause_fetch = False
        new_ships = 0
        new_updates = 0
        failed_updates = 0
        
        try:
            url = f"https://data.aishub.net/ws.php?username={self.api_key}&format=1&output=json&compress=0"
            self.logger.info(f"[DEBUG] Making API request to: {url}")
            response = requests.get(url, timeout=30)
            self.logger.info(f"[DEBUG] API Response Status: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    data = response.json()
                    self.logger.info(f"[DEBUG] Response data type: {type(data)}")
                    
                    if isinstance(data, list) and len(data) > 1:
                        vessels = data[1]
                        self.logger.info(f"[DEBUG] Received {len(vessels)} vessels from API")
                        
                        # Process vessels with interruption capability
                        for index, vessel in enumerate(vessels):
                            # Check EVERY 100 vessels if anomaly calculation is due
                            if index % 100 == 0 and self.enable_anomaly_updates:
                                current_time_in_loop = time.time()
                                time_since_last_anomaly = current_time_in_loop - self.last_anomaly_update
                                self.logger.info(f"[TIMING CHECK] Vessel {index+1}/{len(vessels)}: {time_since_last_anomaly:.1f}s since last anomaly (need {self.anomaly_update_interval}s)")
                                if current_time_in_loop - self.last_anomaly_update >= self.anomaly_update_interval:
                                    self.logger.info(f"[FETCH] TIMER EXPIRED! Anomaly due during vessel processing at {index+1}/{len(vessels)}")
                                    self.should_pause_fetch = True
                            
                            # Check if we should pause for anomaly calculation
                            if self.should_pause_fetch:
                                self.logger.info(f"[FETCH] PAUSING at vessel {index+1}/{len(vessels)} for anomaly calculation...")
                                self.vessels_batch = vessels[index:]  # Save remaining vessels
                                self.current_vessel_index = index
                                self.fetch_in_progress = False
                                return new_ships, new_updates, failed_updates, True  # True = paused
                            
                            try:
                                mmsi = vessel.get('MMSI')
                                if not mmsi:
                                    continue

                                # Compose ship info with all available data using safe_get
                                raw_time = self.safe_get(vessel, 'TIME')
                                parsed_time = parse_timestamp(raw_time)
                                if not parsed_time:
                                    parsed_time = datetime.now()
                                ship_info = {
                                    'MMSI': mmsi,
                                    'Name': self.safe_get(vessel, 'NAME'),
                                    'Latitude': self.safe_get(vessel, 'LATITUDE'),
                                    'Longitude': self.safe_get(vessel, 'LONGITUDE'),
                                    'Speed': f"{self.safe_get(vessel, 'SOG')} knots",
                                    'Course': f"{self.safe_get(vessel, 'COG')}°",
                                    'Heading': f"{self.safe_get(vessel, 'HEADING')}°",
                                    'Status': self.safe_get(vessel, 'NAVSTAT'),
                                    'LastUpdate': parsed_time,
                                    'Destination': self.safe_get(vessel, 'DEST'),
                                    'ETA': parse_timestamp(self.safe_get(vessel, 'ETA')),
                                    'IMO': self.safe_get(vessel, 'IMO'),
                                    'CallSign': self.safe_get(vessel, 'CALLSIGN')
                                }

                                if mmsi not in self.ships_data:
                                    ship_info['FirstSeen'] = parsed_time
                                    new_ships += 1
                                    if self.is_moving(ship_info['Speed']):
                                        self.logger.debug(f"Ship is moving at {ship_info['Speed']} towards {ship_info['Destination']}")
                                else:
                                    ship_info['FirstSeen'] = self.ships_data[mmsi].get('FirstSeen', parsed_time)

                                self.ships_data[mmsi] = ship_info
                                self.update_ship_journey(mmsi, ship_info)

                                # Save to PostgreSQL
                                try:
                                    if self.db.update_ship_data(ship_info):
                                        new_updates += 1
                                    else:
                                        failed_updates += 1
                                except Exception as db_error:
                                    self.logger.error(f"[ERROR] Database error for ship {mmsi}: {str(db_error)}")
                                    failed_updates += 1

                                # Log progress every 500 vessels (more frequent during interruption)
                                if (index + 1) % 500 == 0:
                                    self.logger.info(f"[PROGRESS] Processed {index + 1}/{len(vessels)} vessels...")

                            except Exception as vessel_error:
                                self.logger.error(f"[ERROR] Error processing vessel at index {index}: {str(vessel_error)}")
                                continue  # Continue with next vessel even if one fails

                        # If we reach here, all vessels processed without interruption
                        self.message_count += new_updates
                        self.logger.info(f"[DEBUG] Successfully processed {new_updates} updates, {new_ships} new ships, {failed_updates} failed updates")
                        
                except json.JSONDecodeError as e:
                    self.logger.error(f"[ERROR] Failed to parse JSON response: {e}")
            else:
                self.logger.error(f"[ERROR] Error fetching data: HTTP {response.status_code}")
                
        except Exception as e:
            self.logger.error(f"[ERROR] Error during fetch: {str(e)}")
        
        self.fetch_in_progress = False
        self.vessels_batch = []  # Clear batch data
        return new_ships, new_updates, failed_updates
    
    def resume_fetch_data(self):
        """Resume fetching from where we left off"""
        if not self.vessels_batch:
            self.logger.info("[FETCH] No data to resume")
            return 0, 0, 0
        
        self.logger.info(f"[FETCH] RESUMING from vessel {self.current_vessel_index+1}, {len(self.vessels_batch)} vessels remaining...")
        self.fetch_in_progress = True
        self.should_pause_fetch = False
        new_ships = 0
        new_updates = 0
        failed_updates = 0
        
        try:
            # Continue processing remaining vessels
            for index, vessel in enumerate(self.vessels_batch):
                # Check EVERY 50 vessels if anomaly calculation is due again
                if index % 50 == 0 and self.enable_anomaly_updates:
                    current_time_in_loop = time.time()
                    if current_time_in_loop - self.last_anomaly_update >= self.anomaly_update_interval:
                        self.logger.info(f"[RESUME] TIMER EXPIRED AGAIN! Anomaly due during resume at vessel {self.current_vessel_index + index + 1}")
                        self.should_pause_fetch = True
                
                # Check if we should pause again
                if self.should_pause_fetch:
                    self.logger.info(f"[FETCH] PAUSING AGAIN at vessel {self.current_vessel_index + index + 1}")
                    self.vessels_batch = self.vessels_batch[index:]  # Save remaining vessels
                    self.current_vessel_index += index
                    self.fetch_in_progress = False
                    return new_ships, new_updates, failed_updates
                
                try:
                    mmsi = vessel.get('MMSI')
                    if not mmsi:
                        continue

                    # Same processing logic as before
                    raw_time = self.safe_get(vessel, 'TIME')
                    parsed_time = parse_timestamp(raw_time)
                    if not parsed_time:
                        parsed_time = datetime.now()
                    ship_info = {
                        'MMSI': mmsi,
                        'Name': self.safe_get(vessel, 'NAME'),
                        'Latitude': self.safe_get(vessel, 'LATITUDE'),
                        'Longitude': self.safe_get(vessel, 'LONGITUDE'),
                        'Speed': f"{self.safe_get(vessel, 'SOG')} knots",
                        'Course': f"{self.safe_get(vessel, 'COG')}°",
                        'Heading': f"{self.safe_get(vessel, 'HEADING')}°",
                        'Status': self.safe_get(vessel, 'NAVSTAT'),
                        'LastUpdate': parsed_time,
                        'Destination': self.safe_get(vessel, 'DEST'),
                        'ETA': parse_timestamp(self.safe_get(vessel, 'ETA')),
                        'IMO': self.safe_get(vessel, 'IMO'),
                        'CallSign': self.safe_get(vessel, 'CALLSIGN')
                    }

                    if mmsi not in self.ships_data:
                        ship_info['FirstSeen'] = parsed_time
                        new_ships += 1
                    else:
                        ship_info['FirstSeen'] = self.ships_data[mmsi].get('FirstSeen', parsed_time)

                    self.ships_data[mmsi] = ship_info
                    self.update_ship_journey(mmsi, ship_info)

                    # Save to PostgreSQL
                    try:
                        if self.db.update_ship_data(ship_info):
                            new_updates += 1
                        else:
                            failed_updates += 1
                    except Exception as db_error:
                        self.logger.error(f"[ERROR] Database error for ship {mmsi}: {str(db_error)}")
                        failed_updates += 1

                except Exception as vessel_error:
                    self.logger.error(f"[ERROR] Error processing vessel: {str(vessel_error)}")
                    continue

            # If we reach here, all remaining vessels processed
            self.message_count += new_updates
            self.logger.info(f"[FETCH] RESUME COMPLETED: {new_updates} updates, {new_ships} new ships, {failed_updates} failed updates")
            
        except Exception as e:
            self.logger.error(f"[ERROR] Error during resume: {str(e)}")
        
        self.fetch_in_progress = False
        self.vessels_batch = []  # Clear batch data
        return new_ships, new_updates, failed_updates


# Add this class after imports
default_json_encoder = json.JSONEncoder


class DateTimeEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)


if __name__ == "__main__":
    import argparse
    
    # Set up command line argument parsing
    parser = argparse.ArgumentParser(description='Fetch AIS data and optionally update anomaly scores')
    parser.add_argument('--disable-anomaly', action='store_true', 
                       help='Disable automatic anomaly score updates')
    parser.add_argument('--anomaly-interval', type=int, default=ANOMALY_UPDATE_INTERVAL,
                       help=f'Interval between anomaly updates in seconds (default: {ANOMALY_UPDATE_INTERVAL})')
    parser.add_argument('--anomaly-batch-size', type=int, default=ANOMALY_BATCH_SIZE,
                       help=f'Number of vessels to process per anomaly batch (default: {ANOMALY_BATCH_SIZE})')
    
    args = parser.parse_args()
    
    # Get API key from config
    api_key = API_CONFIG.get('api_key')
    print(f"Debug: API_CONFIG contents: {API_CONFIG}")  # Debug line
    print(f"Debug: API key found: {'Yes' if api_key else 'No'}")  # Debug line
    
    if not api_key:
        print("Error: API key not found in config. Please check your .env file.")
        print("Make sure your .env file contains: AISHUB_API_KEY=your_api_key_here")
        sys.exit(1)
    
    # Create fetcher with anomaly configuration
    enable_anomaly = not args.disable_anomaly
    fetcher = AISDataFetcher(
        api_key=api_key,
        enable_anomaly_updates=enable_anomaly,
        anomaly_update_interval=args.anomaly_interval,
        anomaly_batch_size=args.anomaly_batch_size
    )
    
    print(f"\n{'='*50}")
    print("AIS DATA FETCHER WITH INTEGRATED ANOMALY CALCULATION")
    print(f"{'='*50}")
    print(f"Anomaly updates: {'Enabled' if enable_anomaly else 'Disabled'}")
    if enable_anomaly:
        print(f"Anomaly update interval: {args.anomaly_interval} seconds ({args.anomaly_interval//60} minutes)")
        print(f"Anomaly batch size: {args.anomaly_batch_size}")
    print(f"{'='*50}\n")
    
    fetcher.start() 