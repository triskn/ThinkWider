#!/bin/zsh -f
# Run from Finder in either the checkout's tools directory or a staged Mac preview.
set -eu
umask 077
root=${0:A:h}
if [[ ! -f "$root/server.py" && ${root:t} == tools ]]; then
  root=${root:h}
fi
if [[ ! -f "$root/server.py" ]]; then
  print -u2 "Keep both launchers with the ThinkWider files."
  exit 1
fi

# Finder may start Terminal without the same PATH as an interactive developer shell.
for py in python3.11 "$HOME/.local/bin/python3.11" /opt/homebrew/bin/python3.11 \
          /usr/local/bin/python3.11 "$HOME/.local/bin/python3" /opt/homebrew/bin/python3 \
          /usr/local/bin/python3 python3; do
  if "$py" -IB -c 'import sqlite3, sys, zoneinfo; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
    exec "$py" -IB - "$root" "$@" <<'PY'
import argparse
from contextlib import nullcontext
import os
from pathlib import Path
import signal
import sqlite3
import subprocess
import sys
import tempfile

root = Path(sys.argv[1])
args = argparse.ArgumentParser(prog='Start-ThinkWider.command')
args.add_argument('--preview', action='store_true', help='Simulate days using a temporary learning record')
args.add_argument('--no-browser', action='store_true', help='Print the lesson URL without opening a browser')
options = args.parse_args(sys.argv[2:])

# The Mac preview should never inherit an endpoint or credentials.
for name in list(os.environ):
    if name.startswith('TIINY_') or name == 'EXPAND_PREFIX':
        del os.environ[name]
sys.path.insert(0, str(root))
import server


def data_directory():
    if options.preview:
        print('Time travel demo. Closing this session discards the sample history.')
        return tempfile.TemporaryDirectory(prefix='ThinkWider-demo-')
    path = Path.home() / 'Library' / 'Application Support' / 'ThinkWider' / '0.4-preview'
    if path.parent.is_symlink() or path.is_symlink():
        raise RuntimeError('Use a local data folder.')
    if path.exists() and not (path / 'learning.sqlite3').is_file():
        raise RuntimeError('Restore the missing learning database before restarting.')
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.stat().st_uid != os.getuid() or path.stat().st_mode & 0o077:
        raise RuntimeError('The learning folder must be private.')
    print('Daily mode. Open Start-ThinkWider again to resume your progress.')
    return nullcontext(path)


def stop(*_):
    raise KeyboardInterrupt


for sig in (signal.SIGHUP, signal.SIGTERM):
    signal.signal(sig, stop)

try:
    with data_directory() as data, server.create(data, host='127.0.0.1', port=0, preview=options.preview) as site:
        url = f'http://127.0.0.1:{site.server_port}/'
        print(f'ThinkWider {server.VERSION}  {url}', flush=True)
        print('Keep this window open. Press Control-C here to stop.', flush=True)
        if not options.no_browser:
            try:
                subprocess.run(['/usr/bin/open', url], check=True, timeout=5)
            except (OSError, subprocess.SubprocessError):
                print('Open the address above in your browser.', flush=True)
        site.serve_forever()
except KeyboardInterrupt:
    print('ThinkWider stopped.')
except (OSError, RuntimeError, ValueError, sqlite3.Error):
    sys.exit('Could not start ThinkWider. Check the data folder and available disk space.')
PY
  fi
done
print -u2 "ThinkWider needs Python 3.9 or later with SQLite. Python 3.11 is recommended."
exit 1
