import React from "react";

const ROW_HEIGHT = 48;
const MAX_TABLE_HEIGHT = 600;

const VesselTable = ({
  vessels = [],
  loading = false,
  onVesselSelect,
  selectedVessel = null,
  onVesselHighlight = () => {},
  total = 0,
  page = 0,
  onPageChange = () => {},
}) => {
  const handleRowClick = (vessel) => {
    if (onVesselSelect) {
      onVesselSelect(vessel);
      // Also set this vessel as highlighted to keep map focused
      if (onVesselHighlight) {
        onVesselHighlight(vessel?.mmsi);
      }
    }
  };

  const handleRowHover = (vessel) => {
    // Only allow hover highlighting if no vessel is currently selected
    // or if we're hovering over a different vessel than the selected one
    if (vessel === null && selectedVessel) {
      return; // Don't clear highlight if we have a selected vessel
    }
    
    // If we're hovering over the selected vessel, keep it highlighted
    if (selectedVessel && vessel?.mmsi === selectedVessel?.mmsi) {
      if (onVesselHighlight) {
        onVesselHighlight(vessel?.mmsi);
      }
      return;
    }
    
    // Allow normal hover behavior when no vessel is selected
    // or when hovering over a different vessel
    if (onVesselHighlight) {
      onVesselHighlight(vessel?.mmsi || null);
    }
  };
  const formatDate = (dateString) => {
    if (!dateString) return "N/A";
    return new Date(dateString).toLocaleString();
  };

  return (
    <div className="overflow-x-auto">
      <table className="vessel-table min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              MMSI
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Name
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Call Sign
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              IMO
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Latitude
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Longitude
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Speed
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Course
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Heading
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Status
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Destination
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              Last Update
            </th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
              First Seen
            </th>
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          {loading ? (
            <tr>
              <td colSpan={13} className="text-center py-8">
                Loading vessels...
              </td>
            </tr>
          ) : vessels.length === 0 ? (
            <tr>
              <td colSpan={13} className="text-center py-8">
                No vessels found.
              </td>
            </tr>
          ) : (
            vessels.map((vessel) => (
              <tr
                key={vessel.mmsi}
                onClick={() => handleRowClick(vessel)}
                onMouseEnter={() => handleRowHover(vessel)}
                onMouseLeave={() => handleRowHover(null)}
                className={`cursor-pointer hover:bg-gray-50 ${
                  selectedVessel?.mmsi === vessel.mmsi ? "bg-blue-50" : ""
                }`}
              >
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {vessel.mmsi}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {vessel.name}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {vessel.callSign || vessel.callsign}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {vessel.imo}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {Number(vessel.latitude ?? 0).toFixed(4)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {Number(vessel.longitude ?? 0).toFixed(4)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {Number(vessel.speed ?? 0).toFixed(1)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {Number(vessel.course ?? 0).toFixed(1)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {Number(vessel.heading ?? 0).toFixed(1)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {vessel.status || "N/A"}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {vessel.destination || "N/A"}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {formatDate(vessel.last_update)}
                </td>
                <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
                  {formatDate(vessel.first_seen)}
                </td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
};

export default VesselTable;
