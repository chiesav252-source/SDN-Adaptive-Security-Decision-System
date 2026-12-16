#!/bin/sh
# Configure a GNS3 Open vSwitch appliance (gns3/openvswitch:latest) for OpenFlow 1.3
# Usage inside each GNS3 OVS console:
#   sh setup_gns3_ovs.sh <CONTROLLER_IP> [PORT]
# Example:
#   sh setup_gns3_ovs.sh 192.168.100.10 6653

CTRL_IP="${1:-192.168.100.10}"
CTRL_PORT="${2:-6653}"

ovs-vsctl set bridge br0 protocols=OpenFlow13
ovs-vsctl set-fail-mode br0 secure
ovs-vsctl set bridge br0 rstp_enable=true
ovs-vsctl set-controller br0 "tcp:${CTRL_IP}:${CTRL_PORT}"

echo "[OK] br0 configured for OpenFlow13 -> tcp:${CTRL_IP}:${CTRL_PORT}"
ovs-vsctl show
