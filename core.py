import io
import os
import re
import json
import uuid
import time
import shutil
import socket
import zipfile
import mimetypes
import threading
from flask import Flask, request, send_file, jsonify, abort


def format_size(size_bytes):
    try:
        size_bytes = float(size_bytes)
    except (TypeError, ValueError):
        return "0 B"
    if size_bytes < 0:
        size_bytes = 0.0
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if size_bytes < 1024.0:
            if unit == "B":
                return f"{int(size_bytes)} B"
            return f"{size_bytes:.1f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.1f} PB"


def clean_filename(filename):
    name = os.path.basename(str(filename)).strip()
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    if not name or name in (".", ".."):
        return "element_nou"
    return name


def _is_within(base, target):
    base_abs = os.path.abspath(base)
    target_abs = os.path.abspath(target)
    try:
        return os.path.commonpath([base_abs, target_abs]) == base_abs
    except ValueError:
        return False


def unique_path(folder, filename):
    safe = clean_filename(filename)
    base, ext = os.path.splitext(safe)
    candidate = safe
    n = 1
    while os.path.exists(os.path.join(folder, candidate)):
        candidate = f"{base}_{n}{ext}"
        n += 1
    return os.path.join(folder, candidate)


class ConfigManager:
    """Gestioneaza identitatea, dosarele la share si permisiunile pe dispozitiv + pe dosar."""

    RECEIVED_ID = "__received__"

    def __init__(self, data_dir, os_name="PC"):
        self.data_dir = data_dir
        self.os_name = os_name
        os.makedirs(self.data_dir, exist_ok=True)

        self.received_dir = os.path.join(self.data_dir, "Fisiere_primite")
        os.makedirs(self.received_dir, exist_ok=True)

        self.downloads_dir = os.path.join(self.data_dir, "Descarcari")
        os.makedirs(self.downloads_dir, exist_ok=True)

        self.cache_dir = os.path.join(self.data_dir, "Cache_ruleaza")
        os.makedirs(self.cache_dir, exist_ok=True)

        self.config_file = os.path.join(self.data_dir, "config_v3.json")
        self.lock = threading.Lock()

        self.device_id = uuid.uuid4().hex
        self.device_name = socket.gethostname() or f"Dispozitiv-{os_name}"
        self.shared_items = []
        self.devices = {}
        self.theme = "light"
        self.load()

    def load(self):
        with self.lock:
            if os.path.isfile(self.config_file):
                try:
                    with open(self.config_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    self.device_id = data.get("device_id") or self.device_id
                    self.device_name = data.get("device_name") or self.device_name
                    self.shared_items = data.get("shared_items", [])
                    self.devices = data.get("devices", {})
                    self.theme = data.get("theme", "light")
                except Exception:
                    pass
            self.shared_items = [
                i for i in self.shared_items if os.path.exists(i.get("path", ""))
            ]
        self.save()

    def save(self):
        with self.lock:
            data = {
                "device_id": self.device_id,
                "device_name": self.device_name,
                "shared_items": self.shared_items,
                "devices": self.devices,
                "theme": self.theme,
            }
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

    def set_device_name(self, name):
        name = name.strip()
        if name:
            self.device_name = name
            self.save()

    def set_theme(self, theme):
        if theme in ("light", "dark"):
            self.theme = theme
            self.save()

    def clear_cache(self):
        removed = 0
        if os.path.isdir(self.cache_dir):
            for name in os.listdir(self.cache_dir):
                p = os.path.join(self.cache_dir, name)
                try:
                    if os.path.isdir(p):
                        shutil.rmtree(p, ignore_errors=True)
                    else:
                        os.remove(p)
                    removed += 1
                except Exception:
                    pass
        return removed

    def reset_settings(self):
        with self.lock:
            self.device_name = socket.gethostname() or f"Dispozitiv-{self.os_name}"
            self.shared_items = []
            self.devices = {}
            self.theme = "light"
            if os.path.isfile(self.config_file):
                try:
                    os.remove(self.config_file)
                except Exception:
                    pass
        self.clear_cache()
        self.save()

    def register_device(self, dev_id, name=None, os_name=None, ip=None, port=5000):
        if not dev_id or dev_id == self.device_id:
            return
        changed = False
        now = time.time()
        with self.lock:
            if ip:
                p_int = int(port or 5000)
                stale_ids = [
                    k for k, v in self.devices.items()
                    if k != dev_id and v.get("ip") == ip and int(v.get("port") or 5000) == p_int
                ]
                for sk in stale_ids:
                    del self.devices[sk]
                    changed = True
            if dev_id not in self.devices:
                default_fp = {
                    self.RECEIVED_ID: {"read": True, "transfer": True, "write": True}
                }
                for item in self.shared_items:
                    default_fp[item["id"]] = {"read": True, "transfer": True, "write": True}
                self.devices[dev_id] = {
                    "id": dev_id,
                    "name": name or "Dispozitiv nou",
                    "os": os_name or "Necunoscut",
                    "ip": ip or "",
                    "port": int(port or 5000),
                    "last_seen": now,
                    "folder_perms": default_fp,
                }
                changed = True
            else:
                d = self.devices[dev_id]
                d.setdefault("folder_perms", {})
                if name and d.get("name") != name:
                    d["name"] = name
                    changed = True
                if os_name and d.get("os") != os_name:
                    d["os"] = os_name
                    changed = True
                if ip and d.get("ip") != ip:
                    d["ip"] = ip
                    changed = True
                if port and d.get("port") != int(port):
                    d["port"] = int(port)
                    changed = True
                d["last_seen"] = now
        if changed:
            self.save()

    def set_folder_permission(self, dev_id, item_id, perm_key, value):
        if perm_key not in ("read", "transfer", "write"):
            return
        with self.lock:
            d = self.devices.get(dev_id)
            if not d:
                return
            fp = d.setdefault("folder_perms", {})
            entry = fp.setdefault(item_id, {"read": True, "transfer": True, "write": True})
            entry[perm_key] = bool(value)
        self.save()

    def set_folder_all_permissions(self, dev_id, item_id, allow):
        with self.lock:
            d = self.devices.get(dev_id)
            if not d:
                return
            fp = d.setdefault("folder_perms", {})
            val = bool(allow)
            fp[item_id] = {"read": val, "transfer": val, "write": val}
        self.save()

    def get_folder_permissions(self, dev_id, item_id):
        with self.lock:
            d = self.devices.get(dev_id)
            if not d:
                return {"read": True, "transfer": True, "write": True}
            fp = d.get("folder_perms", {})
            entry = fp.get(item_id)
            if not entry:
                return {"read": True, "transfer": True, "write": True}
            return {
                "read": bool(entry.get("read", True)),
                "transfer": bool(entry.get("transfer", True)),
                "write": bool(entry.get("write", True)),
            }

    def list_devices(self):
        with self.lock:
            items = [dict(v, id=k) for k, v in self.devices.items()]
        items.sort(key=lambda x: x.get("name", "").lower())
        return items

    def remove_device(self, dev_id):
        with self.lock:
            if dev_id in self.devices:
                del self.devices[dev_id]
        self.save()

    def add_share(self, path):
        path = os.path.abspath(path)
        if not os.path.exists(path):
            return False, "Calea nu există."
        with self.lock:
            for item in self.shared_items:
                if os.path.abspath(item["path"]) == path:
                    return False, "Este deja la share."
            name = os.path.basename(path.rstrip(os.sep)) or path
            new_id = uuid.uuid4().hex[:10]
            self.shared_items.insert(0, {
                "id": new_id,
                "name": name,
                "path": path,
                "is_dir": os.path.isdir(path),
            })
            for d in self.devices.values():
                d.setdefault("folder_perms", {})[new_id] = {
                    "read": True, "transfer": True, "write": True
                }
        self.save()
        return True, f"Adăugat: {name}"

    def remove_share(self, item_id):
        if item_id == self.RECEIVED_ID:
            return
        with self.lock:
            self.shared_items = [i for i in self.shared_items if i["id"] != item_id]
            for d in self.devices.values():
                d.get("folder_perms", {}).pop(item_id, None)
        self.save()

    def get_share(self, item_id):
        if item_id == self.RECEIVED_ID:
            return {
                "id": self.RECEIVED_ID,
                "name": "Fișiere primite",
                "path": self.received_dir,
                "is_dir": True,
                "system": True,
            }
        with self.lock:
            for item in self.shared_items:
                if item["id"] == item_id:
                    return dict(item)
        return None

    def list_shares(self, include_received=True):
        result = []
        with self.lock:
            items = list(self.shared_items)
        if include_received:
            items.append({
                "id": self.RECEIVED_ID,
                "name": "Fișiere primite",
                "path": self.received_dir,
                "is_dir": True,
                "system": True,
            })
        for item in items:
            p = item["path"]
            if not os.path.exists(p):
                continue
            if os.path.isdir(p):
                try:
                    cnt = len(os.listdir(p))
                    sz = f"Dosar ({cnt} elemente)"
                except Exception:
                    sz = "Dosar"
            else:
                try:
                    sz = format_size(os.path.getsize(p))
                except Exception:
                    sz = "?"
            result.append({
                "id": item["id"],
                "name": item["name"],
                "is_dir": os.path.isdir(p),
                "size": sz,
                "system": bool(item.get("system", False)),
            })
        return result


def create_api_app(cfg: ConfigManager):
    """Server API pur JSON + streaming binar (FARA HTML)."""
    app = Flask(__name__)

    def get_caller():
        dev_id = request.headers.get("X-Device-ID") or request.args.get("dev", "")
        dev_name = request.headers.get("X-Device-Name") or ""
        dev_os = request.headers.get("X-Device-OS") or ""
        dev_port = request.headers.get("X-Device-Port") or "5000"
        ip = request.remote_addr or ""
        if dev_id:
            cfg.register_device(dev_id, dev_name or None, dev_os or None, ip, dev_port)
        return dev_id

    def check_perm(dev_id, item_id, perm_key):
        if not dev_id:
            abort(401, description="Lipsește identificatorul dispozitivului.")
        perms = cfg.get_folder_permissions(dev_id, item_id)
        if not perms.get(perm_key, False):
            abort(403, description=f"Nu ai permisiunea de {perm_key} pentru acest dosar.")

    def _resolve_target(item_id, sub="", require_exists=True, require_dir=False, forbid_root=False):
        item = cfg.get_share(item_id)
        if not item or not os.path.exists(item["path"]):
            abort(404, description="Dosarul sau fișierul nu a fost găsit.")
        base = os.path.abspath(item["path"])
        sub_clean = (sub or "").strip("/\\")
        if forbid_root and not sub_clean:
            abort(403, description="Operațiunea nu este permisă pe dosarul rădăcină.")
        if os.path.isfile(base):
            if sub_clean or require_dir:
                abort(403, description="Acces interzis.")
            return item, base, base
        target = os.path.abspath(os.path.join(base, sub_clean)) if sub_clean else base
        if not _is_within(base, target):
            abort(403, description="Acces interzis.")
        if require_exists and not os.path.exists(target):
            abort(404, description="Elementul nu există.")
        if require_dir and not os.path.isdir(target):
            abort(400, description="Ținta nu este un dosar.")
        return item, base, target

    @app.errorhandler(400)
    @app.errorhandler(401)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(409)
    @app.errorhandler(500)
    def handle_err(e):
        return jsonify({"error": getattr(e, "description", str(e))}), getattr(e, "code", 500)

    @app.route("/api/ping")
    def ping():
        dev_id = get_caller()
        shares = cfg.list_shares(include_received=True)
        accessible = 0
        if dev_id:
            for s in shares:
                p = cfg.get_folder_permissions(dev_id, s["id"])
                if any(p.values()):
                    accessible += 1
        return jsonify({
            "id": cfg.device_id,
            "name": cfg.device_name,
            "os": cfg.os_name,
            "total_folders": len(shares),
            "accessible_folders": accessible,
        })

    @app.route("/api/folders")
    def api_folders():
        dev_id = get_caller()
        if not dev_id:
            abort(401, description="Lipsește identificatorul dispozitivului.")
        shares = cfg.list_shares(include_received=True)
        out = []
        for s in shares:
            perms = cfg.get_folder_permissions(dev_id, s["id"])
            has_any = perms["read"] or perms["transfer"] or perms["write"]
            out.append({
                "id": s["id"],
                "name": s["name"],
                "is_dir": s["is_dir"],
                "size": s["size"] if has_any else "Acces restricționat",
                "system": s["system"],
                "perms": perms,
                "has_access": has_any,
            })
        out.sort(key=lambda x: (not x["has_access"], x["name"].lower()))
        return jsonify({"items": out})

    @app.route("/api/browse/<item_id>")
    def api_browse(item_id):
        dev_id = get_caller()
        check_perm(dev_id, item_id, "read")
        sub = request.args.get("sub", "").strip("/\\")
        item, base, target = _resolve_target(item_id, sub, require_exists=True, require_dir=True)

        entries = []
        try:
            names = os.listdir(target)
        except Exception:
            abort(403, description="Nu se poate citi dosarul.")

        for name in names:
            full = os.path.join(target, name)
            rel = os.path.relpath(full, base).replace("\\", "/")
            if os.path.isdir(full):
                entries.append({"name": name, "rel": rel, "is_dir": True, "size": "Dosar", "bytes": 0})
            elif os.path.isfile(full):
                try:
                    sz = os.path.getsize(full)
                except Exception:
                    sz = 0
                entries.append({
                    "name": name,
                    "rel": rel,
                    "is_dir": False,
                    "size": format_size(sz),
                    "bytes": sz,
                    "mime": mimetypes.guess_type(name)[0] or "application/octet-stream",
                })
        entries.sort(key=lambda e: (not e["is_dir"], e["name"].lower()))
        return jsonify({
            "root_name": item["name"],
            "sub": sub,
            "perms": cfg.get_folder_permissions(dev_id, item_id),
            "entries": entries,
        })

    @app.route("/api/stream/<item_id>")
    def api_stream(item_id):
        dev_id = get_caller()
        check_perm(dev_id, item_id, "read")
        sub = request.args.get("sub", "")
        _item, _base, target = _resolve_target(item_id, sub, require_exists=True)
        if not os.path.isfile(target):
            abort(400, description="Nu este un fișier.")
        mime = mimetypes.guess_type(target)[0] or "application/octet-stream"
        return send_file(target, mimetype=mime, as_attachment=False, conditional=True)

    @app.route("/api/download/<item_id>")
    def api_download(item_id):
        dev_id = get_caller()
        check_perm(dev_id, item_id, "transfer")
        sub = request.args.get("sub", "")
        item, _base, target = _resolve_target(item_id, sub, require_exists=True)
        if os.path.isfile(target):
            return send_file(target, as_attachment=True, download_name=os.path.basename(target), conditional=True)

        mem = io.BytesIO()
        with zipfile.ZipFile(mem, "w", zipfile.ZIP_DEFLATED) as zf:
            for root, _, files in os.walk(target):
                for fn in files:
                    full = os.path.join(root, fn)
                    zf.write(full, os.path.relpath(full, target))
        mem.seek(0)
        zip_name = os.path.basename(target.rstrip(os.sep)) or item["name"]
        return send_file(mem, as_attachment=True, download_name=f"{zip_name}.zip", mimetype="application/zip")

    @app.route("/api/upload", methods=["POST"])
    def api_upload():
        dev_id = get_caller()
        target_id = request.form.get("target_id", "").strip() or cfg.RECEIVED_ID
        check_perm(dev_id, target_id, "write")
        sub = request.form.get("sub", "").strip("/\\")
        _item, _base, dest_dir = _resolve_target(target_id, sub, require_exists=True, require_dir=True)

        if "file" in request.files:
            f = request.files["file"]
            if f.filename:
                dest = unique_path(dest_dir, f.filename)
                f.save(dest)
                return jsonify({"status": "ok", "saved": os.path.basename(dest)})
        return jsonify({"error": "Lipsește fișierul."}), 400

    @app.route("/api/delete/<item_id>", methods=["DELETE"])
    def api_delete(item_id):
        dev_id = get_caller()
        check_perm(dev_id, item_id, "write")
        sub = request.args.get("sub", "")
        _item, _base, target = _resolve_target(item_id, sub, require_exists=True, forbid_root=True)
        try:
            if os.path.isdir(target):
                shutil.rmtree(target)
            else:
                os.remove(target)
        except Exception as e:
            abort(500, description=f"Nu s-a putut șterge: {e}")
        return jsonify({"status": "deleted"})

    @app.route("/api/rename/<item_id>", methods=["POST"])
    def api_rename(item_id):
        dev_id = get_caller()
        check_perm(dev_id, item_id, "write")
        data = request.get_json(silent=True) or {}
        sub = data.get("sub", "")
        new_name = clean_filename(data.get("new_name", ""))
        _item, base, target = _resolve_target(item_id, sub, require_exists=True, forbid_root=True)
        parent = os.path.dirname(target)
        new_path = os.path.abspath(os.path.join(parent, new_name))
        if not _is_within(base, new_path):
            abort(403, description="Nume invalid.")
        if os.path.exists(new_path) and new_path != target:
            abort(409, description="Există deja un element cu acest nume.")
        try:
            os.rename(target, new_path)
        except Exception as e:
            abort(500, description=f"Nu s-a putut redenumi: {e}")
        return jsonify({"status": "renamed", "name": new_name})

    @app.route("/api/mkdir/<item_id>", methods=["POST"])
    def api_mkdir(item_id):
        dev_id = get_caller()
        check_perm(dev_id, item_id, "write")
        data = request.get_json(silent=True) or {}
        sub = data.get("sub", "")
        name = clean_filename(data.get("name", ""))
        _item, base, dest_dir = _resolve_target(item_id, sub, require_exists=True, require_dir=True)
        new_dir = unique_path(dest_dir, name)
        if not _is_within(base, new_dir):
            abort(403, description="Nume invalid.")
        try:
            os.makedirs(new_dir, exist_ok=False)
        except Exception as e:
            abort(500, description=f"Nu s-a putut crea dosarul: {e}")
        return jsonify({"status": "created", "name": os.path.basename(new_dir)})

    def _copy_or_move(mode):
        dev_id = get_caller()
        data = request.get_json(silent=True) or {}
        src_id = data.get("src_id", "")
        src_sub = data.get("src_sub", "")
        dst_id = data.get("dst_id", "")
        dst_sub = data.get("dst_sub", "")

        check_perm(dev_id, src_id, "read")
        if mode == "move":
            check_perm(dev_id, src_id, "write")
        check_perm(dev_id, dst_id, "write")

        _s_item, _s_base, src_path = _resolve_target(src_id, src_sub, require_exists=True, forbid_root=(mode == "move"))
        _d_item, _d_base, dst_dir = _resolve_target(dst_id, dst_sub, require_exists=True, require_dir=True)

        if os.path.isdir(src_path) and _is_within(src_path, dst_dir):
            abort(400, description="Nu poți copia sau muta un dosar în interiorul lui însuși.")

        dest_path = unique_path(dst_dir, os.path.basename(src_path))
        try:
            if mode == "copy":
                if os.path.isdir(src_path):
                    shutil.copytree(src_path, dest_path)
                else:
                    shutil.copy2(src_path, dest_path)
            else:
                shutil.move(src_path, dest_path)
        except Exception as e:
            abort(500, description=f"Operațiunea a eșuat: {e}")
        return jsonify({"status": "ok", "name": os.path.basename(dest_path)})

    @app.route("/api/copy", methods=["POST"])
    def api_copy():
        return _copy_or_move("copy")

    @app.route("/api/move", methods=["POST"])
    def api_move():
        return _copy_or_move("move")

    return app


class ServerThread(threading.Thread):
    def __init__(self, app, port=5000):
        super().__init__(daemon=True)
        from werkzeug.serving import make_server
        self.server = make_server("0.0.0.0", port, app, threaded=True)
        self.ctx = app.app_context()
        self.ctx.push()

    def run(self):
        self.server.serve_forever()

    def shutdown(self):
        self.server.shutdown()
