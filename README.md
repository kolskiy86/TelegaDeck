# TelegaDeck

**Local Telegram Video Archiver with Web Interface**

TelegaDeck is a local tool for downloading, organizing, and managing video content from Telegram channels.
It creates a structured on-disk archive and provides a lightweight web interface to browse, search, and delete downloaded videos.

---

## What problem does this solve?

Downloading videos from Telegram channels manually is slow, repetitive, and hard to manage at scale.

TelegaDeck automates the process and turns Telegram channels into a **local, searchable video library** with a browser-based interface.

---

## When is this useful?

- Archiving videos from Telegram channels
- Offline access to video content
- Local browsing and management of downloaded videos
- Avoiding re-downloading already processed content
- Safely deleting videos while keeping history consistent

---

## Key features

- Downloads videos from one or multiple Telegram channels
- Tracks downloaded and deleted messages
- Automatically organizes files into size-based chunks (`part1`, `part2`, …)
- Generates a **local HTML gallery** with:
  - Video playback
  - Full-text search
  - Channel filtering
  - Links back to original Telegram posts
- Built-in local HTTP server
- Safe deletion with deletion history (prevents re-downloads)
- Disk space monitoring with automatic stop on low space

---

## How it works (high level)

1. Connects to Telegram using **Telethon**
2. Iterates through configured channels
3. Downloads video messages only
4. Stores each video with metadata (`metadata.json`)
5. Maintains internal state to avoid duplicates
6. Generates a static HTML interface
7. Optionally runs a local HTTP server for browsing and management

---

## Project structure

```
library_dir/
├── part1/
│   ├── 2025-01-12_12345/
│   │   ├── video.mp4
│   │   └── metadata.json
├── part2/
├── index.html
├── deleted_history.json
state.json
config.yaml
```

---

## Requirements

- Python 3.10+
- Telegram API credentials

Python dependencies:
- telethon
- aiofiles
- pyyaml
- jinja2
- tqdm

---

## Configuration

Create `config.yaml`:

```yaml
api_id: YOUR_API_ID
api_hash: YOUR_API_HASH
session_name: telegadeck
library_dir: ./library

channels:
  - some_channel
  - another_channel

limit_per_channel: null
stop_after_consecutive_skips: 20
max_chunk_size_gb: 50
min_free_space_percent: 5
```

---

## Usage

### Download videos

```bash
python TelegaDeck.py
```

### Rebuild HTML gallery

```bash
python TelegaDeck.py --rebuild
```

### Start local web interface

```bash
python TelegaDeck.py --serve
```

The interface will be available at:

- http://localhost:8765

---

## Limitations

- Works only with channels accessible to your Telegram account
- Does not bypass Telegram restrictions
- Intended for **personal archiving and offline use**
- Not designed for cloud or multi-user environments

---

## Why this exists

This tool was built to eliminate manual, repetitive work when dealing with Telegram video content and to keep a clean, controllable local archive instead of scattered files.

---

## License

MIT License
