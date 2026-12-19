import json
import ipaddress
import socket
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

PORTS = [22, 53, 80, 443, 8000, 8080]

class BLEHHandler(SimpleHTTPRequestHandler):
    def send_cors(self):
        self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1:8765")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_cors()
        self.end_headers()

    def do_POST(self):
        if self.path != "/api/scan":
            self.send_error(404)
            return

        try:
            length = int(self.headers.get("Content-Length", 0))
            data = json.loads(self.rfile.read(length))
            ip = ipaddress.ip_address(str(data.get("target", "")).strip())

            if not (ip.is_private or ip.is_loopback):
                raise ValueError("Only private or loopback IPs are allowed.")

            try:
                hostname = socket.gethostbyaddr(str(ip))[0]
            except socket.herror:
                hostname = str(ip)

            lines = [
                "BLEH CYBER AI SECURITY REPORT",
                "Target: " + str(ip),
                "Hostname: " + hostname,
                "",
                "TCP PORT SCAN"
            ]

            for port in PORTS:
                sock = socket.socket()
                sock.settimeout(0.6)
                result = sock.connect_ex((str(ip), port))
                sock.close()
                lines.append(f"Port {port}: {'OPEN' if result == 0 else 'CLOSED'}")

            report = "\n".join(lines)
            with open("bleh_report.txt", "w") as f:
                f.write(report + "\n")

            result = {"success": True, "report": report}

        except Exception as error:
            result = {"success": False, "error": str(error)}

        body = json.dumps(result).encode()
        self.send_response(200)
        self.send_cors()
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

server = ThreadingHTTPServer(("127.0.0.1", 8766), BLEHHandler)
print("BLEH CYBER AI backend running on port 8766")
server.serve_forever()
