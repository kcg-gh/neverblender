# Changelog

## v5.0.0-rc.1 · 2026-12-07

First public release candidate of the unofficial compatibility port from NeverBlender 4.1.0. Blender reports add-on version **5.0.0**.

- Use Blender’s current Action slot and channel APIs while retaining Blender 4.0 compatibility. Restore armature events, preserve key handles when moving keys, and bind light animation to light data.
- Update normals, sharp edges and color attributes. Keep exported skin weights and danglymesh data aligned with exported geometry. Correct animmesh sampling and shape interpolation.
- Update material surface settings and shader height paths. Preserve MTR parameters during import and material matching.
- Fix tile slicing, headless minimaps, batch model-root selection and supermodel paths. Isolate temporary files for optional external decompilation and report malformed input and conversion errors.
- Keep the legacy add-on ZIP and module name. Include the license, source, reproducible packaging and synthetic regression tests. The release includes no third-party binaries.

See the [migration and validation summary](docs/validation.md) for tested builds, asset comparisons and open validation work.
