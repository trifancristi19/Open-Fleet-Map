import React, { useMemo, useState, useEffect } from "react";
import { format, differenceInHours, parseISO } from "date-fns";
import axios from "axios";
import {
  MapPinIcon,
  ClockIcon,
  ArrowPathIcon,
  ArrowsRightLeftIcon,
  ArrowUpIcon,
} from "@heroicons/react/24/outline";

const VesselDetailsPanel = ({ vessel, onClose, timeRangeHours = 24, onTimeRangeChange, viewMode = "map" }) => {
  const [trajectoryData, setTrajectoryData] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const trajectory = vessel.trajectory || [];

  // Fetch trajectory data when vessel or time range changes
  useEffect(() => {
    const fetchTrajectoryData = async () => {
      if (!vessel?.mmsi) return;

      setIsLoading(true);
      try {
        const response = await axios.get(
          "http://localhost:5000/api/vessel/analyze",
          {
            params: {
              mmsi: vessel.mmsi,
              hours: timeRangeHours,
            },
          }
        );

        if (response.data) {
          setTrajectoryData(response.data);
        }
      } catch (error) {
        console.error("Error fetching trajectory data:", error);
        setTrajectoryData(null);
      } finally {
        setIsLoading(false);
      }
    };

    fetchTrajectoryData();
  }, [vessel?.mmsi, timeRangeHours]);

  // Calculate trajectory statistics
  const trajectoryStats = useMemo(() => {
    if (!trajectory || trajectory.length < 2) return null;

    // Helper function to calculate distance between two points in nautical miles
    const calculateDistance = (lat1, lon1, lat2, lon2) => {
      const R = 3440; // Earth's radius in nautical miles
      const dLat = ((lat2 - lat1) * Math.PI) / 180;
      const dLon = ((lon2 - lon1) * Math.PI) / 180;
      const a =
        Math.sin(dLat / 2) * Math.sin(dLat / 2) +
        Math.cos((lat1 * Math.PI) / 180) *
          Math.cos((lat2 * Math.PI) / 180) *
          Math.sin(dLon / 2) *
          Math.sin(dLon / 2);
      const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
      return R * c;
    };

    const startPoint = trajectory[0];
    const endPoint = trajectory[trajectory.length - 1];

    // Calculate total distance
    let totalDistance = 0;
    for (let i = 1; i < trajectory.length; i++) {
      const p1 = trajectory[i - 1];
      const p2 = trajectory[i];
      totalDistance += calculateDistance(p1.lat, p1.lng, p2.lat, p2.lng);
    }

    // Calculate time span
    const startTime = parseISO(startPoint.timestamp);
    const endTime = parseISO(endPoint.timestamp);
    const durationHours = differenceInHours(endTime, startTime) || 1;

    // Calculate average speed in knots
    const avgSpeed = totalDistance / durationHours;

    return {
      startTime,
      endTime,
      durationHours,
      totalDistance: totalDistance.toFixed(1),
      avgSpeed: avgSpeed.toFixed(1),
    };
  }, [trajectory]);

  if (!vessel) return null;

  // Helper function to calculate distance between two points in nautical miles
  const calculateDistance = (lat1, lon1, lat2, lon2) => {
    const R = 3440; // Earth's radius in nautical miles
    const dLat = ((lat2 - lat1) * Math.PI) / 180;
    const dLon = ((lon2 - lon1) * Math.PI) / 180;
    const a =
      Math.sin(dLat / 2) * Math.sin(dLat / 2) +
      Math.cos((lat1 * Math.PI) / 180) *
        Math.cos((lat2 * Math.PI) / 180) *
        Math.sin(dLon / 2) *
        Math.sin(dLon / 2);
    const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
    return R * c;
  };

  const getAnomalyBadgeClass = (score) => {
    if (score < 50)
      return "bg-green-100 text-green-800 border border-green-200";
    if (score <= 60)
      return "bg-amber-100 text-amber-800 border border-amber-200";
    return "bg-red-100 text-red-800 border border-red-200";
  };

  const getAnomalyText = (score) => {
    if (score < 50) return "Normal";
    if (score <= 60) return "Medium Risk";
    return "High Risk";
  };

  const getAnomalyBarColor = (score) => {
    if (score < 50) return "bg-green-500";
    if (score <= 60) return "bg-amber-500";
    return "bg-red-500";
  };

  const getPositionClasses = () => {
    if (viewMode === "split") {
      // In split view, position relative to the right edge of the entire viewport
      return "fixed top-20 right-4 w-80 bg-white rounded-lg shadow-lg z-50 overflow-hidden max-h-[calc(100vh-200px)] overflow-y-auto";
    }
    // In map-only view, position relative to the map container
    return "absolute top-4 right-4 w-80 bg-white rounded-lg shadow-lg z-50 overflow-hidden max-h-[calc(100vh-200px)] overflow-y-auto";
  };

  return (
    <div className={getPositionClasses()}>
      <div className="p-4 border-b border-gray-200 bg-gray-50">
        <div className="flex justify-between items-center">
          <h3 className="text-lg font-medium text-gray-900">
            Vessel Trajectory
          </h3>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-500"
            aria-label="Close panel"
          >
            <svg
              className="h-5 w-5"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M6 18L18 6M6 6l12 12"
              />
            </svg>
          </button>
        </div>
        <div className="mt-1">
          <h4 className="text-lg font-semibold text-gray-900">
            {vessel.name || "Unknown Vessel"}
          </h4>
          <p className="text-sm text-gray-500">MMSI: {vessel.mmsi}</p>
        </div>
      </div>

      <div className="p-4">
        {/* Vessel Info */}
        <div className="mb-4">
          <div className="flex items-center space-x-3 mb-3">
            <div className="flex-shrink-0">
              <div className="h-10 w-10 rounded-full bg-blue-100 flex items-center justify-center">
                <MapPinIcon className="h-5 w-5 text-blue-600" />
              </div>
            </div>
            <div>
              <h3 className="text-lg font-medium text-gray-900">
                {vessel.name || "Unknown Vessel"}
              </h3>
              <p className="text-sm text-gray-500">MMSI: {vessel.mmsi}</p>
            </div>
          </div>

          {/* Anomaly Score */}
          <div className="mb-6 p-3 bg-gray-50 rounded-lg border border-gray-200">
            <div className="flex justify-between items-center mb-2">
              <span className="text-sm font-semibold text-gray-700">
                Anomaly Risk Score
              </span>
              <div className="flex items-center">
                <span
                  className={`px-3 py-1 text-sm font-medium rounded-full ${getAnomalyBadgeClass(
                    vessel.anomaly_score || 0
                  )}`}
                >
                  {getAnomalyText(vessel.anomaly_score || 0)}
                </span>
                <span className="ml-2 text-sm font-bold text-gray-800">
                  {Math.round(vessel.anomaly_score || 0)}/100
                </span>
              </div>
            </div>
            <div className="relative pt-1">
              <div className="flex items-center justify-between">
                <div>
                  <span className="text-xs font-semibold inline-block py-1 px-2 uppercase rounded-full text-gray-600 bg-gray-200">
                    Risk Level
                  </span>
                </div>
                <div className="text-right">
                  <span className="text-xs font-semibold inline-block text-gray-600">
                    {Math.round(vessel.anomaly_score || 0)}%
                  </span>
                </div>
              </div>
              <div className="overflow-hidden h-3 mb-2 text-xs flex rounded bg-gray-200 mt-2">
                <div
                  style={{ width: `${vessel.anomaly_score || 0}%` }}
                  className={`shadow-none flex flex-col text-center whitespace-nowrap text-white justify-center ${getAnomalyBarColor(
                    vessel.anomaly_score || 0
                  )}`}
                ></div>
              </div>
              <div className="flex justify-between text-xs text-gray-600 px-1">
                <span>0</span>
                <span>50</span>
                <span>60</span>
                <span>100</span>
              </div>
            </div>
          </div>

          {/* Trajectory Analysis from API */}
          {trajectoryData && (
            <div className="mb-6 p-3 bg-blue-50 rounded-lg border border-blue-200">
              <h4 className="text-sm font-semibold text-blue-800 mb-3">
                Trajectory Analysis ({timeRangeHours}h)
              </h4>
              <div className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <span className="text-blue-600">Distance:</span>
                  <div className="font-medium text-blue-900">
                    {trajectoryData.total_distance_nm?.toFixed(1) || "0.0"} nm
                  </div>
                </div>
                <div>
                  <span className="text-blue-600">Duration:</span>
                  <div className="font-medium text-blue-900">
                    {trajectoryData.duration_hours
                      ? `${Math.floor(trajectoryData.duration_hours)}h ${Math.round(
                          (trajectoryData.duration_hours % 1) * 60
                        )}m`
                      : "N/A"}
                  </div>
                </div>
                <div>
                  <span className="text-blue-600">Avg Speed:</span>
                  <div className="font-medium text-blue-900">
                    {trajectoryData.average_speed_knots?.toFixed(1) || "0.0"} kts
                  </div>
                </div>
                <div>
                  <span className="text-blue-600">Max Speed:</span>
                  <div className="font-medium text-blue-900">
                    {trajectoryData.max_speed_knots?.toFixed(1) || "0.0"} kts
                  </div>
                </div>
              </div>
              
              {/* Anomaly indicators from trajectory analysis */}
              {trajectoryData.is_anomalous &&
                trajectoryData.anomaly_details?.reasons?.length > 0 && (
                  <div className="mt-3 p-2 bg-red-50 rounded text-sm text-red-700 border border-red-200">
                    <div className="font-medium mb-1">⚠️ Anomaly Indicators:</div>
                    <ul className="list-disc pl-5 space-y-1">
                      {trajectoryData.anomaly_details.reasons
                        .filter(Boolean)
                        .map((reason, i) => (
                          <li key={i}>{reason}</li>
                        ))}
                    </ul>
                  </div>
                )}
            </div>
          )}

          {/* Trajectory Stats */}
          {trajectoryStats && (
            <div className="mt-6 space-y-3">
              <h4 className="text-sm font-medium text-gray-900">
                Trajectory Details
              </h4>
              <div className="grid grid-cols-2 gap-2">
                <div className="flex items-start space-x-2">
                  <ClockIcon className="h-5 w-5 text-gray-400 flex-shrink-0" />
                  <div>
                    <p className="text-xs text-gray-500">Duration</p>
                    <p className="text-sm font-medium">
                      {trajectoryStats.durationHours} hours
                    </p>
                  </div>
                </div>
                <div className="flex items-start space-x-2">
                  <ArrowPathIcon className="h-5 w-5 text-gray-400 flex-shrink-0" />
                  <div>
                    <p className="text-xs text-gray-500">Distance</p>
                    <p className="text-sm font-medium">
                      {trajectoryStats.totalDistance} nm
                    </p>
                  </div>
                </div>
                <div className="flex items-start space-x-2">
                  <ArrowUpIcon className="h-5 w-5 text-gray-400 flex-shrink-0" />
                  <div>
                    <p className="text-xs text-gray-500">Avg Speed</p>
                    <p className="text-sm font-medium">
                      {trajectoryStats.avgSpeed} kts
                    </p>
                  </div>
                </div>
                <div className="flex items-start space-x-2">
                  <ArrowsRightLeftIcon className="h-5 w-5 text-gray-400 flex-shrink-0" />
                  <div>
                    <p className="text-xs text-gray-500">Points</p>
                    <p className="text-sm font-medium">{trajectory.length}</p>
                  </div>
                </div>
              </div>

              <div className="pt-2 border-t border-gray-200 mt-3">
                <p className="text-xs text-gray-500">Time Range</p>
                <p className="text-sm">
                  {format(trajectoryStats.start, "MMM d, yyyy HH:mm")} -{" "}
                  {format(trajectoryStats.end, "MMM d, yyyy HH:mm")}
                </p>
              </div>
            </div>
          )}
        </div>

        <div className="grid grid-cols-2 gap-4 mt-4">
          <div>
            <p className="text-xs text-gray-500">Current Position</p>
            <p className="text-sm font-medium">
              {Number(vessel.latitude ?? 0).toFixed(4)},{" "}
              {Number(vessel.longitude ?? 0).toFixed(4)}
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500">Speed</p>
            <p className="text-sm font-medium">
              {Number(vessel.speed ?? 0).toFixed(1)} knots
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500">Course</p>
            <p className="text-sm font-medium">
              {Number(vessel.course ?? 0).toFixed(1)}°
            </p>
          </div>
          <div>
            <p className="text-xs text-gray-500">Last Update</p>
            <p className="text-sm font-medium">
              {vessel.timestamp
                ? format(new Date(vessel.timestamp), "MMM d, HH:mm")
                : "N/A"}
            </p>
          </div>
        </div>

        {vessel.trajectory && vessel.trajectory.length > 0 && (
          <div className="mt-4 pt-4 border-t border-gray-200">
            <h4 className="text-sm font-medium text-gray-700 mb-2">
              Trajectory Details
            </h4>
            <div className="space-y-2">
              <div className="flex justify-between">
                <span className="text-xs text-gray-500">Points</span>
                <span className="text-xs font-medium">
                  {vessel.trajectory.length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-xs text-gray-500">Time Range</span>
                <span className="text-xs font-medium">
                  {format(
                    new Date(vessel.trajectory[0]?.timestamp),
                    "MMM d, HH:mm"
                  )}{" "}
                  -
                  {format(
                    new Date(
                      vessel.trajectory[vessel.trajectory.length - 1]?.timestamp
                    ),
                    "MMM d, HH:mm"
                  )}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-xs text-gray-500">Duration</span>
                <span className="text-xs font-medium">
                  {(
                    (new Date(
                      vessel.trajectory[vessel.trajectory.length - 1]?.timestamp
                    ) -
                      new Date(vessel.trajectory[0]?.timestamp)) /
                    (1000 * 60 * 60)
                  ).toFixed(1)}{" "}
                  hours
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Time Range Controls */}
        <div className="mt-4 pt-4 border-t border-gray-200">
          <h4 className="text-sm font-medium text-gray-700 mb-3">
            Trajectory Time Range
          </h4>
          <div className="flex space-x-2">
            {[1, 6, 24, 72].map((hours) => (
              <button
                key={hours}
                onClick={() => onTimeRangeChange && onTimeRangeChange(hours)}
                className={`flex-1 px-3 py-2 text-sm rounded ${
                  timeRangeHours === hours
                    ? "bg-blue-600 text-white"
                    : "bg-gray-100 hover:bg-gray-200 text-gray-700"
                }`}
              >
                {hours}h
              </button>
            ))}
          </div>
          <p className="text-xs text-gray-500 mt-2">
            Select time range for trajectory analysis
          </p>
        </div>
      </div>
    </div>
  );
};

export default VesselDetailsPanel;
