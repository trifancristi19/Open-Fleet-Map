"""
Database migration script to add anomaly score fields to ships table
Run this script to update your database schema
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import create_app, db
from app.models.ship import Ship
from sqlalchemy import text

def add_anomaly_fields():
    """Add anomaly score fields to the ships table"""
    app = create_app()
    
    with app.app_context():
        try:
            # Check if the columns already exist
            inspector = db.inspect(db.engine)
            columns = [col['name'] for col in inspector.get_columns('ships')]
            
            if 'anomaly_score' not in columns:
                print("Adding anomaly_score column...")
                with db.engine.connect() as connection:
                    connection.execute(text('ALTER TABLE ships ADD COLUMN anomaly_score FLOAT DEFAULT 0.0'))
                    connection.commit()
                print("✓ anomaly_score column added")
            else:
                print("✓ anomaly_score column already exists")
                
            if 'anomaly_last_calculated' not in columns:
                print("Adding anomaly_last_calculated column...")
                with db.engine.connect() as connection:
                    connection.execute(text('ALTER TABLE ships ADD COLUMN anomaly_last_calculated TIMESTAMP'))
                    connection.commit()
                print("✓ anomaly_last_calculated column added")
            else:
                print("✓ anomaly_last_calculated column already exists")
            
            print("\nDatabase migration completed successfully!")
            print("You can now run the anomaly score calculation.")
            
        except Exception as e:
            print(f"Error during migration: {str(e)}")
            return False
            
    return True

if __name__ == "__main__":
    print("Starting database migration to add anomaly score fields...")
    success = add_anomaly_fields()
    
    if success:
        print("\nNext steps:")
        print("1. Start your Flask application")
        print("2. Call POST /api/anomaly/update to calculate initial scores")
        print("3. Set up a cron job or scheduler to periodically update scores")
    else:
        print("\nMigration failed. Please check the error messages above.") 