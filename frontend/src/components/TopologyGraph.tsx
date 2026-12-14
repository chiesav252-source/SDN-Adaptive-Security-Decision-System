"use client";

import React from "react";
import type { SDNLink, SDNNode } from "@/types/sdn";

interface Props {
  topologyName?: string;
  topologyDescription?: string;
  tierLabels?: string[];
  nodes: SDNNode[];
  links: SDNLink[];
  activeAttack: string;
  enforcedLabel: string;
}

const NODE_COLORS: Record<SDNNode["status"], { fill: string; stroke: string; text: string }> = {
  healthy: { fill: "#0f292e", stroke: "#14b8a6", text: "#99f6e4" },
  elevated: { fill: "#2e240b", stroke: "#f59e0b", text: "#fde68a" },
  congested: { fill: "#331a0d", stroke: "#f97316", text: "#fed7aa" },
  compromised: { fill: "#3b0c16", stroke: "#f43f5e", text: "#fecdd3" },
  isolated: { fill: "#1e1b4b", stroke: "#818cf8", text: "#c7d2fe" },
};

const LINK_COLORS: Record<SDNLink["status"], string> = {
  active: "#334155",
  congested: "#f97316",
  throttled: "#a855f7",
  rerouted: "#06b6d4",
};

export function TopologyGraph({
  topologyName,
  topologyDescription,
  tierLabels,
  nodes,
  links,
  activeAttack,
  enforcedLabel,
}: Props) {
  const nodeMap = new Map(nodes.map((n) => [n.id, n]));
  const labels = tierLabels && tierLabels.length === 4
    ? tierLabels
    : ["CORE LAYER", "AGGREGATION", "EDGE SWITCHES", "HOSTS & GATEWAYS"];

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 shadow-lg">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
            SDN Data Plane Testbed{topologyName ? `: ${topologyName}` : ""}
          </h2>
          <p className="text-xs text-slate-400">
            {topologyDescription || "Live switch TCAM occupancy, link saturation, and adaptive path steering"}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-300">
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-teal-400" /> Healthy
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-amber-400" /> Elevated
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-rose-500" /> Compromised
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-cyan-400" /> Clean Reroute
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-purple-400" /> Throttled/Isolated
          </span>
        </div>
      </div>

      <div className="relative overflow-hidden rounded-lg border border-slate-800/80 bg-[#070d19]">
        <svg viewBox="0 0 900 475" className="h-[320px] w-full select-none">
          {/* Tier subtle guides */}
          {[
            { y: 70, label: labels[0] },
            { y: 185, label: labels[1] },
            { y: 305, label: labels[2] },
            { y: 420, label: labels[3] },
          ].map((tier) => (
            <g key={tier.label}>
              <line
                x1={25}
                y1={tier.y}
                x2={875}
                y2={tier.y}
                stroke="#1e293b"
                strokeDasharray="4 6"
                strokeWidth={1}
              />
              <text x={14} y={tier.y - 26} fill="#475569" fontSize="9" fontWeight="600">
                {tier.label}
              </text>
            </g>
          ))}

          {/* Links */}
          {links.map((link) => {
            const src = nodeMap.get(link.source);
            const dst = nodeMap.get(link.target);
            if (!src || !dst) return null;
            const color = LINK_COLORS[link.status] || "#334155";
            const strokeW = Math.max(1.6, Math.min(5.5, 1.5 + link.utilization * 3.5));
            const midX = (src.x + dst.x) / 2;
            const midY = (src.y + dst.y) / 2;
            return (
              <g key={link.id}>
                <line
                  x1={src.x}
                  y1={src.y}
                  x2={dst.x}
                  y2={dst.y}
                  stroke={color}
                  strokeWidth={strokeW}
                  strokeDasharray={link.is_backup && link.status !== "rerouted" ? "5 4" : undefined}
                  opacity={link.status === "active" && link.is_backup ? 0.55 : 0.92}
                />
                {link.utilization > 0.35 && (
                  <g transform={`translate(${midX}, ${midY})`}>
                    <rect
                      x={-16}
                      y={-8}
                      width={32}
                      height={15}
                      rx={4}
                      fill="#0f172a"
                      stroke={color}
                      strokeWidth={0.8}
                    />
                    <text
                      textAnchor="middle"
                      y={3}
                      fill="#e2e8f0"
                      fontSize="8.5"
                      fontWeight="600"
                    >
                      {Math.round(link.utilization * 100)}%
                    </text>
                  </g>
                )}
              </g>
            );
          })}

          {/* Nodes */}
          {nodes.map((node) => {
            const style = NODE_COLORS[node.status] || NODE_COLORS.healthy;
            const isSwitch = node.role === "core" || node.role === "aggregation" || node.role === "edge";
            const tcamPct = Math.round((node.tcam_used / Math.max(1, node.tcam_capacity)) * 100);
            return (
              <g key={node.id} transform={`translate(${node.x}, ${node.y})`}>
                {isSwitch ? (
                  <rect
                    x={-54}
                    y={-21}
                    width={108}
                    height={42}
                    rx={8}
                    fill={style.fill}
                    stroke={style.stroke}
                    strokeWidth={1.8}
                  />
                ) : (
                  <rect
                    x={-52}
                    y={-18}
                    width={104}
                    height={36}
                    rx={16}
                    fill={style.fill}
                    stroke={style.stroke}
                    strokeWidth={1.6}
                  />
                )}
                <text
                  textAnchor="middle"
                  y={isSwitch ? -4 : 1}
                  fill={style.text}
                  fontSize="10"
                  fontWeight="700"
                >
                  {node.label}
                </text>
                <text textAnchor="middle" y={isSwitch ? 11 : 13} fill="#94a3b8" fontSize="8.5">
                  {isSwitch ? `TCAM ${tcamPct}% | CPU ${Math.round(node.cpu_load * 100)}%` : node.status.toUpperCase()}
                </text>
              </g>
            );
          })}
        </svg>

        <div className="flex flex-wrap items-center justify-between border-t border-slate-800/80 bg-slate-950/60 px-3 py-1.5 text-xs">
          <span className="text-slate-400">
            Active Threat:{" "}
            <strong className={activeAttack === "NORMAL" ? "text-emerald-400" : "text-rose-400"}>
              {activeAttack.replaceAll("_", " ")}
            </strong>
          </span>
          <span className="text-slate-400">
            Enforced OpenFlow Policy:{" "}
            <strong className="text-cyan-300">{enforcedLabel}</strong>
          </span>
        </div>
      </div>
    </div>
  );
}
