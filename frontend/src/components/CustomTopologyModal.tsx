"use client";

import React, { useState } from "react";
import { Download, SlidersHorizontal, X } from "lucide-react";

interface CustomTopologyPayload {
  name: string;
  description: string;
  dist_labels: string[];
  edge_labels: string[];
  zone_labels: string[];
  link_capacity_mbps: number;
}

interface Props {
  open: boolean;
  onClose: () => void;
  onApply: (payload: CustomTopologyPayload) => Promise<void>;
}

export function CustomTopologyModal({ open, onClose, onApply }: Props) {
  const [name, setName] = useState("Host University Main Campus");
  const [description, setDescription] = useState("");
  const [capacity, setCapacity] = useState(100);
  const [distLabels, setDistLabels] = useState([
    "Dist-Academic",
    "Dist-Admin",
    "Dist-DataCenter",
  ]);
  const [edgeLabels, setEdgeLabels] = useState([
    "Edge-WAN-GW",
    "Edge-Student-LAN",
    "Edge-Core-Apps",
  ]);
  const [zoneLabels, setZoneLabels] = useState([
    "ISP / NREN Uplink",
    "Guest Wi-Fi / BYOD",
    "CCS / IT Building",
    "Engineering Hall",
    "University LMS",
    "Registrar & DB",
  ]);
  const [saving, setSaving] = useState(false);

  if (!open) return null;

  const updateAt = (arr: string[], setArr: (v: string[]) => void, idx: number, val: string) => {
    const next = [...arr];
    next[idx] = val;
    setArr(next);
  };

  const handleApply = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await onApply({
        name: name.trim() || "Custom University Campus",
        description: description.trim(),
        dist_labels: distLabels.map((s) => s.trim() || "Dist-Switch"),
        edge_labels: edgeLabels.map((s) => s.trim() || "Edge-Switch"),
        zone_labels: zoneLabels.map((s) => s.trim() || "Campus-Zone"),
        link_capacity_mbps: capacity,
      });
      onClose();
    } finally {
      setSaving(false);
    }
  };

  const handleDownloadMininet = () => {
    const safeName = (name || "custom_campus").replaceAll('"', '\\"');
    const script = `#!/usr/bin/env python3
"""
Custom Campus SDN Testbed for Mininet (OpenFlow 1.3)
Campus: ${safeName}
"""

import argparse
from mininet.cli import CLI
from mininet.link import TCLink
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.topo import Topo


class CustomCampusTopo(Topo):
    def build(self):
        # Core & Failover Clean-Path Switches
        c1 = self.addSwitch("s1", protocols="OpenFlow13")
        c2 = self.addSwitch("s2", protocols="OpenFlow13")

        # Distribution: ${distLabels.join(", ")}
        d1 = self.addSwitch("s3", protocols="OpenFlow13")
        d2 = self.addSwitch("s4", protocols="OpenFlow13")
        d3 = self.addSwitch("s5", protocols="OpenFlow13")

        # Access: ${edgeLabels.join(", ")}
        e1 = self.addSwitch("s6", protocols="OpenFlow13")
        e2 = self.addSwitch("s7", protocols="OpenFlow13")
        e3 = self.addSwitch("s8", protocols="OpenFlow13")

        for dist in (d1, d2, d3):
            self.addLink(c1, dist, bw=${capacity}, delay="1.8ms")
            self.addLink(c2, dist, bw=${capacity}, delay="2.2ms")

        self.addLink(d1, e1, bw=${Math.round(capacity * 0.9)}, delay="1.6ms")
        self.addLink(d1, e2, bw=${Math.round(capacity * 0.8)}, delay="1.8ms")
        self.addLink(d2, e1, bw=${Math.round(capacity * 0.8)}, delay="2.0ms")
        self.addLink(d2, e2, bw=${Math.round(capacity * 0.8)}, delay="1.5ms")
        self.addLink(d2, e3, bw=${Math.round(capacity * 0.8)}, delay="1.8ms")
        self.addLink(d3, e2, bw=${Math.round(capacity * 0.8)}, delay="2.0ms")
        self.addLink(d3, e3, bw=${capacity}, delay="1.2ms")

        # Campus Zones:
        h1 = self.addHost("h1", ip="10.60.1.10/24")  # ${zoneLabels[0]}
        h2 = self.addHost("h2", ip="10.60.1.99/24")  # ${zoneLabels[1]}
        h3 = self.addHost("h3", ip="10.60.2.10/24")  # ${zoneLabels[2]}
        h4 = self.addHost("h4", ip="10.60.2.20/24")  # ${zoneLabels[3]}
        h5 = self.addHost("h5", ip="10.60.3.10/24")  # ${zoneLabels[4]}
        h6 = self.addHost("h6", ip="10.60.3.20/24")  # ${zoneLabels[5]}

        self.addLink(e1, h1, bw=${capacity}, delay="2.5ms")
        self.addLink(e1, h2, bw=${Math.round(capacity * 0.8)}, delay="3.0ms")
        self.addLink(e2, h3, bw=${Math.round(capacity * 0.7)}, delay="1.2ms")
        self.addLink(e2, h4, bw=${Math.round(capacity * 0.7)}, delay="1.2ms")
        self.addLink(e3, h5, bw=${capacity}, delay="1.0ms")
        self.addLink(e3, h6, bw=${capacity}, delay="1.0ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--controller-ip", default="127.0.0.1")
    parser.add_argument("--controller-port", type=int, default=6653)
    args = parser.parse_args()

    setLogLevel("info")
    net = Mininet(
        topo=CustomCampusTopo(),
        controller=lambda n: RemoteController(n, ip=args.controller_ip, port=args.controller_port),
        switch=OVSSwitch,
        link=TCLink,
        autoSetMacs=True,
    )
    net.start()
    print("[*] Running custom campus topology: ${safeName}")
    CLI(net)
    net.stop()
`;
    const blob = new Blob([script], { type: "text/x-python" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "custom_campus_mininet.py";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-xl border border-slate-700 bg-slate-900 p-5 shadow-2xl">
        <div className="mb-4 flex items-center justify-between border-b border-slate-800 pb-3">
          <div className="flex items-center gap-2">
            <SlidersHorizontal className="h-4 w-4 text-emerald-400" />
            <h2 className="text-sm font-bold uppercase tracking-wider text-slate-100">
              Customize Campus / Organization Testbed
            </h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-md p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-200"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleApply} className="space-y-4 text-xs">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <div className="sm:col-span-2">
              <label className="mb-1 block font-medium text-slate-300">
                University / Campus Name
              </label>
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
                maxLength={60}
                className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100 focus:border-emerald-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="mb-1 block font-medium text-slate-300">
                Link Capacity (Mbps)
              </label>
              <input
                type="number"
                min={20}
                max={1000}
                value={capacity}
                onChange={(e) => setCapacity(Number(e.target.value) || 100)}
                className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100 focus:border-emerald-500 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block font-medium text-slate-300">
              Description (Optional)
            </label>
            <input
              type="text"
              placeholder="e.g., Live demonstration topology for host university network"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-100 focus:border-emerald-500 focus:outline-none"
            />
          </div>

          <div>
            <label className="mb-1.5 block font-semibold text-slate-300">
              Distribution Switches (Tier 2)
            </label>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              {distLabels.map((val, idx) => (
                <input
                  key={`dist-${idx}`}
                  type="text"
                  value={val}
                  maxLength={22}
                  onChange={(e) => updateAt(distLabels, setDistLabels, idx, e.target.value)}
                  className="rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200 focus:border-emerald-500 focus:outline-none"
                />
              ))}
            </div>
          </div>

          <div>
            <label className="mb-1.5 block font-semibold text-slate-300">
              Access / Edge Switches (Tier 3)
            </label>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              {edgeLabels.map((val, idx) => (
                <input
                  key={`edge-${idx}`}
                  type="text"
                  value={val}
                  maxLength={22}
                  onChange={(e) => updateAt(edgeLabels, setEdgeLabels, idx, e.target.value)}
                  className="rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200 focus:border-emerald-500 focus:outline-none"
                />
              ))}
            </div>
          </div>

          <div>
            <label className="mb-1.5 block font-semibold text-slate-300">
              6 Campus Buildings / Zones (WAN, Guest Wi-Fi, 2 Academic/User Zones, 2 Core Servers)
            </label>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              {zoneLabels.map((val, idx) => (
                <input
                  key={`zone-${idx}`}
                  type="text"
                  value={val}
                  maxLength={22}
                  onChange={(e) => updateAt(zoneLabels, setZoneLabels, idx, e.target.value)}
                  className="rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-slate-200 focus:border-emerald-500 focus:outline-none"
                />
              ))}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-800 pt-3">
            <button
              type="button"
              onClick={handleDownloadMininet}
              className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 bg-slate-800 px-3 py-2 font-medium text-slate-200 hover:bg-slate-700"
            >
              <Download className="h-3.5 w-3.5" /> Download Mininet (.py)
            </button>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={onClose}
                className="rounded-md border border-slate-700 px-3 py-2 text-slate-300 hover:bg-slate-800"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={saving}
                className="rounded-md bg-emerald-600 px-4 py-2 font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
              >
                {saving ? "Applying..." : "Apply Live Testbed"}
              </button>
            </div>
          </div>
        </form>
      </div>
    </div>
  );
}
