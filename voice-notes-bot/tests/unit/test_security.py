from app.core.security import CryptoService, verify_hmac_signature


def test_encrypt_decrypt_roundtrip() -> None:
    crypto = CryptoService("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa=")
    original = "token123"
    encrypted = crypto.encrypt(original)
    assert encrypted != original
    assert crypto.decrypt(encrypted) == original


def test_signature_verification() -> None:
    payload = b"hello"
    secret = "supersecret"
    import hmac, hashlib
    sig = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    assert verify_hmac_signature(payload, sig, secret)
