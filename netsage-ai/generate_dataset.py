"""
One-off generator for data/cases.csv (Phase 3).
Not part of the running app - run once, inspect the CSV, then discard
(or keep for future dataset edits).
"""
import csv

FIELDS = [
    "case_id", "title", "category", "symptom", "topology", "device",
    "show_output", "expected_fault", "osi_layer", "concept", "severity",
    "expected_next_command", "expected_fix", "verification",
]

cases = []

def add(**kwargs):
    missing = set(FIELDS) - set(kwargs)
    assert not missing, f"{kwargs.get('case_id')} missing fields: {missing}"
    cases.append(kwargs)

# ============================== ROUTING (5) ==============================

add(case_id="PT-001", title="PC cannot reach server across VLANs", category="Routing",
    symptom="PC in VLAN 30 gets an IP and can ping its default gateway, but cannot reach the server in VLAN 10.",
    topology="PC(VLAN30) -- AccessSwitch -- Trunk -- Router -- Server(VLAN10)",
    device="Router1",
    show_output=("Router1#show ip route\n"
                 "C 192.168.10.0/24 is directly connected, GigabitEthernet0/0.10\n"
                 "C 192.168.30.0/24 is directly connected, GigabitEthernet0/0.30\n"
                 "Router1#show access-lists\n"
                 "Extended IP access list BLOCK_VLAN30\n"
                 " 10 deny ip 192.168.30.0 0.0.0.255 192.168.10.0 0.0.0.255\n"
                 " 20 permit ip any any"),
    expected_fault="An ACL on the router is explicitly denying traffic from VLAN 30 to VLAN 10, even though routes to both networks exist.",
    osi_layer="Layer 3/4", concept="Inter-VLAN routing and ACL filtering", severity="High",
    expected_next_command="show access-lists",
    expected_fix="Remove or modify the deny entry in ACL BLOCK_VLAN30 to permit the required VLAN30-to-VLAN10 traffic, or apply a more specific permit above it.",
    verification="Re-run show access-lists to confirm the deny is gone, then verify PC-to-server connectivity with ping and traceroute.")

add(case_id="PT-006", title="Missing static route to remote subnet", category="Routing",
    symptom="HQ router cannot reach the 192.168.50.0/24 branch network even though the WAN link is up.",
    topology="HQ-Router--WAN--Branch-Router--192.168.50.0/24",
    device="HQ-Router",
    show_output=("HQ-Router#show ip route\n"
                 "C 203.0.113.0/30 is directly connected, Serial0/0/0\n"
                 "C 192.168.10.0/24 is directly connected, GigabitEthernet0/0\n"
                 "HQ-Router#show ip interface brief\n"
                 "Serial0/0/0 203.0.113.1 YES manual up up"),
    expected_fault="No route to 192.168.50.0/24 exists in the routing table even though the physical WAN link is up and functioning.",
    osi_layer="Layer 3", concept="Static/dynamic routing configuration", severity="High",
    expected_next_command="show ip route",
    expected_fix="Add a static route: ip route 192.168.50.0 255.255.255.0 203.0.113.2 (or enable the appropriate dynamic routing protocol).",
    verification="Re-run show ip route to confirm the 192.168.50.0/24 route is present, then verify reachability with ping/traceroute to a branch host.")

add(case_id="PT-007", title="OSPF neighbor stuck in EXSTART", category="Routing",
    symptom="Two routers on the same segment are not exchanging full routing tables; remote networks are missing.",
    topology="R1(Gi0/0)--Switch--(Gi0/0)R2, both configured for OSPF area 0",
    device="R1",
    show_output=("R1#show ip ospf neighbor\n"
                 "Neighbor ID     Pri   State           Dead Time   Address         Interface\n"
                 "10.0.0.2          1   EXSTART/DR      00:00:35    10.0.0.2        GigabitEthernet0/0\n"
                 "R1#show ip interface gi0/0 | include MTU\n"
                 "  MTU is 1500 bytes\n"
                 "R2#show ip interface gi0/0 | include MTU\n"
                 "  MTU is 1400 bytes"),
    expected_fault="An MTU mismatch between R1 (1500) and R2 (1400) on the shared segment is preventing the OSPF adjacency from progressing past EXSTART.",
    osi_layer="Layer 3", concept="OSPF adjacency and MTU mismatch", severity="High",
    expected_next_command="show ip ospf neighbor",
    expected_fix="Set matching MTU values on both routers' Gi0/0 interfaces (recommended: both at 1500) using the 'ip mtu 1500' interface command, or configure 'ip ospf mtu-ignore' as a workaround.",
    verification="Re-run show ip ospf neighbor and confirm the state advances to FULL, then confirm remote routes appear in show ip route.")

add(case_id="PT-008", title="Default route missing after ISP link change", category="Routing",
    symptom="All internal hosts can reach each other but no host can reach the internet.",
    topology="LAN(192.168.1.0/24)--EdgeRouter--ISP",
    device="EdgeRouter",
    show_output=("EdgeRouter#show ip route\n"
                 "C 192.168.1.0/24 is directly connected, GigabitEthernet0/1\n"
                 "C 198.51.100.0/30 is directly connected, GigabitEthernet0/0\n"
                 "EdgeRouter#show ip interface brief\n"
                 "GigabitEthernet0/0 198.51.100.1 YES manual up up"),
    expected_fault="No default route (0.0.0.0/0) is present in the routing table, so internal hosts have no path to reach the internet despite the ISP link being up.",
    osi_layer="Layer 3", concept="Default route configuration", severity="Critical",
    expected_next_command="show ip route",
    expected_fix="Add a default route: ip route 0.0.0.0 0.0.0.0 198.51.100.2 pointing to the ISP's next hop.",
    verification="Re-run show ip route and confirm a 'S* 0.0.0.0/0' entry is present, then test internet reachability from an internal host.")

