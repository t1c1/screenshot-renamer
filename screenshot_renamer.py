#!/usr/bin/env python3
"""
Screenshot Renamer - Gangsta file organization for your screenshots
Renames screenshots to: YYYY-MM-DD_descriptive-name.png
Author: t1c1 (Tom Ciszek)
Easter Egg: Type 't1c1' as description for special mode 🔥
"""

import os
import sys
import re
from datetime import datetime
from pathlib import Path
import argparse
from typing import Optional, Tuple
import shutil

# Import AI vision module (optional)
try:
    from ai_vision import VisionAnalyzer, load_api_config
    AI_AVAILABLE = True
except ImportError:
    AI_AVAILABLE = False
    print("💡 AI features not available. Install requirements for AI support.")

# Common screenshot patterns
SCREENSHOT_PATTERNS = [
    # macOS patterns
    r'^Screenshot\s+(\d{4}-\d{2}-\d{2})\s+at\s+(\d{1,2}\.\d{2}\.\d{2})\s*(AM|PM)?\.(.+)$',
    r'^Screen\s*Shot\s+(\d{4}-\d{2}-\d{2})\s+at\s+(\d{1,2}\.\d{2}\.\d{2})\s*(AM|PM)?\.(.+)$',
    # Windows patterns
    r'^Screenshot\s+(\d{4}-\d{2}-\d{2})\s+(\d{6})\.(.+)$',  # Snipping Tool
    r'^Screenshot\s*\((\d+)\)\.(.+)$',  # Win+PrtScn
    r'^Annotation\s+(\d{4}-\d{2}-\d{2})\s+(\d{6})\.(.+)$',  # Snip & Sketch
    r'^ShareX[_-](\d{4}-\d{2}-\d{2})[_-].*\.(.+)$',  # ShareX
    r'^greenshot[_-](\d{4}-\d{2}-\d{2})[_-].*\.(.+)$',  # Greenshot
    r'^(\d{4}-\d{2}-\d{2})\s+(\d{2}_\d{2}_\d{2})\.(.+)$',  # Windows basic
    # Mobile patterns
    r'^Screenshot_(\d{8})[-_](\d{6}).*\.(.+)$',  # Android
    r'^IMG_(\d{8})_(\d{6}).*\.(.+)$',  # iOS
    # Generic fallback
    r'^screenshot.*\.(.+)$',
]

def extract_date_from_filename(filename: str) -> Optional[str]:
    """Extract date from common screenshot naming patterns."""
    for pattern in SCREENSHOT_PATTERNS:
        match = re.match(pattern, filename, re.IGNORECASE)
        if match:
            groups = match.groups()

            # Handle macOS format
            if 'AM' in groups or 'PM' in groups:
                date_str = groups[0]
                return date_str

            # Handle Android/iOS format (YYYYMMDD)
            elif len(groups[0]) == 8 and groups[0].isdigit():
                date_str = groups[0]
                return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"

            # Handle date already in YYYY-MM-DD format
            elif '-' in groups[0]:
                return groups[0]

    # Fallback to file modification time
    return None

def get_file_date(filepath: Path) -> str:
    """Get date from filename or file modification time."""
    filename = filepath.name

    # Try to extract from filename first
    date_str = extract_date_from_filename(filename)
    if date_str:
        return date_str

    # Fallback to modification time
    mtime = os.path.getmtime(filepath)
    return datetime.fromtimestamp(mtime).strftime('%Y-%m-%d')

def sanitize_name(name: str) -> str:
    """Convert name to lowercase, replace spaces/special chars with hyphens."""
    # Remove file extension if present
    name = Path(name).stem

    # Convert to lowercase
    name = name.lower()

    # Replace spaces and special characters with hyphens
    name = re.sub(r'[^\w\-]+', '-', name)

    # Remove multiple consecutive hyphens
    name = re.sub(r'-+', '-', name)

    # Strip leading/trailing hyphens
    name = name.strip('-')

    # Limit length to 50 chars for sanity
    if len(name) > 50:
        name = name[:50].rsplit('-', 1)[0]

    return name

def rename_screenshot(filepath: Path, description: Optional[str] = None,
                     dry_run: bool = False, use_ai: bool = False) -> Tuple[Path, Path]:
    """Rename a screenshot file with date and description."""
    # Easter egg: t1c1 mode
    if description == 't1c1':
        print("🔥 T1C1 MODE ACTIVATED - MAXIMUM GANGSTA NAMING 🔥")
        description = 'absolute-fire'

    # Try AI description if enabled and no manual description provided
    if use_ai and AI_AVAILABLE and not description:
        try:
            config = load_api_config()
            if config.get('ai_enabled', False):
                print(f"🤖 Analyzing with {config['provider'].upper()}...")
                analyzer = VisionAnalyzer(
                    provider=config['provider'],
                    api_key=config.get(f"{config['provider']}_api_key")
                )
                ai_description = analyzer.analyze_screenshot(filepath)
                if ai_description:
                    description = ai_description
                    print(f"✨ AI suggests: {description}")
        except Exception as e:
            print(f"⚠️  AI analysis failed: {e}")

    # Get the date
    date_str = get_file_date(filepath)

    # Get file extension
    extension = filepath.suffix.lower()
    if not extension:
        extension = '.png'  # Default to PNG for screenshots

    # Build new filename
    if description:
        safe_desc = sanitize_name(description)
        new_name = f"{date_str}_{safe_desc}{extension}"
    else:
        # Try to extract meaningful part from original filename
        original = filepath.stem
        # Remove common screenshot prefixes
        cleaned = re.sub(r'^(Screenshot|Screen\s*Shot|IMG|screenshot)[\s_-]*', '',
                         original, flags=re.IGNORECASE)
        cleaned = re.sub(r'^\d{4}-\d{2}-\d{2}[\s_-]*at[\s_-]*', '',
                         cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r'^\d+[\s_-]*', '', cleaned)  # Remove leading numbers

        if cleaned and len(cleaned) > 3:
            safe_desc = sanitize_name(cleaned)
            new_name = f"{date_str}_{safe_desc}{extension}"
        else:
            # Generate unique suffix if no description
            counter = 1
            new_name = f"{date_str}_screenshot{extension}"
            while (filepath.parent / new_name).exists():
                new_name = f"{date_str}_screenshot_{counter:02d}{extension}"
                counter += 1

    new_path = filepath.parent / new_name

    # Handle duplicates
    if new_path.exists() and new_path != filepath:
        counter = 1
        base = new_path.stem
        while new_path.exists():
            new_name = f"{base}_{counter:02d}{extension}"
            new_path = filepath.parent / new_name
            counter += 1

    if not dry_run and filepath != new_path:
        shutil.move(str(filepath), str(new_path))

    return filepath, new_path

