-- Run from vendor/PathOfBuilding-PoE2/src, with the upstream runtime.
local source, target = arg[1], arg[2]
assert(source and target, "usage: export.lua input.xml output.build")
local fh = assert(io.open(source, "rb"))
local xml = fh:read("*a")
fh:close()
assert(xml:find("<PathOfBuilding", 1, true), "expected decoded PoB XML")
dofile("HeadlessWrapper.lua")
assert(type(loadBuildFromXML) == "function", "PoB startup failed")
loadBuildFromXML(xml, "Proxys - native planner export")
assert(build and build.spec and build.spec.allocNodes, "build did not load")
local exporter = require("Modules.BuildExportPoE2")
local result, err = exporter.WriteFile(build, target, {
    name = "Proxys - native planner export",
    author = "Proxys",
    useGeneratedItemText = false
})
assert(result, err)
print(result)
