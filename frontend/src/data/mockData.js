// Helper function to generate a position based on a starting point and movement
const generatePosition = (startLat, startLng, distance, bearing) => {
  const R = 6371; // Earth's radius in km
  const d = distance / R; // Distance in radians
  const brng = bearing * Math.PI / 180; // Bearing in radians

  const lat1 = startLat * Math.PI / 180;
  const lon1 = startLng * Math.PI / 180;

  const lat2 = Math.asin(
    Math.sin(lat1) * Math.cos(d) +
    Math.cos(lat1) * Math.sin(d) * Math.cos(brng)
  );

  const lon2 = lon1 + Math.atan2(
    Math.sin(brng) * Math.sin(d) * Math.cos(lat1),
    Math.cos(d) - Math.sin(lat1) * Math.sin(lat2)
  );

  return {
    lat: lat2 * 180 / Math.PI,
    lng: lon2 * 180 / Math.PI
  };
};

// Generate positions for a vessel moving normally
const generateNormalPositions = (startLat, startLng, speed, course, hours) => {
  const positions = [];
  let currentLat = startLat;
  let currentLng = startLng;

  for (let i = 0; i < hours; i++) {
    const distance = speed * 1.852; // Convert knots to km/h
    const newPos = generatePosition(currentLat, currentLng, distance, course);
    positions.push({
      lat: newPos.lat,
      lng: newPos.lng,
      timestamp: new Date(Date.now() - (hours - i) * 3600000).toISOString()
    });
    currentLat = newPos.lat;
    currentLng = newPos.lng;
  }

  return positions;
};

// Generate positions for a vessel with GPS spoofing
const generateSpoofedPositions = (startLat, startLng, speed, course, hours) => {
  const positions = [];
  let currentLat = startLat;
  let currentLng = startLng;

  for (let i = 0; i < hours; i++) {
    // Simulate GPS spoofing by adding random jumps
    if (i % 2 === 0) {
      const jumpDistance = Math.random() * 0.1; // Random jump in degrees
      const jumpBearing = Math.random() * 360;
      const jump = generatePosition(currentLat, currentLng, jumpDistance * 111, jumpBearing);
      currentLat = jump.lat;
      currentLng = jump.lng;
    } else {
      const distance = speed * 1.852;
      const newPos = generatePosition(currentLat, currentLng, distance, course);
      currentLat = newPos.lat;
      currentLng = newPos.lng;
    }

    positions.push({
      lat: currentLat,
      lng: currentLng,
      timestamp: new Date(Date.now() - (hours - i) * 3600000).toISOString()
    });
  }

  return positions;
};

