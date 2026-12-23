import os
import time
import json
import uuid
import http.client
import urllib.request
import urllib.parse
import urllib.error


class PeerClient:
    def __init__(self, ip, port, my_id, my_name, my_os, my_port=5000):
        self.base_url = f"http://{ip}:{port}"
        self.my_id = my_id
        self.my_name = my_name
        self.my_os = my_os
        self.my_port = str(my_port)

    def _headers(self, extra=None):
        h = {
            "X-Device-ID": self.my_id,
            "X-Device-Name": self.my_name,
            "X-Device-OS": self.my_os,
            "X-Device-Port": self.my_port,
        }
        if extra:
            h.update(extra)
        return h

    def _req_json(self, path, method="GET", payload=None, timeout=15):
        data = None
        extra = {}
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            extra["Content-Type"] = "application/json"
        req = urllib.request.Request(
            self.base_url + path,
            data=data,
            headers=self._headers(extra),
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            try:
                body = json.loads(e.read().decode("utf-8"))
                raise RuntimeError(body.get("error", f"Eroare HTTP {e.code}"))
            except RuntimeError:
                raise
            except Exception:
                raise RuntimeError(f"Eroare HTTP {e.code}")
        except Exception as e:
            raise RuntimeError(f"Conexiune eșuată: {e}")

    def ping(self):
        return self._req_json("/api/ping", timeout=3)

    def list_folders(self):
        return self._req_json("/api/folders")["items"]

    def browse(self, item_id, sub=""):
        q = urllib.parse.urlencode({"sub": sub})
        return self._req_json(f"/api/browse/{item_id}?{q}")

    def stream_url(self, item_id, sub=""):
        params = {"dev": self.my_id}
        if sub:
            params["sub"] = sub
        return f"{self.base_url}/api/stream/{item_id}?{urllib.parse.urlencode(params)}"

    def download_file(self, item_id, dest_path, sub="", on_progress=None, endpoint="download"):
        params = {"dev": self.my_id}
        if sub:
            params["sub"] = sub
        url = f"{self.base_url}/api/{endpoint}/{item_id}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(url, headers=self._headers())
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                total = int(resp.headers.get("Content-Length") or 0)
                done = 0
                start_t = time.time()
                last_cb = 0.0
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                with open(dest_path, "wb") as out:
                    while True:
                        chunk = resp.read(256 * 1024)
                        if not chunk:
                            break
                        out.write(chunk)
                        done += len(chunk)
                        now = time.time()
                        if on_progress and (now - last_cb >= 0.08 or done == total):
                            elapsed = max(0.001, now - start_t)
                            on_progress(done, total, done / elapsed)
                            last_cb = now
            if on_progress:
                elapsed = max(0.001, time.time() - start_t)
                on_progress(done, total or done, done / elapsed)
            return dest_path
        except urllib.error.HTTPError as e:
            if e.code == 403:
                raise RuntimeError("Nu ai permisiunea necesară pentru acest dosar.")
            raise RuntimeError(f"Eroare descărcare (HTTP {e.code})")
        except Exception as e:
            raise RuntimeError(f"Eroare descărcare: {e}")

    def upload_file(self, local_path, target_id, sub="", on_progress=None):
        filename = os.path.basename(local_path)
        boundary = f"----TLLAN{uuid.uuid4().hex}"

        parts = [
            f'--{boundary}\r\nContent-Disposition: form-data; name="target_id"\r\n\r\n{target_id}\r\n'.encode("utf-8")
        ]
        if sub:
            parts.append(
                f'--{boundary}\r\nContent-Disposition: form-data; name="sub"\r\n\r\n{sub}\r\n'.encode("utf-8")
            )

        file_header = (
            f'--{boundary}\r\n'
            f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
            f'Content-Type: application/octet-stream\r\n\r\n'
        ).encode("utf-8")
        parts.append(file_header)
        footer = f"\r\n--{boundary}--\r\n".encode("utf-8")

        file_size = os.path.getsize(local_path)
        header_bytes = b"".join(parts)
        total_len = len(header_bytes) + file_size + len(footer)

        parsed = urllib.parse.urlparse(self.base_url)
        conn = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout=120)
        try:
            headers = self._headers({
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "Content-Length": str(total_len),
            })
            conn.putrequest("POST", "/api/upload")
            for k, v in headers.items():
                conn.putheader(k, v)
            conn.endheaders()

            conn.send(header_bytes)
            sent = 0
            start_t = time.time()
            last_cb = 0.0
            with open(local_path, "rb") as f:
                while True:
                    chunk = f.read(256 * 1024)
                    if not chunk:
                        break
                    conn.send(chunk)
                    sent += len(chunk)
                    now = time.time()
                    if on_progress and (now - last_cb >= 0.08 or sent == file_size):
                        elapsed = max(0.001, now - start_t)
                        on_progress(sent, file_size, sent / elapsed)
                        last_cb = now
            conn.send(footer)

            resp = conn.getresponse()
            body = resp.read().decode("utf-8", errors="ignore")
            if resp.status >= 400:
                try:
                    raise RuntimeError(json.loads(body).get("error", f"HTTP {resp.status}"))
                except RuntimeError:
                    raise
                except Exception:
                    raise RuntimeError(f"Eroare trimitere (HTTP {resp.status})")
            if on_progress:
                elapsed = max(0.001, time.time() - start_t)
                on_progress(file_size, file_size, file_size / elapsed)
            return True
        finally:
            conn.close()

    def delete_file(self, item_id, sub):
        q = urllib.parse.urlencode({"sub": sub})
        return self._req_json(f"/api/delete/{item_id}?{q}", method="DELETE")

    def rename_item(self, item_id, sub, new_name):
        return self._req_json(f"/api/rename/{item_id}", method="POST", payload={"sub": sub, "new_name": new_name})

    def create_folder(self, item_id, sub, name):
        return self._req_json(f"/api/mkdir/{item_id}", method="POST", payload={"sub": sub, "name": name})

    def copy_item(self, src_id, src_sub, dst_id, dst_sub):
        return self._req_json(
            "/api/copy",
            method="POST",
            payload={"src_id": src_id, "src_sub": src_sub, "dst_id": dst_id, "dst_sub": dst_sub},
            timeout=120,
        )

    def move_item(self, src_id, src_sub, dst_id, dst_sub):
        return self._req_json(
            "/api/move",
            method="POST",
            payload={"src_id": src_id, "src_sub": src_sub, "dst_id": dst_id, "dst_sub": dst_sub},
            timeout=120,
        )
