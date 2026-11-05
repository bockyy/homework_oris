import requests

url = "http://127.0.0.1:5000"

r = requests.post(f"{url}/notes", json={"author": "Ivan", "text": "Hello"})
print(r.status_code, r.json())

r = requests.post(f"{url}/notes", json={"text": ""})
print(r.status_code, r.json())

r = requests.post(f"{url}/notes/1/like")
print(r.status_code, r.json())

r = requests.post(f"{url}/notes/999/like")
print(r.status_code, r.json())

r = requests.get(f"{url}/notes", params={"sort": "likes", "order": "desc", "limit": 5})
print(r.status_code, r.json())

r = requests.get(f"{url}/notes", params={"sort": "bad"})
print(r.status_code, r.json())

r = requests.put(f"{url}/notes/1", json={"author": "Ivan", "text": "Updated"})
print(r.status_code, r.json())

r = requests.put(f"{url}/notes/1", json={"author": "Ivan"})
print(r.status_code, r.json())

r = requests.patch(f"{url}/notes/1", json={"text": "Patched"})
print(r.status_code, r.json())

r = requests.get(f"{url}/authors")
print(r.status_code, r.json())

r = requests.delete(f"{url}/notes", params={"author": "Ivan"})
print(r.status_code, r.json())

r = requests.delete(f"{url}/notes")
print(r.status_code, r.json())

r = requests.delete(f"{url}/notes/1")
print(r.status_code, r.text)

r = requests.delete(f"{url}/notes/999")
print(r.status_code, r.json())