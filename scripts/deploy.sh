#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
image="${1:?Usage: deploy.sh IMAGE [NAMESPACE]}"
namespace="${2:-wisecow}"
[[ "$image" =~ ^[a-zA-Z0-9][a-zA-Z0-9._/@:-]+$ ]] || { echo 'Invalid image reference' >&2; exit 2; }
kubectl -n "$namespace" get secret wisecow-tls >/dev/null
sed "s|image: WISECOW_IMAGE|image: $image|" k8s/wisecow.yaml | kubectl -n "$namespace" apply -f -
kubectl -n "$namespace" rollout status deployment/wisecow --timeout=180s
