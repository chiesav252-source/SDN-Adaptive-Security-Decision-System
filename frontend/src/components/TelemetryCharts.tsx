"use client";

import React from "react";
import type { HistoryPoint } from "@/types/sdn";

interface Props {
  history: HistoryPoint[];
}

function buildPolyline(
  points: number[],
  width: number,
  height: number,
  maxVal: number,
  minVal = 0
): string {
  if (points.length === 0) return "";
  const span = Math.max(1e-6, maxVal - minVal);
  return points
    .map((v, idx) => {
      const x = points.length === 1 ? width / 2 : (idx / (points.length - 1)) * width;
      const y = height - ((Math.min(maxVal, Math.max(minVal, v)) - minVal) / span) * (height - 14) - 7;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

export function TelemetryCharts({ history }: Props) {
  const width = 460;
  const height = 145;

  const benignPps = history.map((h) => h.benign_pps);
  const attackPps = history.map((h) => h.attack_pps);
  const maxPps = Math.max(5000, ...benignPps, ...attackPps) * 1.1;

  const anomalySeries = history.map((h) => h.anomaly_score * 100);
  const srcEntSeries = history.map((h) => (h.src_ip_entropy / 8.0) * 100);
  const dstEntSeries = history.map((h) => (h.dst_port_entropy / 7.5) * 100);

  const survivalSeries = history.map((h) => h.benign_survival_rate);
  const mitigationSeries = history.map((h) => h.mitigation_rate);
  const latencySeries = history.map((h) => h.latency_ms);
  const maxLat = Math.max(40, ...latencySeries) * 1.15;

  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
      {/* Chart 1: Traffic Volume */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Ingress Traffic (pps)
          </h3>
          <div className="flex items-center gap-3 text-[11px]">
            <span className="text-sky-400">● Benign</span>
            <span className="text-rose-400">● Attack</span>
          </div>
        </div>
        <svg viewBox={`0 0 ${width} ${height}`} className="h-36 w-full rounded-lg bg-[#070d19]">
          {[0.25, 0.5, 0.75].map((f) => (
            <line
              key={f}
              x1={0}
              y1={height * f}
              x2={width}
              y2={height * f}
              stroke="#1e293b"
              strokeDasharray="3 4"
            />
          ))}
          {history.length > 1 && (
            <>
              <polyline
                fill="none"
                stroke="#38bdf8"
                strokeWidth="2.2"
                points={buildPolyline(benignPps, width, height, maxPps)}
              />
              <polyline
                fill="none"
                stroke="#fb7185"
                strokeWidth="2.2"
                points={buildPolyline(attackPps, width, height, maxPps)}
              />
            </>
          )}
        </svg>
        <div className="mt-2 flex justify-between text-[11px] text-slate-400">
          <span>Latest Benign: {benignPps.at(-1)?.toLocaleString() ?? 0} pps</span>
          <span>Latest Attack: {attackPps.at(-1)?.toLocaleString() ?? 0} pps</span>
        </div>
      </div>

      {/* Chart 2: Real-time Analytics (Entropy + Anomaly) */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Analytics & Shannon Entropy (%)
          </h3>
          <div className="flex items-center gap-2.5 text-[11px]">
            <span className="text-amber-400">● Anomaly</span>
            <span className="text-violet-400">● SrcIP H</span>
            <span className="text-cyan-400">● Port H</span>
          </div>
        </div>
        <svg viewBox={`0 0 ${width} ${height}`} className="h-36 w-full rounded-lg bg-[#070d19]">
          {[0.25, 0.5, 0.75].map((f) => (
            <line
              key={f}
              x1={0}
              y1={height * f}
              x2={width}
              y2={height * f}
              stroke="#1e293b"
              strokeDasharray="3 4"
            />
          ))}
          {history.length > 1 && (
            <>
              <polyline
                fill="none"
                stroke="#a78bfa"
                strokeWidth="1.8"
                points={buildPolyline(srcEntSeries, width, height, 100)}
              />
              <polyline
                fill="none"
                stroke="#22d3ee"
                strokeWidth="1.8"
                points={buildPolyline(dstEntSeries, width, height, 100)}
              />
              <polyline
                fill="none"
                stroke="#fbbf24"
                strokeWidth="2.4"
                points={buildPolyline(anomalySeries, width, height, 100)}
              />
            </>
          )}
        </svg>
        <div className="mt-2 flex justify-between text-[11px] text-slate-400">
          <span>Anomaly Score: {(history.at(-1)?.anomaly_score ?? 0).toFixed(2)}</span>
          <span>Src H: {(history.at(-1)?.src_ip_entropy ?? 0).toFixed(2)} bits</span>
        </div>
      </div>

      {/* Chart 3: QoS & Mitigation */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
        <div className="mb-2 flex items-center justify-between">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-300">
            Mitigation & Service SLA
          </h3>
          <div className="flex items-center gap-2.5 text-[11px]">
            <span className="text-emerald-400">● Benign SLA%</span>
            <span className="text-teal-300">● Mitigated%</span>
            <span className="text-orange-400">● Latency</span>
          </div>
        </div>
        <svg viewBox={`0 0 ${width} ${height}`} className="h-36 w-full rounded-lg bg-[#070d19]">
          {[0.25, 0.5, 0.75].map((f) => (
            <line
              key={f}
              x1={0}
              y1={height * f}
              x2={width}
              y2={height * f}
              stroke="#1e293b"
              strokeDasharray="3 4"
            />
          ))}
          {history.length > 1 && (
            <>
              <polyline
                fill="none"
                stroke="#34d399"
                strokeWidth="2.2"
                points={buildPolyline(survivalSeries, width, height, 100)}
              />
              <polyline
                fill="none"
                stroke="#5eead4"
                strokeWidth="1.8"
                strokeDasharray="4 2"
                points={buildPolyline(mitigationSeries, width, height, 100)}
              />
              <polyline
                fill="none"
                stroke="#fb923c"
                strokeWidth="1.8"
                points={buildPolyline(latencySeries, width, height, maxLat)}
              />
            </>
          )}
        </svg>
        <div className="mt-2 flex justify-between text-[11px] text-slate-400">
          <span>Benign SLA: {(history.at(-1)?.benign_survival_rate ?? 100).toFixed(1)}%</span>
          <span>Latency: {(history.at(-1)?.latency_ms ?? 10).toFixed(1)} ms</span>
        </div>
      </div>
    </div>
  );
}
