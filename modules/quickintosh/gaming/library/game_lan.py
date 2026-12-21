"""Optional NixOS runtime firewall change. Never edit the system configuration."""
import os
import subprocess
import sys

IPTABLES = "/run/current-system/sw/bin/iptables"
PORTS = {"tcp": "47984,47989,48010", "udp": "47998,47999,48000,48002,48010"}
NETWORKS = ("192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12")


def rule(operation, net, protocol):
    return [IPTABLES, "-w", "5", operation, "nixos-fw", "-s", net, "-p", protocol,
            "-m", "multiport", "--dports", PORTS[protocol], "-m", "comment",
            "--comment", "quickintosh-moonlight", "-j", "nixos-fw-accept"]


def change(allow):
    added = []
    try:
        for net in NETWORKS:
            for protocol in PORTS:
                status = subprocess.run(rule("-C", net, protocol)).returncode
                if status not in (0, 1):
                    raise RuntimeError("Firewall unavailable")
                if allow and status == 1:
                    subprocess.run(rule("-I", net, protocol), check=True)
                    added.append((net, protocol))
                elif not allow and status == 0:
                    subprocess.run(rule("-D", net, protocol), check=True)
    except Exception:
        for net, protocol in added:
            subprocess.run(rule("-D", net, protocol))
        raise


if __name__ == "__main__":
    if os.geteuid() or sys.argv[1:] not in (["allow"], ["revoke"]):
        sys.exit(2)
    change(sys.argv[1] == "allow")
