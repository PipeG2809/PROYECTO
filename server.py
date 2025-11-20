import argparse
from urllib.parse import urlparse, parse_qs
from http.server import BaseHTTPRequestHandler, HTTPServer
from json import dumps
import users


# ============================
# SERVIDOR
# ============================

class Server(HTTPServer):
    def __init__(self, address, request_handler):
        super().__init__(address, request_handler)


class RequestHandler(BaseHTTPRequestHandler):

    def __init__(self, request, client_address, server_class):
        self.server_class = server_class
        super().__init__(request, client_address, server_class)

    # -----------------------------------
    # GET
    # -----------------------------------
    def do_GET(self):
        resource = urlparse(self.path).path
        query = parse_qs(urlparse(self.path).query)

        body = {}
        length_header = self.headers.get('Content-Length')
        if length_header:
            try:
                content_len = int(length_header)
                if content_len > 0:
                    post_body = self.rfile.read(content_len)
                    body = parse_qs(post_body.decode(), strict_parsing=False)
            except Exception:
                body = {}

        params = {k: v[0] for k, v in {**body, **query}.items()}

        if resource == "/listdoctors":
            user_id = params.get("id", "")
            response = dumps(users.doctorsList(user_id))

        else:
            response = dumps({"status": "error", "message": "GET endpoint not found"})

        self._send_response(response)

    # -----------------------------------
    # PUT
    # -----------------------------------
    def do_PUT(self):
        resource = urlparse(self.path).path
        print("PUT:", resource)

        content_len = int(self.headers.get("Content-Length"))
        post_body = self.rfile.read(content_len)
        params = parse_qs(post_body.decode(), strict_parsing=True)

        match resource:

            case "/login":
                response = users.openSession(
                    params["id"][0],
                    params["password"][0],
                    params["ip"][0],
                )

            case "/logout":
                response = users.closeSession(params["id"][0])

            case _:
                response = dumps({"status": "error", "message": "PUT endpoint not found"})

        self._send_response(response)

    # -----------------------------------
    # POST
    # -----------------------------------
    def do_POST(self):
        resource = urlparse(self.path).path
        print("POST:", resource)

        content_len = int(self.headers.get("Content-Length"))
        post_body = self.rfile.read(content_len)
        params = parse_qs(post_body.decode(), strict_parsing=True)

        match resource:

            case "/register":
                response = users.registerUser(
                    params["name"][0],
                    params["id"][0],
                    params["role"][0],
                    params["password"][0]
                )

            case "/addappointment":
                response = users.addAppointment(
                    params["id"][0],
                    params["doctorid"][0],
                    params["date"][0],
                    params["time"][0]
                )

            case _:
                response = dumps({"status": "error", "message": "POST endpoint not found"})

        self._send_response(response)

    # -----------------------------------
    # ENVÍA LA RESPUESTA AL CLIENTE
    # -----------------------------------
    def _send_response(self, response):
        try:
            if not isinstance(response, str):
                response = dumps(response)
        except:
            response = dumps({"status": "error", "message": "Invalid response"})

        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response.encode("utf8"))
        self.wfile.flush()


# ============================
# INICIAR SERVIDOR
# ============================

def start_server(addr, port, server_class=Server, handler_class=RequestHandler):
    server_address = (addr, port)
    http_server = server_class(server_address, handler_class)
    print(f"🚀 Starting server on {addr}:{port}")
    http_server.serve_forever()


def main():
    parser = argparse.ArgumentParser(description="Simple HTTP server")

    parser.add_argument("-l", "--listen", default="0.0.0.0")
    parser.add_argument(
        "-p",
        "--port",
        type=int,
        default=8000,  # 🔥 PUERTO CORREGIDO
        help="Server port",
    )

    args = parser.parse_args()
    start_server(args.listen, args.port)


if __name__ == "__main__":
    main()
