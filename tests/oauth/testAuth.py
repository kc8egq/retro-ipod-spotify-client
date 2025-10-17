import http.server
import socketserver
import urllib.parse
import base64
import requests

CLIENT_ID = ""
CLIENT_SECRET = ""
REDIRECT_URI = "http://127.0.0.1:8888/callback" 

class MyHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/callback"):
            query_params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            authorization_code = query_params.get("code", [None])[0]

            if authorization_code:
                print(f"Authorization Code received: {authorization_code}")
                # Now proceed to exchange the code for an access token
                self.send_response(200)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(b"Authorization successful! You can close this window.")
                
                # Exchange code for token (call a separate function)
                exchange_code_for_token(authorization_code)
            else:
                self.send_response(400)
                self.send_header("Content-type", "text/html")
                self.end_headers()
                self.wfile.write(b"Error: Authorization code not found.")
        else:
            self.send_response(404)
            self.send_header("Content-type", "text/html")
            self.end_headers()
            self.wfile.write(b"Not Found")

def get_encoded_auth_header():
    credentials = f"{CLIENT_ID}:{CLIENT_SECRET}"
    encoded_credentials = base64.b64encode(credentials.encode()).decode()
    return f"Basic {encoded_credentials}"

def exchange_code_for_token(authorization_code):
    token_url = "https://accounts.spotify.com/api/token"
    headers = {
        "Authorization": get_encoded_auth_header(),
        "Content-Type": "application/x-www-form-urlencoded"
    }
    payload = {
        "grant_type": "authorization_code",
        "code": authorization_code,
        "redirect_uri": REDIRECT_URI
    }

    response = requests.post(token_url, headers=headers, data=payload)
    token_data = response.json()

    if response.status_code == 200:
        access_token = token_data.get("access_token")
        refresh_token = token_data.get("refresh_token")
        expires_in = token_data.get("expires_in")
        print(f"Access Token: {access_token}")
        print(f"Refresh Token: {refresh_token}")
        print(f"Expires in: {expires_in} seconds")
        # Store these tokens securely for future API requests
    else:
        print(f"Error exchanging code for token: {token_data}")

PORT = 8888
handler = MyHandler
httpd = socketserver.TCPServer(("", PORT), handler)
print(f"Serving at port {PORT}")
# In a real application, you'd likely run this in a separate thread or process
# For simplicity, we'll run it directly here and then stop it after the callback.
# You'll need to manually stop the server (e.g., Ctrl+C) after testing.
# Or, implement a mechanism to shut it down after token acquisition.
httpd.serve_forever()