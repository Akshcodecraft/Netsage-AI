"""
NetSage AI - tests for the deterministic rule checker.
Run from repo root: pytest tests/test_rules.py
(conftest.py adds backend/ and repo root to sys.path)

Phase 4: includes regression tests for the false positives found during
manual QA of the Phase 1 skeleton checker (ACL wildcard masks mistaken for
subnet masks; network addresses shared between a route line and an ACL
line mistaken for duplicate host IPs).
"""
from rule_checker.rules import (
    check_duplicate_ip,
    check_subnet_mask,
    check_gateway_mismatch,
    check_interface_down,
    check_missing_route,
    check_missing_vlan,
)


# ---------- duplicate_ip ----------

def test_duplicate_ip_detected_on_interface_brief():
    output = ("Gi0/1 192.168.1.1 YES manual up up\n"
              "Gi0/2 192.168.1.1 YES manual up up")
    result = check_duplicate_ip(output)
    assert result["status"] == "FAIL"
    assert result["rule"] == "duplicate_ip"


def test_duplicate_ip_pass_on_unique_addresses():
    output = ("Gi0/1 192.168.1.1 YES manual up up\n"
              "Gi0/2 192.168.1.2 YES manual up up")
    assert check_duplicate_ip(output)["status"] == "PASS"


def test_duplicate_ip_ignores_acl_and_route_lines():
    """Regression: a network address in a route line and again in an ACL
    line must NOT be flagged as a duplicate host IP (Phase 1 false positive)."""
    output = ("Router1#show ip route\n"
              "C 192.168.10.0/24 is directly connected, GigabitEthernet0/0.10\n"
              "Router1#show access-lists\n"
              "Extended IP access list BLOCK\n"
              " 10 deny ip 192.168.30.0 0.0.0.255 192.168.10.0 0.0.0.255\n"
              " 20 permit ip any any")
    result = check_duplicate_ip(output)
    assert result["status"] == "PASS"


# ---------- wrong_subnet_mask ----------

def test_subnet_mask_ignores_acl_wildcard_mask():
    """Regression: an ACL wildcard mask (0.0.0.255) must NOT be treated as an
    invalid subnet mask (Phase 1 false positive)."""
    output = ("Extended IP access list PARTNER_ACCESS\n"
              " 10 permit ip 203.0.113.0 0.0.0.255 any")
    result = check_subnet_mask(output)
    assert result["status"] == "PASS"


def test_subnet_mask_detects_syntactically_invalid_mask():
    output = "interface Vlan10\n ip address 192.168.10.1 255.255.1.0"
    result = check_subnet_mask(output)
    assert result["status"] == "FAIL"


def test_subnet_mask_detects_mismatch_with_host_cidr():
    """PT-003 scenario: SVI mask (255.255.0.0 = /16) disagrees with hosts
    explicitly declared as /24 in the same subnet."""
    output = ("interface Vlan10\n"
              " ip address 192.168.10.1 255.255.0.0\n"
              "PC1: 192.168.10.10/24\n"
              "PC2: 192.168.10.20/24")
    result = check_subnet_mask(output)
    assert result["status"] == "FAIL"
    assert "/16" in result["message"] or "255.255.0.0" in result["message"]


def test_subnet_mask_pass_when_consistent():
    output = ("interface Vlan10\n"
              " ip address 192.168.10.1 255.255.255.0\n"
              "PC1: 192.168.10.10/24")
    assert check_subnet_mask(output)["status"] == "PASS"


# ---------- gateway_mismatch ----------

def test_gateway_mismatch_detects_ipconfig_style_output():
    """PT-036 scenario: Windows ipconfig's dotted-padding style must still parse."""
    output = ("IPv4 Address. . . . . . . . . . . : 192.168.5.20\n"
              "Default Gateway . . . . . . . . . : 192.168.6.1")
    result = check_gateway_mismatch(output, topology="PC(192.168.5.20/24)")
    assert result["status"] == "FAIL"


def test_gateway_mismatch_pass_when_same_subnet():
    output = ("IPv4 Address. . . . . . . . . . . : 192.168.10.50\n"
              "Default Gateway . . . . . . . . . : 192.168.10.1")
    result = check_gateway_mismatch(output, topology="PC(192.168.10.50/24)")
    assert result["status"] == "PASS"


# ---------- interface_down ----------

def test_interface_administratively_down():
    output = "GigabitEthernet0/1 203.0.113.1 YES manual administratively down down"
    result = check_interface_down(output)
    assert result["status"] == "FAIL"
    assert result["severity"] == "CRITICAL"


def test_interface_up_passes():
    output = "GigabitEthernet0/1 203.0.113.1 YES manual up up"
    assert check_interface_down(output)["status"] == "PASS"


# ---------- missing_route ----------

def test_missing_route_detected_from_topology():
    output = "C 192.168.10.0/24 is directly connected"
    result = check_missing_route(output, topology="HQ-Router--WAN--Branch--192.168.50.0/24")
    assert result["status"] == "FAIL"


def test_route_present_passes():
    output = "S 192.168.50.0/24 [1/0] via 203.0.113.2"
    result = check_missing_route(output, topology="HQ-Router--WAN--Branch--192.168.50.0/24")
    assert result["status"] == "PASS"


def test_missing_route_no_network_in_topology_passes():
    result = check_missing_route("C 192.168.10.0/24 is directly connected", topology="PC--Switch--Router")
    assert result["status"] == "PASS"


def test_missing_route_ignores_host_address_with_prefix():
    """Regression: 'PC(192.168.5.20/24)' in a topology string is a host
    address (host bits set), not a destination network - must not be
    checked against the routing table (Phase 4 false positive found
    during the full-dataset sweep)."""
    output = "IPv4 Address. . . : 192.168.5.20\nDefault Gateway . . . : 192.168.6.1"
    result = check_missing_route(output, topology="PC(192.168.5.20/24)--SwitchA--Router(192.168.5.1/24)")
    assert result["status"] == "PASS"


def test_missing_route_passes_without_any_route_table_evidence():
    """Regression: PT-025/PT-028 scenario - the evidence is 'show ip nat
    translations' / 'show access-lists' only, with no route table at all,
    while the topology happens to mention the LAN's own subnet (e.g.
    'LAN(192.168.1.0/24)--Router1(NAT)--ISP'). With no actual routing-table
    evidence to check against, this must not be asserted as a missing route
    (Phase 4 false positive found during the full-dataset sweep)."""
    output = "Router1#show ip nat translations\nRouter1#show running-config | section nat\ninterface GigabitEthernet0/1\n ip nat inside"
    result = check_missing_route(output, topology="LAN(192.168.1.0/24)--Router1(NAT)--ISP")
    assert result["status"] == "PASS"


# ---------- missing_vlan ----------

def test_missing_vlan_detected_from_topology():
    output = "VLAN Name Status Ports\n10 DATA active Gi0/1"
    result = check_missing_vlan(output, topology="PC(VLAN40)--SwitchA")
    assert result["status"] == "FAIL"


def test_vlan_present_passes():
    output = "VLAN Name Status Ports\n40 DATA40 active Gi0/3"
    result = check_missing_vlan(output, topology="PC(VLAN40)--SwitchA")
    assert result["status"] == "PASS"


def test_vlan_present_in_trunk_allowed_list_passes():
    output = "Gi0/3 allowed vlans: 1,10,40"
    result = check_missing_vlan(output, topology="PC(VLAN40)--SwitchA")
    assert result["status"] == "PASS"
