"""Build the immutable uninstall list directly from the distribution archives."""
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import sys

def manifest(packages, target):
    with target.open('w',encoding='utf8') as out:
        for path in packages:
            with ZipFile(path) as package:
                for name in package.namelist():
                    if name.endswith('/'):continue
                    digest=sha256()
                    with package.open(name) as reader:
                        for block in iter(lambda: reader.read(2**20),b''):
                            digest.update(block)
                    print(digest.hexdigest().upper(),name,file=out)

if __name__=='__main__':
    manifest(sys.argv[2:], Path(sys.argv[1]))
