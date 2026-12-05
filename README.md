# Wisecow | AccuKnox DevOps trainee practical

Wisecow displays an ASCII cow and a random fortune. The [Apache-2.0 upstream](https://github.com/nyrahul/wisecow/tree/32b220c9deecb46d621f6c849599d838b39ad488) Bash and netcat version is retained in `wisecow.sh` with its original README and license. The container runs a small Python HTTP adapter using the same `fortune` and `cowsay` programs, with standard HTTP response headers, escaped output, bounded subprocesses, and a separate health endpoint.

## Run with Docker

Use Docker Desktop in Linux container mode on Windows. In PowerShell, confirm both the Docker CLI and the engine are available with `docker version`. From the project root:

```text
docker build -t wisecow:local .
docker run --rm -p 127.0.0.1:4499:4499 wisecow:local
```

Open http://127.0.0.1:4499 for the cow or use `python scripts/health_check.py http://127.0.0.1:4499/healthz` from another terminal.

## CI and deployment

Open the repository's **Actions** tab. Pushes and pull requests run the Python tests and start a Docker container for a smoke test. On `main` the workflow also pushes a commit-tagged image to GitHub Container Registry and deploys the exact pushed digest to a temporary kind cluster. This is an automated **demo deployment**, not a persistent hosted environment. The app is reachable in the cluster through a ClusterIP Service on 443; the test port-forwards that Service and verifies both the TLS certificate and a successful application response. The cluster and certificate are discarded with the runner.

The registry package can remain private. CI creates a pull Secret in its demo namespace using only the workflow's short-lived package-read token. The repository itself can be public without exposing registry credentials or certificate private keys.

## Reproduce the Kubernetes demo locally

Use Bash (e.g. WSL with Docker Desktop integration), Docker, kubectl, kind and OpenSSL. These commands create a fresh local demo cluster:

```bash
kind create cluster --name wisecow
docker build -t wisecow:local .
kind load docker-image wisecow:local --name wisecow
bash scripts/demo-tls.sh wisecow ./tls
bash scripts/deploy.sh wisecow:local wisecow
kubectl -n wisecow port-forward service/wisecow 8443:443 --address 127.0.0.1
```

From a second terminal:

```bash
curl --fail --cacert tls/tls.crt https://127.0.0.1:8443/
python3 scripts/health_check.py https://127.0.0.1:8443/healthz --ca-file tls/tls.crt
```

Each Pod contains Wisecow and a non-root Nginx TLS proxy. Only the proxy is accessible through the Service. The proxy forwards plain HTTP to Wisecow over the Pod's loopback interface. The self-signed demo certificate is valid for localhost and 127.0.0.1 and is trusted explicitly by the client, not by disabling verification. For a lasting cluster, provision the `wisecow-tls` Secret with a trusted certificate for the actual hostname, configure registry access if needed, and run `scripts/deploy.sh` with the image digest from CI. A production public endpoint and cluster credentials are not part of this demo. To clean up locally, stop the port-forward, run `kind delete cluster --name wisecow`, and remove the disposable `tls` directory.

## Problem 2: Python scripts

| Script | Run | Behavior |
| --- | --- | --- |
| Log analyzer | `python scripts/log_analyzer.py tests/sample-access.log --top 5` | Counts 404s, ranks requested paths and client IPs, and reports malformed lines. Query strings are ignored for path ranking. |
| Application health checker | `python scripts/health_check.py http://127.0.0.1:4499/healthz` | Reports UP for 2xx; DOWN for other statuses, timeouts or connection failures. Does not follow redirects. Exits 0 for UP, 1 for DOWN, 2 for invalid input. Re-run periodically to sample uptime. |

Run the tests with `python -m unittest discover -s tests -v`.
