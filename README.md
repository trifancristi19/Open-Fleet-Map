# 🚢 Open Fleet - Maritime Vessel Tracking System

A comprehensive maritime vessel tracking system that combines a **Flask backend API** with a **React frontend** to provide real-time ship monitoring capabilities. Think of it as "Google Maps for ships" with advanced maritime features.

## 📋 Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Features](#features)
- [Technology Stack](#technology-stack)
- [Target Users](#target-users)
- [Prerequisites](#prerequisites)
- [Installation Guide](#installation-guide)
- [Library Dependencies](#library-dependencies)
- [Configuration](#configuration)
- [Running the Application](#running-the-application)
- [API Documentation](#api-documentation)
- [Troubleshooting](#troubleshooting)
- [Development](#development)
- [Security Notes](#security-notes)

## 🎯 Overview

Open Fleet consists of two main components:

1. **Flask API Server** - Provides REST endpoints for accessing ship data and collects real-time AIS (Automatic Identification System) data
2. **React Web Application** - Modern web interface for visualizing and interacting with vessel data

The system tracks vessel positions, speeds, courses, and other maritime data, storing everything in a PostgreSQL database for historical analysis and real-time monitoring.

## 🏗️ Architecture

### Backend (Flask API)

- **Purpose**: RESTful API server that collects and serves AIS data
- **Key Components**:
  - Flask web server with REST endpoints
  - AIS data fetcher that collects real-time ship data every 5 minutes
  - PostgreSQL database with spatial data support
  - Comprehensive logging and testing framework

### Frontend (React Web App)

- **Purpose**: Modern web interface for visualizing and interacting with vessel data
- **Key Features**:
  - Interactive world map using Leaflet
  - Real-time vessel tracking with color-coded markers
  - Advanced filtering and search capabilities
  - Time-based analysis (1h to 1 week views)
  - Responsive design for all devices

## ✨ Features

### Real-Time Tracking

- 🌊 Live vessel positions with speed, course, and status
- 📊 Automatic data collection from AISHub API every 5 minutes
- 🗄️ Historical position data storage in PostgreSQL
- 📈 Trajectory tracking showing vessel movement paths

### Anomaly Detection

- 🚨 Identifies suspicious vessel behavior patterns
- 🎨 Color-coded markers: 🟢 Normal, 🟠 Medium anomaly, 🔴 High anomaly
- 🔍 GPS spoofing detection capabilities
- 📊 Risk scoring for vessel behavior analysis

### Advanced Analytics

- ⏰ Time-based analysis from 1 hour to 1 week
- 📍 Comprehensive vessel information (MMSI, IMO, destination, ETA)
- 🔍 Advanced search and filtering capabilities
- 📱 Responsive design for desktop, tablet, and mobile

### User Experience

- 🗺️ Interactive map with zoom/pan controls
- 📋 Table view with sorting and pagination
- 🔍 Search and filter by vessel name, type, destination
- 📊 Multiple view modes (map, table, split view)

## 🛠️ Technology Stack

### Backend

- **Python 3.8+** with Flask framework
- **PostgreSQL** database with spatial extensions
- **AISHub API** for real-time AIS data
- **psycopg2** for database connectivity

### Frontend

- **React.js** for the user interface
- **Tailwind CSS** for modern styling
- **Leaflet** for interactive mapping
- **Heroicons** for beautiful icons

## 👥 Target Users

- **Maritime Professionals**: Port authorities, shipping companies, maritime security
- **Government Agencies**: Coast guard, customs, border control
- **Security Personnel**: Maritime security and monitoring
- **Researchers**: Maritime data analysis and research
- **General Public**: Anyone interested in ship tracking and maritime activities

## 📋 Prerequisites

### Required Software

- **Python 3.8 or higher** - [Download Python](https://www.python.org/downloads/)
- **Node.js 16 or higher** - [Download Node.js](https://nodejs.org/)
- **PostgreSQL 12 or higher** - [Download PostgreSQL](https://www.postgresql.org/download/)
- **Git** - [Download Git](https://git-scm.com/downloads)

### Required Accounts

- **AISHub API Key** - [Get your free API key](https://www.aishub.net/api)

### System Requirements

- **RAM**: Minimum 2GB, Recommended 4GB+
- **Storage**: At least 1GB free space
- **Network**: Internet connection for AIS data fetching

## 🚀 Installation Guide

### Step 1: Clone the Repository

```bash
# Clone the project
git clone <repository-url>
cd project-2.4-open-fleet

# Verify you're in the correct directory
ls
# You should see: backend/, frontend/, README.md
```

### Step 2: Backend Setup

#### Set Up Python Environment

**Windows Users:**

```bash
cd backend
python -m venv venv
.\venv\Scripts\activate
```

**macOS/Linux Users:**

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
```

#### Install Python Dependencies

```bash
# Install all required packages
pip install -r requirements.txt

# Verify installation
pip list
```

#### Set Up PostgreSQL Database

**Windows Users:**

1. Download and install PostgreSQL from [postgresql.org](https://www.postgresql.org/download/windows/)
2. During installation, note down the password you set for the `postgres` user
3. Add PostgreSQL to your system PATH if not done automatically

**macOS Users:**

```bash
# Using Homebrew
brew install postgresql
brew services start postgresql
```

**Linux Users (Ubuntu/Debian):**

```bash
sudo apt update
sudo apt install postgresql postgresql-contrib
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

#### Create Database User (Optional but Recommended)

```bash
# Connect to PostgreSQL as superuser
sudo -u postgres psql

# Create a new user and database (replace 'your_username' and 'your_password')
CREATE USER your_username WITH PASSWORD 'your_password';
CREATE DATABASE ais_data OWNER your_username;
GRANT ALL PRIVILEGES ON DATABASE ais_data TO your_username;
\q
```

### Step 3: Frontend Setup

#### Install Node.js Dependencies

```bash
cd ../frontend
npm install
```

## 📦 Library Dependencies

### Python Dependencies (Backend)

The backend requires these specific Python libraries (automatically installed via `requirements.txt`):

```bash
# Core Framework
Flask==3.0.2                    # Web framework
Flask-SQLAlchemy==3.1.1         # Database ORM
Flask-CORS==4.0.0               # Cross-origin resource sharing

# Database
psycopg2-binary==2.9.9          # PostgreSQL adapter
SQLAlchemy==2.0.27              # Database toolkit
GeoAlchemy2==0.14.3             # Spatial database support
Shapely==2.0.3                  # Geometric operations

# Utilities
python-dotenv==1.0.1            # Environment variable management
requests==2.31.0                # HTTP library for API calls
python-dateutil==2.8.2          # Date utilities

# Testing
pytest==8.0.2                   # Testing framework
```

### Node.js Dependencies (Frontend)

The frontend requires these specific Node.js packages (automatically installed via `package.json`):

```bash
# Core React
react==18.3.1                   # React library
react-dom==18.3.1               # React DOM rendering
react-scripts==5.0.1            # Create React App scripts

# Routing & Navigation
react-router-dom==7.6.1         # Client-side routing

# UI Components & Styling
@heroicons/react==2.2.0         # Icon library
tailwindcss==3.4.17             # CSS framework
autoprefixer==10.4.21           # CSS autoprefixer
postcss==8.5.3                  # CSS post-processor

# Mapping & Visualization
leaflet==1.9.4                  # Interactive maps

# Data Handling
axios==1.9.0                    # HTTP client
date-fns==4.1.0                 # Date utilities
react-window==1.8.11            # Virtualized lists

# Testing
@testing-library/react==13.4.0  # React testing utilities
@testing-library/jest-dom==5.17.0  # Jest DOM matchers
@testing-library/user-event==13.5.0  # User event simulation
web-vitals==2.1.4               # Web performance metrics
```

## ⚙️ Configuration

### Step 1: Create Environment File

Create a `.env` file in the backend directory:

```bash
# Windows
cd backend
notepad .env

# macOS/Linux
cd backend
nano .env
```

### Step 2: Add Configuration Variables

Copy the following content into your `.env` file and replace the placeholder values:

```env
# ========================================
# DATABASE CONFIGURATION
# ========================================
# Database name (default: ais_data)
DB_NAME=ais_data

# Database username (default: postgres)
DB_USER=postgres

# Database password (REQUIRED - set during PostgreSQL installation)
DB_PASSWORD=your_postgres_password_here

# Database host (default: localhost)
DB_HOST=localhost

# Database port (default: 5432)
DB_PORT=5432

# ========================================
# API CONFIGURATION
# ========================================
# AISHub API key (REQUIRED - get from https://www.aishub.net/api)
AISHUB_API_KEY=your_aishub_api_key_here

# ========================================
# FLASK CONFIGURATION
# ========================================
# Secret key for Flask sessions (generate a random string)
SECRET_KEY=your-super-secret-key-change-this-in-production

# Flask environment (development/production)
FLASK_ENV=development

# Enable debug mode (true/false)
FLASK_DEBUG=true

# ========================================
# OPTIONAL CONFIGURATION
# ========================================
# Data collection interval in seconds (default: 300 = 5 minutes)
FETCH_INTERVAL=300

# Log level (DEBUG, INFO, WARNING, ERROR)
LOG_LEVEL=INFO
```

### Step 3: Example Configuration

#### Example `.env` file for development:

```env
DB_NAME=ais_data_dev
DB_USER=postgres
DB_PASSWORD=mypassword123
DB_HOST=localhost
DB_PORT=5432
AISHUB_API_KEY=abc123def456ghi789
SECRET_KEY=dev-secret-key-12345
FLASK_ENV=development
FLASK_DEBUG=true
FETCH_INTERVAL=300
LOG_LEVEL=INFO
```

## 🏃‍♂️ Running the Application

### Step 1: Set Up the Database

```bash
# Make sure your virtual environment is activated
# Windows: .\venv\Scripts\activate
# macOS/Linux: source venv/bin/activate

cd backend
python db_setup.py
```

**Expected Output:**

```
INFO - Created database ais_data
INFO - Database and tables created successfully
```

### Step 2: Start the Backend Server

```bash
# Start the Flask API server
python run.py
```

**Expected Output:**

```
 * Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

### Step 3: Start the Frontend Application

Open a new terminal window/tab and run:

```bash
cd frontend
npm start
```

**Expected Output:**

```
Compiled successfully!

You can now view open-fleet in the browser.

  Local:            http://localhost:3000
  On Your Network:  http://192.168.1.100:3000

Note that the development build is not optimized.
To create a production build, use npm run build.
```

### Step 4: Start the AIS Data Fetcher (Optional)

Open another terminal window/tab and run:

```bash
# Activate virtual environment in new terminal
# Windows: .\venv\Scripts\activate
# macOS/Linux: source venv/bin/activate

cd backend
python fetch_ais_data.py
```

**Expected Output:**

```
==================================================
[START] Starting AIS Data Collection
[INTERVAL] Update interval: 300 seconds
==================================================

==================================================
[UPDATE] Status at 14:30:00
[STATS] Total ships tracked: 0
[NEW] New ships detected: 0
[UPDATES] Updates processed: 0
[NEXT] Next update in: 300 seconds
==================================================
```

## 📚 API Documentation

### Base URL

```
http://localhost:5000
```

### Available Endpoints

#### Health Check

```http
GET /health
```

**Response:**

```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T14:30:00Z",
  "version": "1.0.0"
}
```

#### Get All Ships

```http
GET /api/ships
```

**Response:**

```json
{
  "ships": [
    {
      "mmsi": "123456789",
      "name": "EVER GIVEN",
      "imo": "9811000",
      "callsign": "ABCD",
      "latitude": 25.123456,
      "longitude": -80.123456,
      "speed": 12.5,
      "course": 180.0,
      "status": "Underway using engine",
      "last_update": "2024-01-15T14:30:00Z"
    }
  ],
  "total": 1
}
```

#### Get Ship by MMSI

```http
GET /api/ships/{mmsi}
```

**Example:**

```http
GET /api/ships/123456789
```

#### Get Ship Position History

```http
GET /api/ships/{mmsi}/positions
```

**Query Parameters:**

- `start_time`: Start date (ISO format)
- `end_time`: End date (ISO format)

**Example:**

```http
GET /api/ships/123456789/positions?start_time=2024-01-01T00:00:00Z&end_time=2024-01-15T23:59:59Z
```

## 🗄️ Database Schema

### Tables Overview

#### 1. `ships` Table

Stores current vessel information.

| Column        | Type         | Description                                    |
| ------------- | ------------ | ---------------------------------------------- |
| `mmsi`        | VARCHAR(15)  | Primary key - Maritime Mobile Service Identity |
| `name`        | VARCHAR(100) | Vessel name                                    |
| `imo`         | VARCHAR(15)  | International Maritime Organization number     |
| `callsign`    | VARCHAR(15)  | Radio call sign                                |
| `first_seen`  | TIMESTAMP    | First time vessel was detected                 |
| `last_update` | TIMESTAMP    | Last update timestamp                          |

#### 2. `ship_positions` Table

Stores historical position data.

| Column        | Type         | Description                |
| ------------- | ------------ | -------------------------- |
| `id`          | SERIAL       | Primary key                |
| `mmsi`        | VARCHAR(15)  | Foreign key to ships table |
| `timestamp`   | TIMESTAMP    | Position timestamp         |
| `latitude`    | NUMERIC(9,6) | Latitude coordinate        |
| `longitude`   | NUMERIC(9,6) | Longitude coordinate       |
| `speed`       | NUMERIC(6,2) | Speed in knots             |
| `course`      | NUMERIC(6,2) | Course in degrees          |
| `heading`     | NUMERIC(6,2) | Heading in degrees         |
| `status`      | VARCHAR(50)  | Vessel status              |
| `destination` | VARCHAR(100) | Destination port           |
| `eta`         | TIMESTAMP    | Estimated time of arrival  |

## 🔧 Troubleshooting

### Common Issues and Solutions

#### 1. Database Connection Errors

**Error:** `psycopg2.OperationalError: connection to server at "localhost" failed`

**Solutions:**

```bash
# Check if PostgreSQL is running
# Windows:
services.msc  # Look for "postgresql-x64-15" service

# macOS:
brew services list | grep postgresql

# Linux:
sudo systemctl status postgresql
```

**Start PostgreSQL if stopped:**

```bash
# Windows:
net start postgresql-x64-15

# macOS:
brew services start postgresql

# Linux:
sudo systemctl start postgresql
```

#### 2. Permission Denied Errors

**Error:** `psycopg2.OperationalError: FATAL: password authentication failed`

**Solution:**

```bash
# Connect to PostgreSQL and reset password
sudo -u postgres psql
ALTER USER postgres PASSWORD 'new_password';
\q

# Update your .env file with the new password
```

#### 3. Module Not Found Errors

**Error:** `ModuleNotFoundError: No module named 'flask'`

**Solution:**

```bash
# Make sure virtual environment is activated
# Windows:
.\venv\Scripts\activate

# macOS/Linux:
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

#### 4. Node.js Dependencies Issues

**Error:** `Cannot find module 'react'`

**Solution:**

```bash
cd frontend
# Remove node_modules and reinstall
Remove-Item -Recurse -Force node_modules  # Windows
rm -rf node_modules  # macOS/Linux
Remove-Item package-lock.json  # Windows
rm package-lock.json  # macOS/Linux
npm install
```

#### 5. API Key Errors

**Error:** `ValueError: API key is required`

**Solution:**

1. Get your API key from [AISHub](https://www.aishub.net/api)
2. Add it to your `.env` file:
   ```env
   AISHUB_API_KEY=your_actual_api_key_here
   ```

#### 6. Port Already in Use

**Error:** `OSError: [Errno 48] Address already in use`

**Solution:**

```bash
# Find process using port 5000 (backend) or 3000 (frontend)
# Windows:
netstat -ano | findstr :5000
netstat -ano | findstr :3000

# macOS/Linux:
lsof -i :5000
lsof -i :3000

# Kill the process
# Windows:
taskkill /PID <process_id>

# macOS/Linux:
kill <process_id>
```

### Log Files

Check log files in the `backend/logs/` directory for detailed error information:

- `db_operations_YYYYMMDD.log` - Database operation logs
- `ais_data_YYYYMMDD.log` - AIS data fetcher logs

### Getting Help

If you encounter issues not covered here:

1. Check the log files in the `backend/logs/` directory
2. Verify your `.env` configuration
3. Ensure all prerequisites are installed
4. Check that PostgreSQL is running
5. Verify your API key is valid
6. Check browser console for frontend errors (F12 → Console tab)

## 🛠️ Development

### Project Structure

```
project-2.4-open-fleet/
├── backend/                   # Flask API server
│   ├── app/                   # Flask application
│   │   ├── __init__.py        # Flask app initialization
│   │   ├── config.py          # Flask configuration
│   │   ├── models/            # Database models
│   │   │   ├── __init__.py
│   │   │   └── ship.py        # Ship model
│   │   └── routes/            # API endpoints
│   │       ├── __init__.py
│   │       ├── main.py        # Main routes
│   │       └── ship_routes.py # Ship-related routes
│   ├── logs/                  # Application logs
│   ├── tests/                 # Test files
│   │   ├── test_ship_routes.py
│   │   └── test_vessels_combined.py
│   ├── .env                   # Environment variables (create this)
│   ├── config.py             # Main configuration
│   ├── db_setup.py           # Database setup script
│   ├── fetch_ais_data.py     # AIS data fetcher
│   ├── requirements.txt      # Python dependencies
│   ├── run.py               # Application entry point
│   └── setup_test_db.py     # Test database setup
├── frontend/                  # React web application
│   ├── public/               # Static files
│   │   └── index.html        # Main HTML file
│   ├── src/                  # React source code
│   │   ├── components/       # React components
│   │   │   ├── AnomalyFilter.js
│   │   │   ├── DestinationFilter.js
│   │   │   ├── MapView.js
│   │   │   ├── SearchBar.js
│   │   │   ├── TimeControls.js
│   │   │   ├── TrajectoryLayer.js
│   │   │   ├── VesselDetailsPanel.js
│   │   │   └── VesselTable.js
│   │   ├── data/             # Data files
│   │   │   ├── current_state.json
│   │   │   ├── mockData.js
│   │   │   └── vesselData.js
│   │   ├── App.js            # Main React component
│   │   ├── config.js         # Frontend configuration
│   │   ├── index.css         # Global styles
│   │   └── index.js          # React entry point
│   ├── package.json          # Node.js dependencies
│   ├── tailwind.config.js    # Tailwind CSS configuration
└── README.md                 # This file
```

### Adding New Features

#### Backend

1. **Create new models** in `backend/app/models/`
2. **Add new routes** in `backend/app/routes/`
3. **Update database schema** if needed
4. **Add tests** for new functionality

#### Frontend

1. **Create new components** in `frontend/src/components/`
2. **Add new API calls** in the appropriate component
3. **Update styling** using Tailwind CSS
4. **Add tests** for new functionality

### Running Tests

#### Backend Tests

```bash
cd backend
# Run all tests
pytest

# Run specific test file
pytest tests/test_ship_routes.py

# Run with verbose output
pytest -v
```

#### Frontend Tests

```bash
cd frontend
# Run all tests
npm test

# Run tests in watch mode
npm test -- --watch
```

### Code Style

#### Backend (Python)

The project follows PEP 8 style guidelines. Use a linter like `flake8` or `black`:

```bash
# Install black for code formatting
pip install black

# Format code
black .
```

#### Frontend (JavaScript/React)

The project uses ESLint for code quality. Use Prettier for formatting:

```bash
# Install prettier
npm install --save-dev prettier

# Format code
npx prettier --write src/
```

## 🔒 Security Notes

### Important Security Considerations

1. **Never commit the `.env` file** - It contains sensitive information
2. **Keep API keys secure** - Don't share them publicly
3. **Use strong passwords** - Especially for database access
4. **Regular updates** - Keep dependencies updated for security patches
5. **Production deployment** - Use proper WSGI servers and HTTPS

### Environment File Security

```bash
# Add .env to .gitignore (if not already there)
echo ".env" >> .gitignore

# Verify .env is ignored
git status
# .env should not appear in the output
```

### Production Deployment Checklist

- [ ] Change `SECRET_KEY` to a strong random string
- [ ] Set `FLASK_ENV=production`
- [ ] Set `FLASK_DEBUG=false`
- [ ] Use HTTPS
- [ ] Configure proper database credentials
- [ ] Set up proper logging
- [ ] Use a production WSGI server (Gunicorn, uWSGI)
- [ ] Configure firewall rules
- [ ] Set up monitoring and backups
- [ ] Build frontend for production (`npm run build`)

## 🚀 Quick Start Commands

```bash
# Backend (in backend directory)
python -m venv venv
.\venv\Scripts\activate  # Windows
source venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
python db_setup.py
python run.py

# Frontend (in frontend directory)
npm install
npm start

# AIS Data Fetcher (optional, in backend directory)
python fetch_ais_data.py
```

## 📞 Support

If you need help with this project:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review the log files in the `backend/logs/` directory
3. Verify your configuration in the `.env` file
4. Ensure all prerequisites are properly installed
5. Check browser console for frontend errors (F12 → Console tab)

---

**Happy Sailing! 🚢⚓**
