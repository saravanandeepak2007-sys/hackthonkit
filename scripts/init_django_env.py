import secrets
from pathlib import Path

path = Path.cwd() / ".env"
with path.open("x", encoding="utf-8") as output:
    output.write("DJANGO_SECRET_KEY=" + secrets.token_urlsafe(64) + "\n")
print("Created local .env without displaying its secret. Existing files are never overwritten.")
