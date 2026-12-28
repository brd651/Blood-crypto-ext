#!/usr/bin/env python3
"""Independent local peer. Only test inputs and programs use Python."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BLOOD = os.environ.get("BLOOD", "blood")


def literal(data):
    return "[" + ",".join(str(b) + "u8" for b in data) + "]"


def run_fixtures(source, name):
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        shutil.copyfile(ROOT / "workspace.blood", project / "workspace.blood")
        for directory in ("packages", "examples"):
            shutil.copytree(ROOT / directory, project / directory)
        package, = (project / "packages").iterdir()
        (package / "independent_tests.blood").write_text("namespace " + name + "\n\n" + source)
        subprocess.run([BLOOD, "test", name, "--engine", "native", "--release", "--guard=underflow"],
                       cwd=project, check=True, timeout=180)

# Public deterministic fixture data. Standard-library and cryptography peers
# never link into the shipped library.
import hashlib
import hmac
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.ciphers.aead import AESGCM, ChaCha20Poly1305
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

msg = bytes(range(137))
seed = bytes(range(32))
cases = []
for size, constructor in [(256, hashes.SHA256), (384, hashes.SHA384), (512, hashes.SHA512)]:
    alg = "sha" + str(size)
    digest = hashlib.new(alg, msg).digest()
    tag = hmac.digest(seed, msg, alg)
    derived = HKDF(algorithm=constructor(), length=79, salt=b"salt", info=b"info").derive(msg)
    cases.append(f'''test "independent SHA HMAC and HKDF {size}" {{
 let msg = {literal(msg)}
 let out = [0u8;{size//8}]
 digest(.Sha{size},msg,mut out)?
 assert std.bytes.eq(out,{literal(digest)})
 hmac(.Sha{size},{literal(seed)},msg,mut out)?
 assert std.bytes.eq(out,{literal(tag)})
 extract(.Sha{size},b"salt",msg,mut out)?
 let okm = [0u8;79]
 expand(.Sha{size},out,b"info",mut okm)?
 assert std.bytes.eq(okm,{literal(derived)})
}}''')
for i, (name, cipher, key) in enumerate([
    ("Aes128Gcm", AESGCM, seed[:16]), ("Aes256Gcm", AESGCM, seed),
    ("ChaCha20Poly1305", ChaCha20Poly1305, seed)
]):
    nonce = bytes([i + 1]) * 12
    wire = cipher(key).encrypt(nonce, msg, b"record")
    cases.append(f'''test "independent {name} encryption and opening" {{
 let nonce: [u8;12] = {literal(nonce)}
 let msg = {literal(msg)}
 let key = {literal(key)}
 let wire = {literal(wire)}
 let result = std.bytes.Bytes.new()
 seal(.{name},key,nonce,b"record",msg,mut result)?
 assert std.bytes.eq(result.view_of(),wire)
 let plain = std.bytes.Bytes.new()
 plain.push_bytes(b"prior")
 assert (try open(.{name},key,nonce,b"other",wire,mut plain)).is_err()
 assert std.bytes.eq(plain.view_of(),b"prior")
 let correct = std.bytes.Bytes.new()
 open(.{name},key,nonce,b"record",wire,mut correct)?
 assert std.bytes.eq(correct.view_of(),msg)
}}''')
private = Ed25519PrivateKey.from_private_bytes(seed)
public = private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
signature = private.sign(msg)
cases.append(f'''test "independent Ed25519 signature and verification" {{
 let seed: [u8;32] = {literal(seed)}
 let public: [u8;32] = {literal(public)}
 let msg = {literal(msg)}
 assert std.bytes.eq(ed25519_public(seed),public)
 let sig = std.bytes.Bytes.new()
 ed25519_sign(seed,msg,mut sig)
 assert std.bytes.eq(sig.view_of(),{literal(signature)})
 assert ed25519_verify(public,msg,{literal(signature)})
}}''')
run_fixtures("\n".join(cases), "blood_crypto")
print("PASS seven independent fixture groups")
