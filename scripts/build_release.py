"""Build and verify installable Z_AIO archives using the standard library."""
import ast
import re
import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "z_aio"
DIST = ROOT / "dist"
MODULES = ("__init__.py", "core.py", "presets.py")


def version():
    manifest = tomllib.loads((PACKAGE / "blender_manifest.toml").read_text(encoding="utf-8"))
    value = manifest["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+", value):
        raise ValueError("Expected a stable semantic version")
    tree = ast.parse((PACKAGE / "__init__.py").read_text(encoding="utf-8"))
    info = next(ast.literal_eval(node.value) for node in tree.body
                if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "bl_info" for t in node.targets))
    if tuple(map(int, value.split("."))) != info["version"]:
        raise ValueError("bl_info and manifest versions differ")
    return value


def package(path, members):
    with ZipFile(path, "w", compression=ZIP_DEFLATED) as archive:
        for name, source in sorted(members.items()):
            data = source.read_bytes()
            if source.suffix == ".py":
                compile(data, name, "exec")
            entry = ZipInfo(name)
            entry.compress_type = ZIP_DEFLATED
            entry.external_attr = 0o644 << 16
            archive.writestr(entry, data)
    with ZipFile(path) as archive:
        if archive.testzip() or set(archive.namelist()) != set(members):
            raise RuntimeError(f"Invalid archive: {path}")
        for name, source in members.items():
            if archive.read(name) != source.read_bytes():
                raise RuntimeError(f"Package mismatch: {name}")
    print(path.name)


def main():
    v = version()
    DIST.mkdir(exist_ok=True)
    shared = {name: PACKAGE / name for name in MODULES}
    shared["LICENSE"] = ROOT / "LICENSE"
    extension = dict(shared, **{"blender_manifest.toml": PACKAGE / "blender_manifest.toml"})
    legacy = {"z_aio/" + name: source for name, source in shared.items()}
    package(DIST / f"Z_AIO_{v}_Extension.zip", extension)
    package(DIST / f"Z_AIO_{v}_Legacy.zip", legacy)


if __name__ == "__main__":
    main()
