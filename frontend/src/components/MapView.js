import React, { useEffect, useRef, useState, useCallback } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import axios from "axios";
import VesselDetailsPanel from "./VesselDetailsPanel";
import TrajectoryLayer from "./TrajectoryLayer";

// Fix for default marker icons in Leaflet
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl:
    "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png",
  iconUrl:
    "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png",
  shadowUrl:
    "https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png",
});

// Create a custom vessel icon with different colors based on anomaly score (0-100 scale)
const createVesselIcon = (anomalyScore = 0) => {
  let color = "#4CAF50"; // Green for normal

  if (anomalyScore > 60) {
    color = "#F44336"; // Red for high anomaly
  } else if (anomalyScore >= 50) {
    color = "#FF9800"; // Orange for medium anomaly
  }

  return L.divIcon({
    className: "vessel-marker",
    html: `
      <div style="
        width: 12px;
        height: 12px;
        background: ${color};
        border: 2px solid white;
        border-radius: 50%;
        box-shadow: 0 0 4px rgba(0,0,0,0.4);
        transform: translate(-50%, -50%);
      "></div>
    `,
    iconSize: [12, 12],
    iconAnchor: [6, 6],
    popupAnchor: [0, -6],
  });
};

// Trajectory line creation moved to TrajectoryLayer component

