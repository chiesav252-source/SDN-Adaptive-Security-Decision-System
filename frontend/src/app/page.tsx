"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Activity,
  BarChart3,
  Cpu,
  Pause,
  Play,
  RotateCcw,
  Shield,
  SlidersHorizontal,
  StepForward,
  Zap,
} from "lucide-react";
import { CustomTopologyModal } from "@/components/CustomTopologyModal";
import { DSSPanel } from "@/components/DSSPanel";
import { EvaluationView } from "@/components/EvaluationView";
import { TelemetryCharts } from "@/components/TelemetryCharts";
import { TopologyGraph } from "@/components/TopologyGraph";
import type { EvaluationSummary, TelemetryPayload, TopologyPresetId } from "@/types/sdn";

function getApiBase(): string {
  if (process.env.NEXT_PUBLIC_API_URL) {
    return process.env.NEXT_PUBLIC_API_URL;
  }
  if (typeof window !== "undefined") {
    return `${window.location.protocol}//${window.location.hostname}:8000`;
  }
  return "http://127.0.0.1:8000";
}

function getWsUrl(): string {
  return getApiBase().replace(/^http/, "ws") + "/ws/telemetry";
}

const ATTACK_OPTIONS = [
  { id: "NORMAL", label: "Normal Traffic" },
  { id: "SYN_FLOOD", label: "TCP SYN Flood" },
  { id: "UDP_AMPLIFICATION", label: "UDP Amplification" },
  { id: "HTTP_FLOOD", label: "HTTP App Flood" },
  { id: "PORT_SCAN", label: "Port Scan" },
  { id: "BOTNET_LATERAL", label: "Botnet Lateral" },
  { id: "SLOWLORIS_STEALTH", label: "Slowloris Stealth" },
];

