"""va_security.py - a plain-language check of what this computer is listening on.

It only reads the list of open listening ports (no root needed). It cannot see knocks on ports
nothing is listening on, and it cannot see ports below 1024 unless it is run as root.
"""
import shutil
import subprocess

# Ports that attackers scan for first, with the reason in plain words.
RISKY_PORTS = {
    21: "file transfer (FTP) - often left open with no password",
    23: "remote login (Telnet) - sends passwords in plain text",
    135: "Windows file sharing (RPC)",
    139: "Windows file sharing (NetBIOS)",
    445: "Windows file sharing (SMB) - the port used by most network worms",
    1433: "database (Microsoft SQL)",
    3306: "database (MySQL)",
    3389: "remote desktop (RDP)",
    4444: "a port hackers' tools often use",
    5555: "Android debugging (ADB) - lets a connected device run commands",
    5900: "remote desktop (VNC)",
    6379: "database (Redis) - often open with no password",
    27017: "database (MongoDB) - often open with no password",
}

VALERIE_WEB_PORT = 8790


def listening_ports():
    """Return a list of (address, port) for TCP ports this computer listens on. Empty if unknown."""
    ss = shutil.which("ss")
    if not ss:
        return []
    try:
        out = subprocess.run([ss, "-H", "-tln"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    found = []
    for line in out.splitlines():
        parts = line.split()
        if len(parts) < 4:
            continue
        addr_port = parts[3]
        host, _, port = addr_port.rpartition(":")
        if port.isdigit():
            found.append((host.strip("[]"), int(port)))
    return found


def check_report(listeners=None):
    """Return a list of plain sentences about this computer's open ports (most important first)."""
    listeners = listening_ports() if listeners is None else listeners
    lines = []
    for host, port in sorted(set(listeners), key=lambda x: x[1]):
        if port in RISKY_PORTS and host not in ("127.0.0.1", "::1"):
            lines.append(f"Port {port} is open to your network: {RISKY_PORTS[port]}. "
                         "Nothing in Valerie uses it. Check your network security, or close it.")
    if any(p == VALERIE_WEB_PORT and h not in ("127.0.0.1", "::1") for h, p in listeners):
        lines.append(f"Valerie's phone chat is listening on port {VALERIE_WEB_PORT} for your home network. "
                     "It needs the PIN, and it only answers private addresses.")
    if not lines:
        lines.append("No risky ports are open to your network.")
    return lines


# ---------------------------------------------------------------- unused ports and unknown devices

def expected_ports(cfg):
    """Ports the owner expects to be open to the network (config security.expected_ports).
    Valerie's own phone chat port is always expected when the owner turned phone chat on."""
    s = (cfg or {}).get("security") or {}
    ports = set(int(p) for p in (s.get("expected_ports") or []) if str(p).isdigit())
    return ports


def unexpected_ports(listeners, cfg):
    """Ports open to the network that the owner has not said are expected. Localhost-only ports are ignored."""
    expected = expected_ports(cfg)
    out = []
    for host, port in sorted(set(listeners), key=lambda x: x[1]):
        if host in ("127.0.0.1", "::1", "localhost"):
            continue
        if port not in expected:
            out.append((host, port))
    return out


def neighbours(text=None):
    """Devices seen on the local network: list of (ip, mac). Reads `ip neigh show` (no root, no dashboard)."""
    if text is None:
        ip = shutil.which("ip")
        if not ip:
            return []
        try:
            text = subprocess.run([ip, "neigh", "show"], capture_output=True, text=True, timeout=10).stdout
        except (OSError, subprocess.SubprocessError):
            return []
    devs = []
    for line in text.splitlines():
        parts = line.split()
        if len(parts) >= 5 and "lladdr" in parts and parts[0].count(".") == 3:
            mac = parts[parts.index("lladdr") + 1].lower()
            if "FAILED" not in line and "INCOMPLETE" not in line:
                devs.append((parts[0], mac))
    return sorted(set(devs))


def unknown_devices(devices, cfg):
    """Devices whose MAC is not in config security.known_devices (a list of MAC addresses)."""
    known = {str(m).lower() for m in ((cfg or {}).get("security") or {}).get("known_devices") or []}
    return [(ip, mac) for ip, mac in devices if mac not in known]
