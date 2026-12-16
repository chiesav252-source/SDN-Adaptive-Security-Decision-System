#!/usr/bin/env python3
"""
Real-Time OpenFlow 1.3 Ryu Controller + Telemetry Analytics Bridge for GNS3 / Mininet.

Connects to GNS3 Open vSwitch (br0) or Mininet switches on OpenFlow 1.3 (port 6653),
performs L2 learning switching, polls FlowStats every 1 second, computes Shannon entropy
and SYN/ACK asymmetry, and installs adaptive OpenFlow 1.3 mitigation rules.

Run inside your GNS3 Ryu / Ubuntu controller node:
  ryu-manager --observe-links --ofp-tcp-listen-port 6653 ryu_dss_bridge.py ryu.app.ofctl_rest
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from typing import Dict, Tuple

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, MAIN_DISPATCHER, set_ev_cls
from ryu.lib import hub
from ryu.lib.packet import ethernet, ether_types, ipv4, packet, tcp, udp
from ryu.ofproto import ofproto_v1_3


def _shannon_entropy(counts: Counter) -> float:
    total = sum(counts.values())
    if total <= 0:
        return 0.0
    h = 0.0
    for c in counts.values():
        p = c / float(total)
        if p > 0:
            h -= p * math.log2(p)
    return h


class AdaptiveSDNRyuController(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.mac_to_port: Dict[int, Dict[str, int]] = {}
        self.datapaths: Dict[int, object] = {}

        # 1-second sliding analytics accumulators
        self.tick_pkts = 0
        self.tick_bytes = 0
        self.tick_syn = 0
        self.tick_ack = 0
        self.src_ip_counts: Counter = Counter()
        self.dst_port_counts: Counter = Counter()
        self.blocked_ips: set[str] = set()

        self.monitor_thread = hub.spawn(self._monitor_loop)

    @set_ev_cls(ofp_event.EventOFPStateChange, [MAIN_DISPATCHER, CONFIG_DISPATCHER])
    def _state_change_handler(self, ev) -> None:
        dp = ev.datapath
        if ev.state == MAIN_DISPATCHER:
            self.datapaths[dp.id] = dp
            self.logger.info("GNS3 OVS switch connected: dpid=%016x", dp.id)
        else:
            self.datapaths.pop(dp.id, None)

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def switch_features_handler(self, ev) -> None:
        dp = ev.msg.datapath
        ofproto = dp.ofproto
        parser = dp.ofproto_parser
        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER, ofproto.OFPCML_NO_BUFFER)]
        self._add_flow(dp, priority=0, match=match, actions=actions)

    def _add_flow(
        self,
        dp,
        priority: int,
        match,
        actions,
        idle_timeout: int = 0,
        hard_timeout: int = 0,
    ) -> None:
        ofproto = dp.ofproto
        parser = dp.ofproto_parser
        inst = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)] if actions else []
        mod = parser.OFPFlowMod(
            datapath=dp,
            priority=priority,
            match=match,
            instructions=inst,
            idle_timeout=idle_timeout,
            hard_timeout=hard_timeout,
        )
        dp.send_msg(mod)

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev) -> None:
        msg = ev.msg
        dp = msg.datapath
        ofproto = dp.ofproto
        parser = dp.ofproto_parser
        in_port = msg.match["in_port"]

        pkt = packet.Packet(msg.data)
        eth = pkt.get_protocol(ethernet.ethernet)
        if eth.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        # Extract L3/L4 telemetry for real-time analytics
        ip_pkt = pkt.get_protocol(ipv4.ipv4)
        if ip_pkt is not None:
            self.tick_pkts += 1
            self.tick_bytes += len(msg.data)
            self.src_ip_counts[ip_pkt.src] += 1

            tcp_pkt = pkt.get_protocol(tcp.tcp)
            udp_pkt = pkt.get_protocol(udp.udp)
            if tcp_pkt is not None:
                self.dst_port_counts[tcp_pkt.dst_port] += 1
                if tcp_pkt.bits & tcp.TCP_SYN:
                    self.tick_syn += 1
                if tcp_pkt.bits & tcp.TCP_ACK:
                    self.tick_ack += 1
            elif udp_pkt is not None:
                self.dst_port_counts[udp_pkt.dst_port] += 1

        dst = eth.dst
        src = eth.src
        dpid = dp.id
        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][src] = in_port

        out_port = self.mac_to_port[dpid].get(dst, ofproto.OFPP_FLOOD)
        actions = [parser.OFPActionOutput(out_port)]

        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_dst=dst, eth_src=src)
            self._add_flow(dp, priority=10, match=match, actions=actions, idle_timeout=20)

        data = msg.data if msg.buffer_id == ofproto.OFP_NO_BUFFER else None
        out = parser.OFPPacketOut(
            datapath=dp,
            buffer_id=msg.buffer_id,
            in_port=in_port,
            actions=actions,
            data=data,
        )
        dp.send_msg(out)

    def _monitor_loop(self) -> None:
        while True:
            hub.sleep(1.0)
            src_ent = _shannon_entropy(self.src_ip_counts)
            dst_ent = _shannon_entropy(self.dst_port_counts)
            syn_ack = self.tick_syn / max(1, self.tick_ack)

            if self.tick_pkts > 0:
                self.logger.info(
                    "[Analytics 1Hz] pkt_in=%d bytes=%d syn/ack=%.2f H(src)=%.2f H(port)=%.2f",
                    self.tick_pkts,
                    self.tick_bytes,
                    syn_ack,
                    src_ent,
                    dst_ent,
                )

            # Adaptive mitigation example: drop top offender on sustained SYN/port flood
            if (self.tick_pkts > 250 and syn_ack > 3.0) or (dst_ent > 4.5 and self.tick_pkts > 120):
                if self.src_ip_counts:
                    top_ip, count = self.src_ip_counts.most_common(1)[0]
                    if top_ip not in self.blocked_ips and count > 40:
                        self.blocked_ips.add(top_ip)
                        self.logger.warning(
                            "[DSS Mitigation] Installing 30s DROP rule on all OVS switches for %s (pkts=%d)",
                            top_ip,
                            count,
                        )
                        for dp in list(self.datapaths.values()):
                            parser = dp.ofproto_parser
                            match = parser.OFPMatch(eth_type=0x0800, ipv4_src=top_ip)
                            self._add_flow(dp, priority=500, match=match, actions=[], hard_timeout=30)

            for dp in list(self.datapaths.values()):
                req = dp.ofproto_parser.OFPFlowStatsRequest(dp)
                dp.send_msg(req)

            # Reset 1-second counters
            self.tick_pkts = 0
            self.tick_bytes = 0
            self.tick_syn = 0
            self.tick_ack = 0
            self.src_ip_counts.clear()
            self.dst_port_counts.clear()

    @set_ev_cls(ofp_event.EventOFPFlowStatsReply, MAIN_DISPATCHER)
    def _flow_stats_reply_handler(self, ev) -> None:
        flows = len(ev.msg.body)
        if flows > 2:
            self.logger.debug("dpid=%016x active_flows=%d", ev.msg.datapath.id, flows)
