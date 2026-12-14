#!/usr/bin/env python3
"""
General SDN Sample Testbeds for Mininet + Ryu / OpenDaylight (OpenFlow 1.3).

Supports 4 domain-general SDN topologies matching the Adaptive SDN Security DSS:
  1. enterprise : General 3-Tier Core / Aggregation / Edge topology
  2. datacenter : Spine-Leaf Clos Data Center fabric
  3. isp        : Multi-Region ISP / WAN PoP backbone
  4. iot        : Industrial / IoT Edge & SCADA segmented fabric
  5. campus     : University / Campus Core-Distribution-Access testbed

Usage (on Ubuntu / Mininet VM):
  sudo python3 mininet_general_testbeds.py --topo datacenter --controller-ip 127.0.0.1 --controller-port 6653
"""

from __future__ import annotations

import argparse
from mininet.cli import CLI
from mininet.link import TCLink
from mininet.log import setLogLevel
from mininet.net import Mininet
from mininet.node import OVSSwitch, RemoteController
from mininet.topo import Topo


class Enterprise3TierTopo(Topo):
    """General 3-Tier Enterprise Core/Agg/Edge SDN Testbed."""

    def build(self) -> None:
        c1 = self.addSwitch("s1", protocols="OpenFlow13")
        c2 = self.addSwitch("s2", protocols="OpenFlow13")

        a1 = self.addSwitch("s3", protocols="OpenFlow13")
        a2 = self.addSwitch("s4", protocols="OpenFlow13")
        a3 = self.addSwitch("s5", protocols="OpenFlow13")

        e1 = self.addSwitch("s6", protocols="OpenFlow13")
        e2 = self.addSwitch("s7", protocols="OpenFlow13")
        e3 = self.addSwitch("s8", protocols="OpenFlow13")

        for agg in (a1, a2, a3):
            self.addLink(c1, agg, bw=100, delay="2ms")
            self.addLink(c2, agg, bw=100, delay="2.5ms")

        self.addLink(a1, e1, bw=80, delay="2ms")
        self.addLink(a1, e2, bw=80, delay="2ms")
        self.addLink(a2, e1, bw=80, delay="2ms")
        self.addLink(a2, e2, bw=80, delay="2ms")
        self.addLink(a2, e3, bw=80, delay="2ms")
        self.addLink(a3, e2, bw=80, delay="2ms")
        self.addLink(a3, e3, bw=100, delay="1.5ms")

        h_ext = self.addHost("h1", ip="10.0.1.10/24")
        h_atk = self.addHost("h2", ip="10.0.1.20/24")
        h_usr1 = self.addHost("h3", ip="10.0.2.10/24")
        h_usr2 = self.addHost("h4", ip="10.0.2.20/24")
        h_web = self.addHost("h5", ip="10.0.3.10/24")
        h_db = self.addHost("h6", ip="10.0.3.20/24")

        self.addLink(e1, h_ext, bw=100, delay="3ms")
        self.addLink(e1, h_atk, bw=80, delay="3ms")
        self.addLink(e2, h_usr1, bw=60, delay="1ms")
        self.addLink(e2, h_usr2, bw=60, delay="1ms")
        self.addLink(e3, h_web, bw=100, delay="1ms")
        self.addLink(e3, h_db, bw=100, delay="1ms")


class DataCenterSpineLeafTopo(Topo):
    """Data Center Spine-Leaf Clos SDN Testbed."""

    def build(self) -> None:
        spines = [self.addSwitch(f"s{i}", protocols="OpenFlow13") for i in (1, 2)]
        leaves = [self.addSwitch(f"s{i}", protocols="OpenFlow13") for i in (3, 4, 5, 6)]

        for sp in spines:
            for lf in leaves:
                self.addLink(sp, lf, bw=100, delay="1ms")

        h_wan = self.addHost("h1", ip="10.10.1.10/24")
        h_rogue = self.addHost("h2", ip="10.10.1.99/24")
        h_api = self.addHost("h3", ip="10.10.2.10/24")
        h_wrk = self.addHost("h4", ip="10.10.3.10/24")
        h_cache = self.addHost("h5", ip="10.10.4.10/24")
        h_db = self.addHost("h6", ip="10.10.4.20/24")

        self.addLink(leaves[0], h_wan, bw=100, delay="2ms")
        self.addLink(leaves[0], h_rogue, bw=90, delay="2ms")
        self.addLink(leaves[1], h_api, bw=100, delay="1ms")
        self.addLink(leaves[2], h_wrk, bw=100, delay="1ms")
        self.addLink(leaves[3], h_cache, bw=100, delay="1ms")
        self.addLink(leaves[3], h_db, bw=100, delay="1ms")


