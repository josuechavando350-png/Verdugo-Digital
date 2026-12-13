"""Local-only verified copies. Never read a user's rclone configuration."""
import subprocess
import tempfile
import zipfile
from pathlib import Path
from .setup import NATIVE,pin,digest
NAME="rclone-v1.70.2-linux-amd64"
URL="https://downloads.rclone.org/v1.70.2/"+NAME+".zip"
ARCHIVE="7bfa813f426820d20436e48a4e0b9bf21977fcd513a48f2d28eede3136b4bacb"
BIN="d1d99f58c1ad31592caa093eb400607725afd74eb3655bdeb6dc1886fed8fda8"

def local_copy(fetch=False):
    path=NATIVE/'rclone'
    if fetch:
        source=NATIVE/'rclone.zip'
        pin(source,URL,ARCHIVE,True)
        with tempfile.TemporaryDirectory(dir=NATIVE) as temp,zipfile.ZipFile(source) as z:
            file=Path(temp)/'rclone'
            file.write_bytes(z.read(NAME+'/rclone'))
            pin(file,URL,BIN)
            file.chmod(0o755)
            file.replace(path)
    pin(path,URL,BIN)
    return path

def copy(source,target):
    source=source.resolve(strict=True)
    target=target.resolve()
    subprocess.run([local_copy(),'copyto',source,target,'--config','/dev/null','--checksum','--no-traverse'],
                   check=True,timeout=90,env={'HOME':'/nonexistent','PATH':'/usr/bin:/bin'})
    if digest(source)!=digest(target):
        raise ValueError("Copia alterada")
