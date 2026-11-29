"""Cryptographic utilities: Fernet token encryption with key rotation, password hashing, HMAC."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from cryptography.fernet import Fernet, InvalidToken, MultiFernet


class TokenDecryptionError(Exception):
    """Raised when an encrypted OAuth token cannot be decrypted with active keys."""


def b64(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def hmac_digest(secret: str, value: str) -> str:
    return b64(hmac.new(secret.encode("utf-8"), value.encode("utf-8"), hashlib.sha256).digest())


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${b64(salt)}${b64(dk)}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, n_s, r_s, p_s, salt_b64, dk_b64 = stored_hash.split("$", 5)
        if scheme != "scrypt":
            return False
        salt = b64decode(salt_b64)
        expected = b64decode(dk_b64)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n_s),
            r=int(r_s),
            p=int(p_s),
            dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


class TokenCipher:
    """Envelope encryption for Instagram/Meta OAuth tokens using MultiFernet key rotation."""

    def __init__(self, raw_keys: str = "", fallback_secret: str = "") -> None:
        fernets: list[Fernet] = []
        if raw_keys:
            for item in raw_keys.split(","):
                k = item.strip()
                if k:
                    fernets.append(Fernet(k.encode("utf-8")))
        if not fernets:
            if not fallback_secret:
                raise ValueError("Encryption keys must be provided")
            # Derive a valid 32-byte Fernet key only for non-production fallback
            derived = base64.urlsafe_b64encode(
                hashlib.sha256(f"yuj-token-key:{fallback_secret}".encode("utf-8")).digest()
            )
            fernets.append(Fernet(derived))
        self._multi = MultiFernet(fernets)

    def encrypt(self, plaintext: str) -> str:
        if not plaintext:
            raise ValueError("Cannot encrypt empty token")
        return self._multi.encrypt(plaintext.encode("utf-8")).decode("utf-8")

    def decrypt(self, ciphertext: str) -> str:
        if not ciphertext:
            raise TokenDecryptionError("Empty ciphertext")
        try:
            return self._multi.decrypt(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise TokenDecryptionError("Token could not be decrypted; key mismatch or corrupted token") from exc

    def rotate(self, ciphertext: str) -> str:
        try:
            return self._multi.rotate(ciphertext.encode("utf-8")).decode("utf-8")
        except InvalidToken as exc:
            raise TokenDecryptionError("Token rotation failed due to invalid ciphertext") from exc
