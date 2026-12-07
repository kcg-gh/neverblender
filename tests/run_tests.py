# SPDX-License-Identifier: GPL-3.0-or-later
"""Launch independent, disposable Blender profiles. No user add-on changes."""
import argparse, hashlib, json, os, shutil, subprocess, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
p = argparse.ArgumentParser()
p.add_argument("--blender", required=True, type=Path)
archives = p.add_mutually_exclusive_group()
archives.add_argument("--zip", type=Path, default=root / "dist/neverblender-v5.0.0-rc.1.zip")
archives.add_argument("--baseline-zip", type=Path, help="locally obtained Vault 4.1.0 ZIP")
p.add_argument("--reports-dir", type=Path, default=root / "reports")
p.add_argument("--compiler", type=Path)
mode = p.add_mutually_exclusive_group()
mode.add_argument("--render", action="store_true")
mode.add_argument("--smoke", action="store_true")
args = p.parse_args()
args.blender = args.blender.resolve()
archive = (args.baseline_zip or args.zip).resolve()
if not archive.is_file():
    p.error(f"ZIP does not exist: {archive}. Build it with python scripts/package.py.")
if args.smoke and (args.baseline_zip or args.compiler):
    p.error("--smoke verifies the public release without an external compiler")
version = subprocess.check_output([args.blender, "--version"], stderr=subprocess.STDOUT).decode(errors="replace")
version = next(line.split()[1] for line in version.splitlines() if line.startswith("Blender "))
prefix = "baseline-" if args.baseline_zip else "smoke-" if args.smoke else "port-"
out = args.reports_dir.resolve() / (prefix + version)
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=root) as tmp:
    profile = Path(tmp)
    stage = profile / "output" / out.name
    stage.mkdir(parents=True)
    env = dict(os.environ, BLENDER_USER_RESOURCES=tmp, PYTHONNOUSERSITE="1")
    for key in ("SCRIPTS", "CONFIG", "DATAFILES", "EXTENSIONS"):
        path = profile / key.lower()
        path.mkdir()
        env["BLENDER_USER_" + key] = str(path)
    cmd = [args.blender, "--background", "--factory-startup", "--disable-autoexec",
           "--python-exit-code", "1", "--python", root / "tests/suite.py", "--",
           archive, stage, tmp, str(int(args.render)), str(int(args.smoke)),
           str(int(args.baseline_zip is not None))]
    result = subprocess.run(cmd, env=env, cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = result.stdout.replace(b'\r\r\n', b'\n')
    (stage / "blender.log").write_bytes(log)
    if args.compiler and (stage / "nvstatic.mdl").exists():
        # External acceptance is recorded separately from Blender results.
        target = profile / "compiled.mdl"
        probe = subprocess.run([args.compiler.resolve(), "-ce", stage / "nvstatic.mdl", target],
                               cwd=tmp, capture_output=True, timeout=60)
        ok = probe.returncode == 0 and target.exists() and target.read_bytes().startswith(bytes(4))
        (stage / "compiler.log").write_bytes(
            f"Binary output verified: {ok}, exit {probe.returncode}\n".encode() +
            probe.stdout + probe.stderr)
    manifest = {"blender":version, "archive":archive.name, "sha256":hashlib.sha256(archive.read_bytes()).hexdigest(),
                "exit":result.returncode, "files":sorted(f.name for f in stage.iterdir() if f.is_file())}
    (stage/"run.json").write_text(json.dumps(manifest,indent=2))
    shutil.copytree(stage, out, dirs_exist_ok=True)
    print(log.decode(errors="replace")[-2000:])
    raise SystemExit(result.returncode)
