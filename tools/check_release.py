#!/usr/bin/env python3
"""Check a clean BioMotion release without real credentials or network calls."""
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "BioMotion"
EXPECTED = {
    ".gitignore", "README.md", "tools/check_release.py",
    "BioMotion/BioMotion.ino", "BioMotion/DataBlynk.h",
    "BioMotion/secrets.example.h",
    *(f"BioMotion/{name}.{extension}" for name in
      ("SicaklikSensoru", "HareketSensoru", "NabizSensoru", "Ekran")
      for extension in ("h", "cpp"))
}
PLACEHOLDERS = {
    "BLYNK_TEMPLATE_ID": "YOUR_BLYNK_TEMPLATE_ID",
    "BLYNK_AUTH_TOKEN": "YOUR_BLYNK_AUTH_TOKEN",
    "BIOMOTION_WIFI_SSID": "YOUR_WIFI_SSID",
    "BIOMOTION_WIFI_PASSWORD": "YOUR_WIFI_PASSWORD",
}

def check(condition, message):
    if not condition:
        raise SystemExit("FAIL: " + message)

def main():
    paths = list(ROOT.rglob("*"))
    check(not any(p.is_symlink() for p in paths if ".git" not in p.parts),
          "snapshot contains a symbolic link")
    actual = {p.relative_to(ROOT).as_posix() for p in paths
              if p.is_file() and ".git" not in p.relative_to(ROOT).parts}
    check(actual == EXPECTED,
          "unexpected or missing files; use a fresh credential-free snapshot")
    check(SKETCH.name == (SKETCH / "BioMotion.ino").stem, "Arduino sketch name")
    example = (SKETCH / "secrets.example.h").read_text(encoding="utf-8")
    for name, value in PLACEHOLDERS.items():
        pattern = r'^\s*#define\s+' + re.escape(name) + r'\s+"' + re.escape(value) + r'"\s*$'
        check(len(re.findall(pattern, example, re.MULTILINE)) == 1,
              "credential placeholders must match the expected template")
    header = (SKETCH / "DataBlynk.h").read_text(encoding="utf-8")
    main_source = (SKETCH / "BioMotion.ino").read_text(encoding="utf-8")
    check(header.index('#include "secrets.h"') < header.index('#include <BlynkSimpleEsp32.h>'),
          "local configuration must precede the Blynk header")
    for variable, macro in (("wifiSsid", "BIOMOTION_WIFI_SSID"),
                            ("wifiSifre", "BIOMOTION_WIFI_PASSWORD"),
                            ("authToken", "BLYNK_AUTH_TOKEN")):
        check(re.search(r'\bchar\s+' + variable + r'\s*\[\s*\]\s*=\s*' + macro + r'\s*;',
                        main_source) is not None,
              "connection settings must originate in the local configuration")
    check("Blynk.begin(authToken, wifiSsid, wifiSifre);" in main_source,
          "expected connection call")
    for path in SKETCH.iterdir():
        if path.name == "secrets.example.h":
            continue
        source = path.read_text(encoding="utf-8")
        check(not re.search(r'(?mi)^\s*#\s*define\s+(?:BLYNK_AUTH_TOKEN|BLYNK_TEMPLATE_ID|'
                            r'BIOMOTION_WIFI_SSID|BIOMOTION_WIFI_PASSWORD)\s+"', source),
              "literal credentials in a tracked source file")
        check(not re.search(r'(?mi)\b(?:wifiSsid|wifiSifre|authToken)\s*\[\s*\]\s*=\s*"', source),
              "credential array uses a string literal")
    check(shutil.which("git") is not None, "git is needed to verify ignore rules")
    with tempfile.TemporaryDirectory(prefix="biomotion-ignore-") as location:
        subprocess.run(["git", "init", "-q", location], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        shutil.copy2(ROOT / ".gitignore", Path(location) / ".gitignore")
        for item in ("secrets.h", "BioMotion/secrets.h", "BioMotion/.env", "BioMotion/.env.local"):
            result = subprocess.run(["git", "-C", location, "check-ignore", "--no-index", "-q", item])
            check(result.returncode == 0, "local configuration must be ignored")
        for item in ("BioMotion/secrets.example.h", "BioMotion/BioMotion.ino"):
            result = subprocess.run(["git", "-C", location, "check-ignore", "--no-index", "-q", item])
            check(result.returncode == 1, "template and source must remain trackable")
    print("PASS: package allowlist, Arduino layout, credential boundary, template and ignore rules")
    print("Scope: static release check only; real ESP32 compile and device test not performed.")

if __name__ == "__main__":
    main()
