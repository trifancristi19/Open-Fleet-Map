import React, { useState, useEffect, useCallback, useMemo } from "react";
import VesselTable from "./components/VesselTable";
import MapView from "./components/MapView";
import TimeControls from "./components/TimeControls";
import SearchBar from "./components/SearchBar";
import DestinationFilter from "./components/DestinationFilter";
import AnomalyFilter from "./components/AnomalyFilter";
import { subHours } from "date-fns";
import VesselDetailsPanel from "./components/VesselDetailsPanel";

const TABLE_PAGE_SIZE = 20;
const MAP_PAGE_SIZE = 500;

function App() {
  const [selectedTime, setSelectedTime] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [viewMode, setViewMode] = useState("split"); // 'split', 'map', 'table'
  const [selectedDestinations, setSelectedDestinations] = useState([]);
  const [selectedAnomaly, setSelectedAnomaly] = useState(null);
  const [selectedDateTime, setSelectedDateTime] = useState(new Date());
  const [vessels, setVessels] = useState([]);
  const [loading, setLoading] = useState(false);
  const [page, setPage] = useState(0);
  const [totalVessels, setTotalVessels] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [timeRange, setTimeRange] = useState({
    start: new Date(0), // Beginning of time
    end: new Date(),
    preset: "all",
  });

  // Time range slider state
  const [timeRangeSlider, setTimeRangeSlider] = useState({
    min: new Date(0).getTime(),
    max: new Date().getTime(),
  });
  const [highlightedVessel, setHighlightedVessel] = useState(null);
  const [selectedVessel, setSelectedVessel] = useState(null);
  const [trajectoryTimeRange, setTrajectoryTimeRange] = useState(24);



  useEffect(() => {
    const fetchVessels = async () => {
      setLoading(true);
      try {
        console.log("Fetching vessels with pagination:", {
          page,
          timeRange: {
            start: timeRange.start.toISOString(),
            end: timeRange.end.toISOString(),
          }
        }); // Debug log

        const queryParams = new URLSearchParams({
          page: page.toString(),
          limit: getPageSize().toString(),
          start: timeRange.start.toISOString(),
          end: timeRange.end.toISOString(),
        });

        // Add filter parameters
        console.log("Filter parameters:", {
          searchQuery,
          selectedDestinations,
          selectedAnomaly
        }); // Debug log

        if (searchQuery) {
          queryParams.append('search', searchQuery);
        }
        if (selectedDestinations.length > 0) {
          queryParams.append('destination', selectedDestinations.join(','));
          console.log("Sending destination filter:", selectedDestinations.join(','));
        }
        if (selectedAnomaly) {
          queryParams.append('anomaly', selectedAnomaly);
        }

        const apiUrl = `http://localhost:5000/api/latest_positions?${queryParams.toString()}`;
        console.log("API URL:", apiUrl); // Debug log

        const response = await fetch(apiUrl);

        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        console.log("Fetched vessels:", {
          ships: data.ships?.length || 0,
          total: data.total,
          page: data.page,
          totalPages: data.total_pages
        }); // Debug log
        
        setVessels(data.ships || []);
        setTotalVessels(data.total || 0);
        setTotalPages(data.total_pages || 0);
      } catch (error) {
        console.error("Error fetching vessels:", error);
        setVessels([]);
        setTotalVessels(0);
        setTotalPages(0);
      } finally {
        setLoading(false);
      }
    };

    fetchVessels();
  }, [timeRange, page, searchQuery, selectedDestinations, selectedAnomaly, viewMode]); // Include viewMode for page size changes

  // Handle time range slider change
  const handleTimeSliderChange = useCallback(({ start, end }) => {
    setTimeRange((prev) => ({
      ...prev,
      start: new Date(start),
      end: new Date(end),
      preset: "custom",
    }));
  }, []);

  // Handle time range change for trajectories
  const handleTimeRangeChange = useCallback(({ start, end, preset = null }) => {
    console.log("Time range changed:", { start, end, preset }); // Debug log
    const newStart = new Date(start);
    const newEnd = new Date(end);

    setTimeRange({
      start: newStart,
      end: newEnd,
      preset: preset || "custom",
    });
  }, []);

  // Handle time preset change
  const handlePresetChange = useCallback((preset) => {
    console.log("Preset changed:", preset); // Debug log
    setSelectedTime(preset);
  }, []);

  // Handle vessel highlight from map interaction
  const handleVesselHighlight = useCallback((vesselId) => {
    setHighlightedVessel(vesselId);
  }, []);

  // Handle trajectory time range change
  const handleTrajectoryTimeRangeChange = useCallback((hours) => {
    setTrajectoryTimeRange(hours);
  }, []);

  // Get page size based on view mode
  const getPageSize = () => {
    return viewMode === "map" ? MAP_PAGE_SIZE : TABLE_PAGE_SIZE;
  };

  // Server-side filtering now - no need for client-side filtering

  // Check if any filters are applied (for display purposes)
  const hasFilters = searchQuery !== "" || selectedDestinations.length > 0 || selectedAnomaly !== null;

  // Get vessels based on view mode - Always use server-side paginated vessels now
  const getVesselsForView = () => {
    return vessels; // Server handles all filtering and pagination
  };

  // No more frontend pagination - everything is server-side now

  // Handle time change
  const handleTimeChange = useCallback((timeValue) => {
    console.log("Time value changed:", timeValue); // Debug log
    setSelectedTime(timeValue);
  }, []);

  // Handle date time change
  const handleDateTimeChange = useCallback((dateTime) => {
    console.log("DateTime changed:", dateTime); // Debug log
    setSelectedDateTime(dateTime);
  }, []);

  // Reset to first page when filters change
  useEffect(() => {
    setPage(0);
  }, [searchQuery, selectedDestinations, selectedAnomaly]);

  // Reset to first page when view mode changes (different page sizes)
  useEffect(() => {
    setPage(0);
  }, [viewMode]);

  return (
    <div className="min-h-screen bg-gray-100">
      <div className="container mx-auto px-4 py-8">
        <h1 className="text-3xl font-bold mb-8">
          Maritime Anomaly Detection Dashboard
        </h1>
        
        {/* Debug info for vessel counts */}
        <div className="mb-4 flex items-center justify-between">
          <div className="text-sm text-gray-600">
            {totalVessels > 0 ? (
              <>
                Showing {page * getPageSize() + 1}-{Math.min((page + 1) * getPageSize(), totalVessels)} of {totalVessels} vessels
                {hasFilters && (
                  <span className="ml-2 px-2 py-1 bg-blue-100 text-blue-800 rounded">
                    Filtered
                    {selectedAnomaly && ` by: ${selectedAnomaly} risk`}
                  </span>
                )}
              </>
            ) : (
              <>
                No vessels found
                {hasFilters && (
                  <span className="ml-2 px-2 py-1 bg-red-100 text-red-800 rounded">
                    No results for current filters
                  </span>
                )}
              </>
            )}
          </div>

        </div>

        <div className="flex space-x-4 mb-4">
          <button
            onClick={() => setViewMode("split")}
            className={`px-4 py-2 rounded ${
              viewMode === "split" ? "bg-blue-500 text-white" : "bg-gray-200"
            }`}
          >
            Split View
          </button>
          <button
            onClick={() => setViewMode("map")}
            className={`px-4 py-2 rounded ${
              viewMode === "map" ? "bg-blue-500 text-white" : "bg-gray-200"
            }`}
          >
            Map Only
          </button>
          <button
            onClick={() => setViewMode("table")}
            className={`px-4 py-2 rounded ${
              viewMode === "table" ? "bg-blue-500 text-white" : "bg-gray-200"
            }`}
          >
            Table Only
          </button>
        </div>

        <div className="grid grid-cols-1 gap-4 mb-4">
          <div className="bg-white rounded-lg shadow p-4">
            <div className="flex flex-wrap gap-4">
              <div className="flex-1">
                <SearchBar onSearch={setSearchQuery} />
              </div>
              <div className="flex-1">
                <DestinationFilter
                  vessels={vessels}
                  selectedDestinations={selectedDestinations}
                  onChange={setSelectedDestinations}
                />
              </div>
              <div className="flex-1">
                <AnomalyFilter
                  selectedAnomaly={selectedAnomaly}
                  onChange={setSelectedAnomaly}
                />
              </div>
            </div>
          </div>

          <TimeControls
            selectedTime={selectedTime}
            onTimeChange={handleTimeChange}
            onDateTimeChange={handleDateTimeChange}
            onTimeRangeChange={handleTimeRangeChange}
            onPresetChange={handlePresetChange}
            timeRange={timeRange}
            timeRangeSlider={timeRangeSlider}
          />
        </div>

        <div
          className={`grid gap-4 ${
            viewMode === "split" ? "grid-cols-2" : "grid-cols-1"
          }`}
        >
          {(viewMode === "split" || viewMode === "map") && (
            <div
              className={`relative bg-white rounded-lg shadow ${
                viewMode === "map" ? "h-[80vh]" : "h-[600px]"
              }`}
            >
              <MapView
                key={viewMode}
                vessels={getVesselsForView()}
                timeRange={timeRange}
                onVesselSelect={setSelectedVessel}
                onVesselHighlight={handleVesselHighlight}
                highlightedVessel={highlightedVessel}
                selectedVessel={selectedVessel}
                trajectoryTimeRange={trajectoryTimeRange}
              />
              {/* Vessel Details Panel overlay for split and map view */}
              {(selectedVessel && (viewMode === "split" || viewMode === "map")) && (
                <VesselDetailsPanel
                  vessel={selectedVessel}
                  onClose={() => setSelectedVessel(null)}
                  timeRangeHours={trajectoryTimeRange}
                  onTimeRangeChange={handleTrajectoryTimeRangeChange}
                  viewMode={viewMode}
                />
              )}

              {/* Pagination Controls for Map Only view */}
              {viewMode === "map" && (
                <div className="absolute bottom-4 left-1/2 transform -translate-x-1/2 bg-white rounded-lg shadow-lg px-4 py-2 flex items-center space-x-4 z-50">
                  <button
                    onClick={() => setPage(Math.max(0, page - 1))}
                    disabled={page === 0}
                    className={`px-3 py-1 text-sm rounded ${
                      page === 0
                        ? "bg-gray-200 text-gray-400"
                        : "bg-blue-500 text-white hover:bg-blue-600"
                    }`}
                  >
                    Previous
                  </button>
                  <span className="text-sm font-medium text-gray-700">
                    Page {page + 1} of {totalPages > 0 ? totalPages : 1}
                  </span>
                  <button
                    onClick={() => setPage(Math.min(totalPages - 1, page + 1))}
                    disabled={page >= totalPages - 1 || totalPages === 0}
                    className={`px-3 py-1 text-sm rounded ${
                      page >= totalPages - 1 || totalPages === 0
                        ? "bg-gray-200 text-gray-400"
                        : "bg-blue-500 text-white hover:bg-blue-600"
                    }`}
                  >
                    Next
                  </button>
                </div>
              )}
            </div>
          )}

          {(viewMode === "split" || viewMode === "table") && (
            <div className="bg-white rounded-lg shadow overflow-hidden">
              <VesselTable
                vessels={getVesselsForView()}
                loading={loading}
                onVesselSelect={setSelectedVessel}
                selectedVessel={selectedVessel}
                onVesselHighlight={handleVesselHighlight}
              />

                            {/* Pagination Controls - Only show in table mode or split mode */}
              {(viewMode === "table" || viewMode === "split") && (
                <div className="flex justify-between items-center p-4 border-t">
                  <button
                    onClick={() => setPage(Math.max(0, page - 1))}
                    disabled={page === 0}
                    className={`px-4 py-2 rounded ${
                      page === 0
                        ? "bg-gray-200 text-gray-400"
                        : "bg-blue-500 text-white hover:bg-blue-600"
                    }`}
                  >
                    Previous
                  </button>
                  <span>
                    Page {page + 1} of {totalPages > 0 ? totalPages : 1}
                  </span>
                  <button
                    onClick={() => setPage(Math.min(totalPages - 1, page + 1))}
                    disabled={page >= totalPages - 1 || totalPages === 0}
                    className={`px-4 py-2 rounded ${
                      page >= totalPages - 1 || totalPages === 0
                        ? "bg-gray-200 text-gray-400"
                        : "bg-blue-500 text-white hover:bg-blue-600"
                    }`}
                  >
                    Next
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default App;
