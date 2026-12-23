"""va_network.py - Valerie's home-network guardian tools (generic: no personal data baked in).

network_check()  -> "why is my internet slow?": speed test, live laptop traffic, busiest programs,
                    Wi-Fi signal, devices on the network. Returns plain facts for Valerie to explain.
security_check() -> intrusion watch: listening ports vs the saved baseline, remote logins,
                    unknown devices, new startup programs.
Baselines live in ~/.local/share/valerie-assistant/guardian/ and are created on first run.
"""
import json, os, re, socket, subprocess, time



def is_home_network_address(addr):
    """True only for private (home-network) IPv4 addresses and this laptop's loopback. Anything else is refused."""
    import ipaddress
    try:
        ip = ipaddress.ip_address(str(addr or "").strip())
    except ValueError:
        return False
    if ip.version != 4:
        return False
    if ip.is_loopback:
        return True
    # Only the three home-network ranges. Python's is_private also counts documentation ranges, so do not use it.
    home = (ipaddress.ip_network("10.0.0.0/8"), ipaddress.ip_network("172.16.0.0/12"),
            ipaddress.ip_network("192.168.0.0/16"))
    return any(ip in net for net in home)


def _watch():
    try:
        import config as cfg_mod
        return cfg_mod.load_config().get("network_watch") or {}
    except Exception:
        return {}


def _guard_dir():
    return os.path.expanduser(_watch().get("baseline_dir") or "~/.local/share/valerie-assistant/guardian")


def _dash_status():
    """Optional JSON status file from a home dashboard (config network_watch.status_file); '' = none."""
    return os.path.expanduser(_watch().get("status_file") or "")


def check_services():
    """Is each watched service (config network_watch.services) answering on its port? Skips unset entries."""
    out = []
    for s in _watch().get("services") or []:
        if not isinstance(s, dict) or not s.get("enabled") or not s.get("host"):
            continue
        try:
            port = int(s.get("port") or 0)
        except (TypeError, ValueError):
            continue
        if not 0 < port < 65536:
            continue
        try:
            with socket.create_connection((str(s["host"]), port), timeout=3):
                out.append("%s is answering" % s.get("name", "a service"))
        except OSError:
            out.append("%s is NOT answering" % s.get("name", "a service"))
    return out


def home_summary(max_age=1800):
    """One-line home-system summary from the status collector (works offline). None if missing or stale."""
    try:
        with open(_dash_status()) as f:
            d = json.load(f)
        if time.time() - d.get("generated", 0) > max_age or not d.get("summary"):
            return None
        return d["summary"].strip()
    except Exception:
        return None


def _sh(cmd, timeout=20):
    try:
        return subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except Exception:
        return ""


def _iface():
    route = _sh("ip route show default")
    m = re.search(r"dev (\S+)", route)
    return m.group(1) if m else None


def _bytes(iface):
    for line in open("/proc/net/dev"):
        if line.strip().startswith(iface + ":"):
            p = line.split(":")[1].split()
            return int(p[0]), int(p[8])
    return 0, 0


def _speed_test():
    """Small real test against Cloudflare (about 10 MB down, 2 MB up)."""
    out = {}
    d = _sh("curl -s -o /dev/null -w '%{speed_download} %{time_total}' "
            "'https://speed.cloudflare.com/__down?bytes=10000000' --max-time 40", timeout=45).split()
    if len(d) == 2 and float(d[0]) > 0:
        out["download_mbps"] = round(float(d[0]) * 8 / 1e6, 1)
    u = _sh("head -c 2000000 /dev/zero | curl -s -o /dev/null -w '%{speed_upload}' --data-binary @- "
            "https://speed.cloudflare.com/__up --max-time 40", timeout=45)
    try:
        if float(u) > 0:
            out["upload_mbps"] = round(float(u) * 8 / 1e6, 1)
    except ValueError:
        pass
    p = re.search(r"= [\d.]+/([\d.]+)/", _sh("ping -c 4 -q 1.1.1.1", timeout=15))
    if p:
        out["ping_ms"] = round(float(p.group(1)))
    return out


def network_check(run_speed_test=True):
    facts = []
    iface = _iface()
    if not iface:
        return "The laptop isn't connected to any network right now."
    wifi = _sh("nmcli -t -f ACTIVE,SSID,SIGNAL dev wifi | grep '^yes'").split(":")
    if len(wifi) == 3:
        facts.append(f"Connected to Wi-Fi '{wifi[1]}' at {wifi[2]}% signal" +
                     (" (weak signal can cause slowness)" if wifi[2].isdigit() and int(wifi[2]) < 50 else ""))
    # live traffic on this laptop over 3 seconds
    r1, t1 = _bytes(iface)
    time.sleep(3)
    r2, t2 = _bytes(iface)
    down = (r2 - r1) * 8 / 3 / 1e6
    up = (t2 - t1) * 8 / 3 / 1e6
    facts.append(f"This laptop is using {down:.1f} Mbps down and {up:.1f} Mbps up right now")
    # programs with the most open internet connections
    conns = {}
    for m in re.finditer(r'users:\(\("([^"]+)"', _sh("ss -tunp state established")):
        conns[m.group(1)] = conns.get(m.group(1), 0) + 1
    if conns:
        top = sorted(conns.items(), key=lambda x: -x[1])[:3]
        facts.append("Programs with the most connections: " + ", ".join(f"{n} ({c})" for n, c in top))
    # devices on the network (from the dashboard collector, if installed)
    try:
        with open(_dash_status()) as f:
            devs = json.load(f)["network"]["devices"]
        home = [d for d in devs if d.get("up")]
        new = [d for d in home if not d.get("known")]
        facts.append(f"{len(home)} devices are on the network" +
                     (f", including {len(new)} I don't recognize" if new else ""))
    except Exception:
        pass
    facts.extend(check_services())
    if run_speed_test:
        s = _speed_test()
        if s:
            facts.append("Speed test: " + ", ".join(
                f"{k.replace('_mbps', '').replace('_ms', '')} {v}{' ms' if k.endswith('_ms') else ' Mbps'}"
                for k, v in s.items()))
            os.makedirs(_guard_dir(), exist_ok=True)
            with open(os.path.join(_guard_dir(), "speed-history.jsonl"), "a") as f:
                f.write(json.dumps(dict(s, ts=int(time.time()))) + "\n")
        else:
            facts.append("The speed test couldn't reach the internet, so the internet connection itself may be down")
    facts.append("Note: a laptop can only see its own traffic. Per-device usage needs a router that reports it")
    return ". ".join(facts) + "."


