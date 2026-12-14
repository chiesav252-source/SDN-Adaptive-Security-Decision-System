"use client";

import React from "react";
import type { EvaluationSummary } from "@/types/sdn";

interface Props {
  evaluation: EvaluationSummary | null;
  onRefresh: () => void;
}

function buildCurve(vals: number[], w: number, h: number, minV: number, maxV: number): string {
  if (!vals.length) return "";
  const span = Math.max(1e-6, maxV - minV);
  return vals
    .map((v, i) => {
      const x = vals.length === 1 ? w / 2 : (i / (vals.length - 1)) * w;
      const y = h - ((v - minV) / span) * (h - 20) - 10;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");
}

function movingAverage(vals: number[], win = 12): number[] {
  return vals.map((_, i) => {
    const start = Math.max(0, i - win + 1);
    const slice = vals.slice(start, i + 1);
    return slice.reduce((a, b) => a + b, 0) / slice.length;
  });
}

export function EvaluationView({ evaluation, onRefresh }: Props) {
  if (!evaluation || !evaluation.available) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-8 text-center">
        <h2 className="text-base font-semibold text-slate-200">
          Offline RL Benchmark Results Not Yet Generated
        </h2>
        <p className="mt-2 text-sm text-slate-400">
          Run <code className="rounded bg-slate-800 px-2 py-0.5 text-cyan-300">python experiments/train_and_evaluate.py</code>{" "}
          in <code className="rounded bg-slate-800 px-1.5 py-0.5">backend/</code> to train DQN & PPO and generate benchmark charts.
        </p>
        <button
          onClick={onRefresh}
          className="mt-4 rounded-lg bg-cyan-600 px-4 py-2 text-xs font-semibold text-white hover:bg-cyan-500"
        >
          Reload Evaluation Summary
        </button>
      </div>
    );
  }

  const dqnMa = movingAverage(evaluation.training?.dqn_rewards ?? [], 12);
  const ppoMa = movingAverage(evaluation.training?.ppo_rewards ?? [], 12);
  const allVals = [...dqnMa, ...ppoMa];
  const minR = allVals.length ? Math.min(...allVals) - 10 : 0;
  const maxR = allVals.length ? Math.max(...allVals) + 10 : 300;

  return (
    <div className="space-y-6">
      {/* Overall Benchmark Comparison */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
              Multi-Agent Comparative Benchmark (12 Mixed-Attack Test Episodes)
            </h2>
            <p className="text-xs text-slate-400">
              Comparing trained PPO & Double DQN policies against Threshold IDS, Static Forwarding, and Random baselines
            </p>
          </div>
          <button
            onClick={onRefresh}
            className="rounded-md border border-slate-700 bg-slate-800 px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-slate-700"
          >
            Refresh Benchmarks
          </button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2.5 pr-4">Policy / Agent</th>
                <th className="py-2.5 px-3">Avg Episode Reward</th>
                <th className="py-2.5 px-3">Attack Mitigation %</th>
                <th className="py-2.5 px-3">Benign Delivery %</th>
                <th className="py-2.5 px-3">Benign False Positive %</th>
                <th className="py-2.5 px-3">Avg Latency</th>
                <th className="py-2.5 pl-3">Avg TCAM %</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {evaluation.overall_comparison?.map((row) => {
                const isRL = row.agent === "PPO" || row.agent === "DQN";
                return (
                  <tr key={row.agent} className={isRL ? "bg-cyan-950/15" : ""}>
                    <td className="py-2.5 pr-4 font-semibold text-slate-100">{row.agent}</td>
                    <td className="py-2.5 px-3 font-mono text-cyan-300">
                      {row.avg_episode_reward.toFixed(2)} ± {row.std_episode_reward.toFixed(1)}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-emerald-400">
                      {row.attack_mitigation_pct.toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 font-mono text-sky-300">
                      {row.benign_survival_pct.toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 font-mono text-rose-400">
                      {row.benign_false_positive_pct.toFixed(2)}%
                    </td>
                    <td className="py-2.5 px-3 font-mono text-slate-200">
                      {row.avg_latency_ms.toFixed(2)} ms
                    </td>
                    <td className="py-2.5 pl-3 font-mono text-slate-300">
                      {row.avg_tcam_pct.toFixed(2)}%
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Training Convergence Chart */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wider text-slate-200">
              RL Training Convergence ({evaluation.training?.episodes ?? 0} Episodes)
            </h3>
            <p className="text-xs text-slate-400">12-episode moving average cumulative reward</p>
          </div>
          <div className="flex items-center gap-4 text-xs">
            <span className="text-emerald-400">● PPO</span>
            <span className="text-sky-400">● Double DQN</span>
          </div>
        </div>
        <svg viewBox="0 0 840 230" className="h-56 w-full rounded-lg bg-[#070d19]">
          {[0.25, 0.5, 0.75].map((f) => (
            <line
              key={f}
              x1={0}
              y1={230 * f}
              x2={840}
              y2={230 * f}
              stroke="#1e293b"
              strokeDasharray="4 5"
            />
          ))}
          <polyline
            fill="none"
            stroke="#38bdf8"
            strokeWidth="2.5"
            points={buildCurve(dqnMa, 840, 230, minR, maxR)}
          />
          <polyline
            fill="none"
            stroke="#34d399"
            strokeWidth="2.5"
            points={buildCurve(ppoMa, 840, 230, minR, maxR)}
          />
        </svg>
      </div>

      {/* Per-Attack Breakdown */}
      {evaluation.per_attack_breakdown && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <h3 className="mb-3 text-sm font-semibold uppercase tracking-wider text-slate-200">
            Per-Attack Vector Performance (Reward & Mitigation %)
          </h3>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
            {Object.entries(evaluation.per_attack_breakdown).map(([atk, agentsMap]) => (
              <div key={atk} className="rounded-lg border border-slate-800 bg-[#070d19] p-3">
                <div className="mb-2 text-xs font-bold text-cyan-300">
                  {atk.replaceAll("_", " ")}
                </div>
                <div className="space-y-1.5 text-[11px]">
                  {Object.entries(agentsMap).map(([agentName, vals]) => (
                    <div key={agentName} className="flex items-center justify-between">
                      <span className="font-medium text-slate-300">{agentName}</span>
                      <span className="font-mono text-slate-400">
                        R={vals.avg_reward.toFixed(1)} | Mit={vals.mitigation_pct.toFixed(0)}% | Ben=
                        {vals.benign_survival_pct.toFixed(0)}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
