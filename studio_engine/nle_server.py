"""
nle_server.py - Lightweight local NLE Control Center server (http://localhost:3101)
serving studio_ui/index.html, edit_plan.json, qa_report.json, and MP4 previews.
"""
from __future__ import annotations

import json
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

STUDIO = Path(__file__).resolve().parent.parent
UI_HTML = STUDIO / "studio_ui" / "index.html"
OUT_DIR = STUDIO / "out"
EDIT_PLAN = STUDIO / "src" / "projects" / "pillow_height" / "edit_plan.json"
QA_REPORT = OUT_DIR / "qa_report.json"


class NleHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload: object, code: int = 200) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _serve_file_range(self, path: Path, mime: str) -> None:
        if not path.exists():
            self.send_error(404)
            return
        size = path.stat().st_size
        range_hdr = self.headers.get("Range")
        if range_hdr and range_hdr.startswith("bytes="):
            start_s, end_s = range_hdr.replace("bytes=", "").split("-", 1)
            start = int(start_s) if start_s else 0
            end = int(end_s) if end_s else size - 1
            end = min(end, size - 1)
            length = end - start + 1
            self.send_response(206)
            self.send_header("Content-Type", mime)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            self.send_header("Content-Length", str(length))
            self.end_headers()
            with open(path, "rb") as f:
                f.seek(start)
                self.wfile.write(f.read(length))
            return

        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._serve_file_range(UI_HTML, "text/html; charset=utf-8")
        elif parsed.path == "/api/edit-plan":
            self._serve_file_range(EDIT_PLAN, "application/json")
        elif parsed.path == "/api/qa-report":
            if QA_REPORT.exists():
                self._serve_file_range(QA_REPORT, "application/json")
            else:
                self._send_json({"passed": False, "metrics": {}})
        elif parsed.path.startswith("/media/"):
            name = Path(parsed.path.replace("/media/", "", 1)).name
            self._serve_file_range(OUT_DIR / name, "video/mp4")
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/run-qa":
            proc = subprocess.run(
                [sys.executable, str(STUDIO / "studio_engine" / "qa_reel.py"), str(OUT_DIR / "pillow_height_reel_v3.mp4")],
                text=True,
                capture_output=True,
            )
            data = json.loads(QA_REPORT.read_text(encoding="utf-8")) if QA_REPORT.exists() else {"stderr": proc.stderr}
            self._send_json(data)
        elif parsed.path == "/api/apply-lut":
            qs = parse_qs(parsed.query)
            lut = qs.get("lut", ["warm_editorial"])[0]
            base_mp4 = OUT_DIR / "pillow_height_reel_v3_raw.mp4"
            if not base_mp4.exists():
                base_mp4 = OUT_DIR / "pillow_height_reel_v3.mp4"
            out_mp4 = OUT_DIR / f"pillow_height_reel_{lut}.mp4"
            subprocess.run(
                [sys.executable, str(STUDIO / "studio_engine" / "post_master.py"), str(base_mp4), str(out_mp4), "--lut", lut],
                check=True,
            )
            self._send_json({"ok": True, "lut": lut, "mediaUrl": f"/media/{out_mp4.name}"})
        else:
            self.send_error(404)

    def log_message(self, format: str, *args: object) -> None:
        return


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", 3101), NleHandler)
    print("AI Video Studio NLE Control Center listening on http://127.0.0.1:3101", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
