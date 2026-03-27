"""Security helpers (encryption and signature verification)."""
import base64
import hmac
import hashlib
from cryptography.fernet import Fernet


class CryptoService:
    """Encrypt/decrypt secrets stored in DB."""

    def __init__(self, key: str) -> None:
        normalized = self._normalize_key(key)
        self._fernet = Fernet(normalized)

    @staticmethod
    def _normalize_key(raw_key: str) -> bytes:
        if len(raw_key) == 44 and raw_key.endswith("="):
            return raw_key.encode("utf-8")
        digest = hashlib.sha256(raw_key.encode("utf-8")).digest()
        return base64.urlsafe_b64encode(digest)

    def encrypt(self, value: str) -> str:
        return self._fernet.encrypt(value.encode("utf-8")).decode("utf-8")

    def decrypt(self, value: str) -> str:
        return self._fernet.decrypt(value.encode("utf-8")).decode("utf-8")


def verify_hmac_signature(payload: bytes, signature: str, secret: str) -> bool:
    """Verify HMAC SHA256 signature."""

    expected = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)
