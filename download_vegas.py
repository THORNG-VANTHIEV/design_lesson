import os
import re
import json
import time
import threading
import urllib.request
import concurrent.futures

BASE_DIR = os.getcwd()
OUTPUT_DIR = os.path.join(BASE_DIR, "Magix vegas pro")
os.makedirs(OUTPUT_DIR, exist_ok=True)

with open("courses_data.json", "r", encoding="utf-8") as f:
    courses = json.load(f)

vegas_course = next(c for c in courses if "Vegas" in c["title"])

tasks = []

for s in vegas_course["sections"]:
    sec_name = s["name"] # "Section 0", "Section 1", ...
    sec_dir = os.path.join(OUTPUT_DIR, sec_name)
    os.makedirs(sec_dir, exist_ok=True)
    
    for idx, v in enumerate(s["videos"]):
        raw = v["raw_title"]
        clean_name = re.sub(r"\.mp4$", "", raw, flags=re.IGNORECASE)
        clean_name = re.sub(r"^\d{10,14}-", "", clean_name)
        safe_name = "".join(c for c in clean_name if c not in r'\/:*?"<>|').strip()
        num_prefix = "{:02d}. ".format(idx + 1)
        final_filename = "{}{}.mp4".format(num_prefix, safe_name)
        file_path = os.path.join(sec_dir, final_filename)
        
        tasks.append({
            "section": sec_name,
            "filename": final_filename,
            "file_path": file_path,
            "url": v["url"],
            "title": clean_name
        })

print("=" * 60)
print("⚡ DOWNLOADING MAGIX VEGAS PRO (36 VIDEOS)")
print("📂 Destination: {}".format(OUTPUT_DIR))
print("📦 Total Files: {}".format(len(tasks)))
print("=" * 60)

lock = threading.Lock()
completed = 0
failed = 0
total_downloaded_bytes = 0
start_time = time.time()

def download_video(task):
    global completed, failed, total_downloaded_bytes
    file_path = task["file_path"]
    temp_path = file_path + ".downloading"
    url = task["url"]
    filename = task["filename"]
    sec = task["section"]
    
    headers = {"User-Agent": "Mozilla/5.0"}
    
    # 1. Get expected size from server
    expected_size = None
    try:
        head_req = urllib.request.Request(url, headers=headers, method="HEAD")
        with urllib.request.urlopen(head_req, timeout=15) as hr:
            cl = hr.headers.get("Content-Length")
            if cl:
                expected_size = int(cl)
    except Exception as e:
        pass

    # Check if already complete
    if expected_size and os.path.exists(file_path):
        if os.path.getsize(file_path) == expected_size:
            with lock:
                completed += 1
                curr = completed
            print("[{:02d}/{:02d}] ⏩ Skipped (already verified): [{}] {}".format(curr, len(tasks), sec, filename))
            return True

    # Retry up to 3 times
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=120) as resp, open(temp_path, "wb") as f:
                chunk_size = 1024 * 1024
                while True:
                    chunk = resp.read(chunk_size)
                    if not chunk:
                        break
                    f.write(chunk)
                    with lock:
                        total_downloaded_bytes += len(chunk)
            
            # Verify file size
            if expected_size and os.path.getsize(temp_path) != expected_size:
                raise Exception("Incomplete download (got {} bytes, expected {})".format(os.path.getsize(temp_path), expected_size))
                
            os.replace(temp_path, file_path)
            
            with lock:
                completed += 1
                curr = completed
                size_mb = os.path.getsize(file_path) / (1024 * 1024)
            print("[{:02d}/{:02d}] ✅ ({:.1f} MB) [{}] {}".format(curr, len(tasks), size_mb, sec, filename))
            return True

        except Exception as e:
            if os.path.exists(temp_path):
                try: os.remove(temp_path)
                except: pass
            time.sleep(2)
            if attempt == 3:
                with lock:
                    failed += 1
                    curr = completed + failed
                print("[{:02d}/{:02d}] ❌ Failed: [{}] {} -> {}".format(curr, len(tasks), sec, filename, e))
                return False

# Use 8 concurrent workers
MAX_WORKERS = 8
print("🚀 Starting download engine ({} parallel workers)...\n".format(MAX_WORKERS))

with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = [executor.submit(download_video, t) for t in tasks]
    concurrent.futures.wait(futures)

elapsed = time.time() - start_time
print("\n" + "=" * 60)
print("🎉 ALL VEGAS PRO DOWNLOADS COMPLETE!")
print("📊 Summary:")
print("   - Successfully saved: {} / {}".format(completed, len(tasks)))
print("   - Failed: {}".format(failed))
print("   - Time elapsed: {:.1f}s".format(elapsed))
print("📂 Folder: {}".format(OUTPUT_DIR))
print("=" * 60)
