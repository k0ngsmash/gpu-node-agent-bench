# Node check: smallest version

Proves that one GPU node serves a model at the expected speed. Two dependencies.
Nothing here needs the internet once the two dependencies are on the machine.

| File | What it is |
|---|---|
| `DEPENDENCIES.txt` | The two things to bring in, with exact versions and sizes |
| `fetch-model.sh` | Optional: fetches the model from the source named in `sources.env` |
| `serve.sh` | Starts the model server with Docker |
| `bench.sh` | Sends a fixed load at 1, 2, 4, 8, 16 and 32 requests at once and prints a table |
| `table.py` | Prints the table again from a results folder |
| `EXPECTED.md` | Reference figures from a 96 GB card, and how to read a result |

## Steps

1. Fill in `sources.env` at the repository root (see `sources.env.example`).
2. `python3 check_env.py --sources sources.env`
3. Get the image: `docker pull` the name you set as `IMAGE_VLLM`.
4. Get the model into `MODEL_PATH`: `bash node-check/fetch-model.sh`, or by your own route.
5. `bash node-check/serve.sh` and wait for "ready". First start takes several minutes.
6. `bash node-check/bench.sh`. About 40 minutes. Results go to `./results/`.
7. Compare the table with `EXPECTED.md`.
8. `docker rm -f node-check-vllm` when finished.

## Needs

- Linux, Docker, the NVIDIA container toolkit, one GPU with at least 80 GB of memory.
- Python 3 on the host (only to print the table).
- About 60 GB of disk for the model and 20 GB for the image.

On a smaller card the model will not load at these settings. Run `serve.sh` with a lower
context limit, for example `MAX_MODEL_LEN=32768 bash node-check/serve.sh`, and expect lower
figures than `EXPECTED.md`.

## Status

`serve.sh` and `bench.sh` are cut down from scripts that produced the figures in `EXPECTED.md`:
same server version, same flags, same load. In this reduced form they have been checked for
syntax but not yet run end to end. Treat the first run as their test and report what breaks.