class ISPBackboneWANTopo(Topo):
    """Multi-Region ISP / WAN PoP Backbone Testbed."""

    def build(self) -> None:
        bb_main = self.addSwitch("s1", protocols="OpenFlow13")
        bb_scrub = self.addSwitch("s2", protocols="OpenFlow13")
        pop_w = self.addSwitch("s3", protocols="OpenFlow13")
        pop_c = self.addSwitch("s4", protocols="OpenFlow13")
        pop_e = self.addSwitch("s5", protocols="OpenFlow13")

        for pop in (pop_w, pop_c, pop_e):
            self.addLink(bb_main, pop, bw=100, delay="4ms")
            self.addLink(bb_scrub, pop, bw=100, delay="4.5ms")

        self.addLink(pop_w, pop_c, bw=90, delay="3ms")
        self.addLink(pop_c, pop_e, bw=90, delay="3ms")

        h_ix = self.addHost("h1", ip="172.16.1.10/24")
        h_bot_as = self.addHost("h2", ip="172.16.1.66/24")
        h_fiber = self.addHost("h3", ip="172.16.2.10/24")
        h_5g = self.addHost("h4", ip="172.16.2.20/24")
        h_cdn = self.addHost("h5", ip="172.16.3.10/24")
        h_dns = self.addHost("h6", ip="172.16.3.20/24")

        self.addLink(pop_w, h_ix, bw=100, delay="3ms")
        self.addLink(pop_w, h_bot_as, bw=90, delay="4ms")
        self.addLink(pop_c, h_fiber, bw=80, delay="2ms")
        self.addLink(pop_c, h_5g, bw=80, delay="2ms")
        self.addLink(pop_e, h_cdn, bw=100, delay="1.5ms")
        self.addLink(pop_e, h_dns, bw=100, delay="1.5ms")


class IoTIndustrialEdgeTopo(Topo):
    """Industrial / IoT Edge & SCADA Segmented SDN Testbed."""

    def build(self) -> None:
        ot_core1 = self.addSwitch("s1", protocols="OpenFlow13")
        ot_core2 = self.addSwitch("s2", protocols="OpenFlow13")
        fog_dmz = self.addSwitch("s3", protocols="OpenFlow13")
        fog_field = self.addSwitch("s4", protocols="OpenFlow13")
        fog_scada = self.addSwitch("s5", protocols="OpenFlow13")

        for fg in (fog_dmz, fog_field, fog_scada):
            self.addLink(ot_core1, fg, bw=90, delay="2ms")
            self.addLink(ot_core2, fg, bw=90, delay="2.2ms")

        h_it = self.addHost("h1", ip="192.168.10.10/24")
        h_rogue_iot = self.addHost("h2", ip="192.168.10.99/24")
        h_sensors = self.addHost("h3", ip="192.168.20.10/24")
        h_plc = self.addHost("h4", ip="192.168.20.20/24")
        h_scada = self.addHost("h5", ip="192.168.30.10/24")
        h_hist = self.addHost("h6", ip="192.168.30.20/24")

        self.addLink(fog_dmz, h_it, bw=80, delay="2.5ms")
        self.addLink(fog_dmz, h_rogue_iot, bw=70, delay="3ms")
        self.addLink(fog_field, h_sensors, bw=60, delay="1.2ms")
        self.addLink(fog_field, h_plc, bw=60, delay="1.2ms")
        self.addLink(fog_scada, h_scada, bw=90, delay="1ms")
        self.addLink(fog_scada, h_hist, bw=90, delay="1ms")