add(case_id="PT-009", title="Asymmetric routing causes intermittent server timeouts", category="Routing",
    symptom="A server behind two routers is reachable intermittently; some sessions time out even though ping succeeds.",
    topology="Client--R1--R2--Server (two paths exist between R1 and R2)",
    device="R1",
    show_output=("R1#show ip route 10.0.20.5\n"
                 "Routing entry for 10.0.20.0/24\n"
                 "  Known via \"static\", distance 1, metric 0\n"
                 "  Routing Descriptor Blocks:\n"
                 "  * 10.0.12.2, via GigabitEthernet0/1\n"
                 "R2#show ip route 10.0.10.5\n"
                 "Routing entry for 10.0.10.0/24\n"
                 "  Known via \"static\", distance 1, metric 0\n"
                 "  Routing Descriptor Blocks:\n"
                 "  * 10.0.13.1, via GigabitEthernet0/2"),
    expected_fault="Return traffic from R2 to the client takes a different path (via Gi0/2) than outbound traffic from R1 (via Gi0/1), causing asymmetric routing that a stateful device in the path may be dropping.",
    osi_layer="Layer 3", concept="Asymmetric routing", severity="Medium",
    expected_next_command="show ip route 10.0.20.5",
    expected_fix="Align static routes on R1 and R2 so both directions use the same link, or ensure any stateful inspection device (firewall) is not in the return path only.",
    verification="Re-check show ip route on both routers for matching next-hop interfaces for the same conversation, then confirm sustained session stability, not just ping.")

# ============================== VLAN (5) ==============================

add(case_id="PT-004", title="Trunk port not passing new VLAN", category="VLAN",
    symptom="PCs in newly created VLAN 40 cannot reach anything, not even other hosts in the same VLAN on a different switch.",
    topology="PC(VLAN40)--SwitchA==Trunk==SwitchB--PC(VLAN40)",
    device="SwitchA",
    show_output=("SwitchA#show vlan brief\n"
                 "VLAN Name Status Ports\n"
                 "10 DATA active Gi0/1\n"
                 "20 VOICE active Gi0/2\n"
                 "SwitchA#show interfaces trunk\n"
                 "Port Mode Encapsulation Status Native vlan\n"
                 "Gi0/3 on 802.1q trunking 1\n"
                 "Gi0/3 allowed vlans: 1,10,20"),
    expected_fault="VLAN 40 was never created on SwitchA and is also not included in the trunk's allowed VLAN list.",
    osi_layer="Layer 2", concept="VLAN creation and trunk allowed-list", severity="Medium",
    expected_next_command="show vlan brief",
    expected_fix="Create VLAN 40 with vlan 40 / name DATA40, and add it to the trunk with switchport trunk allowed vlan add 40 on Gi0/3.",
    verification="Re-run show vlan brief to confirm VLAN 40 exists and show interfaces trunk to confirm it is now in the allowed list, then test connectivity between the two VLAN 40 hosts.")

add(case_id="PT-010", title="Access port assigned to wrong VLAN", category="VLAN",
    symptom="A PC that should be in the Finance VLAN (20) is receiving an IP address from the Guest VLAN's DHCP pool instead.",
    topology="PC--SwitchA(Gi0/5, access port)",
    device="SwitchA",
    show_output=("SwitchA#show interfaces gi0/5 switchport\n"
                 "Name: Gi0/5\n"
                 "Switchport: Enabled\n"
                 "Administrative Mode: static access\n"
                 "Operational Mode: static access\n"
                 "Access Mode VLAN: 99 (GUEST)"),
    expected_fault="Interface Gi0/5 is statically assigned to VLAN 99 (Guest) instead of VLAN 20 (Finance).",
    osi_layer="Layer 2", concept="Access port VLAN assignment", severity="Medium",
    expected_next_command="show interfaces gi0/5 switchport",
    expected_fix="Reassign the port with: interface GigabitEthernet0/5 / switchport access vlan 20.",
    verification="Re-run show interfaces gi0/5 switchport and confirm Access Mode VLAN now shows 20, then verify the PC receives a Finance-VLAN IP address.")

add(case_id="PT-011", title="Native VLAN mismatch causes CDP warnings and dropped traffic", category="VLAN",
    symptom="Untagged traffic between two switches over a trunk is being dropped intermittently, and CDP is logging native VLAN mismatch warnings.",
    topology="SwitchA==Trunk(Gi0/1)==SwitchB",
    device="SwitchA",
    show_output=("SwitchA#show interfaces trunk\n"
                 "Port Mode Encapsulation Status Native vlan\n"
                 "Gi0/1 on 802.1q trunking 1\n"
                 "SwitchB#show interfaces trunk\n"
                 "Port Mode Encapsulation Status Native vlan\n"
                 "Gi0/1 on 802.1q trunking 99"),
    expected_fault="SwitchA's trunk native VLAN (1) does not match SwitchB's trunk native VLAN (99) on the same link.",
    osi_layer="Layer 2", concept="Trunk native VLAN mismatch", severity="Medium",
    expected_next_command="show interfaces trunk",
    expected_fix="Set matching native VLANs on both ends, e.g. switchport trunk native vlan 99 on SwitchA's Gi0/1 (or vice versa, per site standard).",
    verification="Re-run show interfaces trunk on both switches and confirm native VLANs match, then confirm CDP no longer logs native VLAN mismatch warnings.")

add(case_id="PT-012", title="VLAN interface (SVI) missing IP address", category="VLAN",
    symptom="Hosts in VLAN 50 cannot reach any other VLAN, though they can reach each other within VLAN 50.",
    topology="PC(VLAN50)--SwitchA(SVI Vlan50)--Router",
    device="SwitchA",
    show_output=("SwitchA#show running-config interface vlan50\n"
                 "interface Vlan50\n"
                 " no ip address\n"
                 " shutdown"),
    expected_fault="The VLAN 50 SVI has no IP address configured and is administratively shut down, so it cannot route traffic out of VLAN 50.",
    osi_layer="Layer 3", concept="SVI configuration for inter-VLAN routing", severity="High",
    expected_next_command="show running-config interface vlan50",
    expected_fix="Configure the SVI with the correct subnet (e.g. ip address 192.168.50.1 255.255.255.0) and issue 'no shutdown'.",
    verification="Re-run show running-config interface vlan50 to confirm the IP is set and the interface is up, then test inter-VLAN connectivity from a VLAN 50 host.")

add(case_id="PT-013", title="Duplicate VLAN ID used for two different purposes", category="VLAN",
    symptom="Voice traffic is intermittently reaching data hosts and vice versa on the same access switch.",
    topology="Phone+PC--SwitchA(Gi0/8)",
    device="SwitchA",
    show_output=("SwitchA#show vlan brief\n"
                 "VLAN Name Status Ports\n"
                 "30 DATA active Gi0/8\n"
                 "30 VOICE active Gi0/8"),
    expected_fault="VLAN ID 30 has been reused for both the DATA and VOICE VLANs, merging traffic that should be logically separated.",
    osi_layer="Layer 2", concept="VLAN ID uniqueness and voice/data separation", severity="High",
    expected_next_command="show vlan brief",
    expected_fix="Assign a distinct VLAN ID to voice (e.g. VLAN 31) and update the port's voice vlan command accordingly: switchport voice vlan 31.",
    verification="Re-run show vlan brief and confirm DATA and VOICE now have distinct VLAN IDs, then confirm traffic separation with show mac address-table.")

