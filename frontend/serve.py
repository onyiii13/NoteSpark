import argparse
import os
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


class RangeRequestHandler(SimpleHTTPRequestHandler):
    range_pattern = re.compile(r"bytes=(\d*)-(\d*)$")

    def do_GET(self):
        self._serve_request(send_body=True)

    def do_HEAD(self):
        self._serve_request(send_body=False)

    def _serve_request(self, send_body):
        range_header = self.headers.get("Range")
        if range_header is None:
            if send_body:
                super().do_GET()
            else:
                super().do_HEAD()
            return

        path = self.translate_path(self.path)
        if os.path.isdir(path) or not os.path.isfile(path):
            if send_body:
                super().do_GET()
            else:
                super().do_HEAD()
            return

        size = os.path.getsize(path)
        match = self.range_pattern.fullmatch(range_header.strip())
        if match is None:
            self._send_range_error(size)
            return

        start_text, end_text = match.groups()
        if not start_text and not end_text:
            self._send_range_error(size)
            return

        if start_text:
            start = int(start_text)
            end = int(end_text) if end_text else size - 1
            if start >= size or end < start:
                self._send_range_error(size)
                return
            end = min(end, size - 1)
        else:
            suffix_length = int(end_text)
            if size == 0 or suffix_length == 0:
                self._send_range_error(size)
                return
            start = max(0, size - suffix_length)
            end = size - 1

        content_length = end - start + 1
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(path))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(content_length))
        self.send_header("Last-Modified", self.date_time_string(os.path.getmtime(path)))
        self.end_headers()

        if send_body:
            with open(path, "rb") as video_file:
                video_file.seek(start)
                remaining = content_length
                while remaining:
                    chunk = video_file.read(min(64 * 1024, remaining))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    remaining -= len(chunk)

    def _send_range_error(self, size):
        self.send_response(416)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Range", f"bytes */{size}")
        self.send_header("Content-Length", "0")
        self.end_headers()


def main():
    parser = argparse.ArgumentParser(description="Serve the NoteSpark frontend with video range support.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Port to listen on (default: 8765)")
    args = parser.parse_args()

    handler = partial(RangeRequestHandler, directory=os.path.dirname(os.path.abspath(__file__)))
    server = ThreadingHTTPServer((args.host, args.port), handler)
    print(f"Serving frontend at http://{args.host}:{args.port}/", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
