import React, { useMemo, useState } from 'react';
import type { RouteItem } from '@/types';

interface IndiaRouteMapProps {
  routes: RouteItem[];
  selectedRouteCode?: string;
  onSelectRoute: (routeCode: string) => void;
}

// Geo projection tuned to India bounding box: Lon [67.5..97.5], Lat [7.5..35.5]
function projectPoint(lat: number, lon: number): { x: number; y: number } {
  const minLon = 67.5;
  const maxLon = 97.5;
  const minLat = 7.5;
  const maxLat = 35.5;
  const x = ((lon - minLon) / (maxLon - minLon)) * 460 + 20;
  const y = ((maxLat - lat) / (maxLat - minLat)) * 480 + 20;
  return { x, y };
}

export const IndiaRouteMap: React.FC<IndiaRouteMapProps> = ({
  routes,
  selectedRouteCode,
  onSelectRoute,
}) => {
  const [hoveredCode, setHoveredCode] = useState<string | null>(null);

  const airports = useMemo(() => {
    const map = new Map<string, { code: string; city: string; x: number; y: number }>();
    for (const r of routes) {
      for (const ap of [r.origin, r.destination]) {
        if (!map.has(ap.iata_code)) {
          const { x, y } = projectPoint(ap.latitude, ap.longitude);
          map.set(ap.iata_code, { code: ap.iata_code, city: ap.city, x, y });
        }
      }
    }
    return Array.from(map.values());
  }, [routes]);

  const activeRoute = routes.find((r) => r.route_code === (hoveredCode || selectedRouteCode));

  return (
    <div className="apix-card relative overflow-hidden p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h3 className="text-base font-bold text-[#101B35] dark:text-white">
            Domestic Aviation Corridor Network
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Click any corridor arc to inspect fare decomposition, volatility, and booking curves.
          </p>
        </div>
        {activeRoute && (
          <div className="rounded-xl border border-blue-200 bg-blue-50/70 px-3 py-1.5 text-xs dark:border-blue-800 dark:bg-blue-950/40">
            <span className="font-bold text-blue-700 dark:text-cyan-300">{activeRoute.route_code}</span>
            <span className="mx-1.5 text-slate-400">|</span>
            <span className="font-medium text-[#101B35] dark:text-slate-200">
              Idx {activeRoute.latest_index_inclusive?.toFixed(2) ?? '—'}
            </span>
            <span className="mx-1.5 text-slate-400">|</span>
            <span className="tabular-nums text-slate-600 dark:text-slate-300">
              ₹{activeRoute.avg_total_fare?.toLocaleString('en-IN') ?? '—'}
            </span>
          </div>
        )}
      </div>

      <div className="relative mx-auto max-w-[480px]">
        <svg viewBox="0 0 500 520" className="h-auto w-full select-none" role="img" aria-label="India Aviation Route Map">
          <defs>
            <radialGradient id="indiaGlow" cx="50%" cy="45%" r="55%">
              <stop offset="0%" stopColor="#2563EB" stopOpacity="0.14" />
              <stop offset="100%" stopColor="#06B6D4" stopOpacity="0.01" />
            </radialGradient>
            <linearGradient id="arcActive" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#2563EB" />
              <stop offset="100%" stopColor="#06B6D4" />
            </linearGradient>
          </defs>

          {/* Subtle stylized India silhouette polygon for spatial context */}
          <path
            d="M 162 42 L 205 32 L 235 66 L 265 110 L 315 142 L 388 158 L 440 144 L 462 178 L 415 215 L 368 205 L 352 248 L 325 278 L 285 328 L 245 385 L 222 448 L 204 494 L 184 468 L 160 402 L 138 338 L 118 282 L 84 242 L 62 214 L 94 185 L 98 148 L 128 112 L 146 72 Z"
            fill="url(#indiaGlow)"
            stroke="currentColor"
            className="text-slate-300 dark:text-slate-700"
            strokeWidth="1.5"
          />

          {/* Coordinate grid lines */}
          {[120, 220, 320, 420].map((y) => (
            <line
              key={y}
              x1="20"
              y1={y}
              x2="480"
              y2={y}
              stroke="currentColor"
              className="text-slate-200/50 dark:text-slate-800/60"
              strokeDasharray="3 5"
              strokeWidth="0.75"
            />
          ))}

          {/* Route arcs */}
          {routes.map((route) => {
            const p1 = projectPoint(route.origin.latitude, route.origin.longitude);
            const p2 = projectPoint(route.destination.latitude, route.destination.longitude);
            const mx = (p1.x + p2.x) / 2;
            const my = (p1.y + p2.y) / 2 - 22;
            const isSelected = route.route_code === selectedRouteCode;
            const isHovered = route.route_code === hoveredCode;
            const active = isSelected || isHovered;

            return (
              <g
                key={route.route_code}
                className="cursor-pointer"
                onClick={() => onSelectRoute(route.route_code)}
                onMouseEnter={() => setHoveredCode(route.route_code)}
                onMouseLeave={() => setHoveredCode(null)}
              >
                <path
                  d={`M ${p1.x} ${p1.y} Q ${mx} ${my} ${p2.x} ${p2.y}`}
                  fill="none"
                  stroke="transparent"
                  strokeWidth="14"
                />
                <path
                  d={`M ${p1.x} ${p1.y} Q ${mx} ${my} ${p2.x} ${p2.y}`}
                  fill="none"
                  stroke={active ? 'url(#arcActive)' : '#64748B'}
                  strokeOpacity={active ? 0.95 : 0.35}
                  strokeWidth={active ? 3 : Math.max(1.2, route.weight * 10)}
                  strokeDasharray={active ? undefined : '4 3'}
                />
              </g>
            );
          })}

          {/* Airport markers */}
          {airports.map((ap) => {
            const connectedSelected =
              activeRoute &&
              (activeRoute.origin.iata_code === ap.code || activeRoute.destination.iata_code === ap.code);

            return (
              <g key={ap.code} transform={`translate(${ap.x}, ${ap.y})`}>
                {connectedSelected && (
                  <circle r="11" fill="#06B6D4" fillOpacity="0.22" className="animate-ping" />
                )}
                <circle
                  r={connectedSelected ? 5.5 : 4}
                  fill={connectedSelected ? '#06B6D4' : '#2563EB'}
                  stroke="#FFFFFF"
                  strokeWidth="1.5"
                />
                <text
                  x="8"
                  y="3"
                  className="fill-[#101B35] text-[10px] font-bold dark:fill-slate-100"
                >
                  {ap.code}
                </text>
              </g>
            );
          })}
        </svg>
      </div>
    </div>
  );
};

