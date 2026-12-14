# General SDN Sample Testbeds (Mininet + Ryu / OpenDaylight)

In addition to the built-in Windows simulator (which now lets you switch between **General 3-Tier Enterprise**, **Data Center Spine-Leaf**, **ISP / Multi-Region WAN**, **Industrial / IoT Edge**, and **University / Campus Topology** directly in the dashboard), [mininet_general_testbeds.py](file:///c:/Users/user/Downloads/capstone/testbeds/mininet_general_testbeds.py) provides matching OpenFlow 1.3 Mininet topologies for Ubuntu/Linux labs.

## Quick Run (Ubuntu / Mininet VM)

1. **Start Ryu (with STP/loop prevention or simple switch + REST)**:
   ```bash
   # Note: For multi-path topologies with redundant backup links, enable rstp or stp on OVS,
   # or start with simple_switch_stp_13 to avoid broadcast storms:
   ryu-manager --observe-links --ofp-tcp-listen-port 6653 \
     ryu.app.simple_switch_stp_13 ryu.app.ofctl_rest ryu.app.rest_topology
   ```
   *(Or use OpenDaylight with `feature:install odl-restconf odl-openflowplugin-flow-services odl-l2switch-switch`.)*

2. **Launch any of the 4 general testbeds**:
   ```bash
   sudo python3 mininet_general_testbeds.py --topo enterprise --controller-ip 127.0.0.1 --controller-port 6653
   sudo python3 mininet_general_testbeds.py --topo datacenter --controller-ip 127.0.0.1 --controller-port 6653
   sudo python3 mininet_general_testbeds.py --topo isp        --controller-ip 127.0.0.1 --controller-port 6653
   sudo python3 mininet_general_testbeds.py --topo iot        --controller-ip 127.0.0.1 --controller-port 6653
   sudo python3 mininet_general_testbeds.py --topo campus     --controller-ip 127.0.0.1 --controller-port 6653
   ```

3. **Test in Mininet CLI**:
   ```text
   mininet> pingall
   mininet> h5 iperf -s &
   mininet> h3 iperf -c 10.0.3.10 -t 10
   ```
