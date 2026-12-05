#!/usr/bin/env bash
set -euo pipefail
umask 077
namespace="${1:-wisecow}"
out="${2:-tls}"
mkdir -p "$out"
[[ ! -e "$out/tls.key" && ! -e "$out/tls.crt" ]] || { echo 'Use a fresh certificate directory' >&2; exit 2; }
openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 2 -keyout "$out/tls.key" -out "$out/tls.crt" -subj '/CN=localhost' -addext 'subjectAltName=DNS:localhost,IP:127.0.0.1'
kubectl create namespace "$namespace" --dry-run=client -o yaml | kubectl apply -f -
kubectl -n "$namespace" create secret tls wisecow-tls --cert="$out/tls.crt" --key="$out/tls.key"
