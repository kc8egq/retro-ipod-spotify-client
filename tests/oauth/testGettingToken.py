import urllib.parse
import webbrowser

# Replace with your own values
CLIENT_ID = ''
REDIRECT_URI = 'http://127.0.0.1:8888/callback'
SCOPE = 'user-read-private user-read-email' # Add more scopes as needed

# Spotify's authorization endpoint
AUTH_URL = 'https://accounts.spotify.com/authorize'

# Construct the authorization URL
params = {
    'client_id': CLIENT_ID,
    'response_type': 'code',
    'redirect_uri': REDIRECT_URI,
    'scope': SCOPE,
}
auth_url = f"{AUTH_URL}?{urllib.parse.urlencode(params)}"

# Open the URL in the web browser
print("Opening browser for Spotify authentication...")
webbrowser.open(auth_url)
print("Please authorize your application and copy the 'code' from the URL of the redirected page.")

