import os
import socket  # socket is a low-level networking interface that allows us to send messages accross networks.
import json
from threading import (
    Thread,
    Lock,
)  # the thread package allows us to run a function in a saparate thead of control.


class Server:
    # constructor:
    def __init__(self, HOST, PORT):
        self.socket = socket.socket(
            socket.AF_INET, socket.SOCK_STREAM
        )  # creates a tcp socket over ipv4.
        self.socket.bind((HOST, PORT))  # bind the host and the port.
        self.socket.listen(
            5
        )  # make the server start listening for connections, at most 5 connections.

        self.messages = []
        self.messages_lock = Lock()

        print(f"Server listening on {HOST}:{PORT}")

    def listen(self):
        while True:
            client_socket, address = self.socket.accept()
            print(f"Connection from: {address}")
            Thread(target=self.handle_client, args=(client_socket,)).start()

    def handle_client(self, client_socket):
        request_stream = client_socket.makefile("rb")
        request_line = request_stream.readline().decode("iso-8859-1").rstrip("\r\n")

        if not request_line:
            client_socket.close()
            return

        # Handles malformed HTTP request lines.
        try:
            method, path, http_version = request_line.split()
        except ValueError:
            self.send_response(client_socket, 400, {"error": "Bad Request"})
            client_socket.close()
            return

        headers = {}

        while True:
            header_line = request_stream.readline()
            if header_line in (b"\r\n", b"\n", b""):
                break

            # Handles malformed HTTP headers.
            try:
                header_line = header_line.decode("iso-8859-1").strip()

                if ":" not in header_line:
                    raise ValueError

                header_name, header_value = header_line.split(":", 1)
                headers[header_name.strip().lower()] = header_value.strip()

            except ValueError:
                self.send_response(client_socket, 400, {"error": "Bad Request"})
                client_socket.close()
                return

        data = {}

        # Handles invalid Content-Length, incomplete or invalid body data, and invalid JSON.
        try:
            content_length = int(headers.get("content-length", 0))

            if content_length < 0:
                raise ValueError

            body = request_stream.read(content_length)

            if len(body) != content_length:
                raise ValueError

            body = body.decode()

            data = json.loads(body) if body else {}
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError):
            self.send_response(client_socket, 400, {"error": "Bad Request"})
            client_socket.close()
            return

        routes = {
            ("GET", "/messages"): self.get_messages,
            ("POST", "/messages"): self.post_message,
            ("OPTIONS", "/messages"): self.options,
        }

        handler = routes.get((method, path))

        if handler:
            try:
                response_data = handler(data)
                status_code = 201 if method == "POST" else 200

            except (ValueError, KeyError):
                response_data = {"error": "Bad Request"}
                status_code = 400
        else:
            response_data = {"error": "Not Found"}
            status_code = 404

        self.send_response(client_socket, status_code, response_data)
        client_socket.close()

        print(f"Method: {method}")
        print(f"Path: {path}")
        print(f"HTTP Version: {http_version}")
        print(f"Headers: {headers}")

    def get_messages(self, data):
        with self.messages_lock:
            messages = self.messages.copy()
        return {"messages": messages}

    def post_message(self, data):
        if not isinstance(data, dict) or "username" not in data or "text" not in data:
            raise ValueError("Missing username or text")

        username = data["username"]
        message = data["text"]

        with self.messages_lock:
            self.messages.append({"username": username, "text": message})

        return {"status": "sent"}

    def send_response(self, client_socket, status_code, data):
        response_body = json.dumps(data).encode()

        status_messages = {
            200: "OK",
            201: "Created",
            404: "Not Found",
            400: "Bad Request",
        }
        status_text = status_messages[status_code]

        response_headers = (
            f"HTTP/1.1 {status_code} {status_text}\r\n"
            f"Content-Type: application/json\r\n"
            f"Content-Length: {len(response_body)}\r\n"
            f"Connection: close\r\n"
            f"Access-Control-Allow-Origin: *\r\n"
            f"Access-Control-Allow-Methods: GET, POST, OPTIONS\r\n"
            f"Access-Control-Allow-Headers: Content-Type\r\n"
            f"\r\n"
        )

        response = response_headers.encode("iso-8859-1") + response_body

        client_socket.sendall(response)

    def options(self, data):
        return {}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    server = Server("0.0.0.0", port)
    server.listen()
