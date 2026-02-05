# Screenshot Renamer

**Cross-platform screenshot organization with AI Vision**

Automatically rename and organize your screenshots with AI-powered descriptions:
- `2024-01-22_slack-conversation.png`
- `2024-01-22_code-review-terminal.png`
- `2024-01-22_email-draft-gmail.png`

## Features

- **AI Vision** - Multimodal analysis using Ollama, OpenAI, or Anthropic
- **Cross-platform** - Works on macOS and Windows
- **Auto-watch** Desktop for new screenshots
- **Smart rename** with date + AI-generated descriptions
- **Auto-organize** into custom folder
- **Background service** - runs automatically on login
- **CLI tool** for manual batch processing
- **Bring Your Own API Key** - Use your preferred AI provider
- **Local-first option** with Ollama (free, private)

## Quick Install

### macOS

```bash
# Clone the repo
git clone https://github.com/t1c1/screenshot-renamer.git
cd screenshot-renamer

# Install dependencies
pip install -r requirements.txt

# Setup AI vision (optional but recommended)
./setup_ai.py

# Configure destination folder
./screenshot_watcher.py --setup

# Install as background service
./screenshot_watcher.py --install
```

### Windows

```powershell
# Clone the repo
git clone https://github.com/t1c1/screenshot-renamer.git
cd screenshot-renamer

# Install dependencies
pip install -r requirements.txt

# Setup AI vision (optional but recommended)
python setup_ai.py

# Configure destination folder
python screenshot_watcher.py --setup

# Install as background service (runs on login)
python screenshot_watcher.py --install
```

**Note:** On Windows, the watcher monitors `Desktop` and `Pictures\Screenshots` by default. Screenshots from Win+PrtScn, Snipping Tool, Snip & Sketch, ShareX, and Greenshot are all recognized.

## AI Vision Setup

### Option 1: Ollama (Local, Free, Private)
```bash
# Install Ollama
brew install ollama

# Download vision model
ollama pull llava

# Start Ollama server
ollama serve

# Configure screenshot-renamer
./setup_ai.py
# Choose option 1 (Ollama)
```

### Option 2: OpenAI Vision (GPT-4)
```bash
# Configure with your API key
./setup_ai.py
# Choose option 2 (OpenAI)
# Enter your API key from https://platform.openai.com/api-keys
```

### Option 3: Anthropic Claude Vision
```bash
# Configure with your API key
./setup_ai.py
# Choose option 3 (Anthropic)
# Enter your API key from https://console.anthropic.com/
```

## Usage

### Auto-Watch Mode (Recommended)

**macOS:**
```bash
# Configure destination folder (default: ~/Documents/Screenshots)
./screenshot_watcher.py --setup

# Install as background service (auto-starts on login)
./screenshot_watcher.py --install

# Or run manually
./screenshot_watcher.py
```

**Windows:**
```powershell
# Configure destination folder (default: Pictures\Screenshots)
python screenshot_watcher.py --setup

# Install as Task Scheduler job (runs on login)
python screenshot_watcher.py --install

# Or run manually
python screenshot_watcher.py
```

### Manual CLI Mode

```bash
# Rename all screenshots in current directory
./screenshot_renamer.py

# Rename screenshots on Desktop
./screenshot_renamer.py ~/Desktop

# Rename single file with description
./screenshot_renamer.py screenshot.png -d "meeting-notes"

# Use AI to analyze and rename
./screenshot_renamer.py screenshot.png --ai

# Process all screenshots with AI descriptions
./screenshot_renamer.py ~/Desktop --ai

# Preview changes without renaming (dry run)
./screenshot_renamer.py --dry-run

# Process recursively
./screenshot_renamer.py -r ~/Pictures
```

## How It Works

1. **Monitors** your Desktop (and Screenshots folder on Windows) for new screenshots
2. **Detects** the active app/window when screenshot was taken
3. **Renames** with format: `YYYY-MM-DD_HHMMSS_description.png`
4. **Moves** to your organized Screenshots folder
5. **Optional** auto-opens with default viewer

## Configuration

Config stored in `~/.screenshot-renamer/config.json`:

```json
{
  "destination": "~/Documents/Screenshots",
  "watch_dirs": ["~/Desktop"],
  "auto_open": false,
  "organize_by_date": true
}
```

## Advanced Setup

### Custom Watch Directories

```bash
# Watch Downloads folder instead
./screenshot_watcher.py --watch ~/Downloads

# Set custom destination
./screenshot_watcher.py --dest ~/Pictures/Screenshots
```

### Background Service Commands

**macOS:**
```bash
# Install service
./screenshot_watcher.py --install

# Uninstall service
./screenshot_watcher.py --uninstall

# View logs
tail -f ~/.screenshot-renamer/output.log
```

**Windows:**
```powershell
# Install as Task Scheduler job
python screenshot_watcher.py --install

# Uninstall
python screenshot_watcher.py --uninstall

# View task status
schtasks /query /tn "ScreenshotRenamerWatcher"
```

## File Naming Patterns

Automatically recognizes and renames:
- macOS: `Screenshot 2024-01-22 at 2.30.45 PM.png`
- Windows Snipping Tool: `Screenshot 2024-01-22 143045.png`
- Windows Win+PrtScn: `Screenshot (1).png`
- Snip & Sketch: `Annotation 2024-01-22 143045.png`
- ShareX: `ShareX_2024-01-22_screenshot.png`
- Greenshot: `greenshot_2024-01-22_capture.png`
- Android: `Screenshot_20240122_143045.png`
- iOS: `IMG_20240122_143045.png`

## Roadmap

- [x] macOS Desktop monitoring
- [x] Background service installation
- [x] Smart app-based naming
- [x] Windows support
- [ ] Android ADB integration
- [ ] iOS shortcuts integration
- [ ] Cloud backup integration
- [x] AI-powered content description

## Contributing

Pull requests welcome! Check out the [issues](https://github.com/t1c1/screenshot-renamer/issues) page.

## License

MIT - Go wild!

## Credits

Forked and enhanced from [DrSkippy/pdf-renamer](https://github.com/DrSkippy/pdf-renamer)

Built by [Tom Ciszek](https://tomciszek.com) for everyone tired of `Screenshot 2024-01-22 at 2.30.45 PM.png`

---

*"Your screenshots deserve better names"*