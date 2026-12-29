import json, os, pathlib, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://graph.instagram.com/v26.0"


def call(path, data=None):
    req = urllib.request.Request(
        f"{API}/{path}",
        data=urllib.parse.urlencode(data).encode() if data else None,
        headers={"Authorization": f"Bearer {os.environ['IG_TOKEN']}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            return json.load(res)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram error {e.code}: {e.read().decode()}")


def main():
    images = sorted(p for p in pathlib.Path("posts").glob("*")
                    if p.suffix.lower() in (".jpg", ".jpeg"))
    if not images:
        print("Queue is empty.")
        return
    image = images[0]
    caption_file = image.with_suffix(".txt")
    caption = caption_file.read_text(encoding="utf-8-sig") if caption_file.exists() else ""
    url = (f"https://raw.githubusercontent.com/{os.environ['GITHUB_REPOSITORY']}/"
           f"{os.environ['GITHUB_SHA']}/posts/{urllib.parse.quote(image.name)}")

    user_id = call("me?fields=user_id")["user_id"]
    container = call(f"{user_id}/media", {"image_url": url, "caption": caption})["id"]

    for _ in range(30):
        status = call(f"{container}?fields=status_code")["status_code"]
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            sys.exit(f"Container failed: {status}")
        time.sleep(10)
    else:
        sys.exit("Timed out waiting for Instagram.")

    call(f"{user_id}/media_publish", {"creation_id": container})
    print("Published:", image.name)

    done = pathlib.Path("posted")
    done.mkdir(exist_ok=True)
    for f in (image, caption_file):
        if f.exists():
            f.rename(done / f.name)


if __name__ == "__main__":
    main()
