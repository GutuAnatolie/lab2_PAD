import http.server
import socketserver
import requests
import threading
import json
import time

# --- Configurații ---
PROXY_PORT = 8080
DW_SERVERS = ["http://localhost:8081", "http://localhost:8082"]

# cache: path -> {"ts": float, "content": bytes, "status": int, "content_type": str}
cache = {}
lock = threading.Lock()
current_server = 0  # pentru Round-Robin

# --- Statistici ---
stats = {
    "total_requests": 0,
    "cache_hits": 0,
    "server_usage": {server: 0 for server in DW_SERVERS},
    "cache_size": 0,
    "last_reset": time.strftime("%Y-%m-%d %H:%M:%S")
}


class ProxyHandler(http.server.BaseHTTPRequestHandler):

    def do_GET(self):
        global current_server
        stats["total_requests"] += 1

        # endpoint special pentru statistici
        if self.path == "/stats":
            stats["cache_size"] = len(cache)
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            # Returnim o copie pentru a evita race conditions în afara lock-ului
            self.wfile.write(json.dumps(stats, indent=2).encode("utf-8"))
            return

        # verificăm cache-ul
        cached = cache.get(self.path)
        if cached:
            print(f"[CACHE HIT] {self.path}")
            stats["cache_hits"] += 1
            # trimitem status și content-type din cache
            self.send_response(cached["status"])
            if cached.get("content_type"):
                self.send_header("Content-type", cached["content_type"])
            self.end_headers()
            self.wfile.write(cached["content"])
            return

        # Round-Robin load balancing
        with lock:
            target_server = DW_SERVERS[current_server]
            current_server = (current_server + 1) % len(DW_SERVERS)
            stats["server_usage"][target_server] += 1

        url = f"{target_server}{self.path}"
        print(f"[FORWARD-GET] {self.path} → {url}")

        try:
            response = requests.get(url, timeout=5)
            # transmite răspuns clientului
            self.send_response(response.status_code)
            # copie header Content-Type dacă există
            content_type = response.headers.get("Content-Type")
            if content_type:
                self.send_header("Content-type", content_type)
            self.end_headers()
            body = response.content or b""
            self.wfile.write(body)

            # stocăm în cache doar dacă 200 OK
            if response.status_code == 200:
                cache[self.path] = {
                    "ts": time.time(),
                    "content": body,
                    "status": response.status_code,
                    "content_type": content_type
                }
        except Exception as e:
            print(f"[EROARE GET] {e}")
            self.send_response(502)
            self.end_headers()
            self.wfile.write(b"Eroare la comunicarea cu DW")

    def do_PUT(self):
        stats["total_requests"] += 1
        self.forward_write("PUT")

    def do_POST(self):
        stats["total_requests"] += 1
        self.forward_write("POST")

    def forward_write(self, method):
        """Trimite cererea către toate serverele DW (broadcast) și golește cache-ul"""
        length = int(self.headers.get('Content-Length', 0))
        data = self.rfile.read(length) if length > 0 else None

        print(f"[{method}-BROADCAST] {self.path} → toate serverele DW")
        for server in DW_SERVERS:
            try:
                url = f"{server}{self.path}"
                # forwards headers and body (simple)
                requests.request(method, url, data=data, timeout=5)
                stats["server_usage"][server] += 1
            except Exception as e:
                print(f"[EROARE {method}] la {server}: {e}")

        # golim cache-ul după modificări
        cache.clear()

        # trimitem răspuns standard către client
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Operatie finalizata pe toate serverele DW")

    def log_message(self, format, *args):
        # Suprimăm log-urile implicite din consola BaseHTTPRequestHandler
        return


def run_proxy():
    with socketserver.ThreadingTCPServer(("", PROXY_PORT), ProxyHandler) as httpd:
        print(f"Proxy-ul rulează pe portul {PROXY_PORT}")
        print(f"Servere DW conectate: {', '.join(DW_SERVERS)}")
        httpd.serve_forever()


if __name__ == "__main__":
    run_proxy()
