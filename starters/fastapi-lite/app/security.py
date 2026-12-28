import secrets

from pwdlib import PasswordHash

password_hasher = PasswordHash.recommended()
# Random, unusable dummy password; reduces username-dependent hashing differences.
dummy_hash = password_hasher.hash(secrets.token_urlsafe(32))
