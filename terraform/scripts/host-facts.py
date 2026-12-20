#!/usr/bin/env python3
"""Terraform external data source: query JSON on stdin, string map on stdout."""

from __future__ import annotations

import json
import os
import pathlib
import platform
import socket
import subprocess
import sys


def command_output(args: list[str]) -> str:
    try:
        return subprocess.check_output(args, text=True, stderr=subprocess.DEVNULL).strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def main() -> None:
    raw = sys.stdin.read() or "{}"
    query = json.loads(raw) if raw.strip() else {}
    models_dir = query.get("models_dir", "")
    gguf_name = query.get("gguf_name", "model.gguf")
    gguf_path = pathlib.Path(models_dir) / gguf_name if models_dir else None

    os_release: dict[str, str] = {}
    os_release_path = pathlib.Path("/etc/os-release")
    if os_release_path.is_file():
        for line in os_release_path.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                key, value = line.split("=", 1)
                os_release[key] = value.strip().strip('"')

    memory_kib = "0"
    cpu_model = ""
    meminfo = pathlib.Path("/proc/meminfo")
    if meminfo.is_file():
        for line in meminfo.read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                memory_kib = line.split()[1]
                break
    cpuinfo = pathlib.Path("/proc/cpuinfo")
    if cpuinfo.is_file():
        for line in cpuinfo.read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break

    runtime_version = command_output(["podman", "version", "--format", "{{.Client.Version}}"])
    weights_present = bool(
        gguf_path is not None and gguf_path.is_file() and gguf_path.stat().st_size > 0
    )

    json.dump(
        {
            "hostname": socket.gethostname(),
            "os_name": os_release.get("NAME", platform.system()),
            "os_version": os_release.get("VERSION_ID", ""),
            "os_pretty": os_release.get("PRETTY_NAME", ""),
            "arch": platform.machine(),
            "cpus": str(os.cpu_count() or 0),
            "memory_mib": str(int(memory_kib) // 1024),
            "cpu_model": cpu_model,
            "runtime": "podman" if runtime_version else "missing",
            "runtime_version": runtime_version,
            "uid": str(os.getuid()),
            "weights_present": "true" if weights_present else "false",
            "weights_path": str(gguf_path) if gguf_path is not None else "",
        },
        sys.stdout,
    )
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
