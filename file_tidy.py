#!/usr/bin/env python3
"""
File Tidy - sort loose files into typed subfolders, event-driven.

Ports the proven bucket map + guardrails from tomciszek `desktop-tidy` (bash)
into Python so a single watchdog daemon owns both screenshot renaming and
general file tidying. Screenshots are handled separately by ScreenshotHandler;
this handler explicitly skips them.

Guardrails (preserved from desktop-tidy):
  - never move directories, dotfiles, or symlinks
  - never move in-progress downloads (.crdownload/.part/.download/.tmp)
  - never move screenshot-named files (the AI renamer owns those)
  - collision-safe (numeric suffix), idempotent
  - every move appended to ~/.config/desktop-tidy/moves.log (shared log)

Usage:
  python file_tidy.py <dir>            # dry run (prints planned moves)
  python file_tidy.py <dir> --apply    # perform moves
"""

import re
import sys
import time
import shutil
from pathlib import Path
from datetime import datetime

try:
    from watchdog.events import FileSystemEventHandler
except Exception:  # watchdog optional for one-shot CLI use
    FileSystemEventHandler = object

# Extension -> destination folder (verbatim from desktop-tidy:folder_for)
_BUCKETS = {
    "Documents": {"pdf", "doc", "docx", "txt", "md", "pages", "key", "ppt",
                  "pptx", "xls", "xlsx", "csv", "numbers", "rtf"},
    "Images": {"png", "jpg", "jpeg", "gif", "heic", "webp", "svg", "tiff", "bmp"},
    "Media": {"mov", "mp4", "m4v", "mp3", "wav", "m4a", "aac"},
    "Archives": {"zip", "tar", "gz", "tgz", "rar", "7z", "bz2"},
    "Installers": {"dmg", "pkg"},
}

# In-progress / partial downloads — never touch until finished.
_PARTIAL_SUFFIXES = {".crdownload", ".part", ".download", ".tmp"}

# Screenshot indicators — the AI renamer owns these (mirror ScreenshotHandler).
_SCREENSHOT_HINTS = (
    "screenshot", "screen shot", "screen recording",
    "cleanshot", "snagit", "monosnap", "skitch",
    "snip", "annotation", "sharex", "greenshot",
)

_LOG = Path.home() / ".config" / "desktop-tidy" / "moves.log"


def folder_for(ext: str) -> str:
    ext = ext.lower()
    for folder, exts in _BUCKETS.items():
        if ext in exts:
            return folder
    return "Other"


def is_screenshot(name: str) -> bool:
    low = name.lower()
    return any(h in low for h in _SCREENSHOT_HINTS)


def should_skip(p: Path) -> bool:
    """True if the file must be left in place."""
    if not p.is_file() or p.is_symlink():
        return True
    if p.name.startswith("."):
        return True
    if p.suffix.lower() in _PARTIAL_SUFFIXES:
        return True
    if is_screenshot(p.name):
        return True
    # The AI renamer owns files it stamps as <date>_<time>_<desc>. Its output
    # often lacks the word "screenshot", so leave these alone or tidy would
    # sweep renamed shots into an Images/ subfolder (re-nesting the folder).
    if re.match(r"^\d{4}-\d{2}-\d{2}_\d{6}_", p.name):
        return True
    return False


def _unique_target(dest_dir: Path, name: str) -> Path:
    stem, suffix = (name.rsplit(".", 1) + [""])[:2]
    suffix = f".{suffix}" if "." in name else ""
    stem = name[: -len(suffix)] if suffix else name
    target = dest_dir / name
    n = 1
    while target.exists():
        target = dest_dir / f"{stem}-{n}{suffix}"
        n += 1
    return target


def _log_move(src: Path, dst: Path) -> None:
    try:
        _LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(_LOG, "a") as f:
            f.write(f"{datetime.now():%F %T}\t{src}\t{dst}\n")
    except Exception:
        pass


def tidy_file(p: Path, apply: bool = False) -> str | None:
    """Sort one file. Returns the destination folder name if it would/did move."""
    if should_skip(p):
        return None
    ext = p.suffix[1:] if p.suffix else ""
    folder = folder_for(ext)
    dest_dir = p.parent / folder
    target = _unique_target(dest_dir, p.name)
    if apply:
        dest_dir.mkdir(parents=True, exist_ok=True)
        try:
            shutil.move(str(p), str(target))
            _log_move(p, target)
            print(f"moved: {p.name} -> {folder}/")
        except Exception as e:
            print(f"FAILED: {p.name} ({e})", file=sys.stderr)
            return None
    else:
        print(f"would move: {p.name} -> {folder}/")
    return folder


def sweep(directory: Path, apply: bool = False) -> int:
    """One-shot tidy of all loose files in a directory (non-recursive)."""
    directory = Path(directory).expanduser().resolve()
    count = 0
    for p in sorted(directory.iterdir()):
        if tidy_file(p, apply=apply):
            count += 1
    return count


class TidyHandler(FileSystemEventHandler):
    """Watchdog handler: tidy a loose file shortly after it lands."""

    def __init__(self):
        self._seen: set[str] = set()

    def _handle(self, src_path: str):
        p = Path(src_path)
        # debounce + let the writer finish (downloads land as .crdownload first)
        if src_path in self._seen:
            return
        self._seen.add(src_path)
        time.sleep(1.0)
        if not p.exists():
            self._seen.discard(src_path)
            return
        try:
            tidy_file(p, apply=True)
        finally:
            if len(self._seen) > 200:
                self._seen.clear()

    def on_created(self, event):
        if not event.is_directory:
            self._handle(event.src_path)

    def on_moved(self, event):
        # e.g. foo.crdownload -> foo.pdf when a download completes
        if not event.is_directory:
            self._handle(event.dest_path)


def main():
    args = sys.argv[1:]
    apply = "--apply" in args
    dirs = [a for a in args if not a.startswith("--")]
    if not dirs:
        print("usage: file_tidy.py <dir> [<dir>...] [--apply]")
        sys.exit(1)
    total = sum(sweep(Path(d), apply=apply) for d in dirs)
    print("---")
    if apply:
        print(f"{total} file(s) sorted.")
    else:
        print(f"{total} file(s) would move. Re-run with --apply to execute.")


if __name__ == "__main__":
    main()
