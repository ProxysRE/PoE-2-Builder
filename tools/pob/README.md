# Path of Building 2 integration

Upstream: https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2
Pinned release: v0.26.0 (3d6df1a6600976d50131baa5698e606f31e51db5), compatible with PoE2 1.0.
The submodule retains the upstream license and is not a modified copy.

```sh
git submodule update --init --recursive
```

PoB's native `src/Modules/BuildExportPoE2.lua` uses each allocated node's
`stringId` and `allocMode`. It must be the authority for converting character
trees to `.build`; the external website is not the authority.

For headless export, in an environment with LuaJIT and PoB runtime dependencies
(the upstream test container is `ghcr.io/pathofbuildingcommunity/pathofbuilding-tests:latest`):

```sh
cd vendor/PathOfBuilding-PoE2/src
LUA_PATH='../runtime/lua/?.lua;../runtime/lua/?/init.lua;;' luajit ../../../tools/pob/export.lua /absolute/input.xml /absolute/output.build
```

Input is a decoded PoB XML document, not a Base64 share code. Keep personal
character exports outside this public repository. Inspect the result's passive
IDs, weapon allocations, and point counts before importing it in-game.
No game client validation is implied.
