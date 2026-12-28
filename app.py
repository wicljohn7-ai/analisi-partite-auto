#!/usr/bin/env python3
"""Bootstrap for the compressed Analisi Partite backend."""
import base64, gzip, os

ROOT = os.path.dirname(os.path.abspath(__file__))
parts = []
for name in sorted(os.listdir(ROOT)):
    if name.startswith("_backend.py.gz.b64."):
        with open(os.path.join(ROOT, name), "rt", encoding="ascii") as handle:
            parts.append(handle.read().strip())
if not parts:
    raise RuntimeError("Backend compresso non trovato")
source = gzip.decompress(base64.b64decode("".join(parts)))
exec(compile(source, os.path.join(ROOT, "_backend.py"), "exec"), globals())
