import os

ROOT = os.path.expanduser("~/storage/shared")
SKIP_DIRS = {"data", "obb"}
largest = []
total_size = 0
file_count = 0
folder_count = 0
skipped = 0

def readable_size(size):
    units = ["B", "KB", "MB", "GB", "TB"]
    size = float(size)
    for unit in units:
        if size < 1024 or unit == "TB":
            return f"{size:.1f} {unit}"
        size /= 1024

def scan_error(error):
    global skipped
    skipped += 1

print("BLEH STORAGE MANAGER")
print("Scanning accessible shared storage...")
print("This is READ-ONLY. Nothing will be deleted.\n")

for current, dirs, files in os.walk(ROOT, onerror=scan_error):
    # Skip Android folders that Android 14 restricts.
    if os.path.normpath(current) == os.path.join(ROOT, "Android"):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]

    folder_count += 1

    for name in files:
        path = os.path.join(current, name)
        try:
            if os.path.islink(path):
                continue

            size = os.path.getsize(path)
            total_size += size
            file_count += 1

            largest.append((size, path))
            if len(largest) > 30:
                largest.sort(reverse=True)
                largest.pop()

        except OSError:
            skipped += 1

print("========== SCAN RESULTS ==========")
print("Files scanned:", file_count)
print("Folders scanned:", folder_count)
print("Total accessible storage:", readable_size(total_size))
print("Files/folders skipped:", skipped)

print("\n========== 30 LARGEST FILES ==========")
for size, path in sorted(largest, reverse=True):
    print(f"{readable_size(size):>10}  {path}")

print("\nBLEH: Scan complete. No files were changed or deleted.")
