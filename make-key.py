"""Print a new encryption key for BACKUP_ENCRYPTION_KEY.

Store a copy of the key somewhere other than the server (a password manager, for
example). Without it the archives cannot be opened.
"""

from cryptography.fernet import Fernet

print(Fernet.generate_key().decode())
