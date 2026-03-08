"""
Quick script to get Shopify Admin API access token via OAuth.
1. Starts local server first
2. Opens browser for you to authorize
3. Catches the redirect and exchanges code for token
4. Prints the token
"""
import http.server
import webbrowser
import urllib.parse
import requests
import os
import uuid
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.getenv("SHOPIFY_CLIENT_ID")
CLIENT_SECRET = os.getenv("SHOPIFY_CLIENT_SECRET")
STORE_DOMAIN = os.getenv("SHOPIFY_STORE_DOMAIN")
SCOPES = "read_products,write_products,read_themes,write_themes,read_content,write_content,read_metaobjects,write_metaobjects"
REDIRECT_URI = "http://localhost:9999/callback"
STATE = str(uuid.uuid4())


class CallbackHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        query = urllib.parse.urlparse(self.path).query
        params = urllib.parse.parse_qs(query)

        if "code" in params:
            code = params["code"][0]
            print(f"\nGot auth code: {code}")
            print("Exchanging for access token...")

            resp = requests.post(
                f"https://{STORE_DOMAIN}/admin/oauth/access_token",
                json={
                    "client_id": CLIENT_ID,
                    "client_secret": CLIENT_SECRET,
                    "code": code,
                },
            )

            if resp.status_code == 200:
                token = resp.json()["access_token"]
                print(f"\n✅ Your access token: {token}")
                print(f"\nAdd this to your .env file as:")
                print(f"SHOPIFY_ACCESS_TOKEN={token}")
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(b"<h1>Done! Go back to your terminal.</h1>")
            else:
                print(f"\n❌ Error: {resp.status_code} {resp.text}")
                self.send_response(500)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(f"<h1>Error: {resp.status_code} {resp.text}</h1>".encode())
        else:
            # Maybe it's the initial redirect without code - show what we got
            print(f"\nReceived request: {self.path}")
            print(f"Params: {params}")
            self.send_response(200)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"<h1>Received but no code param. Check terminal.</h1>")

    def log_message(self, format, *args):
        pass


# Start server FIRST so it's ready for the redirect
server = http.server.HTTPServer(("localhost", 9999), CallbackHandler)
print("Server running on http://localhost:9999")

# Then open browser
auth_url = (
    f"https://{STORE_DOMAIN}/admin/oauth/authorize"
    f"?client_id={CLIENT_ID}"
    f"&scope={SCOPES}"
    f"&redirect_uri={REDIRECT_URI}"
    f"&state={STATE}"
)

print(f"\nOpening browser...")
print(f"If it doesn't open, go to:\n{auth_url}\n")
webbrowser.open(auth_url)

print("Waiting for callback (click Install in the browser)...")
server.handle_request()
server.server_close()
