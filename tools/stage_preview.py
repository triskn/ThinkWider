"""Copy only runtime files and the two launchers into a new Mac preview folder."""
import argparse
from pathlib import Path

if __package__:
    from . import build_image
else:
    import build_image


def stage(destination: Path) -> None:
    # Do not traverse the checkout or copy the model diagnostic, tests, logs or volumes.
    files = {name: name for name in build_image.SOURCE if name != 'model_probe.py'}
    files.update({'Start-ThinkWider.command': 'tools/Start-ThinkWider.command',
                  'Try-ThinkWider.command': 'tools/Try-ThinkWider.command',
                  'Read Me.txt': 'tools/preview_notes.txt'})
    payload = {dest: build_image.read_file(src) for dest, src in files.items()}
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    (destination / 'web').mkdir(mode=0o700)
    for name, data in payload.items():
        path = destination / name
        path.write_bytes(data)
        path.chmod(0o755 if name.endswith('.command') else 0o644)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='A new folder, never an existing installation')
    stage(parser.parse_args().destination)
