import React, { useCallback, useState, useEffect } from "react";
import { format, isAfter } from "date-fns";

const TimeControls = ({
  selectedTime = "all",
  onTimeChange,
  onDateTimeChange,
  onTimeRangeChange,
  onPresetChange,
  timeRange,
}) => {
  // Initialize custom dates from timeRange or defaults
  const [showCustomModal, setShowCustomModal] = useState(false);
  const [customStart, setCustomStart] = useState(new Date());
  const [customEnd, setCustomEnd] = useState(new Date());
  const [tempStart, setTempStart] = useState(new Date());
  const [tempEnd, setTempEnd] = useState(new Date());
  const [error, setError] = useState("");

  // Initialize dates when component mounts
  useEffect(() => {
    if (timeRange) {
      const start = new Date(timeRange.start);
      const end = new Date(timeRange.end);
      setCustomStart(start);
      setCustomEnd(end);
      setTempStart(start);
      setTempEnd(end);
    }
  }, []);

  // Update dates when timeRange changes
  useEffect(() => {
    if (timeRange && selectedTime === "custom") {
      const start = new Date(timeRange.start);
      const end = new Date(timeRange.end);
      setCustomStart(start);
      setCustomEnd(end);
      setTempStart(start);
      setTempEnd(end);
    }
  }, [timeRange, selectedTime]);

  // Handle preset time range selection
  const handlePresetSelect = useCallback(
    (preset) => {
      const end = new Date();
      let start;

      switch (preset) {
        case "24h":
          start = new Date(end.getTime() - 24 * 60 * 60 * 1000);
          break;
        case "1w":
          start = new Date(end.getTime() - 7 * 24 * 60 * 60 * 1000);
          break;
        case "1m":
          start = new Date(end.getTime() - 30 * 24 * 60 * 60 * 1000);
          break;
        case "all":
          start = new Date(0); // Beginning of time (1970)
          break;
        default:
          return;
      }

      onTimeRangeChange?.({ start, end, preset });
      onPresetChange?.(preset);
      onTimeChange?.(preset);
    },
    [onTimeRangeChange, onPresetChange, onTimeChange]
  );

  // Initialize with 'all' only if no timeRange is provided
  useEffect(() => {
    if (!timeRange) {
      handlePresetSelect("all");
    }
  }, []); // Empty dependency array means this runs once on mount

  const handleCustomTimeSubmit = (e) => {
    e.preventDefault();
    setError("");

    if (!customStart || !customEnd) {
      setError("Please select and save both start and end dates");
      return;
    }

    if (!isAfter(customEnd, customStart)) {
      setError("End date must be after start date");
      return;
    }

    const start = new Date(customStart);
    const end = new Date(customEnd);

    onTimeRangeChange?.({
      start,
      end,
      preset: "custom",
    });
    onPresetChange?.("custom");
    onTimeChange?.("custom");
    setShowCustomModal(false);
  };

  const formatDateForInput = (date) => {
    try {
      return format(new Date(date), "yyyy-MM-dd'T'HH:mm");
    } catch (error) {
      console.error("Error formatting date:", error);
      return format(new Date(), "yyyy-MM-dd'T'HH:mm");
    }
  };

  const handleCustomModalOpen = () => {
    setError("");
    // Set temp dates to current custom dates
    setTempStart(new Date(customStart));
    setTempEnd(new Date(customEnd));
    setShowCustomModal(true);
  };

  const handleSaveStart = () => {
    const start = new Date(tempStart);
    const end = new Date(customEnd);

    if (isAfter(end, start)) {
      setCustomStart(start);
      setError("");
    } else {
      setError("Start date must be before end date");
    }
  };

  const handleSaveEnd = () => {
    const start = new Date(customStart);
    const end = new Date(tempEnd);

    if (isAfter(end, start)) {
      setCustomEnd(end);
      setError("");
    } else {
      setError("End date must be after start date");
    }
  };

  return (
    <div className="time-controls p-4 bg-white rounded-lg shadow relative">
      <h2 className="text-lg font-semibold mb-3 text-gray-700">
        Filter by Time
      </h2>
      <div className="flex flex-col space-y-4">
        {/* Preset Buttons */}
        <div className="flex space-x-2">
          {["24h", "1w", "1m", "all", "custom"].map((label) => (
            <button
              key={label}
              onClick={() => {
                if (label === "custom") {
                  handleCustomModalOpen();
                } else {
                  handlePresetSelect(label);
                }
              }}
              className={`px-3 py-1 text-sm rounded ${
                selectedTime === label
                  ? "bg-blue-500 text-white"
                  : "bg-gray-200 text-gray-700 hover:bg-gray-300"
              }`}
            >
              {label === "1w"
                ? "1 week"
                : label === "1m"
                ? "1 month"
                : label === "all"
                ? "All"
                : label === "custom"
                ? "Custom"
                : label}
            </button>
          ))}
        </div>

        {/* Custom Time Range Modal */}
        {showCustomModal && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white p-6 rounded-lg shadow-lg w-96">
              <h3 className="text-lg font-semibold mb-4">Custom Time Range</h3>
              <form onSubmit={handleCustomTimeSubmit}>
                <div className="space-y-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Start Date and Time
                    </label>
                    <div className="flex space-x-2">
                      <input
                        type="datetime-local"
                        value={formatDateForInput(tempStart)}
                        onChange={(e) => {
                          setError("");
                          setTempStart(new Date(e.target.value));
                        }}
                        className="flex-1 p-2 border rounded focus:ring-2 focus:ring-blue-500"
                      />
                      <button
                        type="button"
                        onClick={handleSaveStart}
                        className="px-3 py-1 bg-green-500 text-white rounded hover:bg-green-600"
                      >
                        Save
                      </button>
                    </div>
                    <div className="text-sm text-gray-500 mt-1">
                      Selected: {format(customStart, "MMM d, yyyy HH:mm")}
                    </div>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      End Date and Time
                    </label>
                    <div className="flex space-x-2">
                      <input
                        type="datetime-local"
                        value={formatDateForInput(tempEnd)}
                        onChange={(e) => {
                          setError("");
                          setTempEnd(new Date(e.target.value));
                        }}
                        className="flex-1 p-2 border rounded focus:ring-2 focus:ring-blue-500"
                      />
                      <button
                        type="button"
                        onClick={handleSaveEnd}
                        className="px-3 py-1 bg-green-500 text-white rounded hover:bg-green-600"
                      >
                        Save
                      </button>
                    </div>
                    <div className="text-sm text-gray-500 mt-1">
                      Selected: {format(customEnd, "MMM d, yyyy HH:mm")}
                    </div>
                  </div>
                  {error && (
                    <div className="text-red-500 text-sm mt-2">{error}</div>
                  )}
                  <div className="flex justify-end space-x-2 mt-4">
                    <button
                      type="button"
                      onClick={() => {
                        setError("");
                        setShowCustomModal(false);
                      }}
                      className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800"
                    >
                      Cancel
                    </button>
                    <button
                      type="submit"
                      className="px-4 py-2 text-sm bg-blue-500 text-white rounded hover:bg-blue-600"
                    >
                      Apply
                    </button>
                  </div>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default TimeControls;
