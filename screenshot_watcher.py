#!/usr/bin/env python3
"""
Screenshot Watcher - Auto-rename and organize screenshots
Monitors Desktop for new screenshots and instantly renames/moves them
Supports macOS and Windows.
Author: Tom Ciszek
"""

import re
import time
import shutil
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import json
from screenshot_renamer import rename_screenshot, sanitize_name
from platform_utils import (
    get_active_window_name,
    open_file,
    get_default_config,
    setup_background_service,
    remove_background_service,
)

# AI vision is optional — fall back to app-name naming if unavailable.
try:
    from ai_vision import VisionAnalyzer, load_api_config
    _AI_VISION_AVAILABLE = True
except Exception:
    _AI_VISION_AVAILABLE = False

class ScreenshotHandler(FileSystemEventHandler):
    """Handle new screenshot events."""

    def __init__(self, destination_dir, auto_open=False):
        self.destination_dir = Path(destination_dir)
        self.destination_dir.mkdir(parents=True, exist_ok=True)
        self.auto_open = auto_open
        self.processed_files = set()

        # Build the AI vision analyzer once (local Ollama by default, free/private).
        # Honors api_config.json: provider + ai_enabled. None => app-name fallback only.
        self.analyzer = None
        if _AI_VISION_AVAILABLE:
            try:
                cfg = load_api_config()
                if cfg.get('ai_enabled', True):
                    self.analyzer = VisionAnalyzer(
                        provider=cfg.get('provider', 'ollama'),
                        api_key=(cfg.get('anthropic_api_key') or cfg.get('openai_api_key') or None),
                    )
                    print(f"🧠 AI vision: {cfg.get('provider', 'ollama')}")
            except Exception as e:
                print(f"⚠️  AI vision unavailable ({e}); using app-name fallback")

    def is_screenshot(self, filepath):
        """Check if file is a screenshot based on name pattern."""
        name = Path(filepath).name.lower()
        # Loop guard: our own renamed output looks like 2026-07-10_101408_desc.png.
        # When watch_dir == destination_dir, re-processing it (e.g. "..._screenshot.png"
        # still matches below) would rename forever. Skip already-renamed files.
        if re.match(r"^\d{4}-\d{2}-\d{2}_\d{6}_", Path(filepath).name):
            return False
        screenshot_indicators = [
            'screenshot', 'screen shot', 'screen recording',
            'cleanshot', 'snagit', 'monosnap', 'skitch',
            # Windows indicators
            'snip', 'annotation', 'sharex', 'greenshot',
        ]
        return any(indicator in name for indicator in screenshot_indicators)

    def get_smart_description(self, filepath):
        """Describe a screenshot by its CONTENT (AI vision), falling back to the
        frontmost app name, then to None (generic 'screenshot')."""
        # 1. Content-aware: ask the vision model what the screenshot shows.
        if self.analyzer is not None:
            try:
                desc = self.analyzer.analyze_screenshot(Path(filepath))
                if desc:
                    return sanitize_name(desc)
            except Exception as e:
                print(f"⚠️  vision failed for {Path(filepath).name}: {e}")
        # 2. Fallback: name after the app that was frontmost.
        app_name = get_active_window_name()
        if app_name:
            return sanitize_name(app_name)
        return None

    def on_created(self, event):
        """A file created in place (copied in, or written directly to its name)."""
        if event.is_directory:
            return
        self._process(Path(event.src_path))

    def on_moved(self, event):
        """A file renamed INTO the folder. macOS screencapture (⌘⇧3/4/5) writes a
        temp file in the destination dir then atomically renames it to the final
        'Screenshot ....png' name, which watchdog reports as a move, not a create.
        Without this, real screenshots are never detected. The date-prefix loop
        guard in is_screenshot() keeps our own renames from re-triggering here."""
        if event.is_directory:
            return
        self._process(Path(event.dest_path))

    def _process(self, filepath):
        """Rename + move one screenshot. Shared by on_created and on_moved."""
        # Check if it's a screenshot
        if not self.is_screenshot(filepath):
            return

        # Avoid processing the same file twice
        if filepath in self.processed_files:
            return
        self.processed_files.add(filepath)

        # Wait a moment for file to be fully written
        time.sleep(0.5)

        # Skip if file doesn't exist (may have been quickly deleted)
        if not filepath.exists():
            return

        print(f"\n🎯 New screenshot detected: {filepath.name}")

        try:
            # Get smart description
            description = self.get_smart_description(filepath)

            # Generate new name
            date_str = datetime.now().strftime('%Y-%m-%d')
            time_str = datetime.now().strftime('%H%M%S')

            if description:
                new_name = f"{date_str}_{time_str}_{description}{filepath.suffix}"
            else:
                new_name = f"{date_str}_{time_str}_screenshot{filepath.suffix}"

            # Create destination path
            dest_path = self.destination_dir / new_name

            # Handle duplicates
            counter = 1
            while dest_path.exists():
                base = dest_path.stem
                new_name = f"{base}_{counter:02d}{filepath.suffix}"
                dest_path = self.destination_dir / new_name
                counter += 1

            # Move and rename file
            shutil.move(str(filepath), str(dest_path))
            print(f"✅ Moved to: {dest_path}")

            # Open with default app if requested
            if self.auto_open:
                open_file(dest_path)

            # Clean up processed files set periodically
            if len(self.processed_files) > 100:
                self.processed_files.clear()

        except Exception as e:
            print(f"❌ Error processing {filepath.name}: {e}")
            self.processed_files.discard(filepath)

