"""
NetSage AI - Deterministic rule checker: individual rule functions.

Each rule takes the raw `show_output` text (and sometimes `topology` text)
for a case and returns a result dict:

{
    "rule": "missing_route",
    "status": "PASS" | "FAIL",
    "severity": "LOW" | "MEDIUM" | "HIGH" | "CRITICAL",
    "message": "...",
    "evidence": "..."   # which show command the finding came from
}

These are pure functions with no AI and no network access - fully
deterministic, testable, and safe to run before or after AI diagnosis.

Phase 4 hardening: the Phase 1 skeleton versions of these rules matched
raw IP-looking substrings anywhere in the text, which produced false
positives - e.g. mistaking an ACL wildcard mask ("permit ip 10.0.0.0
0.0.0.255 ...") for a subnet mask, or flagging the same network address
appearing in a route table AND an ACL line as a "duplicate IP". These
versions are context-aware: they only look at lines that actually
represent the kind of evidence each rule cares about (interface tables,
"ip address" config lines, VLAN tables, route tables), and explicitly
skip ACL lines (which use wildcard masks and network/wildcard pairs
that look superficially like IP/mask pairs but mean something different).
"""
import re
from collections import defaultdict

IP_RE = r"\d{1,3}(?:\.\d{1,3}){3}"

# Standard dotted-decimal subnet masks (any valid CIDR length /0-/32).
VALID_MASKS = {
    "255.255.255.255", "255.255.255.254", "255.255.255.252",
    "255.255.255.248", "255.255.255.240", "255.255.255.224",
    "255.255.255.192", "255.255.255.128", "255.255.255.0",
    "255.255.254.0", "255.255.252.0", "255.255.248.0",
    "255.255.240.0", "255.255.224.0", "255.255.192.0", "255.255.128.0",
    "255.255.0.0", "255.254.0.0", "255.252.0.0", "255.248.0.0",
    "255.240.0.0", "255.224.0.0", "255.192.0.0", "255.128.0.0",
    "255.0.0.0", "0.0.0.0",
}


def _mask_to_prefix(mask: str) -> "int | None":
    """Convert a dotted-decimal mask to a CIDR prefix length, or None if invalid."""
    try:
        octets = [int(o) for o in mask.split(".")]
        if len(octets) != 4 or any(o < 0 or o > 255 for o in octets):
            return None
        bits = "".join(f"{o:08b}" for o in octets)
        if "01" in bits:  # a 0 followed by a 1 means it's not a contiguous mask
            return None
        return bits.count("1")
    except (ValueError, AttributeError):
        return None


def _is_acl_or_route_line(line: str) -> bool:
    """True for ACL rule lines and routing-table lines, which use IP/mask-shaped
    tokens (wildcard masks, network prefixes) that are NOT host or interface
    addressing and must not feed the duplicate-IP / subnet-mask checks."""
    lowered = line.lower().strip()
    if any(kw in lowered for kw in ("permit ", "deny ", "access list", "access-list")):
        return True
    # Route table lines conventionally start with a route-type code (C, S, O,
    # D, R, B, i, ...), optionally followed by '*', then a network/prefix.
    if re.match(r"^[a-z]\*?\s+\d{1,3}(?:\.\d{1,3}){3}(?:/\d{1,2})?\s", lowered):
        return True
    return False


def _addressing_lines(show_output: str) -> list:
    """Lines that represent actual host/interface addressing (not ACLs/routes)."""
    return [ln for ln in show_output.splitlines() if ln.strip() and not _is_acl_or_route_line(ln)]


