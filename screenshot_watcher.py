#!/usr/bin/env python3
"""
Screenshot Watcher - Auto-rename and organize macOS screenshots
Monitors Desktop for new screenshots and instantly renames/moves them
Author: Tom Ciszek
"""

import os
import sys
import time
import shutil
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import subprocess
import json
from screenshot_renamer import rename_screenshot, sanitize_name

class ScreenshotHandler(FileSystemEventHandler):
    """Handle new screenshot events."""

    def __init__(self, destination_dir, auto_open=False):
        self.destination_dir = Path(destination_dir)
        self.destination_dir.mkdir(parents=True, exist_ok=True)
        self.auto_open = auto_open
        self.processed_files = set()

    def is_screenshot(self, filepath):
        """Check if file is a screenshot based on name pattern."""
        name = Path(filepath).name.lower()
        screenshot_indicators = [
            'screenshot', 'screen shot', 'screen recording',
            'cleanshot', 'snagit', 'monosnap', 'skitch'
        ]
        return any(indicator in name for indicator in screenshot_indicators)

    def get_smart_description(self, filepath):
        """Extract smart description from screenshot context."""
        # Get active app when screenshot was taken
        try:
            # Get frontmost app using AppleScript
            script = '''
            tell application "System Events"
                set frontApp to name of first application process whose frontmost is true
            end tell
            '''
            result = subprocess.run(['osascript', '-e', script],
                                 capture_output=True, text=True, timeout=2)
            if result.returncode == 0:
                app_name = result.stdout.strip().lower()
                # Clean up app name
                app_name = app_name.replace('.app', '').replace(' ', '-')
                return sanitize_name(app_name)
        except:
            pass
        return None

    def on_created(self, event):
        """Handle new file creation."""
        if event.is_directory:
            return

        filepath = Path(event.src_path)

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

            # Open in Preview if requested
            if self.auto_open:
                subprocess.run(['open', str(dest_path)])

            # Clean up processed files set periodically
            if len(self.processed_files) > 100:
                self.processed_files.clear()

        except Exception as e:
            print(f"❌ Error processing {filepath.name}: {e}")
            self.processed_files.discard(filepath)

def load_config():
    """Load configuration from ~/.screenshot-renamer/config.json."""
    config_path = Path.home() / '.screenshot-renamer' / 'config.json'

    default_config = {
        'destination': str(Path.home() / 'Documents' / 'Screenshots'),
        'watch_dirs': [str(Path.home() / 'Desktop')],
        'auto_open': False,
        'organize_by_date': True,
        'organize_by_app': False
    }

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

def setup_daemon():
    """Setup launchd daemon for auto-start on macOS."""
    plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.tomciszek.screenshot-renamer</string>
    <key>ProgramArguments</key>
    <array>
        <string>{sys.executable}</string>
        <string>{Path(__file__).resolve()}</string>
        <string>--daemon</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>{Path.home()}/.screenshot-renamer/output.log</string>
    <key>StandardErrorPath</key>
    <string>{Path.home()}/.screenshot-renamer/error.log</string>
</dict>
</plist>"""

    plist_path = Path.home() / 'Library' / 'LaunchAgents' / 'com.tomciszek.screenshot-renamer.plist'
    plist_path.write_text(plist_content)

    # Load the daemon
    subprocess.run(['launchctl', 'unload', str(plist_path)], capture_output=True)
    subprocess.run(['launchctl', 'load', str(plist_path)])

    print(f"✅ Screenshot watcher installed as system service!")
    print(f"📝 Logs: ~/.screenshot-renamer/")
    print(f"🛑 To stop: launchctl unload {plist_path}")

def main():
    import argparse

    parser = argparse.ArgumentParser(
        description='📸 Screenshot Watcher - Auto-organize macOS screenshots',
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
                       help='Install as macOS background service')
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
        setup_daemon()
        return

    # Handle uninstall mode
    if args.uninstall:
        plist_path = Path.home() / 'Library' / 'LaunchAgents' / 'com.tomciszek.screenshot-renamer.plist'
        subprocess.run(['launchctl', 'unload', str(plist_path)])
        plist_path.unlink(missing_ok=True)
        print("✅ Screenshot watcher uninstalled")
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

    # Create event handler and observer
    handler = ScreenshotHandler(config['destination'], config['auto_open'])
    observer = Observer()

    # Add watchers for each directory
    for watch_dir in config['watch_dirs']:
        watch_path = Path(watch_dir).expanduser().resolve()
        if watch_path.exists():
            observer.schedule(handler, str(watch_path), recursive=False)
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