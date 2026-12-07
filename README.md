# NeverBlender 5.0.0

NeverBlender is a Blender add-on for creating and editing Aurora models for Neverwinter Nights and Neverwinter Nights Enhanced Edition (NWN:EE). This **unofficial compatibility continuation** of Attila Györkös’s NeverBlender 4.1.0 keeps the existing asset workflow usable on newer Blender releases. It has no official upstream endorsement. See [authors and provenance](AUTHORS.md).

## Compatibility

The target builds are Blender **5.3.0**, **4.5.17 LTS** and **4.0.0**, tested on Windows x64. See the [compatibility matrix and known limitations](docs/validation.md). The GitHub release candidate is tagged **`v5.0.0-rc.1`**. Blender displays the internal add-on version **5.0.0**.

## Installation

1. Download `neverblender-v5.0.0-rc.1.zip` from this repository’s **Releases** tab or build it below. Leave it zipped.
2. In Blender, open **Edit → Preferences → Add-ons** and choose **Install from Disk** from the upper-right menu. Blender 4.0 calls this **Install**.
3. Select the ZIP, enable **Import-Export: Neverblender**, and verify version **5.0.0** in the add-on details.
4. Use **File → Import → Aurora Model (.mdl)**. To export, select a model root or one of its children and use **File → Export → Aurora Model (.mdl)**.

Use a separate Blender profile to evaluate this package alongside an existing NeverBlender installation. Both use the `neverblender` module name.

## Download

[Download NeverBlender v5.0.0-rc.1](../../releases/tag/v5.0.0-rc.1)

This is a public release candidate for testing and community feedback.

## Asset workflows

- Import, edit and export ASCII MDL geometry, materials and animations, including skinned meshes and armature tooling.
- Work with MTR material files, PWK/DWK/WOK walkmeshes and SET tilesets.
- Keep textures, MTR files and walkmesh companions alongside their model during import. Use one material per render node when exporting.

ASCII workflows require only Blender. Binary MDL import uses a separately supplied external decompiler and remains unverified. In-game validation of animated or skinned models, walkmeshes and collision is pending. Other Blender builds and operating systems remain unverified. The [NeverBlender guide on the NWN Wiki](https://nwn.wiki/spaces/NWN1/pages/12027194/NeverBlender-Old) describes older releases and provides background on these workflows.

## In-game validation

*The Profane Inquisitor*, an original modular longsword made in an independent Antigravity experiment with Blender 5.3 and NeverBlender 5.0.0, was tested by the project user in the Aurora Toolset and NWN:EE. The Toolset recognized the resources and assembled the components. Textures, inventory icons and ground appearance rendered correctly. The sword equipped, attached to the hand in the intended orientation and was used in combat. This validates the static modular weapon workflow.

Optional user-provided screenshots with publication permission can be placed in `docs/screenshots/`.

## Build and test

Run from the repository root with Python 3.10+ and a local Blender executable. Replace the path passed to `--blender` with the executable for your platform.

```powershell
python scripts/package.py
python tests/run_tests.py --blender "<path-to-blender>" --smoke
python tests/run_tests.py --blender "<path-to-blender>" --render
```

The smoke check installs the ZIP in an isolated profile, enables the add-on and round-trips a synthetic textured model. The full suite generates its own fixtures and saves results under `reports/`. Run the full suite with each target Blender executable, then run `python tests/compare.py` to compare normalized exports.

`python scripts/package.py --source` writes both ZIPs and their SHA-256 sidecars to `dist/`. Use `--out-dir <directory>` to stage them elsewhere. The build fixes ZIP metadata and stores exact source bytes without compression for repeatability across platforms.

## Issues and license

Use **Issues → New issue** in this repository. See the [reporting guide](CONTRIBUTING.md#reporting-issues), [issue templates](.github/ISSUE_TEMPLATE), and [GitHub’s issue instructions](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/creating-an-issue).

NeverBlender and this continuation are distributed under **GPL-3.0-or-later**. The install ZIP contains the runtime Python source and license. The separate source ZIP also includes build tooling, tests and documentation. See [COPYING](COPYING) and the [changelog](CHANGELOG.md).