class CampusNetworkTopo(Topo):
    """University / Campus Core-Distribution-Access SDN Testbed."""

    def build(self) -> None:
        c1 = self.addSwitch("s1", protocols="OpenFlow13")
        c2 = self.addSwitch("s2", protocols="OpenFlow13")
        dist_acad = self.addSwitch("s3", protocols="OpenFlow13")
        dist_dorm = self.addSwitch("s4", protocols="OpenFlow13")
        dist_res = self.addSwitch("s5", protocols="OpenFlow13")
        acc_gw = self.addSwitch("s6", protocols="OpenFlow13")
        acc_stu = self.addSwitch("s7", protocols="OpenFlow13")
        acc_srv = self.addSwitch("s8", protocols="OpenFlow13")

        for dist in (dist_acad, dist_dorm, dist_res):
            self.addLink(c1, dist, bw=100, delay="1.8ms")
            self.addLink(c2, dist, bw=100, delay="2.2ms")

        self.addLink(dist_acad, acc_gw, bw=90, delay="1.5ms")
        self.addLink(dist_acad, acc_stu, bw=80, delay="1.8ms")
        self.addLink(dist_dorm, acc_gw, bw=80, delay="2ms")
        self.addLink(dist_dorm, acc_stu, bw=80, delay="1.5ms")
        self.addLink(dist_dorm, acc_srv, bw=80, delay="1.8ms")
        self.addLink(dist_res, acc_stu, bw=80, delay="2ms")
        self.addLink(dist_res, acc_srv, bw=100, delay="1.2ms")

        h_isp = self.addHost("h1", ip="10.50.1.10/24")
        h_guest = self.addHost("h2", ip="10.50.1.99/24")
        h_dorms = self.addHost("h3", ip="10.50.2.10/24")
        h_labs = self.addHost("h4", ip="10.50.2.20/24")
        h_lms = self.addHost("h5", ip="10.50.3.10/24")
        h_hpc = self.addHost("h6", ip="10.50.3.20/24")

        self.addLink(acc_gw, h_isp, bw=100, delay="2.5ms")
        self.addLink(acc_gw, h_guest, bw=80, delay="3ms")
        self.addLink(acc_stu, h_dorms, bw=70, delay="1.2ms")
        self.addLink(acc_stu, h_labs, bw=70, delay="1.2ms")
        self.addLink(acc_srv, h_lms, bw=100, delay="1ms")
        self.addLink(acc_srv, h_hpc, bw=100, delay="1ms")


TOPO_MAP = {
    "enterprise": Enterprise3TierTopo,
    "datacenter": DataCenterSpineLeafTopo,
    "isp": ISPBackboneWANTopo,
    "iot": IoTIndustrialEdgeTopo,
    "campus": CampusNetworkTopo,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="General SDN Sample Testbeds for Mininet")
    parser.add_argument(
        "--topo",
        choices=list(TOPO_MAP.keys()),
        default="enterprise",
        help="Testbed topology preset (enterprise, datacenter, isp, iot, campus)",
    )
    parser.add_argument("--controller-ip", default="127.0.0.1", help="Remote controller IP")
    parser.add_argument("--controller-port", type=int, default=6653, help="Remote controller OpenFlow port")
    args = parser.parse_args()

    setLogLevel("info")
    topo = TOPO_MAP[args.topo]()
    net = Mininet(
        topo=topo,
        controller=lambda name: RemoteController(name, ip=args.controller_ip, port=args.controller_port),
        switch=OVSSwitch,
        link=TCLink,
        autoSetMacs=True,
    )
    net.start()
    print(f"\n[*] Started '{args.topo}' Mininet testbed connected to {args.controller_ip}:{args.controller_port}")
    print("[*] Tip: Run 'pingall', 'iperf h3 h5', or 'dpctl dump-flows -O OpenFlow13'")
    CLI(net)
    net.stop()


if __name__ == "__main__":
    main()
