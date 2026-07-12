import urllib.request
import json

url = 'https://desktop-sr23hem.tail91b4c9.ts.net/webhook/29d27853-45ca-4c74-a7a6-d66e2addeec0'

req = urllib.request.Request(url, method='GET')
try:
    resp = urllib.request.urlopen(req, timeout=15)
    print('Status:', resp.status)
    print('Response:', resp.read().decode())
except urllib.error.HTTPError as e:
    print(f'HTTP Error {e.code}: {e.reason}')
    print('Body:', e.read().decode())
except Exception as e:
    print(f'Error: {e}')
