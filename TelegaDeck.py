import asyncio
import json
import shutil
import sys
import os
import threading
import webbrowser
import socket
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List
from http.server import HTTPServer, SimpleHTTPRequestHandler

import aiofiles
import yaml
from jinja2 import Environment
from telethon import TelegramClient
from telethon.tl.types import DocumentAttributeFilename
from tqdm.auto import tqdm

# --- CONFIGURATION ---
SERVER_PORT = 8765

# --- HTML TEMPLATE ---
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TelegaDeck</title>
    <style>
        :root { --bg: #0f0f0f; --card-bg: #1a1a1a; --border: #2a2a2a; --accent: #0066cc; --danger: #cc0000; --text: #e0e0e0; }
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--text); padding-bottom: 50px; }
        .header { background: var(--card-bg); padding: 15px 20px; border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 100; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 15px; }
        .header h1 { font-size: 20px; font-weight: bold; }
        .search-bar { display: flex; gap: 10px; flex: 1; max-width: 600px; }
        .search-input { flex: 1; padding: 8px 12px; background: #000; border: 1px solid var(--border); border-radius: 4px; color: white; font-size: 14px; }
        .channel-select { padding: 8px 12px; background: #000; border: 1px solid var(--border); border-radius: 4px; color: white; font-size: 14px; cursor: pointer; }
        .controls { padding: 15px 20px; display: flex; gap: 10px; align-items: center; border-bottom: 1px solid var(--border); background: #141414; }
        .btn { padding: 8px 16px; background: #333; border: 1px solid #444; border-radius: 4px; color: white; cursor: pointer; font-size: 13px; font-weight: 500; }
        .btn:hover { background: #444; }
        .btn-primary { background: var(--accent); border-color: var(--accent); }
        .btn-primary:hover { opacity: 0.9; }
        .btn-danger { background: var(--danger); border-color: var(--danger); }
        .btn:disabled { opacity: 0.5; cursor: not-allowed; }
        .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 20px; padding: 20px; max-width: 1800px; margin: 0 auto; }
        .card { background: var(--card-bg); border: 1px solid var(--border); border-radius: 8px; overflow: hidden; position: relative; transition: transform 0.2s; display: flex; flex-direction: column; }
        .card:hover { border-color: #444; transform: translateY(-2px); }
        .card.selected { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent); }
        .card.deleting { opacity: 0.3; pointer-events: none; }
        .card-checkbox { position: absolute; top: 10px; right: 10px; width: 20px; height: 20px; z-index: 10; cursor: pointer; display: none; }
        .selection-mode .card-checkbox { display: block; }
        video { width: 100%; aspect-ratio: 16/9; object-fit: contain; background: black; }
        .card-body { padding: 12px; flex: 1; display: flex; flex-direction: column; }
        .meta { font-size: 11px; color: #888; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; }
        .channel-tag { background: #2a2a2a; color: #aaa; padding: 2px 6px; border-radius: 4px; font-weight: 600; letter-spacing: 0.5px; text-transform: uppercase; font-size: 10px; }
        .text { font-size: 13px; line-height: 1.4; max-height: 80px; overflow-y: auto; margin-bottom: 10px; white-space: pre-wrap; flex: 1; }
        .footer-link { margin-top: auto; padding-top: 10px; border-top: 1px solid #222; }
        .footer-link a { color: #4a9eff; font-size: 12px; text-decoration: none; display: flex; align-items: center; gap: 5px; }
        .status-toast { position: fixed; bottom: 20px; right: 20px; background: #333; color: white; padding: 12px 24px; border-radius: 4px; display: none; border-left: 4px solid var(--accent); box-shadow: 0 4px 12px rgba(0,0,0,0.3); z-index: 1000; }
        .text::-webkit-scrollbar { width: 4px; }
        .text::-webkit-scrollbar-track { background: #222; }
        .text::-webkit-scrollbar-thumb { background: #444; border-radius: 2px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>📂 TelegaDeck</h1>
        <div class="search-bar">
            <input type="text" id="searchInput" class="search-input" placeholder="Search videos...">
            <select id="channelFilter" class="channel-select">
                <option value="all">All Channels</option>
            </select>
        </div>
        <div class="stats" id="videoCount">{{ entries|length }} videos</div>
    </div>
    <div class="controls">
        <button id="toggleSelect" class="btn btn-primary">Manage / Delete</button>
        <button id="selectAll" class="btn" style="display:none">Select Visible</button>
        <button id="deleteSelected" class="btn btn-danger" style="display:none">Delete Selected</button>
        <span id="selectionCount" style="display:none; margin-left: 10px; font-weight: bold; font-size: 13px; color: var(--accent);">0 selected</span>
    </div>
    <div class="grid" id="grid">
        {% for entry in entries %}
        <div class="card" data-folder="{{ entry.folder_name }}" data-channel="{{ entry.channel }}" data-chunk="{{ entry.chunk_path }}">
            <input type="checkbox" class="card-checkbox">
            <video controls preload="none" poster="">
                <source src="/video/{{ entry.relative_path }}" type="video/mp4">
            </video>
            <div class="card-body">
                <div class="meta">
                    <span>{{ entry.date }}</span>
                    <span class="channel-tag">{{ entry.channel }}</span>
                </div>
                <div class="text">{{ entry.text }}</div>
                <div class="footer-link">
                    <a href="{{ entry.link }}" target="_blank"><span>↗ Open in Telegram</span></a>
                </div>
            </div>
        </div>
        {% endfor %}
    </div>
    <div id="toast" class="status-toast"></div>
    <script>
        let selectionMode = false;
        const selected = new Set();
        const grid = document.getElementById('grid');
        const searchInput = document.getElementById('searchInput');
        const channelFilter = document.getElementById('channelFilter');
        const videoCount = document.getElementById('videoCount');
        const toggleBtn = document.getElementById('toggleSelect');
        const deleteBtn = document.getElementById('deleteSelected');
        const selectAllBtn = document.getElementById('selectAll');
        const countLabel = document.getElementById('selectionCount');
        const toast = document.getElementById('toast');

        function populateChannels() {
            const channels = new Set();
            document.querySelectorAll('.card').forEach(card => channels.add(card.dataset.channel));
            Array.from(channels).sort().forEach(channel => {
                const option = document.createElement('option');
                option.value = channel;
                option.textContent = channel;
                channelFilter.appendChild(option);
            });
        }

        function filterVideos() {
            const term = searchInput.value.toLowerCase();
            const channel = channelFilter.value;
            let visibleCount = 0;
            document.querySelectorAll('.card').forEach(card => {
                const text = card.querySelector('.text').textContent.toLowerCase();
                const matchesSearch = text.includes(term);
                const matchesChannel = channel === 'all' || card.dataset.channel === channel;
                if (matchesSearch && matchesChannel) {
                    card.style.display = 'flex';
                    visibleCount++;
                } else {
                    card.style.display = 'none';
                }
            });
            videoCount.textContent = `${visibleCount} videos`;
        }

        searchInput.addEventListener('input', filterVideos);
        channelFilter.addEventListener('change', filterVideos);

        toggleBtn.onclick = () => {
            selectionMode = !selectionMode;
            document.body.classList.toggle('selection-mode');
            toggleBtn.textContent = selectionMode ? 'Cancel' : 'Manage / Delete';
            deleteBtn.style.display = selectionMode ? 'block' : 'none';
            selectAllBtn.style.display = selectionMode ? 'block' : 'none';
            countLabel.style.display = selectionMode ? 'inline' : 'none';
            if (!selectionMode) {
                selected.clear();
                document.querySelectorAll('.card-checkbox').forEach(c => c.checked = false);
                document.querySelectorAll('.card').forEach(c => c.classList.remove('selected'));
                updateCount();
            }
        };

        function updateCount() {
            countLabel.textContent = `${selected.size} selected`;
            deleteBtn.textContent = `Delete ${selected.size} Videos`;
            deleteBtn.disabled = selected.size === 0;
        }

        selectAllBtn.onclick = () => {
            document.querySelectorAll('.card').forEach(card => {
                if (card.style.display !== 'none' && !card.classList.contains('deleting')) {
                    card.querySelector('.card-checkbox').checked = true;
                    card.classList.add('selected');
                    // Store chunk path if available, otherwise relative folder path
                    selected.add(card.dataset.chunk || card.dataset.folder);
                }
            });
            updateCount();
        };

        grid.addEventListener('change', (e) => {
            if (e.target.classList.contains('card-checkbox')) {
                const card = e.target.closest('.card');
                const val = card.dataset.chunk || card.dataset.folder;
                if (e.target.checked) {
                    selected.add(val);
                    card.classList.add('selected');
                } else {
                    selected.delete(val);
                    card.classList.remove('selected');
                }
                updateCount();
            }
        });

        function showToast(msg, isError = false) {
            toast.textContent = msg;
            toast.style.display = 'block';
            toast.style.borderLeftColor = isError ? '#cc0000' : '#0066cc';
            setTimeout(() => toast.style.display = 'none', 3000);
        }

        deleteBtn.onclick = async () => {
            if (!confirm(`Permanently delete ${selected.size} videos?`)) return;
            const folders = Array.from(selected);
            deleteBtn.disabled = true;
            deleteBtn.textContent = "Deleting...";
            try {
                const res = await fetch('/api/delete', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({ folders })
                });
                const data = await res.json();
                if (data.status === 'success') {
                    // Handle both chunk paths and simple names
                    data.deleted_folders.forEach(f => {
                        // Try to match by chunk path or folder name
                        let card = document.querySelector(`[data-chunk="${f}"]`);
                        if (!card) card = document.querySelector(`[data-folder="${f}"]`);
                        
                        if (card) {
                            card.classList.add('deleting');
                            setTimeout(() => card.remove(), 500);
                        }
                    });
                    showToast(`Deleted ${data.deleted} videos.`);
                    selected.clear();
                    updateCount();
                } else {
                    showToast('Error deleting files', true);
                }
            } catch (e) {
                showToast('Connection error', true);
            } finally {
                deleteBtn.disabled = false;
                updateCount();
            }
        };
        populateChannels();
    </script>
</body>
</html>
"""

class VideoHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, library_dir, deleted_store, save_callback, **kwargs):
        self.library_dir = library_dir
        self.deleted_store = deleted_store
        self.save_callback = save_callback
        super().__init__(*args, **kwargs)

    def do_GET(self):
        if self.path == '/':
            self.path = str(self.library_dir / 'index.html')
            return super().do_GET()
        
        if self.path.startswith('/video/'):
            rel_path = self.path[7:]
            from urllib.parse import unquote
            rel_path = unquote(rel_path)
            self.path = str(self.library_dir / rel_path)
            return super().do_GET()
            
        self.send_error(404)

    def do_POST(self):
        if self.path == '/api/delete':
            try:
                length = int(self.headers['Content-Length'])
                data = json.loads(self.rfile.read(length))
                folders = data.get('folders', [])
                deleted = []
                failed = []

                for folder_str in folders:
                    # Handle paths relative to library
                    full_path = self.library_dir / folder_str
                    
                    if self.library_dir.resolve() not in full_path.resolve().parents:
                        failed.append(folder_str)
                        continue

                    try:
                        meta_path = full_path / "metadata.json"
                        if meta_path.exists():
                            with open(meta_path, 'r', encoding='utf-8') as f:
                                meta = json.load(f)
                            channel = meta.get('channel_name')
                            msg_id = meta.get('message_id')
                            
                            if channel and msg_id:
                                self.deleted_store.setdefault(channel, [])
                                if msg_id not in self.deleted_store[channel]:
                                    self.deleted_store[channel].append(msg_id)

                        shutil.rmtree(full_path)
                        deleted.append(folder_str)
                    except Exception as e:
                        print(f"Failed to delete {folder_str}: {e}")
                        failed.append(folder_str)

                asyncio.run(self.save_callback())
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    'status': 'success', 'deleted': len(deleted), 'failed': len(failed), 'deleted_folders': deleted
                }).encode())
            except Exception as e:
                print(f"API Error: {e}")
                self.send_error(500)

class Archiver:
    def __init__(self):
        self.config = self._load_config()
        self.library_dir = Path(self.config['library_dir'])
        self.library_dir.mkdir(exist_ok=True)
        self.client = TelegramClient(self.config['session_name'], self.config['api_id'], self.config['api_hash'])
        
        self.state_path = Path('state.json')
        self.deleted_path = self.library_dir / 'deleted_history.json'
        
        self.state = self._load_state_safely()
        self.deleted = self._load_json(self.deleted_path, {})

    def _load_config(self):
        if not Path('config.yaml').exists():
            print("❌ config.yaml missing")
            sys.exit(1)
        with open('config.yaml', 'r') as f: return yaml.safe_load(f)

    def _load_json(self, path, default):
        if not path.exists(): return default
        try:
            with open(path, 'r', encoding='utf-8') as f: return json.load(f)
        except: return default

    def _load_state_safely(self):
        data = self._load_json(self.state_path, {'channels': {}, 'count': 0})
        if 'downloaded_count' in data:
            data['count'] = data.pop('downloaded_count')
        if 'count' not in data:
            data['count'] = 0
        return data

    async def save_deleted(self):
        with open(self.deleted_path, 'w', encoding='utf-8') as f:
            json.dump(self.deleted, f, indent=2)

    async def save_state(self):
        with open(self.state_path, 'w', encoding='utf-8') as f:
            json.dump(self.state, f, indent=2)

    def _get_current_chunk_dir(self) -> Path:
        """Manage disk space via chunk folders (part1, part2, etc)."""
        parts = sorted([p for p in self.library_dir.iterdir() if p.is_dir() and p.name.startswith("part")])
        
        if not parts:
            new_part = self.library_dir / "part1"
            new_part.mkdir(exist_ok=True)
            return new_part

        current_part = parts[-1]
        # Default limit: 50GB if not set in config
        limit_gb = self.config.get('max_chunk_size_gb', 50)
        
        # Check size
        size_bytes = sum(f.stat().st_size for f in current_part.rglob('*') if f.is_file())
        size_gb = size_bytes / (1024 ** 3)

        if size_gb >= limit_gb:
            new_num = int(current_part.name.replace("part", "")) + 1
            new_part = self.library_dir / f"part{new_num}"
            new_part.mkdir(exist_ok=True)
            print(f"📦 Chunk {current_part.name} full ({size_gb:.1f}GB). Switching to {new_part.name}")
            return new_part
            
        return current_part

    def _check_disk_space(self):
        """Return False if disk space is too low."""
        min_percent = self.config.get('min_free_space_percent', 5)
        total, used, free = shutil.disk_usage(self.library_dir)
        free_percent = (free / total) * 100
        if free_percent < min_percent:
            print(f"⚠️ CRITICAL: Disk space low ({free_percent:.1f}% free). Stopping.")
            return False
        return True

    async def generate_gallery(self):
        print("🎨 Generating Interface...")
        entries = []
        for meta_file in self.library_dir.rglob('metadata.json'):
            try:
                folder = meta_file.parent
                vid = next((f for f in folder.iterdir() if f.suffix.lower() in ['.mp4','.mov','.mkv']), None)
                if not vid: continue
                
                with open(meta_file, 'r', encoding='utf-8') as f:
                    meta = json.load(f)
                
                # Calculate relative path for deletion API (e.g., "part1/2025-11-12_ID")
                chunk_path = str(folder.relative_to(self.library_dir)).replace('\\', '/')

                entries.append({
                    'folder_name': folder.name,
                    'chunk_path': chunk_path,
                    'relative_path': str(vid.relative_to(self.library_dir)).replace('\\', '/'),
                    'date': meta.get('message_date', '').replace('T', ' '),
                    'text': meta.get('message_text', ''),
                    'channel': meta.get('channel_name', ''),
                    'link': f"https://t.me/{meta.get('channel_name')}/{meta.get('message_id', '')}"
                })
            except Exception:
                continue
        
        entries.sort(key=lambda x: x['date'], reverse=True)
        template = Environment(autoescape=True).from_string(HTML_TEMPLATE)
        html = template.render(entries=entries, generated=datetime.now())
        
        with open(self.library_dir / 'index.html', 'w', encoding='utf-8') as f:
            f.write(html)

    async def download(self):
        print("🚀 Starting Download...")
        await self.client.start()
        
        if not self._check_disk_space(): return

        for channel in self.config['channels']:
            try:
                entity = await self.client.get_entity(channel)
                name = entity.username or entity.title
                print(f"\n📥 Processing: {name}")
                
                self.state['channels'].setdefault(name, [])
                ignore_ids = set(self.state['channels'][name]) | set(self.deleted.get(name, []))
                
                # Smart Stop Logic
                consecutive_skips = 0
                stop_threshold = self.config.get('stop_after_consecutive_skips', 20)
                limit = self.config.get('limit_per_channel', None)
                
                async for msg in self.client.iter_messages(entity, limit=limit):
                    if msg.id in ignore_ids:
                        consecutive_skips += 1
                        if stop_threshold and consecutive_skips >= stop_threshold:
                            print(f"  ✨ Smart Stop: Found {consecutive_skips} old videos. Channel up to date.")
                            break
                        continue
                    
                    consecutive_skips = 0 # Reset if we find a new message we need to check

                    if msg.video or (msg.document and 'video' in (msg.document.mime_type or '')):
                        # Check disk space before every download
                        if not self._check_disk_space(): return

                        date_str = msg.date.strftime('%Y-%m-%d_%H%M%S')
                        
                        # Get chunk folder (part1/...)
                        chunk_dir = self._get_current_chunk_dir()
                        folder = chunk_dir / f"{date_str}_{msg.id}"
                        folder.mkdir(exist_ok=True)
                        
                        fname = "video"
                        for attr in (msg.video or msg.document).attributes:
                             if isinstance(attr, DocumentAttributeFilename): fname = attr.file_name
                        
                        # Ensure extension
                        if not Path(fname).suffix: fname += ".mp4"

                        path = folder / fname
                        if not any(folder.glob("video*")) and not any(folder.glob("*.mp4")):
                            print(f"  ⬇️  Downloading Message ID: {msg.id}")
                            with tqdm(total=(msg.video or msg.document).size, unit='B', unit_scale=True, desc=fname[:15]) as pbar:
                                await self.client.download_media(msg, file=folder, progress_callback=lambda c,t: pbar.update(c - pbar.n))

                        meta = {
                            'channel_name': name,
                            'message_id': msg.id,
                            'message_date': msg.date.isoformat(),
                            'message_text': msg.text or ''
                        }
                        with open(folder / 'metadata.json', 'w', encoding='utf-8') as f:
                            json.dump(meta, f, indent=2)
                            
                        self.state['channels'][name].append(msg.id)
                        self.state['count'] += 1
                        await self.save_state()
                        
            except Exception as e:
                print(f"❌ Error with {channel}: {e}")
                import traceback
                traceback.print_exc()

        await self.generate_gallery()
        print("\n✅ Done! Run with --serve to manage library.")

    def start_server(self):
        asyncio.run(self.generate_gallery())
        
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(('8.8.8.8', 1))
            local_ip = s.getsockname()[0]
        except Exception:
            local_ip = '127.0.0.1'
        finally:
            s.close()

        print(f"\n" + "="*50)
        print(f"🌐 SERVER RUNNING")
        print(f"="*50)
        print(f"👉 Local:   http://localhost:{SERVER_PORT}")
        print(f"👉 Remote:  http://{local_ip}:{SERVER_PORT}")
        print(f"⚡ Press Ctrl+C to stop")
        
        try:
            webbrowser.open(f"http://localhost:{SERVER_PORT}")
        except:
            pass
        
        server = HTTPServer(('0.0.0.0', SERVER_PORT), 
            lambda *a, **kw: VideoHandler(*a, library_dir=self.library_dir, 
                                        deleted_store=self.deleted, 
                                        save_callback=self.save_deleted, **kw))
        server.serve_forever()

if __name__ == '__main__':
    app = Archiver()
    
    if '--serve' in sys.argv:
        app.start_server()
    elif '--rebuild' in sys.argv:
        asyncio.run(app.generate_gallery())
        print("Rebuilt index.html based on actual files.")
    else:
        asyncio.run(app.download())