#!/usr/bin/env node
/*
  Pictures of the whole map with the current pieces, without uploading anything:

    node preview.js          asks Studio (Edit mode) to run the map builders on a hidden copy, writes preview/layout.json
    blender -b --factory-startup -P preview.py -- all        renders preview/<view>.png from it

  It leaves the place as it was. Take a Studio turn first and pass it on in STUDIO_TURN.
*/
const { execFileSync } = require("child_process"), fs = require("fs"), path = require("path");
const root = path.join(__dirname, "../.."), out = path.join(__dirname, "preview");
fs.mkdirSync(out, { recursive: true });
const HOME = 'game:GetService("ServerStorage").MapPreview';
const quote = (t) => { let e = ""; while (t.includes("]" + e + "]") || t.endsWith("]" + e)) e += "="; return `[${e}[\n${t}]${e}]`; };
function describe(dir, name) {
  const kids = fs.readdirSync(dir).sort().map((f) => {
    const full = path.join(dir, f);
    if (fs.statSync(full).isDirectory()) return ["Config", "Util", "World"].includes(f) ? describe(full, f) : null;
    if (!f.endsWith(".luau") || f.includes(".server") || f.includes(".client")) return null;
    const text = fs.readFileSync(full, "utf8").replace(/\r\n/g, "\n")
      .replaceAll('game:GetService("ReplicatedStorage").Shared', HOME + ".Shared")
      .replaceAll('game:GetService("ServerScriptService").Server', HOME + ".Server")
      .replaceAll('game:GetService("ServerStorage"):FindFirstChild("MapModels")', HOME + ":FindFirstChild('MapModels')");
    return `{"ModuleScript",${JSON.stringify(f.slice(0, -5))},${quote(text)}}`;
  }).filter(Boolean);
  return `{"Folder",${JSON.stringify(name)},nil,{${kids.join(",")}}}`;
}
const info = JSON.parse(fs.readFileSync(path.join(__dirname, "models/AllMap.json"), "utf8"));
const rows = Object.entries(info).map(([n, m]) => `{"${n}","${m.item}",{${m.size}},{${m.offset}},${m.kind === "glow"}}`);
const code = `
local store = game:GetService("ServerStorage")
local old = store:FindFirstChild("MapPreview"); if old then old:Destroy() end
local home = Instance.new("Folder"); home.Name = "MapPreview"; home.Archivable = false
local function make(spec, parent)
  local i = Instance.new(spec[1]); i.Name = spec[2]
  if spec[3] then i.Source = spec[3] end
  for _, child in spec[4] or {} do make(child, i) end
  i.Parent = parent
end
local ok, result = pcall(function()
  make(${describe(path.join(root, "src/shared"), "Shared")}, home)
  make(${describe(path.join(root, "src/server"), "Server")}, home)
  local models = Instance.new("Folder"); models.Name = "MapModels"; models.Parent = home
  for _, row in {${rows.join(",")}} do
    local folder = models:FindFirstChild(row[2]) or Instance.new("Folder")
    folder.Name = row[2]; folder.Parent = models
    local p = Instance.new("Part"); p.Name = row[1]; p.Anchored = true
    p.Size = Vector3.new(unpack(row[3])); p.CFrame = CFrame.new(unpack(row[4])); p:SetAttribute("Mesh", row[1])
    if row[5] then p.Material = Enum.Material.Neon end
    p.Parent = folder
  end
  home.Parent = store
  -- LightingSetup would change the real sky, so it is left out
  home.Server.World.LightingSetup.Source = "return { Apply = function() end }"
  local map = require(home.Server.World.MapBuilder).Build()
  local rows, shapes = {}, { Ball = 1, Cylinder = 2, Block = 3 }
  local r = function(v) return math.round(v * 1000) / 1000 end
  local count = 0
  for _, p in map:GetDescendants() do
    if not p:IsA("BasePart") then continue end
    count += 1
    if p.Transparency > 0.9 then continue end
    local c = { p.CFrame:GetComponents() }
    for i, v in c do c[i] = r(v) end
    local mesh = p:GetAttribute("Mesh")
    table.insert(rows, table.concat({ mesh or "", mesh and 0 or p:IsA("Part") and shapes[p.Shape.Name] or 4, table.concat(c, " "), r(p.Size.X) .. " " .. r(p.Size.Y) .. " " .. r(p.Size.Z), p.Color:ToHex(), p.Material.Name, r(p.Transparency), p.Name }, "|"))
  end
  map:Destroy()
  shared.MapPreview = table.concat(rows, "\\n")
  return count .. " parts, " .. #rows .. " visible, " .. #shared.MapPreview .. " characters"
end)
home:Destroy()
return tostring(result)`;
const tmp = path.join(require("os").tmpdir(), "map-preview.luau");
const run = (text) => { fs.writeFileSync(tmp, text); return execFileSync("node", [path.join(root, "tools/studio.js"), "run", "Edit", tmp], { encoding: "utf8", maxBuffer: 1e8 }).replace(/\r?\n$/, ""); };
const status = run(code); console.log(status);
const size = +(status.match(/(\d+) characters/) || [])[1];
if (!size) process.exit(1);
let text = "";
for (let i = 0; i < size; i += 60000) text += run(`return "<<" .. shared.MapPreview:sub(${i + 1}, ${i + 60000}) .. ">>"`).match(/<<([\s\S]*)>>/)[1];
run("shared.MapPreview = nil"); fs.unlinkSync(tmp);
const parts = text.split("\n").map((l) => { const [mesh, shape, cf, sz, color, material, transparency, name] = l.split("|"); return { mesh, shape: +shape, cf: cf.split(" ").map(Number), size: sz.split(" ").map(Number), color, material, transparency: +transparency, name }; });
fs.writeFileSync(path.join(out, "layout.json"), JSON.stringify(parts));
console.log("saved " + parts.length + " parts to preview/layout.json");
