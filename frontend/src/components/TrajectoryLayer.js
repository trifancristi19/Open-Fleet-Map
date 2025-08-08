import { useEffect, useRef } from 'react';
import PropTypes from 'prop-types';
import L from 'leaflet';

const TrajectoryLayer = ({ map, positions = [], isAnomalous = false, onMarkerClick = null }) => {
  const layerRef = useRef({
    polyline: null,
    markers: [],
    popups: []
  });

  useEffect(() => {
    if (!map || !Array.isArray(positions) || positions.length === 0) {
      return;
    }

    // Clear previous layers
    if (layerRef.current.polyline && map.hasLayer(layerRef.current.polyline)) {
      map.removeLayer(layerRef.current.polyline);
    }
    
    // Remove existing markers
    layerRef.current.markers.forEach(marker => {
      if (marker && map.hasLayer(marker)) {
        map.removeLayer(marker);
      }
    });

    // Create a polyline for the trajectory
    const polyline = L.polyline(positions.map(p => [p.latitude || p.lat, p.longitude || p.lng]), {
      color: isAnomalous ? '#ef4444' : '#3b82f6',
      weight: 3,
      opacity: 0.7,
      dashArray: '5, 5'
    }).addTo(map);

    // Create custom markers
    const startIcon = L.divIcon({
      className: 'vessel-trajectory-marker',
      html: `
        <div class="relative">
          <div class="w-3 h-3 bg-green-500 rounded-full border-2 border-white"></div>
          <div class="absolute -bottom-6 left-1/2 transform -translate-x-1/2 bg-white px-2 py-1 rounded text-xs font-medium shadow-md whitespace-nowrap">
            Start
          </div>
        </div>
      `,
      iconSize: [12, 12],
      iconAnchor: [6, 6],
      popupAnchor: [0, -6]
    });
    
    const endIcon = L.divIcon({
      className: 'vessel-trajectory-marker',
      html: `
        <div class="relative">
          <div class="w-3 h-3 bg-red-500 rounded-full border-2 border-white"></div>
          <div class="absolute -bottom-6 left-1/2 transform -translate-x-1/2 bg-white px-2 py-1 rounded text-xs font-medium shadow-md whitespace-nowrap">
            End
          </div>
        </div>
      `,
      iconSize: [12, 12],
      iconAnchor: [6, 6],
      popupAnchor: [0, -6]
    });
    
    // Add start and end markers
    const startPos = positions[0];
    const endPos = positions[positions.length - 1];
    
    const startMarker = L.marker(
      [startPos.latitude || startPos.lat, startPos.longitude || startPos.lng], 
      { icon: startIcon }
    ).addTo(map);
    
    const endMarker = L.marker(
      [endPos.latitude || endPos.lat, endPos.longitude || endPos.lng],
      { icon: endIcon }
    ).addTo(map);
    
    // Format time for popups
    const formatTime = (timestamp) => {
      if (!timestamp) return 'N/A';
      try {
        const date = new Date(timestamp);
        return isNaN(date.getTime()) ? 'Invalid date' : date.toLocaleString('en-US', {
          month: 'short',
          day: 'numeric',
          hour: '2-digit',
          minute: '2-digit',
          hour12: true
        });
      } catch (e) {
        console.error('Error formatting date:', e);
        return 'Invalid date';
      }
    };
    
    // Add popup for start position
    const startPopup = L.popup().setContent(`
      <div class="text-sm min-w-[180px]">
        <div class="font-medium text-gray-800 mb-1">Start Position</div>
        <div class="grid grid-cols-2 gap-x-2 gap-y-1">
          <span class="text-gray-600">Time:</span>
          <span class="font-medium">${formatTime(startPos.timestamp)}</span>
          
          <span class="text-gray-600">Speed:</span>
          <span class="font-medium">${startPos.speed ? Number(startPos.speed).toFixed(1) + ' kts' : 'N/A'}</span>
          
          <span class="text-gray-600">Course:</span>
          <span class="font-medium">${startPos.course ? Math.round(Number(startPos.course)) + '°' : 'N/A'}</span>
        </div>
      </div>
    `);
    
    // Add popup for end position
    const endPopup = L.popup().setContent(`
      <div class="text-sm min-w-[180px]">
        <div class="font-medium text-gray-800 mb-1">End Position</div>
        <div class="grid grid-cols-2 gap-x-2 gap-y-1">
          <span class="text-gray-600">Time:</span>
          <span class="font-medium">${formatTime(endPos.timestamp)}</span>
          
          <span class="text-gray-600">Speed:</span>
          <span class="font-medium">${endPos.speed ? Number(endPos.speed).toFixed(1) + ' kts' : 'N/A'}</span>
          
          <span class="text-gray-600">Course:</span>
          <span class="font-medium">${endPos.course ? Math.round(Number(endPos.course)) + '°' : 'N/A'}</span>
        </div>
      </div>
    `);
    
    startMarker.bindPopup(startPopup);
    endMarker.bindPopup(endPopup);
    
    // Store references for cleanup
    layerRef.current = {
      polyline,
      markers: [startMarker, endMarker],
      popups: [startPopup, endPopup]
    };
    
    // Add click handlers to markers
    const handleMarkerClick = (position) => {
      if (onMarkerClick) {
        onMarkerClick(position);
      }
      try {
        const latLngs = positions
          .filter(pos => 
            (pos.latitude || pos.lat) != null && 
            (pos.longitude || pos.lng) != null
          )
          .map(pos => [
            pos.latitude || pos.lat, 
            pos.longitude || pos.lng
          ]);
        
        if (latLngs.length > 0) {
          const bounds = L.latLngBounds(latLngs);
          // Only fit bounds if we have more than one point or if the map isn't already at that location
          if (latLngs.length > 1 || !map.getBounds().contains(bounds.getCenter())) {
            map.fitBounds(bounds.pad(0.1));
          }
        }
      } catch (error) {
        console.error('Error fitting bounds:', error);
      }
    };
    
    startMarker.on('click', () => handleMarkerClick(positions[0]));
    endMarker.on('click', () => handleMarkerClick(positions[positions.length - 1]));
    
    // Cleanup function to remove all layers when component unmounts or positions change
    return () => {
      if (!map) return;
      
      // Remove polyline if it exists
      if (layerRef.current.polyline && map.hasLayer(layerRef.current.polyline)) {
        map.removeLayer(layerRef.current.polyline);
      }
      
      // Remove all markers
      layerRef.current.markers.forEach(marker => {
        if (marker && map.hasLayer(marker)) {
          map.removeLayer(marker);
        }
      });
      
      // Clear references
      layerRef.current = {
        polyline: null,
        markers: [],
        popups: []
      };
    };
  }, [map, positions, isAnomalous, onMarkerClick]);
  
  // This is a presentational component that doesn't render anything itself
  return null;
};

// Add prop types for better development experience
TrajectoryLayer.propTypes = {
  map: typeof L !== 'undefined' ? PropTypes.instanceOf(L.Map) : PropTypes.any,
  positions: PropTypes.arrayOf(
    PropTypes.shape({
      lat: PropTypes.number,
      lng: PropTypes.number,
      latitude: PropTypes.number,
      longitude: PropTypes.number,
      timestamp: PropTypes.string,
      speed: PropTypes.number,
      course: PropTypes.number
    })
  ),
  isAnomalous: PropTypes.bool,
  onMarkerClick: PropTypes.func
};

export default TrajectoryLayer;
