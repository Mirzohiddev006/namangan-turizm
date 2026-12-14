import { useMemo, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { Html, OrbitControls } from "@react-three/drei";
import * as THREE from "three";
import { useNavigate } from "react-router";
import { DATA, UN, fmt, shortName } from "@/shared/lib/data";
import { rgb, scaleColor } from "@/shared/lib/scale";
import { useTheme } from "@/shared/lib/stores";
import { useMapValues } from "./MapView";

const lons = DATA.geo.features.flatMap((f) => (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).flatMap((p) => p[0].map((c) => c[0])));
const lats = DATA.geo.features.flatMap((f) => (f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates).flatMap((p) => p[0].map((c) => c[1])));
const [minLon, maxLon, minLat, maxLat] = [Math.min(...lons), Math.max(...lons), Math.min(...lats), Math.max(...lats)];
const KX = Math.cos(((minLat + maxLat) / 2) * Math.PI / 180);
const SCALE = 100 / ((maxLon - minLon) * KX);
const proj = ([x, y]: number[]) => new THREE.Vector2((x - (minLon + maxLon) / 2) * KX * SCALE, (y - (minLat + maxLat) / 2) * SCALE);

const SHAPES = DATA.geo.features.map((f) => {
  const polys = f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates;
  const shapes = polys.map((rings) => {
    const s = new THREE.Shape(rings[0].map(proj));
    for (const hole of rings.slice(1)) s.holes.push(new THREE.Path(hole.map(proj)));
    return s;
  });
  return { slug: f.properties.slug, shapes };
});

function Block({ slug, shapes, h, color, onHover }: { slug: string; shapes: THREE.Shape[]; h: number; color: string; onHover: (s: string | null) => void }) {
  const navigate = useNavigate();
  const geo = useMemo(() => new THREE.ExtrudeGeometry(shapes, { depth: Math.max(h, 0.4), bevelEnabled: false }), [shapes, h]);
  return (
    <mesh geometry={geo} rotation={[-Math.PI / 2, 0, 0]} castShadow receiveShadow
      onPointerOver={(e) => { e.stopPropagation(); onHover(slug); document.body.style.cursor = "pointer"; }}
      onPointerOut={() => { onHover(null); document.body.style.cursor = ""; }}
      onClick={(e) => { e.stopPropagation(); navigate(`/tumanlar/${slug}`); }}>
      <meshStandardMaterial color={color} roughness={0.55} metalness={0.05} />
    </mesh>
  );
}

export default function Map3D({ height = 560 }: { height?: number }) {
  const { vals, max, m, year } = useMapValues();
  const dark = useTheme((s) => s.dark);
  const [hover, setHover] = useState<string | null>(null);
  const label = hover ? UN[hover] : null;
  return (
    <div style={{ height }} className="relative w-full overflow-hidden rounded-2xl bg-gradient-to-b from-surface-2 to-surface">
      <Canvas shadows camera={{ position: [0, 100, 112], fov: 38 }} dpr={[1, 2]}>
        <ambientLight intensity={dark ? 0.9 : 1.1} />
        <directionalLight position={[40, 80, 30]} intensity={dark ? 1.4 : 1.8} castShadow />
        <group>
          {SHAPES.map((s) => {
            const v = vals[s.slug];
            const t = v != null && max ? v / max : 0;
            return <Block key={s.slug + m.k + year} slug={s.slug} shapes={s.shapes} h={v == null ? 0 : Math.max(0.8, t * 26)} color={v == null ? (dark ? "#26332f" : "#cbd5d1") : rgb(scaleColor(t, dark))} onHover={setHover} />;
          })}
        </group>
        <OrbitControls enablePan={false} minDistance={55} maxDistance={220} maxPolarAngle={Math.PI / 2.15} />
        {label && (
          <Html position={[0, 34, 0]} center zIndexRange={[10, 0]} style={{ pointerEvents: "none" }}>
            <div className="glass whitespace-nowrap rounded-xl px-3 py-1.5 text-sm text-ink shadow-xl">
              <b>{shortName(label)}</b> · <span className="num">{vals[label.slug] == null ? "ma'lumot yo'q" : fmt(vals[label.slug])}</span>
            </div>
          </Html>
        )}
      </Canvas>
      <p className="pointer-events-none absolute bottom-3 left-4 text-xs text-mute">Aylantirish: sichqoncha · Balandlik = {m.l.toLowerCase()}, {year}</p>
    </div>
  );
}
