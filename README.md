# gpu-node-agent-bench

A test kit for measuring how well a GPU inference node serves coding agents, using open models and public
benchmarks only.

Status: early. Two parts so far:

- `check_env.py`: checks that a machine and its network can run the kit.
- `node-check/`: the smallest test. One model, two scripts, and reference figures to compare against.

Every file is plain text and small, so it can be read in full before it is run.

## Check that this environment can run the kit

Needs Python 3.9 or later. Nothing to install.

    python3 check_env.py            # local checks only: Python, git, Docker, GPUs, disk
    python3 check_env.py --net      # also checks that the public sources the kit depends on can be reached

`--net` makes one HTTPS request to each host listed in `SOURCES` in the script and sends no data. Run it only where
you are permitted to test outbound access. In a network that serves these through internal mirrors, pass them
instead, for example:

    python3 check_env.py --net --host registry.example.internal --host pypi.example.internal

The script prints a table and exits 0 when every required check passes, 1 otherwise. `--json` prints the same
result as JSON for attaching to a ticket.

## What the kit will need

| Need | Why |
|---|---|
| Linux host with NVIDIA GPUs and a recent driver | Runs the model server |
| Docker with the NVIDIA container toolkit | Model server and benchmark task containers |
| A container registry that can supply the model server image and the benchmark task images | Hundreds of GB of images |
| A source for open model weights | 20 to 150 GB per model |
| A Python package source | The agent and its dependencies |
| Local NVMe with free space | Models, images, results |
