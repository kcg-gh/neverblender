# SPDX-License-Identifier: GPL-3.0-or-later
"""Build reproducible source ZIPs and SHA-256 sidecars from this checkout."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
from stat import S_IFREG
from zipfile import ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
ADDON_VERSION = (5, 0, 0)
RELEASE = "v5.0.0-rc.1"
INSTALL_NAME = f"neverblender-{RELEASE}.zip"
SOURCE_NAME = f"neverblender-{RELEASE}-source.zip"
RUNTIME_FILES = (
    "COPYING", "__init__.py", "nvb_aabb.py", "nvb_anim.py", "nvb_animnode.py",
    "nvb_compat.py", "nvb_def.py", "nvb_material.py", "nvb_materialnode.py",
    "nvb_mdl.py", "nvb_mtr.py", "nvb_node.py", "nvb_ops.py", "nvb_ops_amt.py",
    "nvb_ops_anim.py", "nvb_ops_io.py", "nvb_ops_mtr.py", "nvb_ops_node.py",
    "nvb_ops_set.py", "nvb_parse.py", "nvb_props.py", "nvb_ui.py", "nvb_utils.py",
)
SOURCE_FILES = (
    ".gitattributes", ".gitignore", ".github/ISSUE_TEMPLATE/asset-integrity.md",
    ".github/ISSUE_TEMPLATE/blender-compatibility.md", ".github/ISSUE_TEMPLATE/bug.md",
    ".github/ISSUE_TEMPLATE/feature.md", "AUTHORS.md", "CHANGELOG.md", "CONTRIBUTING.md",
    "COPYING", "README.md", "docs/validation.md", "scripts/package.py",
    "tests/compare.py", "tests/run_tests.py", "tests/suite.py",
)


def version():
    module = ast.parse((ROOT / "neverblender/__init__.py").read_bytes())
    return next(
        ast.literal_eval(statement.value)["version"]
        for statement in module.body
        if isinstance(statement, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id == "bl_info"
                for target in statement.targets)
    )


def write_zip(path, names):
    with ZipFile(path, "w", compression=ZIP_STORED) as archive:
        for name in sorted(names):
            member = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = (S_IFREG | 0o644) << 16
            archive.writestr(member, (ROOT / name).read_bytes())
    digest = sha256(path.read_bytes()).hexdigest()
    path.with_suffix(".zip.sha256").write_bytes(f"{digest}  {path.name}\n".encode("ascii"))
    print(f"{digest}  {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir", type=Path, default=ROOT / "dist")
    parser.add_argument("--source", action="store_true", help="also build a source-and-tests ZIP")
    args = parser.parse_args()
    if version() != ADDON_VERSION:
        parser.error("add-on metadata does not match the release version")
    runtime = [f"neverblender/{name}" for name in RUNTIME_FILES]
    required = runtime + (list(SOURCE_FILES) if args.source else [])
    for name in required:
        path = ROOT / name
        if not path.is_file() or path.resolve() != path:
            parser.error(f"missing file or linked package member: {name}")
    if (ROOT / "COPYING").read_bytes() != (ROOT / "neverblender/COPYING").read_bytes():
        parser.error("root and add-on license files differ")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    write_zip(args.out_dir / INSTALL_NAME, runtime)
    if args.source:
        write_zip(args.out_dir / SOURCE_NAME, required)


if __name__ == "__main__":
    main()
