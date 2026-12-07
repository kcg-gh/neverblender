# Migration and validation

The port starts from the [Neverwinter Vault 4.1.0 release](../AUTHORS.md#source-record). It updates Blender API usage for geometry, materials, animation and tools while keeping the legacy add-on module and Aurora formats. See the [changelog](../CHANGELOG.md) for the migration changes.

## Compatibility matrix

| Blender build | Platform | Migration regression results |
| --- | --- | ---: |
| 5.3.0 · `02f0899d78e3` | Windows x64 | 40/40 |
| 4.5.17 LTS · `2f5ec98689b8` | Windows x64 | 40/40 |
| 4.0.0 · `878f71061b8e` | Windows x64 | 39/39 |

The original migration tests installed the same archive on all three builds. All 22 text exports matched across builds after normalizing line endings and removing the generated version/date and source blend filename. Blender 4.0 lacks Action slots, so the shared-slot check was skipped. The Vault 4.1.0 baseline passed 29/39 on 4.0.0. Of 19 common exports, 18 matched the baseline. The port’s changed export corrected the skin-weight row count after vertex splitting.

The suite covers geometry and normals, materials and textures, animation and rigs, walkmesh and tileset formats, ZIP installation and add-on lifecycle. Test input is generated from [synthetic fixtures in the suite](../tests/suite.py) using inline geometry, colors, animations and material data. No game installation, proprietary test assets or real external compiler is needed.

The candidate ZIP was rebuilt from the public tree and smoke-tested in an isolated 5.3.0 profile. Blender installed and enabled 5.0.0 and round-tripped a textured ASCII model through the normal import and export operators. Relative to the migration runtime, the staged runtime changes are dated notices, a link to the historical NWN Wiki guide, and removal of the upstream bug tracker entry from Blender’s add-on metadata. The [reporting guide](../CONTRIBUTING.md#reporting-issues) directs reports to this continuation.

## In-game scope

The [static modular longsword test](../README.md#in-game-validation) covered the Aurora Toolset and NWN:EE, including equipped use in combat. An earlier NWN:EE smoke check loaded a synthetic GUI mesh and checkerboard texture. Blender regression checks of animation, skinning and walkmeshes establish Blender-side coverage.

## Known limitations

- Binary MDL decompilation is unverified. A mock checks command substitution and temporary-file handling. An earlier external compiler probe produced no binary. The release ships no compiler or decompiler.
- In-game validation of animated and skinned models remains pending.
- In-game validation of walkmesh behavior and collision remains pending.
- Other Blender builds, operating systems and classic NWN in-game workflows remain unverified.
- Use one material per render node. Review topology-changing modifiers on animated vertex meshes and validate complex production rigs and custom shaders on representative assets.
