import React, { useState, useRef, useEffect } from "react";
import { ChevronDownIcon, CheckIcon } from "@heroicons/react/24/outline";

const ANOMALY_OPTIONS = [
  {
    value: null,
    label: "All Risks",
    color: "bg-gray-100 text-gray-800 border-gray-200",
  },
  {
    value: "low",
    label: "Low Risk",
    color: "bg-green-100 text-green-800 border-green-200",
  },
  {
    value: "medium",
    label: "Medium Risk",
    color: "bg-amber-100 text-amber-800 border-amber-200",
  },
  {
    value: "high",
    label: "High Risk",
    color: "bg-red-100 text-red-800 border-red-200",
  },
];

const AnomalyFilter = ({ selectedAnomaly, onChange }) => {
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef(null);

  const toggleDropdown = () => {
    setIsOpen(!isOpen);
  };

  const handleSelect = (value) => {
    onChange(value === selectedAnomaly ? null : value);
    setIsOpen(false);
  };

  const handleClickOutside = (event) => {
    if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
      setIsOpen(false);
    }
  };

  useEffect(() => {
    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, []);

  const selectedOption = ANOMALY_OPTIONS.find(
    (opt) => opt.value === selectedAnomaly
  );

  return (
    <div className="relative w-full" ref={dropdownRef}>
      <button
        type="button"
        className={`relative w-full bg-white border border-gray-300 rounded-md shadow-sm pl-3 pr-10 py-2 text-left cursor-default focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500 sm:text-sm h-[42px] flex items-center ${
          selectedAnomaly ? selectedOption?.color : ""
        }`}
        onClick={toggleDropdown}
        aria-haspopup="listbox"
        aria-expanded="true"
      >
        <span className="block truncate">
          {selectedAnomaly ? selectedOption?.label : "Filter by Risk Level"}
        </span>
        <span className="absolute inset-y-0 right-0 flex items-center pr-2 pointer-events-none">
          <ChevronDownIcon
            className="h-5 w-5 text-gray-400"
            aria-hidden="true"
          />
        </span>
      </button>

      {isOpen && (
        <div className="absolute z-10 mt-1 w-full rounded-md bg-white shadow-lg">
          <ul
            tabIndex="-1"
            role="listbox"
            aria-labelledby="listbox-label"
            className="max-h-60 rounded-md py-1 text-base ring-1 ring-black ring-opacity-5 overflow-auto focus:outline-none sm:text-sm"
          >
            {ANOMALY_OPTIONS.map((option) => (
              <li
                key={option.value === null ? "all" : option.value}
                className={`text-gray-900 cursor-default select-none relative py-2 pl-3 pr-9 hover:bg-gray-50 ${
                  selectedAnomaly === option.value ||
                  (option.value === null && selectedAnomaly === null)
                    ? "bg-blue-50"
                    : ""
                }`}
                onClick={() => handleSelect(option.value)}
                role="option"
                aria-selected={
                  selectedAnomaly === option.value ||
                  (option.value === null && selectedAnomaly === null)
                }
              >
                <div className="flex items-center">
                  <span
                    className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${option.color} border`}
                  >
                    {option.label}
                  </span>
                </div>

                {(selectedAnomaly === option.value ||
                  (option.value === null && selectedAnomaly === null)) && (
                  <span className="text-blue-600 absolute inset-y-0 right-0 flex items-center pr-4">
                    <CheckIcon className="h-5 w-5" aria-hidden="true" />
                  </span>
                )}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};

export default AnomalyFilter;
