# Node check on Kubernetes

The same model server and the same load as `node-check/`, as Kubernetes objects. Use it after
the Docker node check has passed on the same node, so the two can be compared.

| File | What it is |
|---|---|
| `server.yaml.tmpl` | Deployment and Service for the model server: one pod, one GPU |
| `bench-job.yaml.tmpl` | A Job that sends the node check load to `ENDPOINT_URL` |
| `render.py` | Fills the two templates from `sources.env`. Applies nothing |
| `table_from_log.py` | Prints the results table from the Job's log |

## Steps

1. In `sources.env`, fill in the Kubernetes section and set `ENDPOINT_URL` to the address the
   Job should call. For the plain Service that is `http://node-check-vllm.<namespace>.svc:8000`.
2. `python3 k8s/render.py` writes `k8s/out/server.yaml` and `k8s/out/bench-job.yaml`.
3. Read both files. Then:

        kubectl create namespace <namespace>
        kubectl apply -f k8s/out/server.yaml
        kubectl -n <namespace> rollout status deploy/node-check-vllm --timeout=45m
        kubectl apply -f k8s/out/bench-job.yaml
        kubectl -n <namespace> wait --for=condition=complete job/node-check-bench --timeout=90m
        kubectl -n <namespace> logs job/node-check-bench | grep '^RESULT ' | cut -c8- > results.jsonl
        python3 k8s/table_from_log.py results.jsonl

4. Compare with the Docker result on the same node, then with `node-check/EXPECTED.md`.

## Assumptions

- The cluster exposes GPUs as a resource (`K8S_GPU_RESOURCE`, normally `nvidia.com/gpu`).
- The model is already on a volume the pods can mount: a folder on the node (`hostPath:`) or an
  existing claim (`pvc:`). Getting it there is outside these files.
- The image named in `IMAGE_VLLM` can be pulled by the cluster.

## A gateway or scheduler in front (llm-d and similar)

The test does not care what sits between it and the model server. To measure a gateway:

1. Deploy the gateway by its own instructions, serving the same model with the same server
   version and the same flags as `server.yaml.tmpl`. Different flags make a different test.
2. Set `ENDPOINT_URL` to the gateway's address and `SERVED_NAME` to the model name it exposes.
3. Render and apply only `bench-job.yaml`.

Run it first with one model server behind the gateway. That figure against the plain Service
is the gateway's overhead. Only then add servers.

What a gateway is expected to add, and what later tests in this kit will measure:

| Capability | Why it matters |
|---|---|
| A limit on requests in flight per model server | A server past about 16 long requests at once gets slower, not faster |
| Sending a returning session to the server that holds its cache | Otherwise the session is recomputed from nothing |
| Queueing in front of the servers | Work waits at the gateway, where it can be seen and ordered |

## Status

The templates render to valid YAML and mirror the tested Docker settings. They have not been
applied to a cluster. Treat the first apply as their test.
