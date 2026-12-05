"""Check a single HTTP(S) endpoint; exit 0 for up, 1 for down."""
import argparse
import math
import ssl
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, build_opener


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check(url, timeout=5, ca_file=None):
    context = ssl.create_default_context(cafile=ca_file)
    client = build_opener(NoRedirect(), HTTPSHandler(context=context))
    start = time.monotonic()
    try:
        with client.open(url, timeout=timeout) as response:
            status = response.status
        outcome = f"HTTP {status}"
        healthy = 200 <= status < 300
    except HTTPError as error:
        error.close()
        outcome = f"HTTP {error.code}"
        healthy = False
    except (URLError, OSError) as error:
        outcome = f"Connection failed: {error}"
        healthy = False
    return healthy, outcome, round((time.monotonic() - start) * 1000)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("--timeout", type=float, default=5)
    parser.add_argument("--ca-file", help="PEM trust certificate for a local HTTPS endpoint")
    args = parser.parse_args()
    try:
        url = urlsplit(args.url)
        if url.scheme not in ("http", "https") or not url.hostname or url.username or url.password or url.port == 0:
            raise ValueError
    except ValueError:
        parser.error("enter a valid HTTP(S) URL without credentials")
    if args.timeout <= 0 or not math.isfinite(args.timeout):
        parser.error("--timeout must be positive and finite")
    try:
        healthy, outcome, elapsed = check(args.url, args.timeout, args.ca_file)
    except (ValueError, OSError) as error:
        parser.exit(2, f"Check could not run: {error}\n")
    print(f"{'UP' if healthy else 'DOWN'} | {outcome} | {elapsed} ms")
    raise SystemExit(0 if healthy else 1)


if __name__ == "__main__":
    main()