def check_duplicate_ip(show_output: str) -> dict:
    """
    Flags an IP address that is configured as the addressing for more than
    one distinct interface/host. Only considers addressing evidence (show ip
    interface brief rows, 'ip address' config lines, ipconfig-style output,
    DHCP bindings) - ACL and routing-table lines are excluded since their
    IP-shaped tokens are network prefixes/wildcards, not host addresses.
    """
    ip_re = re.compile(r"\b(" + IP_RE + r")\b")
    owners = defaultdict(list)

    for line in _addressing_lines(show_output):
        stripped = line.strip()
        lowered = stripped.lower()
        is_addressing_context = any(kw in lowered for kw in (
            "ip address", "ipv4 address", "yes manual", "yes dhcp", "yes ntp",
        )) or re.search(r"^\S+:\s*" + IP_RE, stripped) or (
            "arpa" in lowered and lowered.startswith("internet")
        )  # "Internet  192.168.4.40  5  AAAA.BBBB.CCCC  ARPA  Vlan4" (show ip arp row)
        if not is_addressing_context:
            continue
        for ip in ip_re.findall(stripped):
            if ip.endswith(".255") or ip.startswith("0.") or ip in VALID_MASKS:
                continue
            owners[ip].append(stripped)

    for ip, lines in owners.items():
        if len(lines) > 1 and lines[0] != lines[1]:
            return {
                "rule": "duplicate_ip",
                "status": "FAIL",
                "severity": "HIGH",
                "message": f"IP address {ip} is configured as the address for more than one interface/host.",
                "evidence": " | ".join(lines[:2]),
            }
    return {
        "rule": "duplicate_ip",
        "status": "PASS",
        "severity": "HIGH",
        "message": "No duplicate IP addresses detected in the supplied addressing evidence.",
        "evidence": "show ip interface brief",
    }


def check_subnet_mask(show_output: str) -> dict:
    """
    Flags subnet mask problems in two forms:
    1. A syntactically invalid mask (not a contiguous run of 1-bits) on an
       interface config line.
    2. A mask on a router/SVI interface that disagrees with the CIDR prefix
       hosts on the same subnet are using (a *mismatch*, even if both masks
       are individually valid - e.g. a /16 on the SVI vs hosts configured as /24).
    ACL lines are excluded entirely - their wildcard masks are not subnet masks.
    """
    addressing = "\n".join(_addressing_lines(show_output))

    for line in addressing.splitlines():
        m = re.search(r"ip address\s+(" + IP_RE + r")\s+(" + IP_RE + r")", line, re.IGNORECASE)
        if m:
            ip, mask = m.groups()
            if _mask_to_prefix(mask) is None:
                return {
                    "rule": "wrong_subnet_mask",
                    "status": "FAIL",
                    "severity": "HIGH",
                    "message": f"Interface {ip} has a syntactically invalid subnet mask: {mask}.",
                    "evidence": line.strip(),
                }

    iface_masks = re.findall(r"ip address\s+(" + IP_RE + r")\s+(" + IP_RE + r")", addressing, re.IGNORECASE)
    host_cidrs = re.findall(r"(" + IP_RE + r")/(\d{1,2})", addressing)

    for iface_ip, iface_mask in iface_masks:
        iface_prefix = _mask_to_prefix(iface_mask)
        if iface_prefix is None:
            continue
        iface_subnet = iface_ip.split(".")[:3]
        for host_ip, host_prefix in host_cidrs:
            if host_ip.split(".")[:3] == iface_subnet and int(host_prefix) != iface_prefix:
                return {
                    "rule": "wrong_subnet_mask",
                    "status": "FAIL",
                    "severity": "HIGH",
                    "message": (
                        f"Interface {iface_ip} uses mask {iface_mask} (/{iface_prefix}), which "
                        f"does not match host addressing in the same subnet declared as /{host_prefix}."
                    ),
                    "evidence": f"ip address {iface_ip} {iface_mask}  |  {host_ip}/{host_prefix}",
                }

    return {
        "rule": "wrong_subnet_mask",
        "status": "PASS",
        "severity": "HIGH",
        "message": "No invalid or mismatched subnet masks detected.",
        "evidence": "show running-config",
    }


