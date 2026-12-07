# gpu-node-agent-bench

A test kit for measuring how well a GPU inference node serves coding agents, using open models
and public benchmarks only.

Every file is plain text and small, so it can be read in full before it is run. Nothing in this
repository contains an address, a credential or a path that belongs to any one environment:
those go in one file, `sources.env`, which each environment fills in for itself.

## How it fits together

| Part | What it is |
|---|---|
| `sources.env.example` | The one file to fill in: where images, models and packages come from here, and where the tests send load |
| `check_env.py` | Checks the machine, and that the sources in `sources.env` can be reached |
| `node-check/` | The smallest test: one model, a fixed load, reference figures. Runs with Docker |
| `k8s/` | The same test on Kubernetes: manifests rendered from `sources.env` |

The tests only need an OpenAI-compatible endpoint (`ENDPOINT_URL`). How the model server is
deployed behind it (Docker, Kubernetes, a gateway or scheduler such as llm-d) is a separate
choice, and the same test measures each of them.

## Start here

    cp sources.env.example sources.env      # then edit it
    python3 check_env.py                    # the machine: Python, git, Docker, GPUs, disk
    python3 check_env.py --sources sources.env   # can the sources you named be reached?

`check_env.py` makes one HTTPS request per source and sends no data. It exits 0 when every
required check passes. Add `--json` for output to attach to a ticket.

Then follow `node-check/README.md`.

## Order of work

1. Node check with Docker on one node. Compare with `node-check/EXPECTED.md`.
2. The same node check through Kubernetes (`k8s/README.md`). The difference from step 1 is the
   cost of the orchestration layer.
3. The same again through any gateway or scheduler placed in front. The difference from step 2
   is the cost or benefit of that layer.

Each step changes one thing, so each difference has one cause.

## What the kit needs

| Need | Why |
|---|---|
| Linux host with NVIDIA GPUs and a recent driver | Runs the model server |
| Docker with the NVIDIA container toolkit, or Kubernetes with the NVIDIA device plugin | Runs the containers |
| A container registry that can supply the model server image | About 10 GB |
| A source for open model weights | About 48 GB for the first model |
| Python 3.9 or later on the machine that runs the scripts | Standard library only |