def _baseline(name, current, save=False):
    """Compare a set of items with the saved baseline. Read-only unless save=True (owner-approved path only)."""
    p = os.path.join(_guard_dir(), name + ".json")
    if not os.path.exists(p):
        if save:
            os.makedirs(_guard_dir(), exist_ok=True)
            with open(p, "w") as f:
                json.dump(sorted(current), f)
        return set(), True
    with open(p) as f:
        known = set(json.load(f))
    return set(current) - known, False


def security_check(save=False):
    """Read-only by default. save=True writes the normal baseline; only accept_baseline() (owner-approved) passes it."""
    facts = []
    # 1. listening ports open to the network (not just localhost)
    ports = set()
    for line in _sh("ss -tulnpH").splitlines():
        p = line.split()
        if len(p) >= 5 and not re.match(r"(127\.|\[::1\]|::1)", p[4]):
            prog = re.search(r'"([^"]+)"', line)
            addr = re.sub(r"\[?fe80::[^\]%]*\]?(%[^:\s]+)?", "[fe80::]", p[4])   # link-local address changes each boot
            port = addr.rsplit(":", 1)[-1]
            if p[0] == "udp" and not prog and port.isdigit() and int(port) >= 32768:
                addr = addr.rsplit(":", 1)[0] + ":random"   # system's random UDP port, new each boot
            ports.add(f"{p[0]} {addr} {prog.group(1) if prog else '?'}")
    new, first = _baseline("ports", ports, save)
    facts.append(f"{len(ports)} programs are listening for network connections" +
                 (" (no saved normal yet; ask me to save this as normal)" if first else
                  f"; NEW since baseline: {', '.join(sorted(new))}" if new else "; all match your normal baseline"))
    # 2. remote logins / sessions
    who = [l for l in _sh("who").splitlines() if re.search(r"\(\d+\.\d+\.\d+\.\d+\)", l)]
    facts.append(f"Remote login sessions right now: {len(who)}" + (f" -> {'; '.join(who)}" if who else ""))
    fails = _sh("journalctl --since '-24h' -q --no-pager 2>/dev/null | grep -ciE 'failed password|authentication failure'")
    if fails and fails != "0":
        facts.append(f"{fails} failed login attempts in the last 24 hours")
    # 3. startup programs (autostart + user services + cron)
    items = set()
    for d in (os.path.expanduser("~/.config/autostart"),):
        if os.path.isdir(d):
            items |= {"autostart:" + f for f in os.listdir(d)}
    items |= {"user-service:" + l.split()[0] for l in
              _sh("systemctl --user list-unit-files --state=enabled --no-legend").splitlines() if l.strip()}
    items |= {"cron:" + l for l in _sh("crontab -l 2>/dev/null").splitlines() if l.strip() and not l.startswith("#")}
    new, first = _baseline("startup", items, save)
    facts.append(f"{len(items)} things start automatically" +
                 (" (no saved normal yet)" if first else
                  f"; NEW since baseline: {', '.join(sorted(new))}" if new else "; nothing new"))
    # 4. unused ports: open to the network but not on the owner's expected list
    import va_security
    import config as cfg_mod
    cfg = cfg_mod.load_config()
    open_to_net = va_security.unexpected_ports(va_security.listening_ports(), cfg)
    facts.append("Ports open to your network that you have not marked as expected: " +
                 (", ".join(str(p) for _h, p in open_to_net) if open_to_net else "none"))
    # 5. device identity: devices on the local network whose MAC is not in the owner's known list
    seen = va_security.neighbours()
    strangers = va_security.unknown_devices(seen, cfg)
    facts.append(f"{len(seen)} devices seen on your network; not yet marked known: " +
                 (", ".join(f"{ip} ({mac})" for ip, mac in strangers) if strangers else "none"))
    facts.append("If something looks wrong, don't delete anything yet; tell the owner first")
    return ". ".join(facts) + "."


def accept_baseline():
    """Owner-approved only (through va_extras.owner_gate): make the current ports/startup items the new normal."""
    for n in ("ports", "startup"):
        p = os.path.join(_guard_dir(), n + ".json")
        if os.path.exists(p):
            os.remove(p)
    security_check(save=True)
    return "Done. I saved what's running now as the new normal."


def repair_guidance(problem=""):
    """No automatic repairs exist. Give safe, read-first steps instead of changing anything."""
    return ("I won't change anything on this laptop by myself. Safe steps for " + (problem or "this") + ": "
            "1) run the check again and note the exact line that looks wrong; "
            "2) if it is a new port or startup item, find the program name and check that you installed it; "
            "3) only if you are sure it is yours, ask me to save the current setup as normal, which needs your OK.")
