// Peta dunia SVG (Natural Earth 110m via world-atlas) dengan kamera yang bisa dianimasikan.
// Negara bisa disorot, ditambah pin lokasi dan busur (arc) antar-titik.

import { geoNaturalEarth1, geoPath, type GeoPermissibleObjects } from "d3-geo";
import React, { useMemo } from "react";
import { feature } from "topojson-client";
import type { GeometryCollection, Topology } from "topojson-specification";
import world from "world-atlas/countries-110m.json";

const topo = world as unknown as Topology<{ countries: GeometryCollection<{ name: string }> }>;
const countries = feature(topo, topo.objects.countries).features;

export type LonLat = [number, number];

export const PLACES: Record<string, LonLat> = {
  usa: [-98, 39],
  washington: [-77.04, 38.9],
  china: [104, 34],
  beijing: [116.4, 39.9],
  singapore: [103.82, 1.35],
  japan: [139.7, 35.7],
  europe: [10, 50],
};

export type Arc = { from: LonLat; to: LonLat; progress: number; color: string; width?: number; lift?: number };
export type Pin = { at: LonLat; color: string; pulse: number; size?: number };

export const WorldMap: React.FC<{
  width: number;
  height: number;
  /** Rotasi bujur (derajat). -150 = Pasifik di tengah, China kiri & AS kanan. */
  rotate: number;
  /** Titik pusat kamera [lon, lat] dan zoom (1 = seluruh dunia). */
  center: LonLat;
  zoom: number;
  highlight: Record<string, string>; // id negara ISO numerik → warna
  arcs?: Arc[];
  pins?: Pin[];
  land?: string;
  stroke?: string;
}> = ({ width, height, rotate, center, zoom, highlight, arcs = [], pins = [], land = "#1B2742", stroke = "#2C3B5E" }) => {
  const projection = useMemo(() => {
    const p = geoNaturalEarth1().rotate([rotate, 0]).fitSize([width, height], { type: "Sphere" } as GeoPermissibleObjects);
    const base = p.scale();
    p.scale(base * zoom);
    // geser supaya `center` berada di tengah kanvas
    const [cx, cy] = p(center) ?? [width / 2, height / 2];
    const [tx, ty] = p.translate();
    p.translate([tx + width / 2 - cx, ty + height / 2 - cy]);
    return p;
  }, [width, height, rotate, center, zoom]);

  const path = geoPath(projection);

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ overflow: "visible" }}>
      {countries.map((c) => {
        const id = String(c.id);
        const fill = highlight[id] ?? land;
        return <path key={id + (c.properties?.name ?? "")} d={path(c) ?? undefined} fill={fill} stroke={stroke} strokeWidth={0.8} />;
      })}
      {arcs.map((a, i) => {
        const p0 = projection(a.from);
        const p1 = projection(a.to);
        if (!p0 || !p1) return null;
        const mx = (p0[0] + p1[0]) / 2;
        const my = (p0[1] + p1[1]) / 2 - (a.lift ?? 160);
        const d = `M ${p0[0]} ${p0[1]} Q ${mx} ${my} ${p1[0]} ${p1[1]}`;
        const len = 2000;
        return (
          <g key={i}>
            <path d={d} fill="none" stroke={a.color} strokeOpacity={0.25} strokeWidth={(a.width ?? 6) * 2.4} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - a.progress)} />
            <path d={d} fill="none" stroke={a.color} strokeWidth={a.width ?? 6} strokeLinecap="round" strokeDasharray={len} strokeDashoffset={len * (1 - a.progress)} />
          </g>
        );
      })}
      {pins.map((pin, i) => {
        const p = projection(pin.at);
        if (!p) return null;
        const r = pin.size ?? 14;
        return (
          <g key={i} transform={`translate(${p[0]} ${p[1]})`}>
            <circle r={r + pin.pulse * 46} fill="none" stroke={pin.color} strokeWidth={4} opacity={1 - pin.pulse} />
            <circle r={r} fill={pin.color} stroke="#fff" strokeWidth={4} />
          </g>
        );
      })}
    </svg>
  );
};

/** Posisi layar sebuah titik dengan kamera yang sama (untuk menaruh avatar/bendera di atas peta). */
export const projectPoint = (width: number, height: number, rotate: number, center: LonLat, zoom: number, at: LonLat): [number, number] => {
  const p = geoNaturalEarth1().rotate([rotate, 0]).fitSize([width, height], { type: "Sphere" } as GeoPermissibleObjects);
  p.scale(p.scale() * zoom);
  const [cx, cy] = p(center) ?? [width / 2, height / 2];
  const [tx, ty] = p.translate();
  p.translate([tx + width / 2 - cx, ty + height / 2 - cy]);
  return p(at) ?? [0, 0];
};
