#!/usr/bin/env python
"""Re-capture inputs/design/reference.png from the reference solution."""
import os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from verify import Browser, serve, ROOT, DESIGN, PORT  # noqa: E402


def main():
    os.makedirs(DESIGN, exist_ok=True)
    srv = serve(ROOT, PORT)
    tmp = tempfile.mkdtemp(prefix="traffic_capture_")
    b = Browser(tmp)
    try:
        b.viewport(1440, 900)
        b.go(f"http://127.0.0.1:{PORT}/solution/index.html")
        out = os.path.join(DESIGN, "reference.png")
        print("captured", out, "sha256=" + b.shot(out))
    finally:
        b.close(); srv.shutdown(); shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
