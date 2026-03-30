#!/usr/bin/env python3
"""
Jarvis CRE — Demo Launcher
--------------------------
* Stores your API key in .jarvis_key (never in the HTML)
* Proxies all Anthropic API calls server-side — no CORS issues
* Opens the app in your browser automatically

Usage:
  First time:  python3 launch_jarvis.py   (prompts for key, saves it)
  After that:  python3 launch_jarvis.py   (key remembered, opens instantly)

Requirements: Python 3.7+  (no pip installs needed — uses stdlib only)
"""

import os, sys, json, threading, webbrowser, time
import http.server, urllib.parse, urllib.request, urllib.error
from pathlib import Path

PORT     = 8742
ENV_FILE = Path(__file__).parent / ".jarvis_key"
HTML_FILE= Path(__file__).parent / "jarvis-lake-county-cre.html"
ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"

GRN="\033[92m"; YLW="\033[93m"; RED="\033[91m"
DIM="\033[2m";  RST="\033[0m";  BLD="\033[1m"

# ── Key storage ────────────────────────────────────────────────────────────────

def load_key():
    if ENV_FILE.exists():
        k = ENV_FILE.read_text().strip()
        if k.startswith("sk-ant-"):
            return k
    return None

def save_key(key):
    ENV_FILE.write_text(key)
    try: os.chmod(ENV_FILE, 0o600)
    except Exception: pass

def prompt_for_key():
    print(f"\n{BLD}Jarvis CRE — First-time setup{RST}")
    print(f"{DIM}Key saved to .jarvis_key — readable only by you{RST}\n")
    key = input("Paste your Anthropic API key (sk-ant-...): ").strip()
    if not key.startswith("sk-ant-"):
        print(f"{RED}That doesn't look like a valid key. Check and try again.{RST}")
        sys.exit(1)
    save_key(key)
    print(f"{GRN}Key saved. You won't be asked again.{RST}")
    return key

# ── HTML builder — strips key-entry screen, points fetch at local proxy ───────

def build_html(api_key):
    html = HTML_FILE.read_text(encoding="utf-8")

    # 1. Auto-boot: hide key screen, show app, set date, call boot()
    boot_script = """
<script>
window.addEventListener('DOMContentLoaded', function() {
  var ks = document.getElementById('key-screen');
  if (ks) ks.style.display = 'none';
  var ap = document.getElementById('app');
  if (ap) ap.style.display = 'grid';
  var tb = document.getElementById('tb-date');
  if (tb) tb.textContent = new Date().toLocaleDateString('en-US',
    {weekday:'short',month:'short',day:'numeric',year:'numeric'});
  if (typeof boot === 'function') boot();
});
</script>
"""
    html = html.replace("</head>", boot_script + "</head>")

    # 2. Point all Anthropic API calls at our local proxy instead
    #    The HTML uses fetch('https://api.anthropic.com/v1/messages', ...)
    #    We redirect that to http://localhost:PORT/api — handled below.
    #    Also strip the x-api-key and anthropic-dangerous-direct-browser-calls
    #    headers from the fetch call since the proxy adds them server-side.
    html = html.replace(
        "let APIKEY='';",
        "let APIKEY='proxied';"   # non-empty sentinel so launch() check passes
    )

    # Redirect the fetch target to our proxy
    html = html.replace(
        "'https://api.anthropic.com/v1/messages'",
        "'/api'"
    )
    html = html.replace(
        '"https://api.anthropic.com/v1/messages"',
        '"/api"'
    )

    # Remove the browser-only headers (proxy adds them server-side)
    html = html.replace(
        "'anthropic-dangerous-direct-browser-calls': 'true',", ""
    ).replace(
        '"anthropic-dangerous-direct-browser-calls": "true",', ""
    ).replace(
        "'x-api-key': APIKEY,", ""
    ).replace(
        '"x-api-key": APIKEY,', ""
    )

    return html

# ── HTTP handler ───────────────────────────────────────────────────────────────

class JarvisHandler(http.server.BaseHTTPRequestHandler):
    api_key = ""

    # ── GET / → serve the app ──────────────────────────────────────────────────
    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ("/", "/index.html"):
            try:
                data = build_html(self.api_key).encode("utf-8")
                self._respond(200, "text/html; charset=utf-8", data,
                              extra=[("Cache-Control","no-store")])
            except FileNotFoundError:
                self.send_error(404, f"jarvis-lake-county-cre.html not found")
        else:
            self.send_error(404, "Not found")

    # ── POST /api → proxy to Anthropic ────────────────────────────────────────
    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        if path != "/api":
            self.send_error(404, "Not found")
            return

        length  = int(self.headers.get("Content-Length", 0))
        payload = self.rfile.read(length)

        req = urllib.request.Request(
            ANTHROPIC_URL,
            data    = payload,
            method  = "POST",
            headers = {
                "Content-Type"    : "application/json",
                "x-api-key"       : self.api_key,
                "anthropic-version": "2023-06-01",
            }
        )

        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                body = resp.read()
                self._respond(resp.status,
                              resp.headers.get("Content-Type","application/json"),
                              body)
        except urllib.error.HTTPError as e:
            body = e.read()
            self._respond(e.code,
                          e.headers.get("Content-Type","application/json"),
                          body)
        except Exception as e:
            err = json.dumps({"error":{"message": str(e)}}).encode()
            self._respond(500, "application/json", err)

    # ── OPTIONS → CORS preflight (browser sends this before POST) ─────────────
    def do_OPTIONS(self):
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def _cors_headers(self):
        self.send_header("Access-Control-Allow-Origin",  "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers",
                         "Content-Type, x-api-key, anthropic-version")

    def _respond(self, code, ctype, body, extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self._cors_headers()
        for k, v in (extra or []):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        # Show proxied API calls in terminal so you can see activity
        msg = fmt % args
        if "POST" in msg and "/api" in msg:
            status = args[1] if len(args) > 1 else "?"
            color  = GRN if str(status).startswith("2") else RED
            print(f"  {color}Jarvis API call → {status}{RST}")
        # Suppress GET / noise

# ── Main ───────────────────────────────────────────────────────────────────────

def open_browser():
    time.sleep(0.7)
    webbrowser.open(f"http://localhost:{PORT}")

def main():
    print(f"\n{BLD}{'─'*52}{RST}")
    print(f"{BLD}  Jarvis CRE Intelligence — Demo Launcher{RST}")
    print(f"{BLD}{'─'*52}{RST}\n")

    if not HTML_FILE.exists():
        print(f"{RED}Error: jarvis-lake-county-cre.html not found in:{RST}")
        print(f"  {HTML_FILE.parent}\n")
        sys.exit(1)

    api_key = load_key()
    if api_key:
        masked = api_key[:12] + "..." + api_key[-4:]
        print(f"{GRN}API key loaded:{RST} {masked}")
        print(f"{DIM}Delete .jarvis_key to reset{RST}\n")
    else:
        api_key = prompt_for_key()
        print()

    JarvisHandler.api_key = api_key

    server = http.server.HTTPServer(("localhost", PORT), JarvisHandler)
    print(f"{GRN}Server:{RST}  http://localhost:{PORT}")
    print(f"{GRN}Proxy:{RST}   All AI calls routed server-side — no CORS issues")
    print(f"{YLW}Opening Jarvis in your browser...{RST}")
    print(f"\n{DIM}Ctrl+C to stop.{RST}\n")

    threading.Thread(target=open_browser, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print(f"\n{DIM}Server stopped.{RST}\n")
        server.server_close()

if __name__ == "__main__":
    main()