# ============================== DHCP (4) ==============================

add(case_id="PT-002", title="New host cannot obtain an IP address", category="DHCP",
    symptom="A newly connected PC in VLAN 20 is stuck on APIPA (169.254.x.x) and cannot get an IP from DHCP.",
    topology="PC(VLAN20) -- AccessSwitch -- Router(DHCP server)",
    device="Router1",
    show_output=("Router1#show ip dhcp binding\n"
                 "Bindings from all pools not associated with VRF:\n"
                 "IP address       Client-ID/Hardware address    Lease expiration    Type\n"
                 "Router1#show running-config | section dhcp\n"
                 "ip dhcp excluded-address 192.168.20.1 192.168.20.20\n"
                 "ip dhcp pool VLAN20_POOL\n"
                 " network 192.168.30.0 255.255.255.0\n"
                 " default-router 192.168.20.1"),
    expected_fault="The DHCP pool VLAN20_POOL is configured with the wrong network (192.168.30.0 instead of 192.168.20.0) so it cannot lease addresses to VLAN 20 hosts.",
    osi_layer="Layer 3/7", concept="DHCP pool/network mismatch", severity="High",
    expected_next_command="show running-config | section dhcp",
    expected_fix="Correct the DHCP pool's network statement to 192.168.20.0 255.255.255.0 to match VLAN 20's actual subnet.",
    verification="Release/renew the PC's IP (ipconfig /renew) and confirm it now shows an address in 192.168.20.0/24, then check show ip dhcp binding for the new lease.")

add(case_id="PT-014", title="DHCP pool exhausted during peak hours", category="DHCP",
    symptom="Some PCs in the Guest VLAN fail to get an IP address only during busy periods, while others succeed.",
    topology="Multiple guest PCs--AccessSwitch--Router(DHCP server)",
    device="Router1",
    show_output=("Router1#show ip dhcp pool GUEST_POOL\n"
                 "Pool GUEST_POOL :\n"
                 " Utilization mark (high/low)    : 100 / 0\n"
                 " Subnet size (first/last)       : 0 / 0\n"
                 " Total addresses                : 25\n"
                 " Leased addresses                : 25\n"
                 " Pending event                    : none"),
    expected_fault="The GUEST_POOL DHCP scope only has 25 addresses total and all 25 are currently leased, so new clients cannot obtain a lease.",
    osi_layer="Layer 7", concept="DHCP scope sizing/exhaustion", severity="Medium",
    expected_next_command="show ip dhcp pool GUEST_POOL",
    expected_fix="Expand the GUEST_POOL network to a larger subnet (e.g. a /23 or /22) or reduce the lease duration so addresses recycle faster during peak hours.",
    verification="Re-run show ip dhcp pool GUEST_POOL after the change and confirm leased addresses stays below total addresses during peak usage.")

add(case_id="PT-015", title="Rogue DHCP server handing out incorrect gateway", category="DHCP",
    symptom="Some PCs on the same VLAN receive an IP address but the wrong default gateway, causing them to lose internet access while others work fine.",
    topology="PC--AccessSwitch(Gi0/10, unmanaged switch behind it)--Router(authorized DHCP server)",
    device="AccessSwitch",
    show_output=("AccessSwitch#show ip dhcp snooping binding\n"
                 "MacAddress          IpAddress       Lease(sec)  Type           VLAN  Interface\n"
                 "00:1A:2B:3C:4D:5E   192.168.5.50    86400       dhcp-snooping  5     GigabitEthernet0/10\n"
                 "AA:BB:CC:11:22:33   192.168.5.99    86400       dhcp-snooping  5     GigabitEthernet0/10\n"
                 "AccessSwitch#show ip dhcp snooping\n"
                 "Switch DHCP snooping is enabled\n"
                 "DHCP snooping is configured on the following VLANs: none"),
    expected_fault="DHCP snooping is enabled globally but not applied to VLAN 5, and Gi0/10 is not configured as a trusted/untrusted boundary, allowing an unauthorized second DHCP server behind that port to respond to clients.",
    osi_layer="Layer 2/7", concept="DHCP snooping and rogue server mitigation", severity="High",
    expected_next_command="show ip dhcp snooping",
    expected_fix="Enable DHCP snooping on VLAN 5 (ip dhcp snooping vlan 5) and mark only the uplink to the authorized DHCP server as trusted, leaving all access ports untrusted.",
    verification="Re-run show ip dhcp snooping and confirm VLAN 5 is listed, then confirm all clients on the VLAN receive addresses only from the authorized pool.")

add(case_id="PT-016", title="DHCP relay (ip helper-address) missing on remote VLAN", category="DHCP",
    symptom="PCs in a newly added remote VLAN cannot get a DHCP address, even though the central DHCP server is working for other VLANs.",
    topology="PC(VLAN60)--SwitchA(SVI Vlan60)--Router==WAN==CentralDHCPServer",
    device="SwitchA",
    show_output=("SwitchA#show running-config interface vlan60\n"
                 "interface Vlan60\n"
                 " ip address 192.168.60.1 255.255.255.0\n"
                 "! no ip helper-address configured"),
    expected_fault="The VLAN 60 SVI has no 'ip helper-address' configured, so DHCP broadcast requests from that VLAN are never forwarded to the central DHCP server.",
    osi_layer="Layer 3/7", concept="DHCP relay configuration", severity="Medium",
    expected_next_command="show running-config interface vlan60",
    expected_fix="Add 'ip helper-address <central-dhcp-server-ip>' under interface Vlan60 to relay DHCP broadcasts to the central server.",
    verification="Re-run show running-config interface vlan60 to confirm the helper-address is present, then confirm a VLAN 60 PC successfully obtains a lease.")

# ============================== DNS (4) ==============================

