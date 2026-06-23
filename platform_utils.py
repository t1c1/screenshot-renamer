#!/usr/bin/env python3
"""
Platform Utilities - Cross-platform abstractions for screenshot-renamer
Supports macOS and Windows with platform-specific implementations.
"""

import os
import sys
import subprocess
from pathlib import Path


def get_platform():
    """Return the current platform: 'darwin' (macOS), 'win32' (Windows), or other."""
    return sys.platform


def get_active_window_name():
    """Get the name of the currently active window/application.

    Returns:
        str: The active app/window name, or None if unavailable.
    """
    platform = get_platform()

    if platform == 'darwin':
        return _get_active_window_macos()
    elif platform == 'win32':
        return _get_active_window_windows()
    else:
        return None


def _get_active_window_macos():
    """Get active window name on macOS using AppleScript."""
    try:
        script = '''
        tell application "System Events"
            set frontApp to name of first application process whose frontmost is true
        end tell
        '''
        result = subprocess.run(
            ['osascript', '-e', script],
            capture_output=True, text=True, timeout=2
        )
        if result.returncode == 0:
            app_name = result.stdout.strip().lower()
            app_name = app_name.replace('.app', '').replace(' ', '-')
            return app_name
    except Exception:
        pass
    return None


def _get_active_window_windows():
    """Get active window title on Windows using ctypes (no external deps)."""
    try:
        from ctypes import windll, create_unicode_buffer

        hwnd = windll.user32.GetForegroundWindow()
        length = windll.user32.GetWindowTextLengthW(hwnd)
        buf = create_unicode_buffer(length + 1)
        windll.user32.GetWindowTextW(hwnd, buf, length + 1)

        title = buf.value
        # Extract app name from window title (usually after last " - ")
        if ' - ' in title:
            return title.split(' - ')[-1].strip().lower().replace(' ', '-')
        return title.lower().replace(' ', '-') if title else None
    except Exception:
        pass
    return None


def open_file(filepath):
    """Open a file with the system's default application.

    Args:
        filepath: Path to the file to open.
    """
    filepath = str(filepath)
    platform = get_platform()

    if platform == 'darwin':
        subprocess.run(['open', filepath])
    elif platform == 'win32':
        os.startfile(filepath)
    else:
        # Linux fallback
        subprocess.run(['xdg-open', filepath])


def get_default_config():
    """Get platform-appropriate default configuration.

    Returns:
        dict: Default configuration with platform-specific paths.
    """
    home = Path.home()
    platform = get_platform()

    if platform == 'darwin':
        return {
            'destination': str(home / 'Documents' / 'Screenshots'),
            'watch_dirs': [str(home / 'Desktop')],
            'auto_open': False,
            'organize_by_date': True,
            'organize_by_app': False
        }
    elif platform == 'win32':
        # Windows screenshot locations
        pictures = home / 'Pictures'
        return {
            'destination': str(pictures / 'Screenshots'),
            'watch_dirs': [
                str(home / 'Desktop'),
                str(pictures / 'Screenshots'),
            ],
            'auto_open': False,
            'organize_by_date': True,
            'organize_by_app': False
        }
    else:
        # Linux fallback
        return {
            'destination': str(home / 'Pictures' / 'Screenshots'),
            'watch_dirs': [str(home / 'Desktop')],
            'auto_open': False,
            'organize_by_date': True,
            'organize_by_app': False
        }


def setup_background_service():
    """Install the watcher as a background service.

    Returns:
        bool: True if successful, False otherwise.
    """
    platform = get_platform()

    if platform == 'darwin':
        return _setup_launchd_service()
    elif platform == 'win32':
        return _setup_task_scheduler()
    else:
        print("Background service not supported on this platform.")
        return False


