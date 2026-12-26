"""A small MCP server with one tool, fetch, that reads one public web page as text.

Only the Python standard library. It refuses any address that is not on the public internet, on every redirect too, so
an agent cannot use it to reach your own network. It reads at most 2 MB and returns at most 40,000 characters.
"""
import html.parser
import http.client
import http.server
import ipaddress
import json
import socket
import ssl
import urllib.parse

NAME = "web"
MAX_BYTES = 2_000_000
MAX_TEXT = 40_000
MAX_REDIRECTS = 5
TOOL = {
    "name": "fetch",
    "description": "Fetches one public web page over HTTP or HTTPS and returns its text.",
    "inputSchema": {"type": "object", "properties": {"url": {"type": "string", "description": "The page's address"}},
                    "required": ["url"], "additionalProperties": False},
}


class Text(html.parser.HTMLParser):
    """The readable text of a page, without its scripts and styles."""
    HIDDEN = {"script", "style", "noscript", "template", "svg"}
    BREAKS = {"p", "br", "div", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "section", "article"}

    def __init__(self):
        super().__init__()
        self.parts, self.hidden = [], 0

    def handle_starttag(self, tag, attributes):
        self.hidden += tag in self.HIDDEN
        if tag in self.BREAKS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.HIDDEN and self.hidden:
            self.hidden -= 1

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)

    def text(self):
        lines = (" ".join(line.split()) for line in "".join(self.parts).splitlines())
        return "\n".join(line for line in lines if line)


def public_address(host, port):
    """The first address of the host, when every one of them is public. IPv4 only: some IPv6 forms hide a private one."""
    found = [entry[4][0] for entry in socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)]
    for address in map(ipaddress.ip_address, found):
        if not address.is_global or address.is_multicast:
            raise ValueError(f"{host} is not on the public internet")
    return found[0]


def get(url):
    parts = urllib.parse.urlsplit(url)
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username:
        raise ValueError("only a plain http or https address is allowed")
    secure = parts.scheme == "https"
    port = parts.port or (443 if secure else 80)
    # Connects to the very address that was checked, so a second name lookup cannot give another one.
    link = socket.create_connection((public_address(parts.hostname, port), port), timeout=15)
    if secure:
        link = ssl.create_default_context().wrap_socket(link, server_hostname=parts.hostname)
    connection = http.client.HTTPConnection(parts.hostname, port, timeout=15)
    connection.sock = link
    path = urllib.parse.quote(parts.path or "/", safe="/%:@!$&'()*+,;=~-._") + ("?" + parts.query if parts.query else "")
    host = parts.hostname if parts.port is None else f"{parts.hostname}:{port}"
    try:
        connection.request("GET", path, headers={"Host": host, "User-Agent": "agent-run-example/1.0",
                                                 "Accept": "text/html, text/plain, application/json",
                                                 "Accept-Encoding": "identity", "Connection": "close"})
        response = connection.getresponse()
        return response.status, response.headers, response.read(MAX_BYTES)
    finally:
        connection.close()


def run(arguments):
    url = arguments["url"]
    for _ in range(MAX_REDIRECTS + 1):
        status, headers, body = get(url)
        if status in (301, 302, 303, 307, 308) and headers.get("Location"):
            url = urllib.parse.urljoin(url, headers["Location"])
            continue
        if status != 200:
            raise ValueError(f"{url} answered {status}")
        page = body.decode(headers.get_content_charset() or "utf-8", errors="replace")
        if headers.get_content_type() == "text/html":
            reader = Text()
            reader.feed(page)
            page = reader.text()
        return f"{url}\n\n{page[:MAX_TEXT]}"
    raise ValueError("too many redirects")


def reply(message):
    """One JSON-RPC message of the Model Context Protocol; None for a notification."""
    method, params = message.get("method"), message.get("params") or {}
    if "id" not in message:
        return None
    if method == "initialize":
        result = {"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                  "serverInfo": {"name": NAME, "version": "1.0.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call" and params.get("name") == TOOL["name"]:
        try:
            text, failed = run(params.get("arguments") or {}), False
        except Exception as problem:  # the agent reads the reason and may try again
            text, failed = f"{type(problem).__name__}: {problem}", True
        result = {"content": [{"type": "text", "text": text}], "isError": failed}
    else:
        return {"jsonrpc": "2.0", "id": message["id"], "error": {"code": -32601, "message": "not supported"}}
    return {"jsonrpc": "2.0", "id": message["id"], "result": result}


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_POST(self):
        size = int(self.headers.get("Content-Length") or 0)
        if size > 1_000_000:
            return self.send(413)
        try:
            answer = reply(json.loads(self.rfile.read(size)))
        except (ValueError, AttributeError):
            return self.send(400)
        return self.send(202) if answer is None else self.send(200, json.dumps(answer).encode())

    def do_GET(self):
        self.send(405)

    def do_DELETE(self):
        self.send(405)

    def send(self, status, body=b""):
        self.send_response(status)
        if body:
            self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *arguments):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
