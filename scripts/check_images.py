import urllib.request, re, sys

c = open('scripts/patch_images.py', encoding='utf-8').read()
matches = re.findall(r'(\d+):\s+"(https?://[^"]+)".*#\s*(.*)', c)
print(f"Total entries: {len(matches)}")

broken = []
for id_, url, name in matches:
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        resp = urllib.request.urlopen(req, timeout=8)
        size = len(resp.read())
        if size < 5000:
            print(f"SMALL  ID {id_:>3} size={size} | {name.strip()}")
            broken.append((id_, name.strip(), url, f"small:{size}"))
        else:
            print(f"OK     ID {id_:>3} | {name.strip()}")
    except Exception as e:
        print(f"BROKEN ID {id_:>3} | {name.strip()} => {e}")
        broken.append((id_, name.strip(), url, str(e)))

print(f"\n--- {len(broken)} broken/small images ---")
for b in broken:
    print(f"  ID {b[0]} ({b[1]}): {b[3]}\n  {b[2]}")
