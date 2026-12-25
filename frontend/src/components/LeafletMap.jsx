import { useEffect, useRef } from 'react';
import L from 'leaflet';

// Real OpenStreetMap / Leaflet interactive map (no fake marker positions).
export function LeafletMap({ center, markers = [], heightClass = 'h-64', zoom = 13, onPickLocation }) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const layerRef = useRef(null);

  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const initCenter = center || [17.385, 78.4867];
    const map = L.map(containerRef.current, {
      center: initCenter,
      zoom,
      zoomControl: true,
    });
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map);
    layerRef.current = L.layerGroup().addTo(map);

    if (onPickLocation) {
      map.on('click', (e) => {
        onPickLocation({ lat: Number(e.latlng.lat.toFixed(6)), lng: Number(e.latlng.lng.toFixed(6)) });
      });
    }

    mapRef.current = map;
    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!mapRef.current || !center) return;
    mapRef.current.setView(center, zoom, { animate: true });
  }, [center?.[0], center?.[1], zoom]);

  useEffect(() => {
    if (!layerRef.current) return;
    layerRef.current.clearLayers();
    markers.forEach((m) => {
      if (m.lat == null || m.lng == null) return;
      const color = m.color || '#F2BF42';
      const border = m.border || '#111114';
      const marker = L.circleMarker([m.lat, m.lng], {
        radius: m.radius || 9,
        fillColor: color,
        color: border,
        weight: 2.5,
        opacity: 1,
        fillOpacity: 0.95,
      }).addTo(layerRef.current);
      if (m.label) {
        marker.bindPopup(`<div style="font-size:12px;font-weight:600;color:#111">${m.label}</div>`);
      }
    });
  }, [markers]);

  return (
    <div
      ref={containerRef}
      className={`w-full ${heightClass} rounded-3xl overflow-hidden border border-gray-200/80 shadow-card bg-gray-100`}
    />
  );
}
