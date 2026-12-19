import os
import hashlib
from collections import defaultdict

ROOT = os.path.expanduser("~/storage/shared")
groups = defaultdict(list)
errors = 0

def digest(path):
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None

def onerror(error):
    global errors
    errors += 1

print("BLEH: Looking for duplicate files...")
print("Read-only scan. Nothing will be deleted.\n")

for current, dirs, files in os.walk(ROOT, onerror=onerror):
    if os.path.normpath(current) == os.path.join(ROOT, "Android"):
        dirs[:] = [d for d in dirs if d not in ("data", "obb")]

    for name in files:
        path = os.path.join(current, name)
        try:
            if os.path.islink(path):
                continue
            size = os.path.getsize(path)
            if size > 0:
                groups[size].append(path)
        except OSError:
            errors += 1

duplicates = defaultdict(list)

for size, paths in groups.items():
    if len(paths) < 2:
        continue

    hashes = defaultdict(list)
    for path in paths:
        result = digest(path)
        if result:
            hashes[result].append(path)

    for files in hashes.values():
        if len(files) > 1:
            duplicates[size].append(files)

saved = 0
print("========== DUPLICATE REPORT ==========")

for size, sets in duplicates.items():
    for files in sets:
        print(f"\nIdentical files ({size / 1024 / 1024:.2f} MB each):")
        for path in files:
            print(" ", path)
        saved += size * (len(files) - 1)

print("\nPotential space recoverable:", round(saved / 1024 / 1024, 2), "MB")
print("Read errors:", errors)
print("BLEH: No files were changed or deleted.")