def load_config():
    """Load configuration from ~/.screenshot-renamer/config.json."""
    config_path = Path.home() / '.screenshot-renamer' / 'config.json'

    # Get platform-specific defaults
    default_config = get_default_config()

    if config_path.exists():
        try:
            with open(config_path, 'r') as f:
                user_config = json.load(f)
                default_config.update(user_config)
        except:
            pass

    return default_config

def save_config(config):
    """Save configuration."""
    config_dir = Path.home() / '.screenshot-renamer'
    config_dir.mkdir(exist_ok=True)

    config_path = config_dir / 'config.json'
    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)

    print(f"💾 Config saved to {config_path}")


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description='Screenshot Watcher - Auto-organize screenshots (macOS/Windows)',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Setup:
  %(prog)s --setup              # Configure destination folder
  %(prog)s --install            # Install as background service
  %(prog)s --uninstall          # Remove background service

Run:
  %(prog)s                      # Start watching (foreground)
  %(prog)s --daemon             # Run as daemon (background)
  %(prog)s --auto-open          # Auto-open screenshots after rename

Examples:
  %(prog)s --setup --dest ~/Documents/Screenshots
  %(prog)s --install            # Auto-start on login
  %(prog)s --watch ~/Downloads  # Watch custom directory
        """
    )

    parser.add_argument('--setup', action='store_true',
                       help='Configure screenshot destination')
    parser.add_argument('--install', action='store_true',
                       help='Install as background service')
    parser.add_argument('--uninstall', action='store_true',
                       help='Remove background service')
    parser.add_argument('--daemon', action='store_true',
                       help='Run as background daemon')
    parser.add_argument('--dest', '--destination',
                       help='Set destination folder for screenshots')
    parser.add_argument('--watch',
                       help='Directory to watch (default: ~/Desktop)')
    parser.add_argument('--auto-open', action='store_true',
                       help='Automatically open renamed screenshots')

    args = parser.parse_args()

    # Load configuration
    config = load_config()

    # Handle setup mode
    if args.setup:
        print("📸 Screenshot Watcher Setup")
        print("=" * 40)

        if args.dest:
            dest = args.dest
        else:
            default_dest = config['destination']
            dest = input(f"Screenshot destination [{default_dest}]: ").strip()
            if not dest:
                dest = default_dest

        config['destination'] = str(Path(dest).expanduser().resolve())

        # Ask about auto-open
        auto_open = input("Auto-open screenshots after rename? (y/N): ").strip().lower()
        config['auto_open'] = auto_open == 'y'

        # Save configuration
        save_config(config)
        print("\n✅ Configuration saved!")
        print(f"📁 Screenshots will be saved to: {config['destination']}")
        print("\n💡 Run 'screenshot-watcher --install' to auto-start on login")
        return

    # Handle install mode
    if args.install:
        setup_background_service()
        return

    # Handle uninstall mode
    if args.uninstall:
        remove_background_service()
        return

    # Update config with CLI args
    if args.dest:
        config['destination'] = str(Path(args.dest).expanduser().resolve())
    if args.auto_open:
        config['auto_open'] = True
    if args.watch:
        config['watch_dirs'] = [str(Path(args.watch).expanduser().resolve())]

    # Start watching
    print("📸 Screenshot Watcher Active")
    print("=" * 40)
    print(f"👀 Watching: {', '.join(config['watch_dirs'])}")
    print(f"📁 Saving to: {config['destination']}")
    print(f"🎯 Auto-open: {'Yes' if config['auto_open'] else 'No'}")
    print("\n⌨️  Press Ctrl+C to stop\n")

    # Create event handlers and observer. One daemon owns both jobs:
    #   ScreenshotHandler -> AI-rename screenshots into destination
    #   TidyHandler       -> sort other loose files into typed folders
    handler = ScreenshotHandler(config['destination'], config['auto_open'])
    tidy_handler = None
    if config.get('tidy_files', True):
        try:
            from file_tidy import TidyHandler
            tidy_handler = TidyHandler()
            print("🗂️  File tidy: on (typed-folder sort)")
        except Exception as e:
            print(f"⚠️  File tidy unavailable ({e})")
    observer = Observer()

    # Add watchers for each directory
    for watch_dir in config['watch_dirs']:
        watch_path = Path(watch_dir).expanduser().resolve()
        if watch_path.exists():
            observer.schedule(handler, str(watch_path), recursive=False)
            if tidy_handler is not None:
                observer.schedule(tidy_handler, str(watch_path), recursive=False)
            print(f"✅ Monitoring: {watch_path}")
        else:
            print(f"⚠️  Skipping (not found): {watch_path}")

    # Start watching
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n👋 Stopping screenshot watcher...")
        observer.stop()

    observer.join()
    print("✅ Screenshot watcher stopped")

if __name__ == '__main__':
    main()