def _setup_launchd_service():
    """Setup launchd daemon for auto-start on macOS."""
    script_path = Path(__file__).parent / 'screenshot_watcher.py'

    workdir = script_path.parent.resolve()
    plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.tomciszek.screenshot-renamer</string>
    <key>ProgramArguments</key>
    <array>
        <string>{sys.executable}</string>
        <string>-u</string>
        <string>{script_path.resolve()}</string>
        <string>--daemon</string>
    </array>
    <key>WorkingDirectory</key>
    <string>{workdir}</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PYTHONUNBUFFERED</key>
        <string>1</string>
    </dict>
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
    plist_path.parent.mkdir(parents=True, exist_ok=True)
    plist_path.write_text(plist_content)

    # Load the daemon
    subprocess.run(['launchctl', 'unload', str(plist_path)], capture_output=True)
    subprocess.run(['launchctl', 'load', str(plist_path)])

    print("Screenshot watcher installed as system service!")
    print(f"Logs: ~/.screenshot-renamer/")
    print(f"To stop: launchctl unload {plist_path}")
    return True


def _setup_task_scheduler():
    """Setup Task Scheduler for auto-start on Windows."""
    script_path = Path(__file__).parent / 'screenshot_watcher.py'

    # Use pythonw.exe for no console window
    python_exe = sys.executable
    if python_exe.endswith('python.exe'):
        pythonw = python_exe.replace('python.exe', 'pythonw.exe')
        if Path(pythonw).exists():
            python_exe = pythonw

    task_name = "ScreenshotRenamerWatcher"

    # Create the task
    cmd = [
        'schtasks', '/create',
        '/tn', task_name,
        '/tr', f'"{python_exe}" "{script_path.resolve()}" --daemon',
        '/sc', 'ONLOGON',
        '/rl', 'LIMITED',
        '/f'  # Force overwrite if exists
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode == 0:
        print("Screenshot watcher installed as Windows Task!")
        print(f"Task name: {task_name}")
        print("To remove: screenshot_watcher.py --uninstall")
        return True
    else:
        print(f"Failed to create task: {result.stderr}")
        return False


def remove_background_service():
    """Remove the background service.

    Returns:
        bool: True if successful, False otherwise.
    """
    platform = get_platform()

    if platform == 'darwin':
        return _remove_launchd_service()
    elif platform == 'win32':
        return _remove_task_scheduler()
    else:
        print("Background service not supported on this platform.")
        return False


def _remove_launchd_service():
    """Remove launchd daemon on macOS."""
    plist_path = Path.home() / 'Library' / 'LaunchAgents' / 'com.tomciszek.screenshot-renamer.plist'

    subprocess.run(['launchctl', 'unload', str(plist_path)], capture_output=True)

    try:
        plist_path.unlink(missing_ok=True)
        print("Screenshot watcher uninstalled")
        return True
    except Exception as e:
        print(f"Error removing service: {e}")
        return False


def _remove_task_scheduler():
    """Remove Task Scheduler task on Windows."""
    task_name = "ScreenshotRenamerWatcher"

    result = subprocess.run(
        ['schtasks', '/delete', '/tn', task_name, '/f'],
        capture_output=True, text=True
    )

    if result.returncode == 0:
        print("Screenshot watcher uninstalled")
        return True
    else:
        print(f"Failed to remove task: {result.stderr}")
        return False


def get_service_status():
    """Check if the background service is running.

    Returns:
        str: 'running', 'stopped', or 'not_installed'
    """
    platform = get_platform()

    if platform == 'darwin':
        return _get_launchd_status()
    elif platform == 'win32':
        return _get_task_scheduler_status()
    else:
        return 'not_supported'


def _get_launchd_status():
    """Check launchd service status on macOS."""
    plist_path = Path.home() / 'Library' / 'LaunchAgents' / 'com.tomciszek.screenshot-renamer.plist'

    if not plist_path.exists():
        return 'not_installed'

    result = subprocess.run(
        ['launchctl', 'list', 'com.tomciszek.screenshot-renamer'],
        capture_output=True, text=True
    )

    if result.returncode == 0:
        return 'running'
    return 'stopped'


def _get_task_scheduler_status():
    """Check Task Scheduler status on Windows."""
    task_name = "ScreenshotRenamerWatcher"

    result = subprocess.run(
        ['schtasks', '/query', '/tn', task_name],
        capture_output=True, text=True
    )

    if result.returncode != 0:
        return 'not_installed'

    if 'Running' in result.stdout:
        return 'running'
    return 'stopped'
