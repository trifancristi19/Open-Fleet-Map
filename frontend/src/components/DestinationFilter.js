import React, { useState, useEffect, useRef } from "react";
import { API_BASE_URL } from "../config";
// import { getVessels } from '../data/vesselData';

const cleanDestination = (dest) => {
  if (!dest || dest === "Unknown") return null;
  // Clean up the destination string
  return dest
    .replace(/\^\d+[^\s]*/g, "") // Remove ^ followed by numbers and other characters
    .replace(/[^\w\s-]/g, "") // Remove special characters except spaces and hyphens
    .trim() // Trim whitespace
    .toUpperCase(); // Convert to uppercase for consistency
};

const DestinationFilter = ({ selectedDestinations, onChange }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [destinations, setDestinations] = useState([]);
  const dropdownRef = useRef(null);

  // Get unique destinations from backend
  useEffect(() => {
    const fetchDestinations = async () => {
      try {
        const response = await fetch(`${API_BASE_URL}/api/unique_destinations`);
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        const data = await response.json();
        setDestinations((data.destinations || []).map((d) => d.destination));
      } catch (error) {
        console.error("Error fetching destinations:", error);
        setDestinations([]);
      }
    };
    fetchDestinations();
  }, []);

  // Debug: Log when destinations change
  useEffect(() => {
    console.log("Destinations updated:", destinations);
  }, [destinations]);

  // Debug: Log when dropdown opens/closes
  useEffect(() => {
    console.log("Dropdown is now:", isOpen ? "open" : "closed");
    if (isOpen) {
      console.log("Current destinations in dropdown:", destinations);
    }
  }, [isOpen]);

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const toggleDestination = (destination) => {
    const newSelection = selectedDestinations.includes(destination)
      ? selectedDestinations.filter((d) => d !== destination)
      : [...selectedDestinations, destination];

    onChange(newSelection);
  };

  const clearAll = () => {
    onChange([]);
  };

  const selectAll = () => {
    onChange([...destinations]);
  };

  return (
    <div className="relative inline-block text-left" ref={dropdownRef}>
      <div>
        <button
          type="button"
          onClick={() => setIsOpen(!isOpen)}
          className="inline-flex justify-between w-full rounded-md border border-gray-300 shadow-sm px-4 py-2 bg-white text-sm font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-offset-gray-100 focus:ring-blue-500"
          id="destination-menu"
          aria-haspopup="true"
          aria-expanded={isOpen}
        >
          {selectedDestinations.length > 0
            ? `${selectedDestinations.length} selected`
            : "Filter by Destination"}
          <svg
            className="-mr-1 ml-2 h-5 w-5"
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 20 20"
            fill="currentColor"
          >
            <path
              fillRule="evenodd"
              d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z"
              clipRule="evenodd"
            />
          </svg>
        </button>
      </div>

      {isOpen && (
        <div
          className="origin-top-right absolute right-0 mt-2 w-64 rounded-md shadow-lg bg-white ring-1 ring-black ring-opacity-5 focus:outline-none z-50 max-h-96 overflow-y-auto"
          style={{ minWidth: "16rem" }}
        >
          <div
            className="py-1"
            role="menu"
            aria-orientation="vertical"
            aria-labelledby="destination-menu"
          >
            <div className="px-4 py-2 border-b border-gray-100 flex justify-between items-center bg-gray-50">
              <span className="text-xs font-medium text-gray-700">
                Destinations ({destinations.length})
              </span>
              <div className="flex space-x-2">
                <button
                  onClick={selectAll}
                  className="text-xs text-blue-600 hover:text-blue-800 px-2 py-1 rounded hover:bg-blue-50"
                >
                  Select All
                </button>
                <button
                  onClick={clearAll}
                  className="text-xs text-gray-500 hover:text-gray-700 px-2 py-1 rounded hover:bg-gray-100"
                >
                  Clear
                </button>
              </div>
            </div>
            <div className="max-h-64 overflow-y-auto">
              {destinations.length > 0 ? (
                destinations.map((destination) => (
                  <div
                    key={destination}
                    className="px-4 py-2 hover:bg-gray-50 border-b border-gray-100 last:border-b-0"
                  >
                    <label className="flex items-center space-x-3 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={selectedDestinations.includes(destination)}
                        onChange={() => toggleDestination(destination)}
                        className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                      />
                      <span
                        className="text-sm text-gray-700 truncate"
                        title={destination}
                      >
                        {destination}
                      </span>
                    </label>
                  </div>
                ))
              ) : (
                <div className="px-4 py-3 text-sm text-gray-500 text-center">
                  No destinations available
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default DestinationFilter;
