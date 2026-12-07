# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare normalized text exports from successful port test runs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FORMATS = {".mdl", ".wok", ".dwk", ".pwk", ".set", ".mtr"}


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def exports(folder):
    manifest = read_json(folder / "run.json")
    return {
        name: [
            line for line in (folder / name).read_text(encoding="utf-8").splitlines()
            if not line.startswith(("# NeverBlender ", "filedependancy "))
        ]
        for name in manifest["files"]
        if Path(name).suffix in FORMATS
    }


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reports-dir", type=Path, default=ROOT / "reports")
    parser.add_argument("--zip", type=Path, default=ROOT / "dist/neverblender-v5.0.0-rc.1.zip")
    parser.add_argument("--baseline-report", type=Path, help="optional Vault 4.1.0 report directory")
    args = parser.parse_args()
    folders = sorted(args.reports_dir.glob("port-*"))
    require(len(folders) >= 2, "Run the suite on at least two Blender versions first.")
    digest = sha256(args.zip.read_bytes()).hexdigest()
    with ZipFile(args.zip) as archive:
        runtime = ROOT / "neverblender"
        expected = sorted(f"neverblender/{path.name}" for path in runtime.iterdir()
                          if path.is_file() and (path.suffix == ".py" or path.name == "COPYING"))
        require(sorted(archive.namelist()) == expected, "Unexpected ZIP members.")
        for name in expected:
            require(archive.read(name) == (ROOT / name).read_bytes(), f"ZIP differs from source: {name}")

    reference = exports(folders[0])
    require(len(reference) == 22, "Expected 22 text exports from the full suite.")
    for folder in folders:
        manifest = read_json(folder / "run.json")
        tests = read_json(folder / "results.json")
        require(manifest["sha256"] == digest and manifest["exit"] == 0,
                f"Run failed or used a different ZIP: {folder}")
        require(len(tests) >= 37 and all(result == "PASS" for result in tests.values()),
                f"Missing checks or failures: {folder}")
        actual = exports(folder)
        require(actual.keys() == reference.keys(), f"Export set differs: {folder}")
        for name, lines in actual.items():
            require(lines == reference[name], f"Export differs: {folder / name}")
        print(f"{folder.name}: {len(tests)} checks passed, {len(actual)} normalized exports matched")

    if args.baseline_report:
        baseline = exports(args.baseline_report)
        require(len(baseline) == 19 and baseline.keys() <= reference.keys(),
                "Unexpected Vault 4.1.0 export set.")
        differences = {name for name, lines in baseline.items() if lines != reference[name]}
        require(differences == {"split.mdl"} and "  weights 6" in reference["split.mdl"],
                f"Unexpected changes against Vault 4.1.0: {sorted(differences)}")
        print("Vault 4.1.0: 18 exports matched, split.mdl has the expected weight-row fix")


if __name__ == "__main__":
    main()