def process_directory(directory: Path, pattern: str = "*.png",
                     dry_run: bool = False, recursive: bool = False, use_ai: bool = False) -> None:
    """Process all screenshots in a directory."""
    # Compile patterns for common screenshot formats
    patterns = ["*.png", "*.jpg", "*.jpeg", "*.gif", "*.bmp", "*.tiff", "*.webp"]

    if pattern != "*.png":
        patterns = [pattern]

    files_found = []
    for pat in patterns:
        if recursive:
            files_found.extend(directory.rglob(pat))
        else:
            files_found.extend(directory.glob(pat))

    # Filter to likely screenshots
    screenshots = []
    for f in files_found:
        fname = f.name.lower()
        if any(x in fname for x in ['screenshot', 'screen shot', 'img_', 'capture', 'snap']):
            screenshots.append(f)
        elif fname.startswith('20') or fname.startswith('19'):  # Likely date-prefixed
            screenshots.append(f)
        elif not recursive:  # In non-recursive mode, include all images in target dir
            screenshots.append(f)

    if not screenshots:
        print(f"❌ No screenshots found in {directory}")
        return

    print(f"🔍 Found {len(screenshots)} screenshot(s) to process")
    if dry_run:
        print("🧪 DRY RUN MODE - No files will be renamed\n")

    renamed = 0
    skipped = 0

    for filepath in sorted(screenshots):
        old_path, new_path = rename_screenshot(filepath, dry_run=dry_run, use_ai=use_ai)

        if old_path == new_path:
            skipped += 1
            print(f"⏩ Skipped: {old_path.name} (already formatted)")
        else:
            renamed += 1
            prefix = "🎯 Would rename" if dry_run else "✅ Renamed"
            print(f"{prefix}:")
            print(f"   {old_path.name}")
            print(f"   → {new_path.name}")

    print(f"\n📊 Summary: {renamed} renamed, {skipped} skipped")
    if dry_run:
        print("💡 Run without --dry-run to apply changes")

def main():
    parser = argparse.ArgumentParser(
        description='🚀 Screenshot Renamer - Organize your screenshots like a boss',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                    # Rename screenshots in current directory
  %(prog)s ~/Desktop          # Rename screenshots on Desktop
  %(prog)s -r ~/Pictures      # Recursively process Pictures folder
  %(prog)s -d "meeting-notes" # Rename single file with description
  %(prog)s --dry-run          # Preview changes without renaming
        """
    )

    parser.add_argument('path', nargs='?', default='.',
                       help='File or directory to process (default: current directory)')
    parser.add_argument('-d', '--description',
                       help='Description for the screenshot (single file mode only)')
    parser.add_argument('-r', '--recursive', action='store_true',
                       help='Process subdirectories recursively')
    parser.add_argument('--dry-run', action='store_true',
                       help='Preview changes without renaming files')
    parser.add_argument('-p', '--pattern', default='*.png',
                       help='File pattern to match (default: *.png)')
    parser.add_argument('--ai', action='store_true',
                       help='Use AI vision to generate descriptions')
    parser.add_argument('--setup-ai', action='store_true',
                       help='Configure AI vision settings')

    args = parser.parse_args()

    path = Path(args.path).resolve()

    print("📸 Screenshot Renamer v1.0")
    print("=" * 40)

    if path.is_file():
        # Single file mode
        if not any(path.suffix.lower() == ext for ext in ['.png', '.jpg', '.jpeg', '.gif', '.bmp', '.tiff', '.webp']):
            print(f"❌ Error: {path.name} is not an image file")
            sys.exit(1)

        old_path, new_path = rename_screenshot(path, args.description, args.dry_run, args.ai)

        if old_path == new_path:
            print(f"ℹ️  {old_path.name} is already properly formatted")
        else:
            prefix = "🎯 Would rename" if args.dry_run else "✅ Renamed"
            print(f"{prefix}: {old_path.name} → {new_path.name}")

    elif path.is_dir():
        # Directory mode
        if args.description:
            print("⚠️  Warning: --description ignored in directory mode")
        process_directory(path, args.pattern, args.dry_run, args.recursive, args.ai)

    else:
        print(f"❌ Error: {path} not found")
        sys.exit(1)

if __name__ == '__main__':
    main()