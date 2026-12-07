# Authors and provenance

- **Attila Györkös** (Attila Gyoerkoes in the source, `gyoerkaa` on GitHub, Symmetric on the Vault) authored the NeverBlender code used as this port’s base. The base is the 4.1.0 archive from the [Neverwinter Vault release page](https://neverwintervault.org/project/nwnee/other/tool/neverblender-40). See also the [author’s mdltools repository](https://github.com/gyoerkaa/mdltools).
- **SpacePope** authored the Blender 5 work credited by the [plenarius continuation](https://github.com/plenarius/neverblender#credits).
- **plenarius** maintains that separate GPL-3.0-or-later continuation. Its 4.5.9 source served as a compatibility reference for slotted Actions and groups, armature events, normals, and shader setup. The port’s source follows the Vault base and includes no vendored CleanModels package, PLT tools or other additional features from that continuation.

## Source record

| Source | Archive identity | SHA-256 |
| --- | --- | --- |
| Vault 4.1.0 | `neverblender_40-010.zip`, Vault file 293234 | `4c94dada3c3ab6fdd3cf34c8563b6f2355af156b6e850d416d7994d64fb78c5a` |
| Community 4.5.9 | `community.zip`, commit ID `46d3a9ebcc055886aceaecec37d543130008b799` recorded in the archive | `7549c254dcf6daeca5a93267cc4683a2c0d8181b4507ad6909422d1168e56050` |

The Vault version and GPL-3.0-or-later grant are in its add-on header. The community snapshot’s README declares GPL-3.0-or-later and identifies its contributors. Both archives shipped the same [license text](COPYING). The Vault archive identifies the exact base used here. A matching revision in the author’s public Git repository has not been established.

Original notices are preserved. Files modified for the port carry a dated notice, and the migration is summarized in the [changelog](CHANGELOG.md).