add(case_id="PT-017", title="Internal hosts cannot resolve internal hostnames", category="DNS",
    symptom="PCs can ping internal servers by IP address successfully, but browsing to the server by hostname fails.",
    topology="PC--Switch--Router--InternalDNSServer",
    device="PC",
    show_output=("C:\\>ipconfig /all\n"
                 "   IPv4 Address. . . . . . . . . . . : 192.168.10.50\n"
                 "   Default Gateway . . . . . . . . . : 192.168.10.1\n"
                 "   DNS Servers . . . . . . . . . . . : 8.8.8.8\n"
                 "C:\\>nslookup fileserver.corp.local\n"
                 "Server:  dns.google\n"
                 "Address:  8.8.8.8\n"
                 "*** dns.google can't find fileserver.corp.local: Non-existent domain"),
    expected_fault="The PC is configured to use a public DNS server (8.8.8.8) instead of the internal DNS server, so it cannot resolve internal-only hostnames like fileserver.corp.local.",
    osi_layer="Layer 7", concept="DNS server configuration for internal name resolution", severity="Medium",
    expected_next_command="nslookup fileserver.corp.local",
    expected_fix="Configure the PC (or the DHCP scope it receives an address from) to use the internal DNS server's IP address instead of a public DNS server.",
    verification="Re-run ipconfig /all to confirm the DNS server is now the internal server, then re-run nslookup fileserver.corp.local and confirm it resolves.")

add(case_id="PT-018", title="DNS server unreachable due to ACL", category="DNS",
    symptom="All hosts on a segment can reach the internet by IP but every website fails to load by name.",
    topology="LAN--Router(ACL applied)--DNSServer",
    device="Router1",
    show_output=("Router1#show access-lists\n"
                 "Extended IP access list LAN_OUT\n"
                 " 10 permit tcp any any eq 80\n"
                 " 20 permit tcp any any eq 443\n"
                 " 30 deny ip any any"),
    expected_fault="ACL LAN_OUT only permits TCP ports 80 and 443 and implicitly denies everything else, including UDP/TCP port 53 (DNS), so DNS queries never leave the network.",
    osi_layer="Layer 3/4", concept="ACL blocking required DNS port", severity="High",
    expected_next_command="show access-lists",
    expected_fix="Add a permit entry for DNS: permit udp any any eq 53 (and permit tcp any any eq 53 for larger DNS responses/zone transfers) above the final deny.",
    verification="Re-run show access-lists to confirm the DNS permit entries are present, then confirm hostname-based browsing works from a LAN host.")

add(case_id="PT-019", title="Stale DNS record pointing to decommissioned server", category="DNS",
    symptom="Users report an internal application is unreachable by name, though the new server hosting it is confirmed up and reachable by IP.",
    topology="PC--Switch--Router--DNSServer--AppServer(new IP)",
    device="PC",
    show_output=("C:\\>nslookup app.corp.local\n"
                 "Server:  dns1.corp.local\n"
                 "Address:  192.168.1.10\n"
                 "Name:    app.corp.local\n"
                 "Address:  192.168.1.55\n"
                 "C:\\>ping 192.168.1.55\n"
                 "Request timed out.\n"
                 "C:\\>ping 192.168.1.75\n"
                 "Reply from 192.168.1.75: bytes=32 time=1ms TTL=128"),
    expected_fault="The DNS A record for app.corp.local still points to the old server IP (192.168.1.55), which no longer responds, instead of the new server's IP (192.168.1.75).",
    osi_layer="Layer 7", concept="Stale DNS records after server migration", severity="Medium",
    expected_next_command="nslookup app.corp.local",
    expected_fix="Update the A record for app.corp.local on dns1.corp.local to point to 192.168.1.75, and reduce the record's TTL temporarily to speed propagation of future changes.",
    verification="Flush the local DNS cache, re-run nslookup app.corp.local, and confirm it now returns 192.168.1.75, then confirm the application loads by name.")

add(case_id="PT-020", title="DNS server not configured on router's forwarder list", category="DNS",
    symptom="Branch office PCs using the router as their DNS server cannot resolve any external names, though internal DNS lookups via a directly-specified server work.",
    topology="PC(uses Router as DNS)--Router(ip dns server)--ISP",
    device="Router1",
    show_output=("Router1#show running-config | include dns\n"
                 "ip dns server\n"
                 "! no 'ip name-server' entries configured"),
    expected_fault="The router has 'ip dns server' (proxy) enabled but no upstream 'ip name-server' addresses configured, so it has nowhere to forward queries it cannot answer itself.",
    osi_layer="Layer 7", concept="Router DNS proxy/forwarder configuration", severity="Medium",
    expected_next_command="show running-config | include dns",
    expected_fix="Add upstream resolvers with 'ip name-server 8.8.8.8 1.1.1.1' (or the ISP-provided DNS servers) so the router can forward unresolved queries.",
    verification="Re-run show running-config | include dns to confirm name-server entries are present, then verify external name resolution from a branch PC.")

# ============================== ACL (4) ==============================

add(case_id="PT-021", title="Legitimate management traffic blocked by ACL order", category="ACL",
    symptom="IT staff can no longer SSH into a router from the management subnet after a recent ACL update, even though a permit rule for SSH exists.",
    topology="MgmtPC(10.0.99.5)--Router1(vty ACL applied)",
    device="Router1",
    show_output=("Router1#show access-lists MGMT_IN\n"
                 "Extended IP access list MGMT_IN\n"
                 " 10 deny ip any any\n"
                 " 20 permit tcp host 10.0.99.5 any eq 22"),
    expected_fault="The permit rule for the management host's SSH traffic is listed after a blanket 'deny ip any any', so it never gets evaluated - ACLs process top-down and stop at the first match.",
    osi_layer="Layer 3/4", concept="ACL rule ordering", severity="High",
    expected_next_command="show access-lists MGMT_IN",
    expected_fix="Reorder the ACL so the specific permit for 10.0.99.5 on port 22 comes before the deny-all entry (e.g. renumber so permit is sequence 5, deny is sequence 20).",
    verification="Re-run show access-lists MGMT_IN to confirm the permit now precedes the deny, then confirm SSH access from the management host succeeds.")

