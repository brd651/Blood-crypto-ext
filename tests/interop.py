#!/usr/bin/env python3
"""Independent local peer. Only test inputs and programs use Python."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BLOOD = os.environ.get("BLOOD", "blood")


def copy_project(project):
    shutil.copyfile(ROOT / "workspace.blood", project / "workspace.blood")
    for directory in ("packages", "examples"):
        shutil.copytree(ROOT / directory, project / directory)


def literal(data):
    return "[" + ",".join(str(b) + "u8" for b in data) + "]"


def run_fixtures(source, name):
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        copy_project(project)
        package, = (project / "packages").iterdir()
        (package / "independent_tests.blood").write_text("namespace " + name + "\n\n" + source)
        for flags in ([], ["--release", "--guard=underflow"]):
            subprocess.run([BLOOD, "test", name, "--engine", "native", *flags],
                           cwd=project, check=True, timeout=180)


def consume_exports():
    """Read actual native output with an independent peer using public fixtures."""
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        copy_project(project)
        binary = project / "export"
        subprocess.run([BLOOD, "build", "--release", "crypto_export.main", "-o", str(binary)],
                       cwd=project, check=True, timeout=180)
        result = subprocess.run([str(binary)], cwd=project, check=True, timeout=30,
                                text=True, capture_output=True)
        if result.stderr:
            raise AssertionError("unexpected diagnostic output from fixture exporter")
        lines = iter(result.stdout.splitlines())
        def read_section(name, size):
            assert next(lines) == name
            return bytes(int(next(lines)) for _ in range(size))
        sealed = read_section("sealed", len(b"public message") + 16)
        signature = read_section("signature", 64)
        digest = read_section("digest", 32)
        assert next(lines, None) is None
        assert AESGCM(bytes([7]) * 16).decrypt(bytes([2]) * 12, sealed, b"fixture") == b"public message"
        Ed25519PrivateKey.from_private_bytes(bytes([3]) * 32).public_key().verify(signature, b"public message")
        assert digest == hashlib.sha256(b"public message").digest()


def check_type_boundaries():
    """Compile intentionally invalid calls without embedding secret material."""
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        copy_project(project)
        fixture = project / "packages/crypto_ext/type_negative.blood"
        fixture.write_text("""namespace blood_crypto_ext
