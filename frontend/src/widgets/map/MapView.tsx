import { useEffect, useMemo } from "react";
import { CircleMarker, GeoJSON, MapContainer, TileLayer, Tooltip, useMap } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useNavigate } from "react-router";
import { DATA, UN, fmt, get, shortName, METRICS } from "@/shared/lib/data";
import { rgb, scaleColor } from "@/shared/lib/scale";
import { useMapState, useTheme } from "@/shared/lib/stores";

export function useMapValues() {
  const { metric, year } = useMapState();
  const m = METRICS[metric];
  return useMemo(() => {
    const vals: Record<string, number | null> = {};
    let max = 0;
    for (const u of DATA.units) {
      const r = get(u.slug, year, m.k, m.c);
      vals[u.slug] = r?.v ?? null;
      if (r?.v != null) max = Math.max(max, r.v);
    }
    return { vals, max, m, year };
  }, [m, year]);
}

const bounds = L.geoJSON(DATA.regionGeo as unknown as GeoJSON.FeatureCollection).getBounds();

function Fit() {
  const map = useMap();
  useEffect(() => { map.fitBounds(bounds, { padding: [10, 10] }); }, [map]);
  return null;
}

export function MapView({ height = 560, interactive = true }: { height?: number | string; interactive?: boolean }) {
  const { vals, max, m, year } = useMapValues();
  const markers = useMapState((s) => s.markers);
  const dark = useTheme((s) => s.dark);
  const navigate = useNavigate();
  const pts = useMemo(() => DATA.places.filter((p) => p.lat != null && p.lng != null), []);

  return (
    <MapContainer bounds={bounds} scrollWheelZoom={interactive} dragging={interactive} zoomControl={interactive}
      style={{ height }} className="w-full rounded-2xl" attributionControl>
      <Fit />
      <TileLayer attribution='© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors' url="https://tile.openstreetmap.org/{z}/{x}/{y}.png" maxZoom={18} />
      <GeoJSON
        key={`${m.k}-${year}-${dark}`}
        data={DATA.geo as unknown as GeoJSON.FeatureCollection}
        style={(f) => {
          const v = vals[f!.properties.slug];
          return {
            color: dark ? "#07120f" : "#ffffff", weight: 1.5, fillOpacity: 0.78,
            fillColor: v == null ? (dark ? "#26332f" : "#cbd5d1") : rgb(scaleColor(max ? v / max : 0, dark)),
            dashArray: v == null ? "4 4" : undefined,
          };
        }}
        onEachFeature={(f, layer) => {
          const slug: string = f.properties.slug;
          const u = UN[slug];
          const v = vals[slug];
          layer.bindTooltip(
            `<strong>${u.name}</strong><br/>${m.l}, ${year}: <b>${v == null ? "ma'lumot yo'q" : fmt(v)}</b>`,
            { sticky: true, className: "nt" },
          );
          layer.on({
            mouseover: (e) => (e.target as L.Path).setStyle({ weight: 3, fillOpacity: 0.95 }),
            mouseout: (e) => (e.target as L.Path).setStyle({ weight: 1.5, fillOpacity: 0.78 }),
            click: () => navigate(`/tumanlar/${slug}`),
          });
        }}
      />
      {markers && pts.map((p) => (
        <CircleMarker key={p.id} center={[p.lat!, p.lng!]} radius={7}
          pathOptions={{ color: "#fff", weight: 2, fillColor: "#f59e0b", fillOpacity: 1 }}
          eventHandlers={{ click: () => navigate(`/joylar?q=${encodeURIComponent(p.name)}`) }}>
          <Tooltip className="nt">{p.name}{p.d ? ` · ${shortName(UN[p.d])}` : ""}</Tooltip>
        </CircleMarker>
      ))}
    </MapContainer>
  );
}
