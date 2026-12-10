#!/usr/bin/env bash
# Presets the SystemTechnics server and public key before compiling.
# Runs in CI after checkout (with submodules); fails loudly if a pattern no longer matches.
set -euo pipefail

HOST="remote.systemtechnics.de"
KEY="UntMsfyISd5iJqvyhB9P7WO+VyoFZMyykD8bb9PuStg="
PRODUCT="SystemTechnics IT Remote"

python3 -I - "$HOST" "$KEY" "$PRODUCT" <<'PY'
import sys
host, key, product = sys.argv[1:4]

def patch(path, old, new):
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    if text.count(old) != 1:
        sys.exit(f"{path}: expected exactly one match for: {old}")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text.replace(old, new))
    print(f"patched {path}")

cfg = "libs/hbb_common/src/config.rs"
patch(cfg,
      'pub const RENDEZVOUS_SERVERS: &[&str] = &["rs-ny.rustdesk.com"];',
      f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{host}"];')
patch(cfg,
      'pub const RS_PUB_KEY: &str = "OeVuKk5nlHiXp+APNn0Y3pC1Iwpwn44JGqrQCsWqmBw=";',
      f'pub const RS_PUB_KEY: &str = "{key}";')

rc = "flutter/windows/runner/Runner.rc"
patch(rc, 'VALUE "FileDescription", "RustDesk Remote Desktop"',
      f'VALUE "FileDescription", "{product}"')
patch(rc, 'VALUE "ProductName", "RustDesk"', f'VALUE "ProductName", "{product}"')
PY
