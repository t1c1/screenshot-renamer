# 📸 Screenshot Renamer

**Gangsta file organization for your screenshots**

Automatically rename and organize your screenshots with intelligent naming:
- `2024-01-22_meeting-notes.png`
- `2024-01-22_143022_slack.png`
- `2024-01-22_code-review.png`

## 🚀 Features

- **Auto-watch** macOS Desktop for new screenshots
- **Smart rename** with date + context-aware descriptions
- **Auto-organize** into custom Documents folder
- **Background service** - runs automatically on login
- **CLI tool** for manual batch processing
- **Cross-platform** ready (Windows/Android/iOS coming soon)

## ⚡ Quick Install

```bash
# Clone the repo
git clone https://github.com/t1c1/screenshot-renamer.git
cd screenshot-renamer

# Install dependencies
pip install -r requirements.txt

# Setup and configure
./screenshot_watcher.py --setup

# Install as background service (macOS)
./screenshot_watcher.py --install
```

## 🎯 Usage

### Auto-Watch Mode (Recommended)

```bash
# Configure destination folder (default: ~/Documents/Screenshots)
./screenshot_watcher.py --setup

# Install as background service (auto-starts on login)
./screenshot_watcher.py --install

# Or run manually
./screenshot_watcher.py
```

### Manual CLI Mode

```bash
# Rename all screenshots in current directory
./screenshot_renamer.py

# Rename screenshots on Desktop
./screenshot_renamer.py ~/Desktop

# Rename single file with description
./screenshot_renamer.py screenshot.png -d "meeting-notes"

# Preview changes without renaming (dry run)
./screenshot_renamer.py --dry-run

# Process recursively
./screenshot_renamer.py -r ~/Pictures
```

## 🎨 How It Works

1. **Monitors** your Desktop for new screenshots
2. **Detects** the active app when screenshot was taken
3. **Renames** with format: `YYYY-MM-DD_HHMMSS_description.png`
4. **Moves** to your organized Screenshots folder
5. **Optional** auto-opens in Preview

## ⚙️ Configuration

Config stored in `~/.screenshot-renamer/config.json`:

```json
{
  "destination": "~/Documents/Screenshots",
  "watch_dirs": ["~/Desktop"],
  "auto_open": false,
  "organize_by_date": true
}
```

## 🛠️ Advanced Setup

### Custom Watch Directories

```bash
# Watch Downloads folder instead
./screenshot_watcher.py --watch ~/Downloads

# Set custom destination
./screenshot_watcher.py --dest ~/Pictures/Screenshots
```

### Background Service Commands

```bash
# Install service
./screenshot_watcher.py --install

# Uninstall service
./screenshot_watcher.py --uninstall

# View logs
tail -f ~/.screenshot-renamer/output.log
```

## 📝 File Naming Patterns

Automatically recognizes and renames:
- macOS: `Screenshot 2024-01-22 at 2.30.45 PM.png`
- Windows: `2024-01-22 14_30_45.png` *(coming soon)*
- Android: `Screenshot_20240122_143045.png` *(coming soon)*
- iOS: `IMG_20240122_143045.png` *(coming soon)*

## 🔮 Roadmap

- [x] macOS Desktop monitoring
- [x] Background service installation
- [x] Smart app-based naming
- [ ] Windows support
- [ ] Android ADB integration
- [ ] iOS shortcuts integration
- [ ] Cloud backup integration
- [ ] AI-powered content description

## 🤝 Contributing

Pull requests welcome! Check out the [issues](https://github.com/t1c1/screenshot-renamer/issues) page.

## 📜 License

MIT - Go wild!

## 🙏 Credits

Forked and enhanced from [DrSkippy/pdf-renamer](https://github.com/DrSkippy/pdf-renamer)

Built by [Tom Ciszek](https://tomciszek.com) for everyone tired of `Screenshot 2024-01-22 at 2.30.45 PM.png`

---

*"Your screenshots deserve better names"* 🔥