#!/usr/bin/env python3
"""Render the Kubernetes manifests from sources.env. Standard library only.

    python3 k8s/render.py                 # writes k8s/out/*.yaml
    python3 k8s/render.py --sources FILE

Nothing is applied. Read the output, then apply it yourself:
    kubectl create namespace <namespace>
    kubectl apply -f k8s/out/server.yaml
    kubectl apply -f k8s/out/bench-job.yaml      # after the server is ready
"""
import argparse
import os
import string
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def read_sources(path):
    out = {}
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def model_volume(spec):
    kind, _, value = spec.partition(":")
    if kind == "hostPath" and value:
        return "        - name: model\n          hostPath: {path: %s, type: Directory}" % value
    if kind == "pvc" and value:
        return "        - name: model\n          persistentVolumeClaim: {claimName: %s, readOnly: true}" % value
    sys.exit("K8S_MODEL_VOLUME must be hostPath:<folder> or pvc:<claim name>, got: " + repr(spec))


def pod_extras(src, gpu):
    lines = []
    sel = src.get("K8S_NODE_SELECTOR", "")
    if sel:
        if "=" not in sel:
            sys.exit("K8S_NODE_SELECTOR must be key=value")
        k, v = sel.split("=", 1)
        lines.append('      nodeSelector: {"%s": "%s"}' % (k, v))
    secret = src.get("K8S_IMAGE_PULL_SECRET", "")
    if secret:
        lines.append("      imagePullSecrets: [{name: %s}]" % secret)
    if gpu:
        lines.append("      tolerations:")
        lines.append("        - {key: %s, operator: Exists, effect: NoSchedule}" % src["K8S_GPU_RESOURCE"])
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sources", default=os.path.join(HERE, "..", "sources.env"))
    ap.add_argument("--out", default=os.path.join(HERE, "out"))
    a = ap.parse_args()
    if not os.path.isfile(a.sources):
        sys.exit("no sources file at %s: copy sources.env.example to sources.env" % a.sources)
    src = read_sources(a.sources)
    need = ["IMAGE_VLLM", "SERVED_NAME", "ENDPOINT_URL", "K8S_NAMESPACE", "K8S_GPU_RESOURCE",
            "K8S_GPU_COUNT", "K8S_MODEL_VOLUME", "K8S_MODEL_SUBPATH"]
    missing = [k for k in need if not src.get(k)]
    if missing:
        sys.exit("not set in %s: %s" % (a.sources, ", ".join(missing)))
    if "127.0.0.1" in src["ENDPOINT_URL"] or "localhost" in src["ENDPOINT_URL"]:
        print("note: ENDPOINT_URL is local. For the Job use the Service address, for example\n"
              "      http://node-check-vllm.%s.svc:8000" % src["K8S_NAMESPACE"])
    values = dict(src)
    values["MODEL_VOLUME"] = model_volume(src["K8S_MODEL_VOLUME"])
    values["POD_EXTRAS"] = pod_extras(src, gpu=True)
    values["POD_EXTRAS_NOGPU"] = pod_extras(src, gpu=False)
    os.makedirs(a.out, exist_ok=True)
    for name in ("server.yaml", "bench-job.yaml"):
        text = open(os.path.join(HERE, name + ".tmpl")).read()
        rendered = string.Template(text).safe_substitute(values)
        rendered = "\n".join(line for line in rendered.splitlines() if line.strip() != "") + "\n"
        with open(os.path.join(a.out, name), "w") as f:
            f.write(rendered)
        print("wrote", os.path.join(a.out, name))


if __name__ == "__main__":
    main()
