"use client";

import React from "react";
import { AlertTriangle, CheckCircle2, ShieldAlert, ShieldCheck, Terminal } from "lucide-react";
import type { TelemetryPayload } from "@/types/sdn";

interface Props {
  dss: TelemetryPayload["dss"];
  analytics: TelemetryPayload["analytics"];
  onDecision: (approved: boolean, actionId?: number, note?: string) => void;
}

const RISK_BADGE: Record<string, string> = {
  LOW: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30",
  MEDIUM: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  HIGH: "bg-orange-500/15 text-orange-300 border-orange-500/30",
  CRITICAL: "bg-rose-500/15 text-rose-300 border-rose-500/30",
};

export function DSSPanel({ dss, analytics, onDecision }: Props) {
  const pending = dss.pending_recommendation;

  return (
    <div className="flex flex-col gap-4 rounded-xl border border-slate-800 bg-slate-900/70 p-4 shadow-lg">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
              Intelligent Decision Support (DSS)
            </h2>
          </div>
          <p className="mt-0.5 text-xs text-slate-400">
            Explainable RL policy attribution, action confidence & OpenFlow rule synthesis
          </p>
        </div>
        <span
          className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${
            RISK_BADGE[dss.risk_level] || RISK_BADGE.LOW
          }`}
        >
          {dss.risk_level} RISK • {Math.round(dss.confidence * 100)}% CONF
        </span>
      </div>

      {/* Human-in-the-loop Pending Approval Banner */}
      {pending && (
        <div className="rounded-lg border border-amber-500/50 bg-amber-950/35 p-3">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-400" />
            <div className="flex-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase tracking-wide text-amber-300">
                  Human-in-the-Loop Approval Required
                </span>
                <span className="text-[11px] text-amber-200/80">
                  Vector: {pending.suspected_vector} (Anomaly {pending.anomaly_score.toFixed(2)})
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-200">
                <strong>{pending.agent}</strong> proposes{" "}
                <span className="font-semibold text-amber-300">{pending.action_label}</span>.{" "}
                {pending.top_offenders.length > 0 && (
                  <>Top offending sources: {pending.top_offenders.join(", ")}.</>
                )}
              </p>
              <div className="mt-2.5 flex flex-wrap gap-2">
                <button
                  onClick={() => onDecision(true, pending.recommended_action)}
                  className="inline-flex items-center gap-1.5 rounded-md bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Approve {pending.action_label}
                </button>
                <button
                  onClick={() => onDecision(false, 3, "Operator overrode to Clean Path Reroute")}
                  className="rounded-md border border-cyan-500/40 bg-cyan-950/50 px-2.5 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-900/60"
                >
                  Override: Reroute Clean Path
                </button>
                <button
                  onClick={() => onDecision(false, 2, "Operator overrode to Strict Rate-Limit")}
                  className="rounded-md border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
                >
                  Override: Rate-Limit 25%
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Rationale & OpenFlow Rule */}
      <div className="rounded-lg border border-slate-800 bg-[#070d19] p-3">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
          <span className="text-slate-400">
            Enforced Action:{" "}
            <strong className="text-cyan-300">{dss.enforced_label}</strong>
          </span>
          <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] font-medium text-slate-300">
            {dss.status.replaceAll("_", " ")}
          </span>
        </div>
        <p className="mt-2 text-xs leading-relaxed text-slate-300">{dss.rationale}</p>
        <div className="mt-2.5 flex items-center gap-2 rounded border border-slate-800/90 bg-slate-950 px-2.5 py-1.5 font-mono text-[11px] text-emerald-300">
          <Terminal className="h-3.5 w-3.5 shrink-0 text-slate-500" />
          <span className="truncate">{dss.openflow_rule}</span>
        </div>
      </div>

      {/* Policy Action Probabilities + Top Feature Drivers */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div>
          <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            RL Policy Action Scores ({dss.agent})
          </h3>
          <div className="space-y-2">
            {dss.action_breakdown.map((act) => {
              const pct = Math.round(act.probability * 100);
              return (
                <div key={act.id} className="space-y-1">
                  <div className="flex items-center justify-between text-[11px]">
                    <span
                      className={
                        act.is_enforced
                          ? "font-semibold text-cyan-300"
                          : act.is_recommended
                          ? "font-semibold text-amber-300"
                          : "text-slate-300"
                      }
                    >
                      {act.label}
                      {act.is_enforced ? " ★" : ""}
                    </span>
                    <span className="font-mono text-slate-400">
                      {pct}% (Q={act.q_value.toFixed(2)})
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className={`h-full transition-all duration-300 ${
                        act.is_enforced
                          ? "bg-cyan-400"
                          : act.is_recommended
                          ? "bg-amber-400"
                          : "bg-slate-600"
                      }`}
                      style={{ width: `${Math.max(2, pct)}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div>
          <h3 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            Why This Decision? (Gradient Saliency)
          </h3>
          <div className="space-y-2">
            {dss.top_drivers.map((drv) => {
              const impPct = Math.round(drv.importance * 100);
              return (
                <div
                  key={drv.feature}
                  className="rounded-md border border-slate-800/80 bg-[#070d19] px-2.5 py-1.5"
                >
                  <div className="flex items-center justify-between text-[11px]">
                    <span className="font-medium text-slate-200">{drv.label}</span>
                    <span className="font-mono text-cyan-300">{impPct}% weight</span>
                  </div>
                  <div className="mt-1 flex items-center gap-2">
                    <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full bg-violet-400 transition-all duration-300"
                        style={{ width: `${Math.min(100, Math.max(4, impPct * 2.2))}%` }}
                      />
                    </div>
                    <span className="font-mono text-[10px] text-slate-400">
                      val={drv.value.toFixed(2)}
                    </span>
                  </div>
                </div>
              );
            })}
          </div>

          {analytics.top_offenders.length > 0 && (
            <div className="mt-3 rounded-md border border-rose-500/30 bg-rose-950/20 px-2.5 py-2 text-[11px]">
              <div className="flex items-center gap-1.5 font-semibold text-rose-300">
                <ShieldAlert className="h-3.5 w-3.5" /> Suspect Source IPs
              </div>
              <div className="mt-1 font-mono text-rose-200/90">
                {analytics.top_offenders.join(" • ")}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Quick Manual Override Bar */}
      <div className="border-t border-slate-800 pt-3">
        <div className="mb-1.5 text-[11px] font-medium text-slate-400">
          Manual SOC Override (enforces for 5 control intervals):
        </div>
        <div className="flex flex-wrap gap-1.5">
          {dss.action_breakdown.map((act) => (
            <button
              key={act.id}
              onClick={() => onDecision(false, act.id, `Manual override to ${act.label}`)}
              className={`rounded-md border px-2 py-1 text-[11px] font-medium transition ${
                act.is_enforced
                  ? "border-cyan-500/60 bg-cyan-500/15 text-cyan-200"
                  : "border-slate-700 bg-slate-800/70 text-slate-300 hover:border-slate-600 hover:bg-slate-800"
              }`}
            >
              {act.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
