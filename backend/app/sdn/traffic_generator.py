from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

import numpy as np


@dataclass
class FlowRecord:
    src_ip: str
    dst_ip: str
    src_port: int
    dst_port: int
    protocol: str
    packets: int
    bytes: int
    syn_count: int
    ack_count: int
    duration_s: float
    is_attack: bool
    attack_type: str


class TrafficGenerator:
    """Stochastic SDN flow generator supporting benign traffic, flash crowds, and 6 cyberattacks."""

    BENIGN_SRC_POOL = [f"10.10.{i // 20}.{10 + (i % 20)}" for i in range(40)]
    BENIGN_DST_POOL = ["10.20.1.10", "10.20.1.11", "10.20.2.20", "10.20.2.21"]
    BENIGN_PORTS = [80, 443, 443, 443, 53, 3306, 8080, 22]

    ATTACKER_SUBNET_POOL = [f"198.51.100.{i}" for i in range(2, 26)]
    BOT_INTERNAL_POOL = [f"10.10.2.{i}" for i in range(30, 42)]

    def __init__(self, seed: Optional[int] = None) -> None:
        self.rng = np.random.default_rng(seed)
        self.tick_count = 0

    def seed(self, seed: Optional[int]) -> None:
        self.rng = np.random.default_rng(seed)
        self.tick_count = 0

    def generate_tick_flows(
        self,
        attack_type: str = "NORMAL",
        attack_intensity: float = 0.0,
        benign_burst: bool = False,
    ) -> List[FlowRecord]:
        self.tick_count += 1
        flows: List[FlowRecord] = []

        # 1. Benign background flows (plus occasional legitimate flash crowd)
        diurnal = 1.0 + 0.2 * np.sin(self.tick_count * 0.12)
        n_benign = int(self.rng.integers(28, 44) * diurnal * (1.85 if benign_burst else 1.0))

        for _ in range(n_benign):
            src_ip = self.BENIGN_SRC_POOL[int(self.rng.integers(0, len(self.BENIGN_SRC_POOL)))]
            dst_ip = self.BENIGN_DST_POOL[int(self.rng.integers(0, len(self.BENIGN_DST_POOL)))]
            dst_port = self.BENIGN_PORTS[int(self.rng.integers(0, len(self.BENIGN_PORTS)))]
            proto = "UDP" if dst_port == 53 else "TCP"
            pkts = int(self.rng.integers(25, 110))
            pkt_sz = int(self.rng.integers(450, 1280))
            syn = int(self.rng.integers(1, 3)) if proto == "TCP" else 0
            ack = int(max(1, pkts * 0.52)) if proto == "TCP" else 0
            dur = float(self.rng.uniform(1.2, 8.5))
            flows.append(
                FlowRecord(
                    src_ip=src_ip,
                    dst_ip=dst_ip,
                    src_port=int(self.rng.integers(1024, 65000)),
                    dst_port=dst_port,
                    protocol=proto,
                    packets=pkts,
                    bytes=pkts * pkt_sz,
                    syn_count=syn,
                    ack_count=ack,
                    duration_s=dur,
                    is_attack=False,
                    attack_type="NORMAL",
                )
            )

        if attack_type == "NORMAL" or attack_intensity <= 0.02:
            return flows

        # 2. Malicious flows tailored to each attack signature
        scale = float(np.clip(attack_intensity, 0.15, 1.0))

        if attack_type == "SYN_FLOOD":
            n_atk = int(45 + 95 * scale)
            for _ in range(n_atk):
                # Spoofed random source IPs -> very high src IP entropy
                src_ip = f"{int(self.rng.integers(11, 220))}.{int(self.rng.integers(0, 255))}.{int(self.rng.integers(0, 255))}.{int(self.rng.integers(1, 254))}"
                pkts = int(self.rng.integers(85, 220) * (0.6 + 0.6 * scale))
                flows.append(
                    FlowRecord(
                        src_ip=src_ip,
                        dst_ip="10.20.1.10",
                        src_port=int(self.rng.integers(1024, 65000)),
                        dst_port=443,
                        protocol="TCP",
                        packets=pkts,
                        bytes=pkts * 64,
                        syn_count=pkts,
                        ack_count=0,
                        duration_s=float(self.rng.uniform(0.05, 0.4)),
                        is_attack=True,
                        attack_type=attack_type,
                    )
                )

        elif attack_type == "UDP_AMPLIFICATION":
            n_atk = int(28 + 55 * scale)
            for _ in range(n_atk):
                src_ip = self.ATTACKER_SUBNET_POOL[int(self.rng.integers(0, 12))]
                pkts = int(self.rng.integers(140, 320) * (0.6 + 0.6 * scale))
                pkt_sz = int(self.rng.integers(1200, 1460))
                flows.append(
                    FlowRecord(
                        src_ip=src_ip,
                        dst_ip="10.20.1.11",
                        src_port=123,
                        dst_port=int(self.rng.choice([80, 443, 53])),
                        protocol="UDP",
                        packets=pkts,
                        bytes=pkts * pkt_sz,
                        syn_count=0,
                        ack_count=0,
                        duration_s=float(self.rng.uniform(0.5, 2.5)),
                        is_attack=True,
                        attack_type=attack_type,
                    )
                )

        elif attack_type == "HTTP_FLOOD":
            n_atk = int(40 + 80 * scale)
            for _ in range(n_atk):
                src_ip = self.ATTACKER_SUBNET_POOL[int(self.rng.integers(0, len(self.ATTACKER_SUBNET_POOL)))]
                pkts = int(self.rng.integers(45, 115) * (0.6 + 0.6 * scale))
                pkt_sz = int(self.rng.integers(320, 720))
                flows.append(
                    FlowRecord(
                        src_ip=src_ip,
                        dst_ip="10.20.1.10",
                        src_port=int(self.rng.integers(1024, 65000)),
                        dst_port=443,
                        protocol="TCP",
                        packets=pkts,
                        bytes=pkts * pkt_sz,
                        syn_count=int(pkts * 0.25),
                        ack_count=int(pkts * 0.35),
                        duration_s=float(self.rng.uniform(0.4, 2.0)),
                        is_attack=True,
                        attack_type=attack_type,
                    )
                )

        elif attack_type == "PORT_SCAN":
            n_atk = int(65 + 110 * scale)
            scanner_ip = self.ATTACKER_SUBNET_POOL[0]
            for _ in range(n_atk):
                pkts = int(self.rng.integers(1, 5))
                flows.append(
                    FlowRecord(
                        src_ip=scanner_ip,
                        dst_ip=self.BENIGN_DST_POOL[int(self.rng.integers(0, len(self.BENIGN_DST_POOL)))],
                        src_port=int(self.rng.integers(40000, 60000)),
                        dst_port=int(self.rng.integers(1, 65535)),
                        protocol="TCP",
                        packets=pkts,
                        bytes=pkts * 60,
                        syn_count=pkts,
                        ack_count=0,
                        duration_s=float(self.rng.uniform(0.02, 0.2)),
                        is_attack=True,
                        attack_type=attack_type,
                    )
                )

        elif attack_type == "BOTNET_LATERAL":
            n_atk = int(40 + 75 * scale)
            for _ in range(n_atk):
                src_ip = self.BOT_INTERNAL_POOL[int(self.rng.integers(0, 5))]
                dst_ip = f"10.20.{int(self.rng.integers(1, 4))}.{int(self.rng.integers(10, 40))}"
                pkts = int(self.rng.integers(12, 35))
                flows.append(
                    FlowRecord(
                        src_ip=src_ip,
                        dst_ip=dst_ip,
                        src_port=int(self.rng.integers(1024, 65000)),
                        dst_port=int(self.rng.choice([22, 445, 3389, 3306, 6379, 5432, 9200])),
                        protocol="TCP",
                        packets=pkts,
                        bytes=pkts * int(self.rng.integers(120, 360)),
                        syn_count=int(pkts * 0.45),
                        ack_count=int(pkts * 0.20),
                        duration_s=float(self.rng.uniform(0.5, 3.0)),
                        is_attack=True,
                        attack_type=attack_type,
                    )
                )

        elif attack_type == "SLOWLORIS_STEALTH":
            # Low pps/bps, massive concurrent long-lived flows exhausting TCAM/sockets
            n_atk = int(95 + 160 * scale)
            for _ in range(n_atk):
                src_ip = self.ATTACKER_SUBNET_POOL[int(self.rng.integers(0, 8))]
                pkts = int(self.rng.integers(2, 6))
                flows.append(
                    FlowRecord(
                        src_ip=src_ip,
                        dst_ip="10.20.1.10",
                        src_port=int(self.rng.integers(1024, 65000)),
                        dst_port=80,
                        protocol="TCP",
                        packets=pkts,
                        bytes=pkts * 96,
                        syn_count=1,
                        ack_count=1,
                        duration_s=float(self.rng.uniform(22.0, 35.0)),
                        is_attack=True,
                        attack_type=attack_type,
                    )
                )

        return flows
