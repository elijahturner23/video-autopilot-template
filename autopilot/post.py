"""Publish a finished video to Instagram, TikTok and YouTube Shorts through Upload-Post.

Facebook is not posted to directly: Instagram auto-shares to the linked Facebook Page.

Needs env: UPLOAD_POST_USER (the profile name you made in Upload-Post). The API key is a
network secret on api.upload-post.com (or, failing that, env UPLOAD_POST_API_KEY).
"""
import os
import uuid

import requests

API = "https://api.upload-post.com/api/upload"


def publish(video_path, caption, platforms, title=None, when=None):
    """`when` is a timezone-aware datetime; Upload-Post holds the post until then."""
    data = [("user", os.environ["UPLOAD_POST_USER"]),
            ("title", title or (caption.splitlines() or ["New video"])[0][:100]),  # YouTube Shorts title
            ("description", caption)]
    data += [("platform[]", p) for p in platforms]
    if when:
        data.append(("scheduled_date", when.isoformat()))
    body = Multipart(data, "video", video_path)
    # With a network secret for api.upload-post.com, the proxy adds this header instead.
    key = os.environ.get("UPLOAD_POST_API_KEY")
    headers = {"Content-Type": body.content_type, "Content-Length": str(len(body))}
    if key:
        headers["Authorization"] = f"Apikey {key}"
    # Long-form YouTube files run to several GB: streamed from disk, with time to send them.
    timeout = max(900, os.path.getsize(video_path) / 2e6)
    r = requests.post(API, headers=headers, data=body, timeout=(60, timeout))
    if not r.ok:
        raise requests.HTTPError(f"{r.status_code} from Upload-Post: {r.text[:400]}", response=r)
    return r.json()


class Multipart:
    """multipart/form-data body read from disk as it is sent (requests' files= builds it all in memory)."""

    def __init__(self, fields, file_field, path):
        self.boundary = uuid.uuid4().hex
        self.content_type = f"multipart/form-data; boundary={self.boundary}"
        head = b"".join(f"--{self.boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n".encode()
                        + str(v).encode() + b"\r\n" for k, v in fields)
        name = os.path.basename(path).replace('"', "")
        head += (f"--{self.boundary}\r\nContent-Disposition: form-data; name=\"{file_field}\"; filename=\"{name}\"\r\n"
                 f"Content-Type: video/mp4\r\n\r\n").encode()
        self.parts = [head, path, f"\r\n--{self.boundary}--\r\n".encode()]
        self.size = len(head) + os.path.getsize(path) + len(self.parts[2])

    def __len__(self):
        return self.size

    def __iter__(self):
        yield self.parts[0]
        with open(self.parts[1], "rb") as f:
            while chunk := f.read(8 * 1024 * 1024):
                yield chunk
        yield self.parts[2]
