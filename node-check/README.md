# Node check: smallest version

Proves that one GPU node serves a model at the expected speed. Two dependencies, two scripts.
Nothing here needs the internet once the two dependencies are on the machine.

Files, in the order you use them:

| File | What it is |
|---|---|
| `DEPENDENCIES.txt` | The two things to bring in, with exact versions and sizes |
| `serve.sh` | Starts the model server |
| `bench.sh` | Sends a fixed load at 1, 2, 4, 8, 16 and 32 requests at once and prints a table |
| `EXPECTED.md` | Reference figures from a node with 96 GB cards, to compare against |

## Steps

1. Get the container image and the model in `DEPENDENCIES.txt` onto the machine.
2. Edit the three settings at the top of `serve.sh` (image name, model folder, GPU).
3. `bash serve.sh` and wait for "ready". First start takes several minutes.
4. `bash bench.sh`. About 40 minutes. Results go to `./results/`.
5. Compare the table with `EXPECTED.md`.
6. `docker rm -f node-check-vllm` when finished.

## Needs

- Linux, Docker, the NVIDIA container toolkit, one GPU with at least 80 GB of memory.
- Python 3 on the host (only to print the table).
- About 60 GB of disk for the model and 20 GB for the image.

On a smaller card the model will not load at these settings. Lower `MAX_MODEL_LEN` in `serve.sh`,
and expect lower figures than `EXPECTED.md`.