add(case_id="PT-022", title="Wildcard mask miscalculated in ACL", category="ACL",
    symptom="An ACL intended to permit only a single /29 subnet is inadvertently permitting a much larger range of addresses.",
    topology="LAN--Router1(ACL applied to outbound interface)",
    device="Router1",
    show_output=("Router1#show access-lists PARTNER_ACCESS\n"
                 "Extended IP access list PARTNER_ACCESS\n"
                 " 10 permit ip 203.0.113.0 0.0.0.255 any"),
    expected_fault="The wildcard mask 0.0.0.255 permits the entire /24 (203.0.113.0-255) instead of the intended /29 subnet, which would require a wildcard mask of 0.0.0.7.",
    osi_layer="Layer 3", concept="ACL wildcard mask calculation", severity="High",
    expected_next_command="show access-lists PARTNER_ACCESS",
    expected_fix="Correct the wildcard mask to 0.0.0.7 to match only the intended /29 range: permit ip 203.0.113.0 0.0.0.7 any.",
    verification="Re-run show access-lists PARTNER_ACCESS and confirm the wildcard mask matches the intended /29, then test that only in-range hosts are permitted.")

add(case_id="PT-023", title="ACL applied in wrong direction on interface", category="ACL",
    symptom="Outbound internet traffic from the LAN works fine, but an ACL meant to restrict inbound traffic from the WAN has no effect at all.",
    topology="LAN--Router1(Gi0/0=LAN, Gi0/1=WAN)--Internet",
    device="Router1",
    show_output=("Router1#show ip interface gi0/1 | include access list\n"
                 "  Outgoing access list is not set\n"
                 "  Inbound  access list is WAN_FILTER"),
    expected_fault="ACL WAN_FILTER is applied inbound on Gi0/1, which filters traffic entering the router from the WAN - the config itself looks correct, but the reported symptom suggests the intended restriction was actually meant for a different interface or direction than what's applied; evidence should be re-checked against the design intent.",
    osi_layer="Layer 3/4", concept="ACL directionality (in vs out) on an interface", severity="Medium",
    expected_next_command="show ip interface gi0/1",
    expected_fix="Confirm the design intent, then apply WAN_FILTER to the correct interface/direction - most commonly inbound on the WAN-facing interface, which should already be the case here; if the LAN-facing interface was the intended enforcement point, move the ACL there instead.",
    verification="Re-run show ip interface gi0/1 (and gi0/0) to confirm the ACL is applied on the intended interface and direction, then test traffic against the intended policy.")

add(case_id="PT-024", title="ACL blocking return traffic for established connections", category="ACL",
    symptom="Internal hosts can initiate connections to the internet, but responses seem to be dropped for certain applications while others work fine.",
    topology="LAN--Router1(ACL applied inbound on WAN interface)--Internet",
    device="Router1",
    show_output=("Router1#show access-lists INTERNET_IN\n"
                 "Extended IP access list INTERNET_IN\n"
                 " 10 permit tcp any any eq 443\n"
                 " 20 permit tcp any any eq 80\n"
                 " 30 deny ip any any"),
    expected_fault="ACL INTERNET_IN is a plain (non-reflexive/non-stateful) ACL that only permits inbound TCP 80/443, so return traffic for other protocols/ports initiated by internal hosts (e.g. FTP data channels, some UDP-based apps) is dropped because it isn't statically permitted.",
    osi_layer="Layer 3/4", concept="Stateless ACLs and return-traffic handling", severity="Medium",
    expected_next_command="show access-lists INTERNET_IN",
    expected_fix="Replace the static inbound ACL with a reflexive ACL or a stateful firewall/zone-based firewall so return traffic for internally-initiated sessions is automatically permitted regardless of port.",
    verification="Re-run show access-lists INTERNET_IN after the change, then confirm previously-failing applications now complete their sessions successfully.")

# ============================== NAT (4) ==============================

add(case_id="PT-025", title="Internal hosts cannot reach internet despite valid routes", category="NAT",
    symptom="LAN hosts have correct IPs and default gateway, and routes to the internet exist, but no external website loads.",
    topology="LAN(192.168.1.0/24)--Router1(NAT)--ISP",
    device="Router1",
    show_output=("Router1#show ip nat translations\n"
                 "Router1#show running-config | section nat\n"
                 "interface GigabitEthernet0/1\n"
                 " ip nat inside\n"
                 "interface GigabitEthernet0/0\n"
                 " ip nat outside\n"
                 "! no ip nat inside source list / pool configured"),
    expected_fault="Interfaces are correctly marked as NAT inside/outside, but no 'ip nat inside source' rule (with an access-list and pool or interface overload) has been configured, so no translations ever occur.",
    osi_layer="Layer 3", concept="NAT inside-source rule configuration", severity="Critical",
    expected_next_command="show ip nat translations",
    expected_fix="Configure NAT overload: ip nat inside source list <acl-permitting-192.168.1.0/24> interface GigabitEthernet0/0 overload.",
    verification="Re-run show ip nat translations while a LAN host generates traffic and confirm translation entries appear, then confirm internet access works.")

add(case_id="PT-026", title="Port forwarding rule not reaching internal web server", category="NAT",
    symptom="An internally-hosted web server is unreachable from outside the network, though it works fine from inside the LAN.",
    topology="Internet--Router1(static NAT)--WebServer(192.168.1.100)",
    device="Router1",
    show_output=("Router1#show running-config | include nat\n"
                 "ip nat inside source static tcp 192.168.1.100 8080 203.0.113.5 80\n"
                 "Router1#show ip nat translations\n"
                 "Pro Inside global      Inside local       Outside local      Outside global"),
    expected_fault="The static NAT rule maps external port 80 to internal port 8080, but the web server is actually listening on port 80 internally, so the port forward is pointed at the wrong internal port.",
    osi_layer="Layer 3/4", concept="Static NAT port mapping accuracy", severity="Medium",
    expected_next_command="show running-config | include nat",
    expected_fix="Correct the static NAT rule to match the server's actual listening port: ip nat inside source static tcp 192.168.1.100 80 203.0.113.5 80.",
    verification="Re-run show running-config | include nat to confirm the corrected mapping, then test external access to the web server on port 80.")

add(case_id="PT-027", title="NAT overload pool exhausted causing dropped sessions", category="NAT",
    symptom="During busy periods, some internal users lose internet connectivity for new sessions while already-open sessions continue working.",
    topology="LAN(200+ hosts)--Router1(NAT overload, small public pool)--ISP",
    device="Router1",
    show_output=("Router1#show ip nat statistics\n"
                 "Total active translations: 4096 (0 static, 4096 dynamic; 4096 extended)\n"
                 "Outside interfaces:\n"
                 "  GigabitEthernet0/0\n"
                 "Inside interfaces:\n"
                 "  GigabitEthernet0/1\n"
                 "Hits: 985234  Misses: 312"),
    expected_fault="NAT translation misses are climbing (312) alongside a very high active-translation count, indicating the NAT overload table/port pool is being exhausted during peak usage, causing new session attempts to fail.",
    osi_layer="Layer 3/4", concept="NAT overload capacity limits", severity="High",
    expected_next_command="show ip nat statistics",
    expected_fix="Increase available NAT capacity - add additional public IPs to the NAT pool, reduce the NAT translation timeout for idle sessions, or deploy a device with a larger NAT table.",
    verification="Re-run show ip nat statistics during peak hours after the change and confirm misses stay near zero, then confirm no users report new-session failures.")

