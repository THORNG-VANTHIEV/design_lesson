import os
import re
import json
import time
import threading
import urllib.request
import urllib.parse
import concurrent.futures

BASE_DIR = os.getcwd()
OUTPUT_DIR = os.path.join(BASE_DIR, "adobe photoshop lesson")

with open("courses_data.json", "r", encoding="utf-8") as f:
    courses = json.load(f)

ps_course = courses[0]
tasks = []

for s in ps_course["sections"]:
    sec_name = s["name"]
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
        
        # Check if already downloaded and non-empty (>500KB)
        # Note: Section 6 lesson 5 (២.៣__ការកំណត់_Guide) might be small or valid. Let us check actual content length.
        if os.path.exists(file_path) and os.path.getsize(file_path) > 1024 * 100:
            continue
            
        tasks.append({
            "section": sec_name,
            "filename": final_filename,
            "file_path": file_path,
            "url": v["url"],
            "title": clean_name
        })

print(f"==================================================")
print(f"🔄 RETRYING MISSING DOWNLOADS: {len(tasks)} videos")
print(f"==================================================")

lock = threading.Lock()
completed = 0
failed = 0

def download_one(task):
    global completed, failed
    file_path = task["file_path"]
    temp_path = file_path + ".part"
    url = task["url"]
    filename = task["filename"]
    sec = task["section"]
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    }
    
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=300) as resp, open(temp_path, "wb") as f:
                chunk_size = 512 * 1024
                while True:
                    chunk = resp.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
            
            if os.path.exists(temp_path):
                os.replace(temp_path, file_path)
            
            with lock:
                completed += 1
                curr = completed
            size_mb = os.path.getsize(file_path) / (1024 * 1024)
            print(f"[{curr:02d}/{len(tasks):02d}] ✅ ({size_mb:.1f} MB) [{sec}] {filename}")
            return True
        except Exception as e:
            if os.path.exists(temp_path):
                try: os.remove(temp_path)
                except: pass
            time.sleep(2)
            if attempt == 3:
                with lock:
                    failed += 1
                print(f"❌ Failed: [{sec}] {filename} -> {e}")
                return False

with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
    futures = [executor.submit(download_one, t) for t in tasks]
    concurrent.futures.wait(futures)

print(f"\nFinished retry! Completed: {completed}, Failed: {failed}")
