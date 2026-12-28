"""Build the optional native reservation package in a disposable workspace."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

repo = Path(__file__).resolve().parents[1]
storage = Path(os.getenv("STORAGE", repo.parent / "blood-storage-ext")).resolve()
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    members = []
    for source, name, suffix in [(repo, "blood-crypto-ext", "packages/crypto_ext"),
                                 (repo, "blood-crypto-ext", "adapters/nonce_store"),
                                 (storage, "blood-storage-ext", "packages/storage_ext")]:
        members.append(f"{name}/{suffix}")
        shutil.copytree(source / suffix, root / members[-1])
    (root / "workspace.blood").write_text(
        'Workspace { members: ' + json.dumps(members) + ', toolchain: "0.0.25" }\n')
    for threads, extra in [(1, []), (4, ["--release", "--guard=underflow"])]:
        subprocess.run([os.getenv("BLOOD", "blood"), "test", "blood_crypto_ext_nonce_store",
                        "--engine", "native", *extra], cwd=root, timeout=240, check=True,
                       env=dict(os.environ, BLOOD_OFFLINE="1", BLOOD_TOOLCHAIN="0.0.25",
                                BLOOD_THREADS=str(threads), BLOOD_NO_VERDICT_CACHE="1"))