def check_gateway_mismatch(show_output: str, topology: str = "") -> dict:
    """
    Flags when a host's configured default gateway is outside the host's
    own subnet. Handles both plain 'gateway: x.x.x.x' phrasing and Windows
    ipconfig's dotted-padding style ('Default Gateway . . . : x.x.x.x').
    """
    combined = show_output + "\n" + topology
    gw_match = re.search(r"gateway[.:\s]+(" + IP_RE + r")", combined, re.IGNORECASE)
    host_match = re.search(r"(?:pc|host)[^\n]*?(" + IP_RE + r")", combined, re.IGNORECASE)
    if not host_match:
        host_match = re.search(r"ipv4 address[.:\s]+(" + IP_RE + r")", combined, re.IGNORECASE)

    if gw_match and host_match:
        gw_octets = gw_match.group(1).split(".")[:3]
        host_octets = host_match.group(1).split(".")[:3]
        if gw_octets != host_octets:
            return {
                "rule": "gateway_mismatch",
                "status": "FAIL",
                "severity": "HIGH",
                "message": (
                    f"Host gateway {gw_match.group(1)} is outside the host's own "
                    f"subnet ({host_match.group(1)})."
                ),
                "evidence": "topology / show running-config",
            }
    return {
        "rule": "gateway_mismatch",
        "status": "PASS",
        "severity": "HIGH",
        "message": "Gateway appears consistent with host subnet.",
        "evidence": "topology / show running-config",
    }


def check_interface_down(show_output: str) -> dict:
    """Flags interfaces reported administratively down or down/down (protocol down)."""
    for line in show_output.splitlines():
        lowered = line.lower()
        if "administratively down" in lowered:
            return {
                "rule": "interface_down",
                "status": "FAIL",
                "severity": "CRITICAL",
                "message": "Interface is administratively down.",
                "evidence": line.strip(),
            }
        if re.search(r"\bdown\s+down\b", lowered):
            return {
                "rule": "interface_down",
                "status": "FAIL",
                "severity": "HIGH",
                "message": "Interface is down/down (protocol down).",
                "evidence": line.strip(),
            }
    return {
        "rule": "interface_down",
        "status": "PASS",
        "severity": "HIGH",
        "message": "No down interfaces detected.",
        "evidence": "show ip interface brief",
    }


_VLAN_TABLE_HEADER_RE = re.compile(r"vlan\s+name\s+status", re.IGNORECASE)
_VLAN_TRUNK_LIST_RE = re.compile(r"(allowed vlans?|trunking vlans enabled)\s*:", re.IGNORECASE)


def _has_vlan_evidence(show_output: str) -> bool:
    """True if the evidence includes something that actually looks like VLAN
    table or trunk-allowed-list output (not just any mention of the word
    'vlan')."""
    return bool(_VLAN_TABLE_HEADER_RE.search(show_output) or _VLAN_TRUNK_LIST_RE.search(show_output))


def check_missing_vlan(show_output: str, topology: str = "", expected_vlan: "str | None" = None) -> dict:
    """
    Flags when a VLAN ID referenced in the topology (e.g. "PC(VLAN40)") does
    not appear as an actual row in a 'show vlan brief'-style table, or in a
    trunk's allowed-VLAN list, in the evidence.

    Only matches VLAN IDs at the start of a table row (a bare number
    followed by whitespace), not any incidental digit elsewhere. And -
    importantly - only asserts FAIL when the evidence actually *contains* a
    VLAN table or trunk-list to check against; if no such evidence was
    supplied at all, that's a case of insufficient evidence, not a
    confirmed-missing VLAN, so this returns PASS with a note rather than
    over-claiming a problem it can't actually see (Phase 4 fix - the Phase 3
    version FAILed every case that simply didn't include a VLAN table,
    regardless of whether VLANs were even relevant to that case's fault).
    """
    vlan_ref = expected_vlan
    if not vlan_ref:
        m = re.search(r"vlan\s*(\d+)", topology, re.IGNORECASE)
        vlan_ref = m.group(1) if m else None

    if vlan_ref and _has_vlan_evidence(show_output):
        present_as_row = re.search(r"(?m)^\s*" + re.escape(vlan_ref) + r"\s+\S", show_output)
        present_in_trunk = re.search(
            r"(allowed vlans?|trunking vlans enabled)\s*:.*\b" + re.escape(vlan_ref) + r"\b",
            show_output, re.IGNORECASE,
        )
        if not present_as_row and not present_in_trunk:
            return {
                "rule": "missing_vlan",
                "status": "FAIL",
                "severity": "MEDIUM",
                "message": f"VLAN {vlan_ref} is referenced in the topology but does not appear in the VLAN/trunk evidence.",
                "evidence": "show vlan brief / show interfaces trunk",
            }
    return {
        "rule": "missing_vlan",
        "status": "PASS",
        "severity": "MEDIUM",
        "message": "Referenced VLAN(s) exist in the VLAN table/trunk allowed-list, or no VLAN table evidence was supplied to check against.",
        "evidence": "show vlan brief",
    }


