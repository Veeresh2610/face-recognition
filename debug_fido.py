from fido2.webauthn import PublicKeyCredentialRpEntity
try:
    rp = PublicKeyCredentialRpEntity("localhost", "Test")
    print("Success 1")
except Exception as e:
    print(f"Error 1: {e}")

try:
    rp = PublicKeyCredentialRpEntity(id="localhost", name="Test")
    print("Success 2")
except Exception as e:
    print(f"Error 2: {e}")

try:
    rp = PublicKeyCredentialRpEntity({"id": "localhost", "name": "Test"})
    print("Success 3")
except Exception as e:
    print(f"Error 3: {e}")
