import json
import time
import socket
import threading

DISCOVERY_PORT = 50505
BEACON_INTERVAL = 2.0
PEER_TIMEOUT = 8.0


def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


class NetworkDiscovery:
    """Descopera automat dispozitivele din reteaua locala folosind UDP Broadcast."""

    def __init__(self, device_id, get_name_fn, os_name, api_port, on_peer_found=None):
        self.device_id = device_id
        self.get_name_fn = get_name_fn
        self.os_name = os_name
        self.api_port = api_port
        self.on_peer_found = on_peer_found

        self.peers = {}  # device_id -> dict
        self.lock = threading.Lock()
        self.running = False
        self._recv_thread = None
        self._send_thread = None
        self._sock = None

    def start(self):
        if self.running:
            return
        self.running = True
        self._recv_thread = threading.Thread(target=self._listen_loop, daemon=True)
        self._send_thread = threading.Thread(target=self._broadcast_loop, daemon=True)
        self._recv_thread.start()
        self._send_thread.start()

    def stop(self):
        self.running = False
        if self._sock:
            try:
                self._sock.close()
            except Exception:
                pass
            self._sock = None

    def _build_beacon(self, msg_type="HELLO"):
        payload = {
            "app": "TransferLocalLAN",
            "version": 3,
            "type": msg_type,
            "id": self.device_id,
            "name": self.get_name_fn(),
            "os": self.os_name,
            "port": self.api_port,
        }
        return json.dumps(payload).encode("utf-8")

    def send_scan(self):
        self._send_packet(self._build_beacon("SCAN"))

    def _send_packet(self, data, addr=("255.255.255.255", DISCOVERY_PORT)):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            s.settimeout(1.0)
            s.sendto(data, addr)
            s.close()
        except Exception:
            pass

    def _broadcast_loop(self):
        while self.running:
            self._send_packet(self._build_beacon("HELLO"))
            time.sleep(BEACON_INTERVAL)

    def _listen_loop(self):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            except Exception:
                pass
            sock.bind(("", DISCOVERY_PORT))
            sock.settimeout(1.0)
            self._sock = sock
        except Exception:
            return

        while self.running:
            try:
                data, (ip, _port) = sock.recvfrom(4096)
            except socket.timeout:
                continue
            except Exception:
                break

            try:
                msg = json.loads(data.decode("utf-8"))
            except Exception:
                continue

            if msg.get("app") != "TransferLocalLAN":
                continue

            peer_id = msg.get("id")
            if not peer_id or peer_id == self.device_id:
                continue

            peer_info = {
                "id": peer_id,
                "name": str(msg.get("name", "Dispozitiv")),
                "os": str(msg.get("os", "Necunoscut")),
                "ip": ip,
                "port": int(msg.get("port", 5000)),
                "last_seen": time.time(),
            }

            with self.lock:
                self.peers[peer_id] = peer_info

            if self.on_peer_found:
                try:
                    self.on_peer_found(peer_info)
                except Exception:
                    pass

            if msg.get("type") == "SCAN":
                self._send_packet(self._build_beacon("HELLO"), (ip, DISCOVERY_PORT))

    def get_online_map(self):
        now = time.time()
        with self.lock:
            return {
                pid: dict(p)
                for pid, p in self.peers.items()
                if now - p["last_seen"] <= PEER_TIMEOUT
            }