add(case_id="PT-028", title="NAT ACL accidentally matches too broad a range", category="NAT",
    symptom="A subnet that should not have internet access (an isolated lab VLAN) is unexpectedly able to reach external websites.",
    topology="LabVLAN(192.168.99.0/24)--Router1(NAT)--ISP",
    device="Router1",
    show_output=("Router1#show access-lists NAT_SOURCES\n"
                 "Standard IP access list NAT_SOURCES\n"
                 " 10 permit 192.168.0.0 0.0.255.255"),
    expected_fault="The ACL used for NAT source matching (NAT_SOURCES) uses a wildcard mask covering the entire 192.168.0.0/16 range, which unintentionally includes the isolated lab VLAN (192.168.99.0/24) that should be excluded from NAT/internet access.",
    osi_layer="Layer 3", concept="NAT source ACL scope", severity="High",
    expected_next_command="show access-lists NAT_SOURCES",
    expected_fix="Narrow the NAT_SOURCES ACL to explicitly permit only the intended subnets and add a deny for 192.168.99.0/24 above the broad permit, or replace the single broad entry with explicit per-subnet entries.",
    verification="Re-run show access-lists NAT_SOURCES to confirm the lab subnet is excluded, then confirm lab VLAN hosts can no longer reach the internet.")

# ============================== WIRELESS (4) ==============================

add(case_id="PT-029", title="Guest Wi-Fi can reach internal server", category="Wireless",
    symptom="Guest Wi-Fi clients are able to reach an internal file server that should be isolated from the guest network.",
    topology="GuestWiFi(VLAN99)--AP--SwitchA--Router--InternalServer(VLAN10)",
    device="Router1",
    show_output=("Router1#show access-lists GUEST_ISOLATION\n"
                 "Extended IP access list GUEST_ISOLATION\n"
                 " 10 permit ip any any\n"
                 "Router1#show vlan brief\n"
                 "VLAN Name Status Ports\n"
                 "10 INTERNAL active Gi0/1\n"
                 "99 GUEST active Gi0/2"),
    expected_fault="The GUEST_ISOLATION ACL only contains a 'permit ip any any' entry, meaning it does not actually block anything - the intended deny rules isolating VLAN 99 from VLAN 10 were never added.",
    osi_layer="Layer 3/4", concept="Guest network isolation via ACL", severity="Critical",
    expected_next_command="show access-lists GUEST_ISOLATION",
    expected_fix="Rewrite GUEST_ISOLATION to explicitly deny traffic from 192.168.99.0/24 (Guest) to internal subnets (e.g. 192.168.10.0/24), with a permit for internet-bound traffic only, applied to the guest VLAN's routed interface.",
    verification="Re-run show access-lists GUEST_ISOLATION to confirm deny rules are present and correctly ordered, then confirm guest clients can no longer reach the internal server while internet access still works.")

add(case_id="PT-030", title="Wireless clients associate but never get an IP", category="Wireless",
    symptom="Laptops connect to the corporate SSID and show as associated, but never receive an IP address and time out.",
    topology="Laptop--AP(VLAN15)--SwitchA(AP uplink port)",
    device="SwitchA",
    show_output=("SwitchA#show interfaces gi0/4 switchport\n"
                 "Name: Gi0/4\n"
                 "Switchport: Enabled\n"
                 "Administrative Mode: trunk\n"
                 "Operational Mode: trunk\n"
                 "Trunking VLANs Enabled: 1,10,20"),
    expected_fault="The AP's uplink port (Gi0/4) is trunked but VLAN 15, the VLAN the wireless clients should be placed on, is not included in the trunk's allowed VLAN list, so their DHCP requests never reach the DHCP server's VLAN.",
    osi_layer="Layer 2", concept="AP uplink trunk VLAN allowed-list", severity="High",
    expected_next_command="show interfaces gi0/4 switchport",
    expected_fix="Add VLAN 15 to the trunk's allowed list: switchport trunk allowed vlan add 15 on Gi0/4.",
    verification="Re-run show interfaces gi0/4 switchport to confirm VLAN 15 is now allowed, then confirm wireless clients receive an IP address.")

add(case_id="PT-031", title="Wireless clients randomly disconnect due to channel overlap", category="Wireless",
    symptom="Users across the building report frequent, brief Wi-Fi disconnections, especially in areas where multiple APs are within range of each other.",
    topology="Multiple APs on overlapping coverage, all on channel 6",
    device="WLC1",
    show_output=("WLC1#show ap summary\n"
                 "AP Name      Channel   TxPower   Clients\n"
                 "AP-Floor1-A  6         1         18\n"
                 "AP-Floor1-B  6         1         22\n"
                 "AP-Floor1-C  6         1         15"),
    expected_fault="All three overlapping APs are statically configured on the same 2.4GHz channel (6), causing co-channel interference and client disconnections in overlapping coverage areas.",
    osi_layer="Layer 1/2", concept="RF channel planning and co-channel interference", severity="Medium",
    expected_next_command="show ap summary",
    expected_fix="Stagger the APs across non-overlapping channels (1, 6, 11) or enable dynamic channel assignment (RRM/DCA) on the wireless controller.",
    verification="Re-run show ap summary after the change and confirm neighboring APs use different non-overlapping channels, then confirm disconnection reports decrease.")

add(case_id="PT-032", title="WPA2 pre-shared key mismatch blocks new devices", category="Wireless",
    symptom="Existing devices remain connected to the corporate Wi-Fi, but any newly added device fails authentication and is rejected.",
    topology="NewLaptop--AP(SSID CorpWiFi, WPA2-PSK)",
    device="AP1",
    show_output=("AP1#show wlan security\n"
                 "WLAN Name: CorpWiFi\n"
                 "Security: WPA2-PSK\n"
                 "AP1#show client-exclusion-log\n"
                 "MAC: AA:BB:CC:DD:EE:FF  Reason: 802.1X/PSK 4-way handshake failure"),
    expected_fault="New devices are failing the WPA2 4-way handshake, consistent with the device (or the person configuring it) using an outdated or incorrect pre-shared key - most likely the PSK was rotated and not communicated, or the new device has the wrong key entered.",
    osi_layer="Layer 2", concept="WPA2-PSK authentication failure", severity="Medium",
    expected_next_command="show client-exclusion-log",
    expected_fix="Confirm the current PSK with IT and re-enter it correctly on the new device; if the PSK was recently rotated, ensure it is distributed through the approved channel to avoid repeat failures.",
    verification="Re-run show client-exclusion-log and confirm no new handshake failures for the affected device's MAC address, then confirm the device connects successfully.")

