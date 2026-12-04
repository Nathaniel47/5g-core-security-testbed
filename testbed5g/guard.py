"""Lab-only guard. Every attack and traffic command calls assert_lab_target() first.

A target is allowed only if every address it resolves to lies inside the lab subnet (or the
simulated phones' address pool behind the lab UPF). Names are resolved from a fixed table in
config, never through DNS, so a poisoned or surprising DNS answer cannot widen the scope.
"""

import ipaddress
import json
import re
import subprocess

from testbed5g import config


class LabGuardError(RuntimeError):
    """Raised when a target or the lab network fails a safety check."""


def _lab_networks() -> list[ipaddress.IPv4Network]:
    return [ipaddress.ip_network(config.LAB_SUBNET), ipaddress.ip_network(config.LAB_UE_SUBNET)]


def _strip(target: str) -> str:
    t = target.strip()
    t = re.sub(r"^[a-z][a-z0-9+.-]*://", "", t, flags=re.I)  # scheme
    t = t.split("/", 1)[0] if "/" in t and not re.fullmatch(r"[\d.]+/\d+", t) else t
    if t.startswith("["):  # bracketed IPv6 with optional port
        return t[1 : t.index("]")] if "]" in t else t
    if t.count(":") == 1:  # host:port
        t = t.split(":", 1)[0]
    return t


def resolve_lab_target(target: str) -> list[str]:
    """Return the addresses a target stands for, or raise LabGuardError."""
    if not isinstance(target, str) or not target.strip():
        raise LabGuardError("empty target")
    host = _strip(target)
    if host.lower() in config.LAB_HOSTS:
        return [config.LAB_HOSTS[host.lower()]]
    if "/" in host:
        try:
            net = ipaddress.ip_network(host, strict=False)
        except ValueError as exc:
            raise LabGuardError(f"not an address or lab name: {target!r}") from exc
        return [str(net)]
    try:
        ipaddress.ip_address(host)
    except ValueError as exc:
        raise LabGuardError(f"not an address or lab name: {target!r}") from exc
    return [host]


def assert_lab_target(target: str) -> list[str]:
    """Raise LabGuardError unless the target is wholly inside the lab. Returns its addresses."""
    allowed = _lab_networks()
    gateway = ipaddress.ip_address(config.LAB_GATEWAY)
    addresses = resolve_lab_target(target)
    for item in addresses:
        net = ipaddress.ip_network(item, strict=False)
        if net.version != 4:
            raise LabGuardError(f"{target!r}: only IPv4 lab addresses are allowed")
        if not any(net.subnet_of(a) for a in allowed):
            raise LabGuardError(f"{target!r} is outside the lab network {config.LAB_SUBNET}")
        if gateway in net:
            raise LabGuardError(f"{target!r} includes the Docker gateway (the host side)")
    return addresses


def check_network_info(info: list[dict]) -> None:
    """Pure check on `docker network inspect` output, so it can be tested without Docker."""
    if not info:
        raise LabGuardError(f"Docker network {config.LAB_NETWORK_NAME} does not exist")
    net = info[0]
    if not net.get("Internal"):
        raise LabGuardError("lab network is not internal: it could reach the internet")
    subnets = [c.get("Subnet") for c in (net.get("IPAM") or {}).get("Config") or []]
    if subnets != [config.LAB_SUBNET]:
        raise LabGuardError(f"lab network subnet is {subnets}, expected {[config.LAB_SUBNET]}")


def assert_lab_network_internal() -> None:
    """Refuse to continue unless Docker says the lab network is internal and has our subnet."""
    try:
        out = subprocess.run(
            ["docker", "network", "inspect", config.LAB_NETWORK_NAME],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout
    except (subprocess.SubprocessError, FileNotFoundError) as exc:
        raise LabGuardError(f"cannot inspect the lab network: {exc}") from exc
    check_network_info(json.loads(out))
