"""Turn base64 uploads back into binary files (and unpack upload bundles).

Files uploaded through text-only tools arrive as `<path>.<NNN>-of-<MMM>.b64` parts.
When every part of a file is present, this writes `<path>` and deletes the parts.
A restored `_upload_bundle.tar.gz` is unpacked into the repo root and then deleted.
Run by .github/workflows/restore-binaries.yml.
"""
import base64
import re
import tarfile
from collections import defaultdict
from pathlib import Path

PART = re.compile(r"^(?P<target>.+)\.(?P<i>\d{3})-of-(?P<n>\d{3})\.b64$")


def main(root: Path = Path(".")) -> list[str]:
    groups = defaultdict(dict)
    for p in root.rglob("*.b64"):
        if ".git" in p.parts:
            continue
        m = PART.match(p.name)
        if m:
            groups[(p.parent / m["target"], int(m["n"]))][int(m["i"])] = p
    restored = []
    for (target, n), parts in groups.items():
        if sorted(parts) != list(range(1, n + 1)):
            print(f"waiting for parts of {target}: have {sorted(parts)} of {n}")
            continue
        data = base64.b64decode("".join(parts[i].read_text().strip() for i in range(1, n + 1)), validate=True)
        target.write_bytes(data)
        for p in parts.values():
            p.unlink()
        restored.append(str(target))
        print(f"restored {target} ({len(data):,} bytes)")
        if target.name == "_upload_bundle.tar.gz":
            unpack(target, root)
    return restored


def unpack(archive: Path, root: Path):
    base = root.resolve()
    with tarfile.open(archive) as t:
        for m in t.getmembers():
            dest = (base / m.name).resolve()
            if not m.isfile() or base not in dest.parents or ".github" in Path(m.name).parts:
                raise SystemExit(f"refusing unsafe bundle member: {m.name}")
        t.extractall(base, filter="data")
        print(f"unpacked {len(t.getmembers())} files")
    archive.unlink()


if __name__ == "__main__":
    main()