# ============================== INTERFACE (4) ==============================

add(case_id="PT-005", title="Interface administratively down after config", category="Interface",
    symptom="A branch office link is completely unreachable after a recent configuration change.",
    topology="Router1--Gi0/1--Router2 (WAN link)",
    device="Router1",
    show_output=("Router1#show ip interface brief\n"
                 "Interface IP-Address OK? Method Status Protocol\n"
                 "GigabitEthernet0/1 203.0.113.1 YES manual administratively down down"),
    expected_fault="GigabitEthernet0/1 was left administratively down, likely from an incomplete configuration session (shutdown not reverted).",
    osi_layer="Layer 1/2", concept="Interface administrative state", severity="Critical",
    expected_next_command="show ip interface brief",
    expected_fix="Enter interface GigabitEthernet0/1 and run 'no shutdown' to bring the interface back up.",
    verification="Re-run show ip interface brief and confirm status shows 'up up', then verify reachability to the remote branch.")

add(case_id="PT-033", title="Duplex mismatch causing severe performance degradation", category="Interface",
    symptom="A server connected to the switch has connectivity but transfers are extremely slow and error counters keep climbing.",
    topology="Server--SwitchA(Gi0/12)",
    device="SwitchA",
    show_output=("SwitchA#show interfaces gi0/12\n"
                 "GigabitEthernet0/12 is up, line protocol is up\n"
                 "  Full-duplex, 100Mb/s, media type is 10/100/1000BaseTX\n"
                 "  5 minute input rate 200000 bits/sec\n"
                 "  1245 input errors, 890 CRC, 355 frame\n"
                 "Server NIC settings: Half-duplex, 100Mb/s (fixed)"),
    expected_fault="The switch port is set to full-duplex while the server's NIC is fixed at half-duplex, causing a duplex mismatch that produces CRC/frame errors and severe performance loss.",
    osi_layer="Layer 1/2", concept="Duplex mismatch", severity="High",
    expected_next_command="show interfaces gi0/12",
    expected_fix="Set both ends to auto-negotiate, or explicitly match both sides to full-duplex (preferred: fix the server NIC to auto or full-duplex to match the switch).",
    verification="Re-run show interfaces gi0/12 and confirm the error counters stop climbing and duplex matches on both ends, then confirm transfer speeds return to normal.")

add(case_id="PT-034", title="Interface err-disabled after repeated violations", category="Interface",
    symptom="A user's PC lost network connectivity after being unplugged and plugged into a different jack, and the port link light stays off.",
    topology="PC--SwitchA(Gi0/15, port security enabled)",
    device="SwitchA",
    show_output=("SwitchA#show interfaces gi0/15 status\n"
                 "Port      Name     Status       Vlan       Duplex  Speed Type\n"
                 "Gi0/15             err-disabled 10         auto    auto 10/100/1000BaseTX\n"
                 "SwitchA#show port-security interface gi0/15\n"
                 "Port Security: Enabled\n"
                 "Violation Mode: Shutdown\n"
                 "Last Source Address:Vlan: AA:BB:CC:DD:EE:FF:10\n"
                 "Security Violation Count: 1"),
    expected_fault="Port security on Gi0/15 detected a new MAC address (from the PC being moved) exceeding the allowed maximum and put the interface into err-disabled state per the configured violation mode (shutdown).",
    osi_layer="Layer 2", concept="Port security violation and err-disable recovery", severity="Medium",
    expected_next_command="show port-security interface gi0/15",
    expected_fix="Clear the violation and re-enable the port with 'shutdown' followed by 'no shutdown' on Gi0/15, and either update the allowed MAC address or increase the maximum if the move was legitimate.",
    verification="Re-run show interfaces gi0/15 status and confirm it returns to 'connected'/'up', then confirm the PC regains network connectivity.")

add(case_id="PT-035", title="Fiber uplink flapping due to mismatched SFP transceiver", category="Interface",
    symptom="An inter-switch fiber uplink intermittently drops and reconnects, disrupting traffic across the whole switch stack.",
    topology="SwitchA(Gi0/24, SFP)==Fiber==SwitchB(Gi0/24, SFP)",
    device="SwitchA",
    show_output=("SwitchA#show interfaces gi0/24 transceiver\n"
                 "Transceiver detected: yes\n"
                 "Vendor: Generic-1000BASE-SX\n"
                 "SwitchB#show interfaces gi0/24 transceiver\n"
                 "Transceiver detected: yes\n"
                 "Vendor: Generic-1000BASE-LX\n"
                 "SwitchA#show interfaces gi0/24 | include line protocol\n"
                 "GigabitEthernet0/24 is up, line protocol is up (flapping)"),
    expected_fault="The two ends of the fiber uplink use mismatched SFP transceiver types (1000BASE-SX on SwitchA vs 1000BASE-LX on SwitchB), which are not compatible over the same fiber run and cause the link to flap.",
    osi_layer="Layer 1", concept="Transceiver type mismatch on fiber links", severity="High",
    expected_next_command="show interfaces gi0/24 transceiver",
    expected_fix="Replace one of the transceivers so both ends use matching, compatible SFP types (both SX for multimode fiber, or both LX for the appropriate single-mode run).",
    verification="Re-run show interfaces gi0/24 transceiver on both switches to confirm matching transceiver types, then confirm the link stays stable (no flapping) over an extended period.")