export default function DashboardPage() {
  const [data, setData] = useState<TelemetryPayload | null>(null);
  const [evaluation, setEvaluation] = useState<EvaluationSummary | null>(null);
  const [activeTab, setActiveTab] = useState<"live" | "evaluation">("live");
  const [wsConnected, setWsConnected] = useState(false);
  const [intensity, setIntensity] = useState(0.82);
  const [benignBurst, setBenignBurst] = useState(false);
  const [customModalOpen, setCustomModalOpen] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const wsRef = useRef<WebSocket | null>(null);

  const fetchState = useCallback(async () => {
    try {
      const res = await fetch(`${getApiBase()}/api/state`);
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const json: TelemetryPayload = await res.json();
      setData(json);
      setApiError(null);
    } catch {
      setApiError("Cannot connect to SDN FastAPI backend on port 8000.");
    }
  }, []);

  const fetchEvaluation = useCallback(async () => {
    try {
      const res = await fetch(`${getApiBase()}/api/evaluation`);
      if (res.ok) {
        const json: EvaluationSummary = await res.json();
        setEvaluation(json);
      }
    } catch {
      // Ignore until backend is up
    }
  }, []);

  useEffect(() => {
    fetchState();
    fetchEvaluation();

    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    const connect = () => {
      try {
        const ws = new WebSocket(getWsUrl());
        wsRef.current = ws;
        ws.onopen = () => {
          setWsConnected(true);
          setApiError(null);
        };
        ws.onmessage = (evt) => {
          try {
            const payload: TelemetryPayload = JSON.parse(evt.data);
            setData(payload);
          } catch {
            // ignore parse failure
          }
        };
        ws.onclose = () => {
          setWsConnected(false);
          reconnectTimer = setTimeout(connect, 2000);
        };
        ws.onerror = () => {
          ws.close();
        };
      } catch {
        setWsConnected(false);
      }
    };

    connect();
    return () => {
      if (reconnectTimer) clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, [fetchState, fetchEvaluation]);

  const sendControl = async (command: "start" | "pause" | "reset" | "step") => {
    const res = await fetch(`${getApiBase()}/api/simulation/control`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command }),
    });
    if (res.ok) setData(await res.json());
  };

  const triggerAttack = async (attackType: string, scenarioMode: "MANUAL" | "MIXED" = "MANUAL") => {
    const res = await fetch(`${getApiBase()}/api/simulation/attack`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        attack_type: attackType,
        intensity,
        benign_burst: benignBurst,
        scenario_mode: scenarioMode,
      }),
    });
    if (res.ok) setData(await res.json());
  };

  const updateConfig = async (patch: {
    agent?: "PPO" | "DQN" | "RULE_BASELINE" | "STATIC";
    decision_mode?: "AUTO_RL" | "HUMAN_IN_THE_LOOP";
    topology?: TopologyPresetId;
  }) => {
    const res = await fetch(`${getApiBase()}/api/simulation/config`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    });
    if (res.ok) setData(await res.json());
  };

  const handleDecision = async (approved: boolean, actionId?: number, note?: string) => {
    const res = await fetch(`${getApiBase()}/api/dss/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ approved, action_id: actionId, note: note || "" }),
    });
    if (res.ok) {
      const json = await res.json();
      if (json.state) setData(json.state);
    }
  };

  const applyCustomTopology = async (payload: {
    name: string;
    description: string;
    dist_labels: string[];
    edge_labels: string[];
    zone_labels: string[];
    link_capacity_mbps: number;
  }) => {
    const res = await fetch(`${getApiBase()}/api/simulation/custom-topology`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (res.ok) setData(await res.json());
  };

  return (
    <div className="min-h-screen bg-[#060b14] text-slate-100">
      {/* Top Header */}
      <header className="sticky top-0 z-20 border-b border-slate-800/80 bg-[#060b14]/90 backdrop-blur">
        <div className="mx-auto flex max-w-[1480px] flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-500/15 ring-1 ring-cyan-500/40">
              <Shield className="h-5 w-5 text-cyan-400" />
            </div>
            <div>
              <h1 className="text-sm font-bold tracking-tight text-slate-100 sm:text-base">
                Adaptive SDN Security DSS
              </h1>
              <p className="text-[11px] text-slate-400">
                Real-Time Network Analytics & Reinforcement Learning (PPO / Double DQN)
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Navigation Tabs */}
            <div className="flex rounded-lg border border-slate-800 bg-slate-900 p-0.5 text-xs">
              <button
                onClick={() => setActiveTab("live")}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium transition ${
                  activeTab === "live"
                    ? "bg-cyan-600 text-white"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <Activity className="h-3.5 w-3.5" /> Live SDN Operations
              </button>
              <button
                onClick={() => {
                  setActiveTab("evaluation");
                  fetchEvaluation();
                }}
                className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 font-medium transition ${
                  activeTab === "evaluation"
                    ? "bg-cyan-600 text-white"
                    : "text-slate-400 hover:text-slate-200"
                }`}
              >
                <BarChart3 className="h-3.5 w-3.5" /> RL Benchmarks
              </button>
            </div>

            {/* Connection Pill */}
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium ${
                wsConnected
                  ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                  : "border-rose-500/40 bg-rose-500/10 text-rose-300"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  wsConnected ? "animate-pulse bg-emerald-400" : "bg-rose-400"
                }`}
              />
              {wsConnected ? "Telemetry Live (1Hz)" : "Disconnected"}
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-[1480px] space-y-5 px-4 py-5 sm:px-6">
        {apiError && (
          <div className="rounded-lg border border-rose-500/40 bg-rose-950/40 px-4 py-3 text-xs text-rose-200">
            {apiError} Start the FastAPI server with{" "}
            <code className="rounded bg-slate-900 px-1.5 py-0.5 text-cyan-300">
              uvicorn app.api.main:app --reload
            </code>
            .
          </div>
        )}

        {activeTab === "evaluation" ? (
          <EvaluationView evaluation={evaluation} onRefresh={fetchEvaluation} />
        ) : data ? (
          <>
            {/* Control Strip */}
            <section className="grid grid-cols-1 gap-4 xl:grid-cols-12">
              {/* Simulation & Agent Controls */}
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/70 p-3.5 xl:col-span-6">
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    onClick={() => sendControl(data.simulation.running ? "pause" : "start")}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold text-white ${
                      data.simulation.running
                        ? "bg-amber-600 hover:bg-amber-500"
                        : "bg-emerald-600 hover:bg-emerald-500"
                    }`}
                  >
                    {data.simulation.running ? (
                      <>
                        <Pause className="h-3.5 w-3.5" /> Pause
                      </>
                    ) : (
                      <>
                        <Play className="h-3.5 w-3.5" /> Resume
                      </>
                    )}
                  </button>
                  <button
                    onClick={() => sendControl("step")}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
                  >
                    <StepForward className="h-3.5 w-3.5" /> Step
                  </button>
                  <button
                    onClick={() => sendControl("reset")}
                    className="inline-flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
                  >
                    <RotateCcw className="h-3.5 w-3.5" /> Reset
                  </button>
                  <span className="ml-1 font-mono text-xs text-slate-400">
                    Tick #{data.simulation.step}
                  </span>
                </div>

                <div className="flex flex-wrap items-center gap-2">
                  <label className="text-[11px] font-medium text-slate-400">Policy:</label>
                  <select
                    value={data.dss.agent}
                    onChange={(e) =>
                      updateConfig({
                        agent: e.target.value as "PPO" | "DQN" | "RULE_BASELINE" | "STATIC",
                      })
                    }
                    className="rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs font-semibold text-cyan-300"
                  >
                    <option value="PPO">PPO Agent</option>
                    <option value="DQN">Double DQN Agent</option>
                    <option value="RULE_BASELINE">Threshold IDS (Baseline)</option>
                    <option value="STATIC">No Mitigation (Static)</option>
                  </select>

                  <select
                    value={data.dss.decision_mode}
                    onChange={(e) =>
                      updateConfig({
                        decision_mode: e.target.value as "AUTO_RL" | "HUMAN_IN_THE_LOOP",
                      })
                    }
                    className="rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs font-semibold text-amber-300"
                  >
                    <option value="AUTO_RL">Mode: Auto-RL Enforce</option>
                    <option value="HUMAN_IN_THE_LOOP">Mode: Human-in-the-Loop</option>
                  </select>

                  <select
                    value={data.simulation.topology_id || data.topology.id || "ENTERPRISE_3TIER"}
                    onChange={(e) => {
                      const val = e.target.value as TopologyPresetId;
                      if (val === "CUSTOM_TOPOLOGY") {
                        setCustomModalOpen(true);
                      } else {
                        updateConfig({ topology: val });
                      }
                    }}
                    className="rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1 text-xs font-semibold text-emerald-300"
                  >
                    {(data.simulation.available_topologies || [
                      { id: "ENTERPRISE_3TIER", name: "General 3-Tier Enterprise" },
                      { id: "DATA_CENTER_SPINE_LEAF", name: "Data Center Spine-Leaf" },
                      { id: "ISP_BACKBONE_WAN", name: "ISP / Multi-Region WAN" },
                      { id: "IOT_INDUSTRIAL_EDGE", name: "Industrial / IoT Edge" },
                      { id: "CAMPUS_NETWORK", name: "University / Campus Topology" },
                    ]).map((t) => (
                      <option key={t.id} value={t.id}>
                        Testbed: {t.name}
                      </option>
                    ))}
                    {data.topology.id === "CUSTOM_TOPOLOGY" && (
                      <option value="CUSTOM_TOPOLOGY">
                        Custom: {data.topology.name}
                      </option>
                    )}
                  </select>

                  <button
                    onClick={() => setCustomModalOpen(true)}
                    className="inline-flex items-center gap-1 rounded-md border border-emerald-500/40 bg-emerald-950/40 px-2.5 py-1 text-xs font-semibold text-emerald-300 hover:bg-emerald-900/50"
                    title="Customize topology labels for any University Campus"
                  >
                    <SlidersHorizontal className="h-3.5 w-3.5" /> Customize Campus
                  </button>
                </div>
              </div>

              {/* Attack Injection Panel */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5 xl:col-span-6">
                <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-300">
                    <Zap className="h-3.5 w-3.5 text-rose-400" /> Attack Scenario Injector
                  </div>
                  <div className="flex items-center gap-3 text-[11px]">
                    <label className="flex items-center gap-1.5 text-slate-300">
                      <input
                        type="checkbox"
                        checked={benignBurst}
                        onChange={(e) => setBenignBurst(e.target.checked)}
                        className="rounded border-slate-700 bg-slate-900"
                      />
                      Benign Flash Crowd
                    </label>
                    <label className="flex items-center gap-1.5 text-slate-300">
                      Intensity {Math.round(intensity * 100)}%
                      <input
                        type="range"
                        min={0.25}
                        max={1.0}
                        step={0.05}
                        value={intensity}
                        onChange={(e) => setIntensity(parseFloat(e.target.value))}
                        className="w-20 accent-rose-500"
                      />
                    </label>
                  </div>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {ATTACK_OPTIONS.map((opt) => {
                    const active =
                      data.simulation.scenario_mode === "MANUAL" &&
                      data.simulation.active_attack === opt.id;
                    return (
                      <button
                        key={opt.id}
                        onClick={() => triggerAttack(opt.id, "MANUAL")}
                        className={`rounded-md border px-2.5 py-1 text-[11px] font-medium transition ${
                          active
                            ? opt.id === "NORMAL"
                              ? "border-emerald-500/60 bg-emerald-500/20 text-emerald-200"
                              : "border-rose-500/60 bg-rose-500/20 text-rose-200"
                            : "border-slate-700 bg-slate-800/80 text-slate-300 hover:bg-slate-800"
                        }`}
                      >
                        {opt.label}
                      </button>
                    );
                  })}
                  <button
                    onClick={() => triggerAttack("NORMAL", "MIXED")}
                    className={`rounded-md border px-2.5 py-1 text-[11px] font-medium transition ${
                      data.simulation.scenario_mode === "MIXED"
                        ? "border-violet-500/60 bg-violet-500/20 text-violet-200"
                        : "border-slate-700 bg-slate-800/80 text-slate-300 hover:bg-slate-800"
                    }`}
                  >
                    Auto Mixed Schedule
                  </button>
                </div>
              </div>
            </section>

            {/* KPI Cards */}
            <section className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
              {[
                {
                  label: "Anomaly Score",
                  value: data.analytics.anomaly_score.toFixed(2),
                  sub: `Z=${data.analytics.ewma_zscore.toFixed(2)} | ${data.analytics.suspected_vector}`,
                  color:
                    data.analytics.anomaly_score >= 0.55
                      ? "text-rose-400"
                      : data.analytics.anomaly_score >= 0.35
                      ? "text-amber-300"
                      : "text-emerald-400",
                },
                {
                  label: "Attack Mitigation",
                  value: `${data.metrics.mitigation_rate.toFixed(1)}%`,
                  sub: `Dropped ${Math.round(data.metrics.dropped_attack_pps)} pps`,
                  color: "text-cyan-300",
                },
                {
                  label: "Benign SLA Delivery",
                  value: `${data.metrics.benign_survival_rate.toFixed(1)}%`,
                  sub: `FP Drop ${data.metrics.false_positive_rate.toFixed(1)}%`,
                  color: data.metrics.benign_survival_rate >= 94 ? "text-emerald-400" : "text-amber-300",
                },
                {
                  label: "Avg Latency",
                  value: `${data.metrics.latency_ms.toFixed(1)} ms`,
                  sub: `Throughput ${data.metrics.throughput_mbps.toFixed(1)} Mbps`,
                  color: data.metrics.latency_ms <= 22 ? "text-sky-300" : "text-orange-400",
                },
                {
                  label: "TCAM Occupancy",
                  value: `${data.metrics.tcam_ratio.toFixed(1)}%`,
                  sub: `${data.analytics.active_flows} active flows`,
                  color: data.metrics.tcam_ratio > 75 ? "text-orange-400" : "text-slate-200",
                },
                {
                  label: "Step RL Reward",
                  value: data.metrics.reward.toFixed(2),
                  sub: `Cumulative: ${data.simulation.cumulative_reward.toFixed(1)}`,
                  color: data.metrics.reward >= 1.0 ? "text-emerald-400" : "text-amber-300",
                },
              ].map((kpi) => (
                <div
                  key={kpi.label}
                  className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5"
                >
                  <div className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
                    {kpi.label}
                  </div>
                  <div className={`mt-1 font-mono text-2xl font-bold ${kpi.color}`}>
                    {kpi.value}
                  </div>
                  <div className="mt-1 truncate text-[11px] text-slate-400">{kpi.sub}</div>
                </div>
              ))}
            </section>

            {/* Telemetry Charts */}
            <TelemetryCharts history={data.history} />

            {/* Topology + DSS Panel */}
            <section className="grid grid-cols-1 gap-5 xl:grid-cols-12">
              <div className="space-y-5 xl:col-span-7">
                <TopologyGraph
                  topologyName={data.topology.name}
                  topologyDescription={data.topology.description}
                  tierLabels={data.topology.tier_labels}
                  nodes={data.topology.nodes}
                  links={data.topology.links}
                  activeAttack={data.simulation.active_attack}
                  enforcedLabel={data.dss.enforced_label}
                />

                {/* Analytics Feature Summary + Audit Log */}
                <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
                  <div className="mb-3 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <Cpu className="h-4 w-4 text-violet-400" />
                      <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-200">
                        Real-Time Analytics & Mitigation Audit Ledger
                      </h2>
                    </div>
                    <span className="font-mono text-[11px] text-slate-400">
                      SYN/ACK={data.analytics.syn_ack_ratio.toFixed(2)} | AvgPkt=
                      {data.analytics.avg_packet_size}B | Dur={data.analytics.avg_flow_duration}s
                    </span>
                  </div>

                  <div className="max-h-52 space-y-2 overflow-y-auto pr-1">
                    {data.dss.audit_log.map((entry, idx) => (
                      <div
                        key={`${entry.timestamp}-${idx}`}
                        className="rounded-lg border border-slate-800/80 bg-[#070d19] px-3 py-2 text-xs"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-semibold text-cyan-300">
                            {entry.action_label}{" "}
                            <span className="ml-1 rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                              {entry.event_type}
                            </span>
                          </span>
                          <span className="font-mono text-[10px] text-slate-500">
                            {entry.step ? `Step #${entry.step} • ` : ""}
                            {new Date(entry.timestamp).toLocaleTimeString()}
                          </span>
                        </div>
                        <p className="mt-1 text-[11px] text-slate-400">{entry.note}</p>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="xl:col-span-5">
                <DSSPanel
                  dss={data.dss}
                  analytics={data.analytics}
                  onDecision={handleDecision}
                />
              </div>
            </section>
          </>
        ) : (
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-10 text-center text-sm text-slate-400">
            Waiting for SDN simulation telemetry...
          </div>
        )}
      </main>

      <CustomTopologyModal
        open={customModalOpen}
        onClose={() => setCustomModalOpen(false)}
        onApply={applyCustomTopology}
      />
    </div>
  );
}