export const mockVessels = [
  {
    mmsi: 123456789,
    name: "MAERSK SEALAND",
    type: "Container Ship",
    latitude: 21.5432,
    longitude: 39.1234,
    speed: 12.5,
    course: 45.0,
    heading: 44.5,
    status: "Underway using engine",
    eta: "2024-03-20T10:00:00Z",
    destination: "JEDDAH",
    anomalyScore: 0.85,
    lastPositions: generateSpoofedPositions(21.5432, 39.1234, 12.5, 45.0, 5)
  },
  {
    mmsi: 987654321,
    name: "COSCO PACIFIC",
    type: "Container Ship",
    latitude: 21.5678,
    longitude: 39.1567,
    speed: 14.2,
    course: 90.0,
    heading: 89.5,
    status: "Underway using engine",
    eta: "2024-03-20T12:00:00Z",
    destination: "JEDDAH",
    anomalyScore: 0.0,
    lastPositions: generateNormalPositions(21.5678, 39.1567, 14.2, 90.0, 5)
  },
  {
    mmsi: 456789123,
    name: "MSC MEDITERRANEAN",
    type: "Container Ship",
    latitude: 21.5890,
    longitude: 39.1890,
    speed: 0.0,
    course: 0.0,
    heading: 0.0,
    status: "At anchor",
    eta: "2024-03-20T15:00:00Z",
    destination: "JEDDAH",
    anomalyScore: 0.0,
    lastPositions: Array(5).fill({
      lat: 21.5890,
      lng: 39.1890,
      timestamp: new Date().toISOString()
    })
  },
  {
    mmsi: 789123456,
    name: "EVER GIVEN",
    type: "Container Ship",
    latitude: 21.6123,
    longitude: 39.2123,
    speed: 15.8,
    course: 180.0,
    heading: 179.5,
    status: "Underway using engine",
    eta: "2024-03-20T18:00:00Z",
    destination: "JEDDAH",
    anomalyScore: 0.45,
    lastPositions: generateSpoofedPositions(21.6123, 39.2123, 15.8, 180.0, 5)
  },
  {
    mmsi: 321654987,
    name: "CMA CGM MARCO POLO",
    type: "Container Ship",
    latitude: 21.6345,
    longitude: 39.2456,
    speed: 13.1,
    course: 270.0,
    heading: 269.5,
    status: "Underway using engine",
    eta: "2024-03-20T21:00:00Z",
    destination: "JEDDAH",
    anomalyScore: 0.0,
    lastPositions: generateNormalPositions(21.6345, 39.2456, 13.1, 270.0, 5)
  },
  {
    mmsi: 234567890,
    name: "SEA EXPLORER",
    type: "Tanker",
    latitude: 51.5074,
    longitude: -0.1278,
    speed: 8.2,
    course: 180.0,
    heading: 178.5,
    status: "At anchor",
    eta: "2024-03-21T09:15:00Z",
    destination: "London"
  },
  {
    mmsi: 345678901,
    name: "PACIFIC STAR",
    type: "Container",
    latitude: 35.6762,
    longitude: 139.6503,
    speed: 15.8,
    course: 90.0,
    heading: 88.2,
    status: "Underway using engine",
    eta: "2024-03-19T23:45:00Z",
    destination: "Tokyo"
  },
  {
    mmsi: 456789012,
    name: "ATLANTIC PRIDE",
    type: "Bulk Carrier",
    latitude: 48.8566,
    longitude: 2.3522,
    speed: 10.3,
    course: 270.0,
    heading: 268.7,
    status: "Moored",
    eta: "2024-03-22T16:20:00Z",
    destination: "Paris"
  },
  {
    mmsi: 567890123,
    name: "INDIAN OCEAN",
    type: "Cargo",
    latitude: 19.0760,
    longitude: 72.8777,
    speed: 9.7,
    course: 135.0,
    heading: 133.8,
    status: "Underway using engine",
    eta: "2024-03-21T11:30:00Z",
    destination: "Mumbai"
  },
  {
    mmsi: 678901234,
    name: "ARCTIC EXPLORER",
    type: "Research Vessel",
    latitude: 78.2232,
    longitude: 15.6267,
    speed: 5.5,
    course: 0.0,
    heading: 359.8,
    status: "Underway using engine",
    eta: "2024-03-25T08:45:00Z",
    destination: "Longyearbyen"
  },
  {
    mmsi: 789012345,
    name: "SOUTHERN CROSS",
    type: "Passenger",
    latitude: -33.8688,
    longitude: 151.2093,
    speed: 14.2,
    course: 225.0,
    heading: 223.5,
    status: "Underway using engine",
    eta: "2024-03-20T19:15:00Z",
    destination: "Sydney"
  },
  {
    mmsi: 890123456,
    name: "GOLDEN HORIZON",
    type: "Cruise Ship",
    latitude: 25.2048,
    longitude: 55.2708,
    speed: 11.8,
    course: 315.0,
    heading: 313.2,
    status: "At anchor",
    eta: "2024-03-23T13:00:00Z",
    destination: "Dubai"
  },
  {
    mmsi: 901234567,
    name: "SILVER WAVE",
    type: "Fishing Vessel",
    latitude: 60.1699,
    longitude: 24.9384,
    speed: 7.5,
    course: 180.0,
    heading: 178.9,
    status: "Fishing",
    eta: "2024-03-24T06:30:00Z",
    destination: "Helsinki"
  },
  {
    mmsi: 123456780,
    name: "BLUE HORIZON",
    type: "Yacht",
    latitude: 43.7102,
    longitude: 7.2620,
    speed: 6.8,
    course: 90.0,
    heading: 88.5,
    status: "Underway using engine",
    eta: "2024-03-22T15:45:00Z",
    destination: "Nice"
  }
]; 