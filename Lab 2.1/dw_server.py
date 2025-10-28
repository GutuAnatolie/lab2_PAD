from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
import urllib.parse
import json
import threading
import xml.etree.ElementTree as ET


# ==========================
# THREAD-SAFE STORAGE
# ==========================
data_lock = threading.Lock()
employees = {
    1: {"id": 1, "name": "Ion Popescu", "position": "Developer"},
    2: {"id": 2, "name": "Ana Ionescu", "position": "Tester"}
}


# ==========================
# HELPER FUNCTIONS
# ==========================
def to_json(data):
    return json.dumps(data, indent=2)


def to_xml(data):
    root = ET.Element("employees" if isinstance(data, list) else "employee")

    if isinstance(data, list):
        for item in data:
            emp = ET.SubElement(root, "employee")
            for key, val in item.items():
                ET.SubElement(emp, key).text = str(val)
    else:
        for key, val in data.items():
            ET.SubElement(root, key).text = str(val)

    return ET.tostring(root, encoding="utf-8", method="xml").decode()


def respond(handler, content, content_type="application/json", status=200):
    handler.send_response(status)
    handler.send_header("Content-type", content_type)
    handler.end_headers()
    handler.wfile.write(content.encode("utf-8"))


# ==========================
# CONTROLLER (Handler)
# ==========================
class DWRequestHandler(BaseHTTPRequestHandler):

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        params = urllib.parse.parse_qs(parsed.query)
        format_type = params.get("format", ["json"])[0].lower()

        if path.startswith("/employees"):
            offset = int(params.get("offset", [0])[0])
            limit = int(params.get("limit", [len(employees)])[0])

            with data_lock:
                emps_list = list(employees.values())[offset:offset + limit]

            if format_type == "xml":
                content = to_xml(emps_list)
                respond(self, content, "application/xml")
            else:
                content = to_json(emps_list)
                respond(self, content)

        elif path.startswith("/employee"):
            emp_id = int(params.get("id", [0])[0])
            with data_lock:
                emp = employees.get(emp_id)

            if emp:
                if format_type == "xml":
                    content = to_xml(emp)
                    respond(self, content, "application/xml")
                else:
                    content = to_json(emp)
                    respond(self, content)
            else:
                respond(self, json.dumps({"error": "Employee not found"}), status=404)

        else:
            respond(self, json.dumps({"error": "Invalid endpoint"}), status=404)

    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/employee"):
            params = urllib.parse.parse_qs(parsed.query)
            emp_id = int(params.get("id", [0])[0])
            name = params.get("name", ["Unknown"])[0]
            position = params.get("position", ["Unknown"])[0]

            with data_lock:
                employees[emp_id] = {"id": emp_id, "name": name, "position": position}

            respond(self, json.dumps({"status": "Employee added/updated"}))
        else:
            respond(self, json.dumps({"error": "Invalid PUT path"}), status=404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path.startswith("/employee"):
            length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(length)
            data = json.loads(body)

            emp_id = int(data.get("id", 0))
            with data_lock:
                if emp_id in employees:
                    employees[emp_id].update(data)
                    respond(self, json.dumps({"status": "Employee modified"}))
                else:
                    respond(self, json.dumps({"error": "Employee not found"}), status=404)
        else:
            respond(self, json.dumps({"error": "Invalid POST path"}), status=404)


# ==========================
# SERVER CONFIGURATION
# ==========================
class ThreadedHTTPServer(ThreadingMixIn, HTTPServer):
    """Handle requests in separate threads."""


def run_server(host="localhost", port=8080):
    print(f"Starting DW Server on {host}:{port} ...")
    server = ThreadedHTTPServer((host, port), DWRequestHandler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()


if __name__ == "__main__":
    run_server()