const MapView = ({
  vessels = [],
  timeRange = { start: null, end: null },
  onVesselSelect = () => {},
  onVesselHighlight = () => {},
  highlightedVessel = null,
  selectedVessel = null,
  trajectoryTimeRange = 24,
}) => {
  // Refs
  const mapRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const markersRef = useRef({});
  const trajectoryLayersRef = useRef({});
  const mapKeyRef = useRef(`map-${Math.random().toString(36).substr(2, 9)}`);

  // State
  const [selectedVesselData, setSelectedVesselData] = useState(null);
  const [showVesselDetails, setShowVesselDetails] = useState(false);
  const [loadingTrajectories, setLoadingTrajectories] = useState({});
  const [trajectoryData, setTrajectoryData] = useState(null);
  const [isLoadingTrajectory, setIsLoadingTrajectory] = useState(false);

  // Initialize map when the component mounts and container is available
  useEffect(() => {
    if (!mapRef.current || mapInstanceRef.current) return;

    const container = mapRef.current;

    // Clean up any existing Leaflet instance on this container
    if (container._leaflet_id) {
      delete container._leaflet_id;
    }

    // Clear the container
    container.innerHTML = '';

    // Ensure container has dimensions
    container.style.height = "100%";
    container.style.width = "100%";
    container.style.minHeight = "400px";

    try {
      // Create map instance
      const map = L.map(container, {
        center: [20, 0],
        zoom: 3,
        zoomControl: false, // Disable default zoom control
        preferCanvas: true,
        worldCopyJump: true,
        minZoom: 2,
        maxBoundsViscosity: 0.0,
      });

      // Add tile layer
      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution:
          '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19,
        noWrap: false,
        tileSize: 256,
      }).addTo(map);

      // Add zoom control
      L.control
        .zoom({
          position: "topleft",
        })
        .addTo(map);

      mapInstanceRef.current = map;

      // Force a resize event to ensure the map renders correctly
      setTimeout(() => {
        if (mapInstanceRef.current) {
          mapInstanceRef.current.invalidateSize();
        }
      }, 100);
    } catch (error) {
      console.error("Error initializing map:", error);
    }

    // Cleanup function
    return () => {
      if (mapInstanceRef.current) {
        try {
          const map = mapInstanceRef.current;
          
          // Remove all event listeners
          map.off();
          
          // Remove all layers
          map.eachLayer((layer) => {
            map.removeLayer(layer);
          });
          
          // Remove the map instance
          map.remove();
          
          // Clean up container
          if (container) {
            container.innerHTML = '';
            if (container._leaflet_id) {
              delete container._leaflet_id;
            }
          }
        } catch (e) {
          console.error("Error cleaning up map:", e);
        } finally {
          mapInstanceRef.current = null;
        }
      }
    };
  }, []);

  // Fetch vessel trajectory data
  const fetchVesselTrajectory = useCallback(
    async (vessel) => {
      if (!vessel?.mmsi) return;

      setIsLoadingTrajectory(true);

      try {
        setLoadingTrajectories((prev) => ({ ...prev, [vessel.mmsi]: true }));

                  const response = await axios.get(
            "http://localhost:5000/api/vessel/analyze",
            {
              params: {
                mmsi: vessel.mmsi,
                hours: trajectoryTimeRange,
              },
            }
          );

        if (response.data) {
          // Transform the data to match the expected format
          const trajectory = {
            ...response.data,
            positions:
              response.data.positions?.map((pos) => ({
                lat: pos.latitude || pos.lat,
                lng: pos.longitude || pos.lng,
                timestamp: pos.timestamp,
                speed: pos.speed,
                course: pos.course,
              })) || [],
          };

          setTrajectoryData(trajectory);

          // Fit map to show the trajectory if we have positions
          if (trajectory.positions.length > 0 && mapInstanceRef.current) {
            const bounds = L.latLngBounds(
              trajectory.positions.map((pos) => [pos.lat, pos.lng])
            );
            mapInstanceRef.current.fitBounds(bounds.pad(0.1));
          }
        }
      } catch (error) {
        console.error("Error fetching vessel trajectory:", error);
        // Error is logged to console, no need for separate error state
      } finally {
        setIsLoadingTrajectory(false);
      }
    },
    [trajectoryTimeRange]
  );

  // Handle vessel selection changes
  useEffect(() => {
    if (selectedVessel) {
      const vessel = vessels.find((v) => v.mmsi === selectedVessel.mmsi);
      if (vessel) {
        setSelectedVesselData(vessel);
        setShowVesselDetails(true);
        fetchVesselTrajectory(vessel);

        // Center map on selected vessel
        if (mapInstanceRef.current) {
          mapInstanceRef.current.flyTo(
            [selectedVessel.latitude, selectedVessel.longitude],
            12, // Zoom level
            {
              duration: 1,
            }
          );
        }
      }
    } else {
      setTrajectoryData(null);
      setShowVesselDetails(false);
      setSelectedVesselData(null);
    }
  }, [selectedVessel, fetchVesselTrajectory, vessels]);

  // Re-fetch trajectory when time range changes
  useEffect(() => {
    if (selectedVessel) {
      const vessel = vessels.find((v) => v.mmsi === selectedVessel.mmsi);
      if (vessel) {
        fetchVesselTrajectory(vessel);
      }
    }
  }, [trajectoryTimeRange, fetchVesselTrajectory, selectedVessel, vessels]);

  // Update markers when vessels change
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map || !vessels || !Array.isArray(vessels)) return;

    // Remove old markers
    Object.values(markersRef.current).forEach((marker) => {
      try {
        if (marker && map.hasLayer(marker)) {
          map.removeLayer(marker);
        }
      } catch (e) {
        // Ignore cleanup errors
      }
    });
    markersRef.current = {};

    // Add new markers
    vessels.forEach((vessel) => {
      if (!vessel || !vessel.latitude || !vessel.longitude) return;

      try {
        // Normalize longitude to be within -180 to 180
        let normalizedLng = vessel.longitude;
        while (normalizedLng > 180) normalizedLng -= 360;
        while (normalizedLng < -180) normalizedLng += 360;

        const marker = L.marker([vessel.latitude, normalizedLng], {
          icon: createVesselIcon(vessel.anomaly_score),
          title: vessel.vessel_name || `MMSI: ${vessel.mmsi}`,
        });

        marker.on("click", () => {
          onVesselSelect(vessel);
          setSelectedVesselData(vessel);
          setShowVesselDetails(true);
        });

        marker.addTo(map);
        markersRef.current[vessel.mmsi] = marker;
      } catch (e) {
        console.error("Error adding marker for vessel:", vessel.mmsi, e);
      }
    });
  }, [vessels, onVesselSelect]);

  // Handle map click to clear selection
  useEffect(() => {
    if (!mapInstanceRef.current) return;

    const map = mapInstanceRef.current;

    function handleMapClick() {
      onVesselSelect(null);
      onVesselHighlight(null);
    }

    map.on("click", handleMapClick);

    return () => {
      map.off("click", handleMapClick);
    };
  }, [onVesselSelect, onVesselHighlight]);

  // Fit bounds to show all markers if no vessel is highlighted
  useEffect(() => {
    if (!mapInstanceRef.current || !vessels.length) return;

    const map = mapInstanceRef.current;

    // If a vessel is highlighted, find it and center the map
    if (highlightedVessel) {
      const vesselToHighlight = vessels.find(v => v.mmsi == highlightedVessel);
      if (vesselToHighlight) {
        map.setView(
          [vesselToHighlight.latitude, vesselToHighlight.longitude],
          map.getZoom() > 10 ? map.getZoom() : 10,
          { animate: true, pan: { duration: 0.5 } }
        );
      }
      return; // Stop here if a vessel is highlighted
    }

    // If no vessel is highlighted, fit bounds to all vessels
    const bounds = L.latLngBounds(
      vessels
        .filter((v) => v.latitude !== undefined && v.longitude !== undefined)
        .map((v) => [v.latitude, v.longitude])
    );

    if (bounds.isValid()) {
      map.fitBounds(bounds, { padding: [50, 50] });
    } else {
      map.setView([0, 0], 2);
    }
  }, [vessels, highlightedVessel, mapInstanceRef.current]);



  return (
    <div className="relative w-full h-full">
      <div
        ref={mapRef}
        key={mapKeyRef.current}
        className="w-full h-full rounded-lg shadow-lg"
        style={{
          minHeight: "400px",
          background: "#f8f9fa",
        }}
      />

      {/* Trajectory Layer */}
      {trajectoryData?.positions && (
        <TrajectoryLayer
          map={mapInstanceRef.current}
          positions={trajectoryData.positions}
          isAnomalous={trajectoryData.is_anomalous}
        />
      )}





      {/* Loading indicators */}
      {isLoadingTrajectory && (
        <div className="absolute top-4 left-1/2 transform -translate-x-1/2 bg-white bg-opacity-90 px-4 py-2 rounded-full shadow-md text-sm font-medium text-gray-700 flex items-center">
          <svg
            className="animate-spin -ml-1 mr-2 h-4 w-4 text-blue-500"
            xmlns="http://www.w3.org/2000/svg"
            fill="none"
            viewBox="0 0 24 24"
          >
            <circle
              className="opacity-25"
              cx="12"
              cy="12"
              r="10"
              stroke="currentColor"
              strokeWidth="4"
            ></circle>
            <path
              className="opacity-75"
              fill="currentColor"
              d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
            ></path>
          </svg>
          Analyzing trajectory...
        </div>
      )}

      {selectedVessel && loadingTrajectories[selectedVessel.mmsi] && (
        <div className="absolute top-4 left-1/2 transform -translate-x-1/2 bg-white bg-opacity-90 px-4 py-2 rounded-md shadow-md flex items-center space-x-2">
          <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600"></div>
          <span className="text-sm font-medium text-gray-700">
            Loading trajectory data...
          </span>
        </div>
      )}

      <style jsx="true">{`
        @keyframes spin {
          to {
            transform: rotate(360deg);
          }
        }
      `}</style>
    </div>
  );
};

export default MapView;
