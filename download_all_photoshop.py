import os
import re
import json
import time
import threading
import urllib.request
import urllib.parse
import concurrent.futures

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "adobe photoshop lesson")
os.makedirs(OUTPUT_DIR, exist_ok=True)

with open(os.path.join(BASE_DIR, "courses_data.json"), "r", encoding="utf-8") as f:
    courses = json.load(f)

ps_course = courses[0]

download_tasks = []

for s in ps_course["sections"]:
    sec_name = s["name"] # "Section 0", "Section 1", ...
    sec_dir = os.path.join(OUTPUT_DIR, sec_name)
    os.makedirs(sec_dir, exist_ok=True)
    
    for idx, v in enumerate(s["videos"]):
        raw = v["raw_title"]
        clean_name = re.sub(r"\.mp4$", "", raw, flags=re.IGNORECASE)
        clean_name = re.sub(r"^\d{10,14}-", "", clean_name)
        safe_name = "".join(c for c in clean_name if c not in r'\/:*?"<>|').strip()
        num_prefix = f"{idx + 1:02d}. "
        final_filename = f"{num_prefix}{safe_name}.mp4"
        file_path = os.path.join(sec_dir, final_filename)
        
        download_tasks.append({
            "section": sec_name,
            "filename": final_filename,
            "file_path": file_path,
            "url": v["url"],
            "title": clean_name
        })

total_files = len(download_tasks)
print(f"==================================================")
print(f"⚡ DOWNLOADING ADOBE PHOTOSHOP CC (167 VIDEOS)")
print(f"📂 Destination: {OUTPUT_DIR}")
print(f"📦 Total Files: {total_files}")
print(f"==================================================")

completed_count = 0
failed_count = 0
skipped_count = 0
total_downloaded_bytes = 0
start_time = time.time()
lock = threading.Lock()

def download_file(task, task_idx):
    global completed_count, failed_count, skipped_count, total_downloaded_bytes
    file_path = task["file_path"]
    url = task["url"]
    filename = task["filename"]
    sec = task["section"]
    
    if os.path.exists(file_path):
        size = os.path.getsize(file_path)
        if size > 1024 * 500: # greater than 500KB
            with lock:
                skipped_count += 1
                completed_count += 1
                curr = completed_count
            print(f"[{curr:03d}/{total_files:03d}] ⏩ Skipped (exists): [{sec}] {filename}")
            return True

    temp_path = file_path + ".tmp"
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=120) as response, open(temp_path, "wb") as out_f:
            chunk_size = 1024 * 1024
            downloaded = 0
            
            while True:
                chunk = response.read(chunk_size)
                if not chunk:
                    break
                out_f.write(chunk)
                downloaded += len(chunk)
                with lock:
                    total_downloaded_bytes += len(chunk)

        os.replace(temp_path, file_path)
        
        with lock:
            completed_count += 1
            curr = completed_count
            elapsed = time.time() - start_time
            mb_downloaded = total_downloaded_bytes / (1024 * 1024)
            speed_mb = mb_downloaded / max(0.1, elapsed)

        size_mb = os.path.getsize(file_path) / (1024 * 1024)
        print(f"[{curr:03d}/{total_files:03d}] ✅ ({size_mb:.1f} MB | {speed_mb:.1f} MB/s) [{sec}] {filename}")
        return True

    except Exception as e:
        if os.path.exists(temp_path):
            try: os.remove(temp_path)
            except: pass
        with lock:
            failed_count += 1
            curr = completed_count + failed_count
        print(f"[{curr:03d}/{total_files:03d}] ❌ Error: [{sec}] {filename} -> {e}")
        return False

MAX_WORKERS = 10
print(f"🚀 Starting multi-threaded download engine ({MAX_WORKERS} workers)...\n")

with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = [executor.submit(download_file, task, i + 1) for i, task in enumerate(download_tasks)]
    concurrent.futures.wait(futures)

elapsed_total = time.time() - start_time
total_gb = total_downloaded_bytes / (1024 * 1024 * 1024)

print("\n" + "=" * 60)
print(f"🎉 ALL DOWNLOADS COMPLETE!")
print(f"📊 Summary:")
print(f"   - Successfully saved: {completed_count} / {total_files}")
print(f"   - Failed: {failed_count}")
print(f"   - Downloaded data: {total_gb:.2f} GB")
print(f"   - Total time: {elapsed_total / 60:.1f} minutes ({total_gb * 1024 / max(1, elapsed_total):.1f} MB/s avg)")
print(f"📂 Saved to: {OUTPUT_DIR}")
print("=" * 60)
