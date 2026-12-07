#!/usr/bin/env python3
"""Check whether this machine and network can run the kit. Standard library only.

Local checks always run. Network checks run only with --net and make one HTTPS request per host, sending no data.
"""
import argparse
import json
import shutil
import socket
import ssl
import subprocess
import sys
import urllib.error
import urllib.request

# Public sources the kit depends on. Replace with internal mirrors using --host where a network requires it.
SOURCES = [
    ("github.com", "kit source"),
    ("pypi.org", "Python packages"),
    ("files.pythonhosted.org", "Python package files"),
    ("registry-1.docker.io", "container images"),
    ("huggingface.co", "open model weights and benchmark data"),
]


def read_sources(path):
    """Parse a sources.env file: KEY=VALUE lines, comments and blank lines ignored."""
    out = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def hosts_from_sources(src):
    """The hosts a filled-in sources file points at, with what each is for."""
    from urllib.parse import urlparse
    out = []
    image = src.get("IMAGE_VLLM", "")
    if image:
        first = image.split("/", 1)[0]
        is_host = "." in first or ":" in first or first == "localhost"
        host = first if is_host and "/" in image else "docker.io"
        out.append(("registry-1.docker.io" if host == "docker.io" else host, "IMAGE_VLLM registry"))
    for key, why in (("HF_ENDPOINT", "model source"), ("PIP_INDEX_URL", "Python packages")):
        url = src.get(key, "")
        if url:
            out.append((urlparse(url).netloc or url, key + ": " + why))
    return out


def run(cmd, timeout=15):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout or p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def local_checks():
    out = []
    v = sys.version_info
    out.append(("python", v >= (3, 9), f"{v.major}.{v.minor}.{v.micro}", True))
    for tool, required in (("git", True), ("docker", True), ("nvidia-smi", False)):
        path = shutil.which(tool)
        out.append((tool, path is not None, path or "not found", required))
    if shutil.which("docker"):
        rc, text = run(["docker", "info", "--format", "{{.ServerVersion}} runtimes={{json .Runtimes}}"])
        out.append(("docker daemon", rc == 0, text[:80] if rc == 0 else "cannot reach the daemon", True))
        out.append(("nvidia container runtime", rc == 0 and "nvidia" in text, "present" if "nvidia" in text else "not listed", False))
    if shutil.which("nvidia-smi"):
        rc, text = run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
        gpus = [line.strip() for line in text.splitlines() if line.strip()] if rc == 0 else []
        out.append(("gpus", bool(gpus), "; ".join(gpus)[:80] or "none reported", False))
    free_gb = shutil.disk_usage(".").free / 2**30
    out.append(("free disk here", free_gb >= 50, f"{free_gb:.0f} GiB (the full kit needs several hundred)", False))
    return out


def net_check(host, timeout=10):
    try:
        socket.getaddrinfo(host, 443)
    except OSError as e:
        return False, f"name does not resolve ({e.__class__.__name__})"
    req = urllib.request.Request(f"https://{host}/", method="HEAD", headers={"User-Agent": "check_env"})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
            return True, f"HTTP {r.status}"
    except urllib.error.HTTPError as e:
        # Any HTTP answer means the host was reached; registries answer 401 or 404 at the root.
        return True, f"HTTP {e.code} (reached)"
    except ssl.SSLError as e:
        return False, f"TLS error: {getattr(e, 'reason', e)} (an inspecting proxy needs its CA trusted)"
    except (urllib.error.URLError, OSError) as e:
        return False, f"not reachable: {getattr(e, 'reason', e)}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--net", action="store_true", help="also check that the sources can be reached")
    ap.add_argument("--host", action="append", default=[], help="check this host instead of the default sources (repeatable)")
    ap.add_argument("--sources", metavar="FILE", help="check the sources named in a filled-in sources.env")
    ap.add_argument("--json", action="store_true", help="print JSON")
    a = ap.parse_args()

    rows = [{"check": n, "ok": ok, "detail": d, "required": req} for n, ok, d, req in local_checks()]
    if a.sources:
        src = read_sources(a.sources)
        for key in ("HTTPS_PROXY", "NO_PROXY"):
            if src.get(key):
                import os
                os.environ[key] = src[key]
        if src.get("CA_BUNDLE"):
            import os
            ok = os.path.isfile(src["CA_BUNDLE"])
            rows.append({"check": "CA_BUNDLE file", "ok": ok, "detail": src["CA_BUNDLE"], "required": True})
            if ok:
                os.environ["SSL_CERT_FILE"] = src["CA_BUNDLE"]
        if src.get("MODEL_PATH"):
            import os
            ok = os.path.isdir(src["MODEL_PATH"])
            detail = src["MODEL_PATH"] + ("" if ok else " (not there yet: fetch or copy the model)")
            rows.append({"check": "MODEL_PATH folder", "ok": ok, "detail": detail, "required": False})
        for host, why in hosts_from_sources(src):
            ok, detail = net_check(host)
            rows.append({"check": f"reach {host}", "ok": ok, "detail": f"{detail}; {why}", "required": True})
    elif a.net:
        hosts = [(h, "given with --host") for h in a.host] or SOURCES
        for host, why in hosts:
            ok, detail = net_check(host)
            rows.append({"check": f"reach {host}", "ok": ok, "detail": f"{detail}; {why}", "required": True})
    failed = [r for r in rows if r["required"] and not r["ok"]]
    if a.json:
        print(json.dumps({"ok": not failed, "checks": rows}, indent=2))
    else:
        w = max(len(r["check"]) for r in rows)
        for r in rows:
            mark = "ok  " if r["ok"] else ("FAIL" if r["required"] else "warn")
            print(f"{mark}  {r['check']:<{w}}  {r['detail']}")
        print("\nall required checks passed" if not failed else f"\n{len(failed)} required check(s) failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
