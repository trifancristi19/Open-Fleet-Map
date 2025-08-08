#!/usr/bin/env python3
"""
Standalone script to update vessel anomaly scores
This script can be run as a cron job for periodic updates

Usage:
    python update_anomaly_scores.py [--force] [--batch-size=100]

Options:
    --force         Update all vessels, even if recently calculated
    --batch-size    Number of vessels to process at once (default: 100)
"""

import sys
import os
import argparse
import logging
from datetime import datetime

# Add the project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import create_app
from app.utils.anomaly_calculator import update_anomaly_scores, get_anomaly_stats

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/anomaly_updates.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def main():
    parser = argparse.ArgumentParser(description='Update vessel anomaly scores')
    parser.add_argument('--force', action='store_true', 
                       help='Update all vessels, even if recently calculated')
    parser.add_argument('--batch-size', type=int, default=100,
                       help='Number of vessels to process at once')
    
    args = parser.parse_args()
    
    # Create Flask app context
    app = create_app()
    
    with app.app_context():
        try:
            logger.info("Starting anomaly score update process...")
            
            # Get current stats before update
            stats_before = get_anomaly_stats()
            if stats_before:
                logger.info(f"Before update - Total vessels: {stats_before['total_vessels']}, "
                           f"Low risk: {stats_before['low_risk']}, "
                           f"Medium risk: {stats_before['medium_risk']}, "
                           f"High risk: {stats_before['high_risk']}")
            
            # Update scores
            result = update_anomaly_scores(
                batch_size=args.batch_size,
                force_update=args.force
            )
            
            logger.info(f"Update completed: {result['updated']} out of {result['processed']} vessels updated")
            
            # Get stats after update
            stats_after = get_anomaly_stats()
            if stats_after:
                logger.info(f"After update - Total vessels: {stats_after['total_vessels']}, "
                           f"Low risk: {stats_after['low_risk']}, "
                           f"Medium risk: {stats_after['medium_risk']}, "
                           f"High risk: {stats_after['high_risk']}")
            
            logger.info("Anomaly score update process completed successfully")
            
        except Exception as e:
            logger.error(f"Error during anomaly score update: {str(e)}")
            sys.exit(1)

if __name__ == "__main__":
    main() 