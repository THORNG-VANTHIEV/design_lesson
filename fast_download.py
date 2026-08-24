import os
import json
import concurrent.futures
import urllib.request
import urllib.parse
import time
import sys

def download_video(item, output_dir, total_count, index):
    title = item["title"]
    url = item["url"]
    section_name = item.get("sectionName", "Section")
    
    sec_dir = os.path.join(output_dir, section_name)
    os.makedirs(sec_dir, exist_ok=True)
    
    # Clean filename
    safe_title = "".join(c for c in title if c not in r'\/:*?"<>|').strip()
    file_path = os.path.join(sec_dir, f"{safe_title}.mp4")
    
    if os.path.exists(file_path) and os.path.getsize(file_path) > 100000:
        print(f"[{index}/{total_count}] Already exists: {safe_title}")
        return True
    
    print(f"[{index}/{total_count}] ⚡ Downloading: {safe_title}...")
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
            }
        )
        with urllib.request.urlopen(req, timeout=60) as response, open(file_path, "wb") as out_file:
            chunk_size = 1024 * 1024  # 1MB chunks
            while True:
                chunk = response.read(chunk_size)
                if not chunk:
                    break
                out_file.write(chunk)
        print(f"[{index}/{total_count}] Done: {safe_title}")
        return True
    except Exception as e:
        print(f"[{index}/{total_count}] Failed: {safe_title} -> {e}")
        return False

def main():
    with open("courses_data.json", "r", encoding="utf-8") as f:
        courses = json.load(f)
    
    print("=" * 60)
    print("⚡ HIGH-SPEED MULTI-THREADED COURSE DOWNLOADER")
    print("=" * 60)
    print("Available courses:")
    for i, c in enumerate(courses):
        total_vids = sum(len(s["videos"]) for s in c["sections"])
        print(f"  [{i + 1}] {c['title']} ({total_vids} videos)")
    
    choice = input("\nSelect course number (default: 1 for Photoshop): ").strip()
    idx = int(choice) - 1 if choice.isdigit() and 1 <= int(choice) <= len(courses) else 0
    
    selected_course = courses[idx]
    course_name = selected_course["title"]
    output_dir = os.path.join(os.getcwd(), "downloaded_courses", course_name)
    os.makedirs(output_dir, exist_ok=True)
    
    all_videos = []
    for s in selected_course["sections"]:
        for v in s["videos"]:
            all_videos.append({
                "title": v["title"],
                "url": v["url"],
                "sectionName": s["name"]
            })
    
    total = len(all_videos)
    print(f"\nStarting Turbo Download for '{course_name}' ({total} videos)...")
    print(f"Saving to: {output_dir}\n")
    
    # 8 concurrent download threads
    MAX_WORKERS = 8
    start_time = time.time()
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = [
            executor.submit(download_video, vid, output_dir, total, i + 1)
            for i, vid in enumerate(all_videos)
        ]
        concurrent.futures.wait(futures)
    
    elapsed = time.time() - start_time
    print("\n" + "=" * 60)
    print(f" All downloads finished in {elapsed:.1f} seconds!")
    print(f"📂 Folder: {output_dir}")
    print("=" * 60)

if __name__ == "__main__":
    main()
