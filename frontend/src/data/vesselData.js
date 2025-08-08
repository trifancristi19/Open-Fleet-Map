import { isWithinInterval, subHours, subDays, parseISO } from "date-fns";

// Helper function to get time range based on selected time
const getTimeRange = (selectedTime, selectedDateTime) => {
  const now = selectedDateTime || new Date();
  let start,
    end = now;

  switch (selectedTime) {
    case "1h":
      start = subHours(now, 1);
      break;
    case "6h":
      start = subHours(now, 6);
      break;
    case "24h":
      start = subHours(now, 24);
      break;
    case "1w":
      start = subDays(now, 7);
      break;
    case "1m":
      start = subDays(now, 30);
      break;
    case "custom":
      start = new Date(0);
      end = selectedDateTime;
      break;
    default:
      start = subHours(now, 1);
  }

  return { start, end };
};

// Process the vessel data from the API response
export const processVesselData = (data) => {
  try {
    if (!data || !data.ships) {
      console.warn("No vessel data received from API");
      return [];
    }

    return data.ships.map((ship) => ({
      mmsi: ship.mmsi,
      name: ship.name || "Unknown",
      callSign: ship.callsign || "Unknown",
      imo: ship.imo || "Unknown",
      latitude: ship.latitude !== undefined ? parseFloat(ship.latitude) : 0,
      longitude: ship.longitude !== undefined ? parseFloat(ship.longitude) : 0,
      speed: ship.speed !== undefined ? parseFloat(ship.speed) : 0,
      course: ship.course !== undefined ? parseFloat(ship.course) : 0,
      heading: ship.heading !== undefined ? parseFloat(ship.heading) : 0,
      status: ship.status || "Unknown",
      destination: ship.destination || "Unknown",
      eta: ship.eta || null,
      firstSeen: ship.first_seen || null,
      lastUpdate: ship.last_update || ship.timestamp || null,
      anomalyScore: 0, // Placeholder
      lastPositions: [], // Placeholder
    }));
  } catch (error) {
    console.error("Error processing vessel data:", error);
    return [];
  }
};

// Fetch vessels from the API
export const getVessels = async (
  selectedTime = "1h",
  selectedDateTime = new Date(),
  page = 0,
  limit = 200
) => {
  try {
    const response = await fetch(
      `http://localhost:5000/api/latest_positions?limit=200`
    );
    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }
    const data = await response.json();
    return processVesselData(data);
  } catch (error) {
    console.error("Error fetching vessels:", error);
    return [];
  }
};
