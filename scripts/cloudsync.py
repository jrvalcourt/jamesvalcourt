"""Keep generated folders (dist/, .cache/, .deploy/) out of cloud sync.

This repo lives in a macOS File Provider folder (~/Library/CloudStorage/Dropbox).
If Dropbox syncs build output while a build deletes and rewrites it, Dropbox
saves "conflicted copy" files into it, which a deploy could then publish.
File Provider clients skip anything carrying the attribute below; the item
stays on this Mac and is removed from the cloud copy."""

import subprocess
import sys
from pathlib import Path

IGNORE_ATTR = "com.apple.fileprovider.ignore#P"


def exclude(path: Path) -> None:
    """Create `path` if needed and mark it as not synced. No-op off macOS or
    outside ~/Library/CloudStorage."""
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform != "darwin" or "/Library/CloudStorage/" not in str(path.resolve()):
        return
    already = subprocess.run(["xattr", "-p", IGNORE_ATTR, str(path)], capture_output=True)
    if already.returncode != 0:
        subprocess.run(["xattr", "-w", IGNORE_ATTR, "1", str(path)], check=True)


def conflicted_copies(root: Path) -> list[Path]:
    """Files a sync client saved alongside a conflicting edit."""
    return [p for p in root.rglob("*") if "conflicted copy" in p.name]
