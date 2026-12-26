import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
if any((root / name).exists() for name in ("assets", "runtime", "AutoClip.exe")):
    sys.exit("Usa una copia limpia del repositorio.")
with open(sys.argv[1], "rb") as package:
    digest = hashlib.file_digest(package, "sha256").hexdigest().upper()
    if digest != "9EA11A657009650D2074458B58A84B235D5002CF0762EF43BE624363E8F41F01":
        sys.exit("Paquete incompatible")
    with zipfile.ZipFile(package) as archive:
        archive.extractall(root)
subprocess.run([r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe",
                "/nologo", "/target:winexe", "/platform:x64",
                "/win32icon:windows/AutoClip.ico", "/out:AutoClip.exe",
                "windows/Launcher.cs"], cwd=root, check=True)