add(case_id="PT-039", title="Statically assigned PC conflicts with an existing host", category="Interface",
    symptom="A PC that was just given a manual (static) IP address intermittently loses connectivity, and another user on the same subnet reports the same symptom at the same times.",
    topology="PC-A(static)--SwitchA--PC-B(static)--SwitchA",
    device="SwitchA",
    show_output=("SwitchA#show ip arp\n"
                 "Protocol  Address          Age (min)  Hardware Addr   Type   Interface\n"
                 "Internet  192.168.4.40            5   AAAA.BBBB.CCCC  ARPA   Vlan4\n"
                 "Internet  192.168.4.40            0   1111.2222.3333  ARPA   Vlan4\n"
                 "SwitchA#show interfaces gi0/6 | include line protocol\n"
                 "GigabitEthernet0/6 is up, line protocol is up (flapping ARP)"),
    expected_fault="Two different hosts (MAC addresses AAAA.BBBB.CCCC and 1111.2222.3333) are both statically configured with the same IP address 192.168.4.40, causing intermittent connectivity for both as the switch's ARP table repeatedly relearns which MAC owns that IP.",
    osi_layer="Layer 3", concept="Duplicate IP address on statically-configured hosts", severity="High",
    expected_next_command="show ip arp",
    expected_fix="Identify which of the two hosts should own 192.168.4.40 and reassign the other to an unused address in the same subnet (or move both to DHCP to prevent recurrence).",
    verification="Re-run show ip arp after the change and confirm 192.168.4.40 maps to a single stable MAC address, then confirm both hosts maintain steady connectivity.")

# ============================== GATEWAY (5) ==============================

add(case_id="PT-003", title="Wrong subnet mask on router interface", category="Gateway",
    symptom="Two PCs on the same switch, same VLAN, cannot ping each other even though both have IPs configured.",
    topology="PC1 -- Switch -- PC2 (same VLAN 10)",
    device="Switch1",
    show_output=("Switch1#show running-config interface vlan10\n"
                 "interface Vlan10\n"
                 " ip address 192.168.10.1 255.255.0.0\n"
                 "PC1: 192.168.10.10/24\n"
                 "PC2: 192.168.10.20/24"),
    expected_fault="The VLAN 10 SVI is configured with an incorrect subnet mask (255.255.0.0) that does not match the /24 masks used by the hosts.",
    osi_layer="Layer 3", concept="Subnet mask consistency", severity="Medium",
    expected_next_command="show running-config interface vlan10",
    expected_fix="Change the VLAN 10 SVI mask to 255.255.255.0 to match the host configuration.",
    verification="Re-check show running-config interface vlan10 for the corrected mask, then verify PC1-to-PC2 ping succeeds.")

add(case_id="PT-036", title="PC configured with gateway outside its own subnet", category="Gateway",
    symptom="A single PC cannot reach anything beyond its own subnet, while every other PC on the same switch works fine.",
    topology="PC(192.168.5.20/24)--SwitchA--Router(192.168.5.1/24)",
    device="PC",
    show_output=("C:\\>ipconfig\n"
                 "   IPv4 Address. . . . . . . . . . . : 192.168.5.20\n"
                 "   Subnet Mask . . . . . . . . . . . : 255.255.255.0\n"
                 "   Default Gateway . . . . . . . . . : 192.168.6.1"),
    expected_fault="The PC's manually configured default gateway (192.168.6.1) is outside its own subnet (192.168.5.0/24), so it cannot reach the actual gateway at 192.168.5.1.",
    osi_layer="Layer 3", concept="Gateway must reside within the host's own subnet", severity="Medium",
    expected_next_command="show running-config interface vlan5",
    expected_fix="Correct the PC's default gateway to 192.168.5.1 (or, if DHCP-assigned, fix the DHCP scope's default-router setting).",
    verification="Re-run ipconfig on the PC to confirm the corrected gateway, then verify connectivity beyond the local subnet.")

add(case_id="PT-037", title="HSRP virtual IP misconfigured, breaking gateway redundancy", category="Gateway",
    symptom="After the primary router in a redundant pair was taken down for maintenance, all hosts on the VLAN lost their default gateway.",
    topology="PC--SwitchA--Router1(HSRP active)+Router2(HSRP standby)",
    device="Router2",
    show_output=("Router2#show standby brief\n"
                 "Interface   Grp  Pri P State    Active          Standby         Virtual IP\n"
                 "Vlan10      10   90    Standby  192.168.10.2    local           192.168.10.254\n"
                 "Router1#show standby brief\n"
                 "Interface   Grp  Pri P State    Active          Standby         Virtual IP\n"
                 "Vlan10      10   100   Active   local           192.168.10.3    192.168.10.1"),
    expected_fault="Router1 and Router2 are configured with different HSRP virtual IPs (192.168.10.1 vs 192.168.10.254) for the same group, so when Router1 (the address hosts were actually using) went down, Router2's differently-addressed standby could not seamlessly take over.",
    osi_layer="Layer 3", concept="HSRP/first-hop redundancy virtual IP consistency", severity="Critical",
    expected_next_command="show standby brief",
    expected_fix="Configure both routers with the identical HSRP virtual IP for group 10 (e.g. standby 10 ip 192.168.10.1 on both), matching the gateway address hosts are actually configured to use.",
    verification="Re-run show standby brief on both routers to confirm matching virtual IPs, then simulate a failover and confirm hosts retain gateway connectivity.")

add(case_id="PT-038", title="Secondary IP address missing on router causing partial subnet outage", category="Gateway",
    symptom="Hosts in the upper half of a subnet that was recently split across two VLANs cannot reach their gateway, while the lower half works fine.",
    topology="PC(192.168.7.150)--SwitchA--Router(single primary IP only)",
    device="Router1",
    show_output=("Router1#show running-config interface gi0/0\n"
                 "interface GigabitEthernet0/0\n"
                 " ip address 192.168.7.1 255.255.255.128"),
    expected_fault="The interface is configured with a /25 mask (192.168.7.0/25, covering .1-.126), so hosts in the upper half of the original /24 (like 192.168.7.150) fall outside this subnet and cannot use this interface as their gateway.",
    osi_layer="Layer 3", concept="Subnet boundary and addressing plan mismatch", severity="High",
    expected_next_command="show running-config interface gi0/0",
    expected_fix="Either re-address the upper-half hosts into the correct subnet for their VLAN, or if they're meant to share this interface, adjust the addressing plan (e.g. use the full /24, or add a secondary IP/sub-interface for the second half).",
    verification="Re-run show running-config interface gi0/0 to confirm the addressing matches the design, then confirm previously-unreachable hosts can reach their gateway.")

with open("data/cases.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    writer.writeheader()
    for c in cases:
        writer.writerow(c)

print(f"Wrote {len(cases)} cases to data/cases.csv")

# sanity: category counts
from collections import Counter
print(Counter(c["category"] for c in cases))