_ROUTE_TABLE_LINE_RE = re.compile(
    r"(?m)^[A-Za-z]\*?\s+\d{1,3}(?:\.\d{1,3}){3}(?:/\d{1,2})?\s"
)


def _has_route_table_evidence(show_output: str) -> bool:
    """True only if the evidence includes something that actually looks like
    routing-table output (route-code-prefixed lines, e.g. 'C 10.0.0.0/24 is
    directly connected' or 'S 192.168.50.0/24 [1/0] via ...'). Without an
    actual route table to check against, we cannot tell whether a network is
    missing a route or simply wasn't part of the command the evidence
    happened to capture - asserting FAIL in that case would be guessing, not
    checking (Phase 4 fix: PT-025/PT-028 only supply 'show ip nat
    translations' / 'show access-lists' evidence with no route table at all,
    and the topology mentions their own local subnet - the Phase 3 version
    incorrectly flagged those as a missing route)."""
    return bool(_ROUTE_TABLE_LINE_RE.search(show_output))


def check_missing_route(show_output: str, topology: str = "", destination_network: "str | None" = None) -> dict:
    """
    Flags when a destination network explicitly named in the topology (e.g.
    "...--192.168.50.0/24") does not appear anywhere in the routing evidence
    - i.e. there's no route toward a network the topology says should be
    reachable.

    Only treats a "x.x.x.x/n" token as a *network* if it's actually a valid
    network address (host bits all zero) - "192.168.5.20/24" in a topology
    string like "PC(192.168.5.20/24)" is a host address, not a destination
    network, and must not be checked against the routing table (Phase 4 fix;
    the Phase 3 version of this rule flagged such host addresses as missing
    routes, which was never the intent).

    Also requires actual route-table evidence to be present before ever
    asserting FAIL - see _has_route_table_evidence above.
    """
    import ipaddress

    if not _has_route_table_evidence(show_output):
        return {
            "rule": "missing_route",
            "status": "PASS",
            "severity": "HIGH",
            "message": "No routing-table evidence was supplied to check against (nothing to assess).",
            "evidence": "show ip route",
        }

    if destination_network:
        nets = [destination_network]
    else:
        candidates = re.findall(r"(" + IP_RE + r"/\d{1,2})", topology)
        nets = []
        for c in candidates:
            try:
                ipaddress.ip_network(c, strict=True)
                nets.append(c)
            except ValueError:
                continue  # host address with host bits set, not a network - skip

    for net in nets:
        if net not in show_output:
            return {
                "rule": "missing_route",
                "status": "FAIL",
                "severity": "HIGH",
                "message": f"No route exists to {net}, though the topology indicates it should be reachable.",
                "evidence": "show ip route",
            }
    return {
        "rule": "missing_route",
        "status": "PASS",
        "severity": "HIGH",
        "message": "All destination networks named in the topology are present in the routing table.",
        "evidence": "show ip route",
    }


ALL_RULES = [
    check_duplicate_ip,
    check_subnet_mask,
    check_gateway_mismatch,
    check_interface_down,
    check_missing_vlan,
    check_missing_route,
]