pub fn invalid_key_type(key: Key128) -> [u8;32] {
    signing_public(key)
}
""")
        result = subprocess.run([BLOOD, "check"], cwd=project, text=True,
                                capture_output=True, timeout=180)
        diagnostic = result.stdout + result.stderr
        if result.returncode == 0 or "Key128" not in diagnostic or "SigningSeed" not in diagnostic:
            raise AssertionError("expected typed key mismatch diagnostic")

# Public deterministic fixture data. Standard-library and cryptography peers
# never link into the shipped library.
import hashlib
import hmac
import json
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
 assert verify_mac(.Sha{size},{literal(seed)},msg,{literal(tag)})
 assert !verify_mac(.Sha{size},b"wrong",msg,{literal(tag)})
 let verify = MacState.new(.Sha{size},{literal(seed)})
 verify.update(msg)
 assert MacState.finish_verify(move verify,{literal(tag)})
 let stream = DigestState.new(.Sha{size})
 stream.update(msg[0..0])
 stream.update(msg[0..17])
 stream.update(msg[17..137])
 stream.finish(mut out)?
 assert std.bytes.eq(out,{literal(digest)})
 let mac = MacState.new(.Sha{size},{literal(seed)})
 mac.update(msg[0..17])
 mac.update(msg[17..137])
 mac.finish(mut out)?
 assert std.bytes.eq(out,{literal(tag)})
 extract(.Sha{size},b"salt",msg,mut out)?
 let okm = [0u8;79]
 expand(.Sha{size},out,b"info",mut okm)?
 assert std.bytes.eq(okm,{literal(derived)})
 derive_key(.Sha{size},b"salt",msg,b"info",mut okm)?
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
    if name == "Aes128Gcm":
        cases.append(f'''test "typed AES-128 peer fixture" {{
 let key = Key128.from_bytes({literal(key)})
 defer Key128.destroy(move key)
 let nonce = Nonce.from_bytes({literal(nonce)})
 let sealed = std.bytes.Bytes.new()
 seal_key128(key,nonce,b"record",{literal(msg)},mut sealed)?
 assert std.bytes.eq(sealed.view_of(),{literal(wire)})
 let plain = std.bytes.Bytes.new()
 open_key128(key,nonce,b"record",{literal(wire)},mut plain)?
 assert std.bytes.eq(plain.view_of(),{literal(msg)})
}}''')
# RFC 8439 section 2.8.2 public vector.
rfc_key = bytes(range(0x80, 0xa0))
rfc_nonce = bytes.fromhex("070000004041424344454647")
rfc_aad = bytes.fromhex("50515253c0c1c2c3c4c5c6c7")
rfc_plain = (b"Ladies and Gentlemen of the class of '99: If I could offer you only one "
             b"tip for the future, sunscreen would be it.")
rfc_wire = bytes.fromhex(
    "d31a8d34648e60db7b86afbc53ef7ec2a4aded51296e08fea9e2b5a736ee62d6"
    "3dbea45e8ca9671282fafb69da92728b1a71de0a9e060b2905d6a5b67ecd3b36"
    "92ddbd7f2d778b8c9803aee328091b58fab324e4fad675945585808b4831d7bc"
    "3ff4def08e4b7a9de576d26586cec64b6116"
    "1ae10b594f09e26a7e902ecbd0600691")
assert ChaCha20Poly1305(rfc_key).encrypt(rfc_nonce, rfc_plain, rfc_aad) == rfc_wire
cases.append(f'''test "RFC 8439 AEAD public vector" {{
 let key = {literal(rfc_key)}
 let nonce: [u8;12] = {literal(rfc_nonce)}
 let aad = {literal(rfc_aad)}
 let msg = {literal(rfc_plain)}
 let wire = {literal(rfc_wire)}
 let sealed = std.bytes.Bytes.new()
 sealed.push_bytes(b"prefix")
 seal(.ChaCha20Poly1305,key,nonce,aad,msg,mut sealed)?
 assert std.bytes.eq(sealed.view_of()[0..6],b"prefix")
 assert std.bytes.eq(sealed.view_of()[6..],wire)
 let opened = std.bytes.Bytes.new()
 open(.ChaCha20Poly1305,key,nonce,aad,wire,mut opened)?
 assert std.bytes.eq(opened.view_of(),msg)
}}''')
for index, (name, cipher, key) in enumerate([
    ("Aes128Gcm", AESGCM, seed[:16]), ("Aes256Gcm", AESGCM, seed),
    ("ChaCha20Poly1305", ChaCha20Poly1305, seed)
]):
    for length in (0, 1, 65, 257):
        message = bytes(i % 256 for i in range(length))
        nonce = bytes([40 + index]) * 11 + bytes([length % 256])
        wire = cipher(key).encrypt(nonce, message, b"matrix")
        cases.append(f'''test "matrix {name} length {length}" {{
 let key = {literal(key)}
 let nonce: [u8;12] = {literal(nonce)}
 let msg = {literal(message)}
 let wire = {literal(wire)}
 let sealed = std.bytes.Bytes.new()
 seal(.{name},key,nonce,b"matrix",msg,mut sealed)?
 assert std.bytes.eq(sealed.view_of(),wire)
 let plain = std.bytes.Bytes.new()
 plain.push_bytes(b"prefix")
 assert (try open(.{name},key,nonce,b"wrong",wire,mut plain)) is .Err(.Authentication)
 assert std.bytes.eq(plain.view_of(),b"prefix")
 open(.{name},key,nonce,b"matrix",wire,mut plain)?
 assert std.bytes.eq(plain.view_of()[0..6],b"prefix")
 assert std.bytes.eq(plain.view_of()[6..],msg)
}}''')
private = Ed25519PrivateKey.from_private_bytes(seed)
public = private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
signature = private.sign(msg)
cases.append(f'''test "independent Ed25519 signature and verification" {{
 let seed: [u8;32] = {literal(seed)}
 let public: [u8;32] = {literal(public)}
 let msg = {literal(msg)}
 assert std.bytes.eq(std.crypto.ed25519_public(seed),public)
 let sig = std.bytes.Bytes.new()
 let signer = SigningSeed.from_bytes(seed)
 signing_sign(signer,msg,mut sig)
 signer.destroy()
 assert std.bytes.eq(sig.view_of(),{literal(signature)})
 assert std.crypto.ed25519_verify_bytes(public,msg,{literal(signature)}) is std.crypto.SignatureCheck.Valid
 let typed = SigningSeed.from_bytes(seed)
 defer SigningSeed.destroy(move typed)
 assert std.bytes.eq(signing_public(typed),public)
 let typed_sig = std.bytes.Bytes.new()
 signing_sign(typed,msg,mut typed_sig)
 assert std.bytes.eq(typed_sig.view_of(),{literal(signature)})
}}''')
def go_fixtures():
    result = subprocess.run([os.environ.get("GO", "go"), "run", str(ROOT / "tests/reference.go")],
                            check=True, capture_output=True, text=True, timeout=180)
    answers = {k: bytes.fromhex(v) for k, v in json.loads(result.stdout).items()}
    msg = literal(b"public message")
    key = literal(bytes([7]) * 32)
    for size in (256, 384, 512):
        n = size // 8
        cases.append(f'''test "Go SHA HMAC HKDF {size}" {{
 let msg = {msg}
 let key = {key}
 let out: [u8;{n}] = [0;{n}]
 digest(.Sha{size},msg,mut out)?
 assert std.bytes.eq(out,{literal(answers["sha"+str(size)])})
 hmac(.Sha{size},key,msg,mut out)?
 assert std.bytes.eq(out,{literal(answers["mac"+str(size)])})
 extract(.Sha{size},msg,key,mut out)?
 assert std.bytes.eq(out,{literal(answers["extract"+str(size)])})
 let okm: [u8;73] = [0;73]
 derive_key(.Sha{size},msg,key,b"context",mut okm)?
 assert std.bytes.eq(okm,{literal(answers["derive"+str(size)])})
}}''')
    for bits in (128, 256):
        cases.append(f'''test "Go AES GCM {bits}" {{
 let key = {literal(bytes([7]) * (bits // 8))}
 let nonce: [u8;12] = [2;12]
 let out = std.bytes.Bytes.new()
 seal(.Aes{bits}Gcm,key,nonce,b"fixture",{msg},mut out)?
 assert std.bytes.eq(out.view_of(),{literal(answers["aes"+str(bits)])})
}}''')
    cases.append(f'''test "Go Ed25519" {{
 let seed: [u8;32] = [3;32]
 let public = std.crypto.ed25519_public(seed)
 assert std.bytes.eq(public,{literal(answers["public"])})
 let sig = std.bytes.Bytes.new()
 let signer = SigningSeed.from_bytes(seed)
 signing_sign(signer,{msg},mut sig)
 signer.destroy()
 assert std.bytes.eq(sig.view_of(),{literal(answers["signature"])})
 assert std.crypto.ed25519_verify_bytes(public,{msg},sig.view_of()) is std.crypto.SignatureCheck.Valid
}}''')

go_fixtures()
run_fixtures("\n".join(cases), "blood_crypto_ext")
consume_exports()
check_type_boundaries()
print("PASS seven independent fixture groups")
