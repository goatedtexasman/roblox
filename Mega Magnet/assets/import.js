#!/usr/bin/env node
/*
  Puts the models in models/All.glb into the open Mega Magnet Studio (Edit mode).

    node import.js upload <studio id>   uploads what roblox.json does not list yet. PERMANENT: ask the owner first.
    node import.js build <studio id>    builds ReplicatedStorage.RigModels and writes RigModels.model.json, which
                                        `rojo build` puts in the place file; safe to repeat

  Studio ids: node ../tools/studio.js list. Needs, in Studio's MCP permissions: this folder's `models`
  as an upload directory, and asset:read + asset:write.
  After changing a model: build.py, pack.py, move roblox.json aside, upload, build.
*/
const { spawn } = require("child_process"), fs = require("fs"), path = require("path");
const RECORD = path.join(__dirname, "roblox.json"), MODELS = path.join(__dirname, "models");
const info = JSON.parse(fs.readFileSync(path.join(MODELS, "All.json"), "utf8"));
const uploads = [["All", "Model", "Mega Magnet models", "All.glb"]];
for (const m of Object.values(info)) if (m.group === "paint")
  for (const kind of ["rusty", "clean"]) uploads.push([`${m.name}_${kind}`, "Decal", `Mega Magnet ${m.item} ${kind}`, `${m.name}_${kind}.png`]);

const versions = path.join(process.env.LOCALAPPDATA, "Roblox", "Versions");
const exe = fs.readdirSync(versions).map((v) => path.join(versions, v, "StudioMCP.exe")).filter((f) => fs.existsSync(f))
  .sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0];
const child = spawn(exe, ["--stdio"], { stdio: ["pipe", "pipe", "ignore"] });
let buffer = "", next = 0; const waiting = {};
child.stdout.on("data", (d) => {
  buffer += d; let end;
  while ((end = buffer.indexOf("\n")) >= 0) {
    try { const m = JSON.parse(buffer.slice(0, end)); if (waiting[m.id]) waiting[m.id](m); } catch {}
    buffer = buffer.slice(end + 1);
  }
});
const send = (method, params) => new Promise((r) => { const id = ++next; waiting[id] = r; child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n"); });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let studio;
async function call(name, args = {}) {
  const m = await send("tools/call", { name, arguments: { ...(studio && { studio_id: studio.id }), ...args } });
  const text = m.error ? JSON.stringify(m.error) : m.result.content.map((c) => c.text || "").join("\n");
  if (m.error || m.result.isError) throw new Error(name + ": " + text);
  return text;
}
const luau = (code) => call("execute_luau", { datamodel_type: "Edit", code });
const read = () => (fs.existsSync(RECORD) ? JSON.parse(fs.readFileSync(RECORD)) : {});
const save = (key, value) => fs.writeFileSync(RECORD, JSON.stringify({ ...read(), [key]: value }, null, 1));

async function upload() {
  const user = (await luau('return "user " .. game:GetService("StudioService"):GetUserId()')).match(/user (\d+)/);
  if (!user || user[1] === "0") throw new Error("Nobody is signed in to Studio.");
  for (const [key, assetType, displayName, file] of uploads) {
    let entry = read()[key];
    if (entry && entry.assetId) { console.log(key + " is already uploaded"); continue; }
    if (!entry) {
      const made = await call("open_cloud_invoke", {
        method: "POST", endpoint: "/assets/v1/assets", scopes: ["asset:read", "asset:write"],
        body: JSON.stringify({ request: { assetType, displayName, description: "Models for Mega Magnet", creationContext: { creator: { userId: user[1] } } } }),
        files: [{ name: "fileContent", path: path.join(MODELS, file) }],
      });
      const op = made.match(/operations\/([\w-]+)/);
      if (!op) throw new Error("No operation id in the reply. Check the account's assets before trying again: " + made);
      save(key, entry = { operation: op[1] });
    }
    for (let i = 0; i < 30 && !entry.assetId; i++) {
      await sleep(3000);
      const state = await call("open_cloud_invoke", { method: "GET", endpoint: "/assets/v1/operations/" + entry.operation, scopes: ["asset:read"] });
      const id = state.match(/assetId\W+(\d+)/);
      if (id) save(key, entry = { ...entry, assetId: id[1] });
    }
    if (!entry.assetId) throw new Error(key + " is still processing. Run upload again: it carries on from roblox.json.");
    console.log(key + " uploaded: " + entry.assetId);
  }
}

async function build() {
  const record = read();
  await luau('for _, d in workspace:GetChildren() do if d.Name:match("^RigImport") then d:Destroy() end end');
  const decals = {};
  for (const [key, assetType] of uploads) {
    if (!(record[key] && record[key].assetId)) throw new Error(key + " is not uploaded yet");
    if (assetType === "Decal") decals[key] = record[key].assetId;
    else await call("insert_asset", { assetId: record[key].assetId, assetType, assetName: "RigImport_" + key, parentPath: "game.Workspace" });
  }
  const out = await luau(`
local info = game:GetService("HttpService"):JSONDecode([==[${JSON.stringify(info)}]==])
local found, textures, pictures = {}, {}, {}
for _, root in workspace:GetChildren() do
  if not root.Name:match("^RigImport") then continue end
  local all = root:GetDescendants(); table.insert(all, root)
  for _, d in all do
    if d:IsA("MeshPart") then
      local name = info[d.Name] and d.Name or d.Name:gsub("_Node$", "")
      found[name] = d
      local sa = d:FindFirstChildWhichIsA("SurfaceAppearance")
      local texture = d.TextureID ~= "" and d.TextureID or sa and sa.ColorMap or ""
      if info[name] and texture ~= "" then textures[info[name].item] = texture end
    end
  end
end
-- A decal's id is not a picture: TextureID needs the image id that the decal points to
for key, id in game:GetService("HttpService"):JSONDecode([==[${JSON.stringify(decals)}]==]) do
  local decal = game:GetObjects("rbxassetid://" .. id)[1]
  pictures[key] = decal.Texture
  decal:Destroy()
end
local folder, rows = Instance.new("Folder"), {}
folder.Name = "RigModels"
for name, spec in info do
  local mesh = assert(found[name], "missing mesh " .. name)
  local model = folder:FindFirstChild(spec.item)
  if not model then
    model = Instance.new("Model"); model.Name = spec.item; model.Parent = folder
  end
  local p = mesh:Clone()
  p:ClearAllChildren()
  p.Name = spec.group
  p.Size = Vector3.new(unpack(spec.size))
  p.CFrame = CFrame.new(unpack(spec.offset)) * CFrame.Angles(0, math.pi, 0) -- the importer turns each mesh to face +Z
  p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.Massless = true, false, false, false, true
  p.Material, p.Color, p.TextureID, p.Transparency = Enum.Material.SmoothPlastic, Color3.new(1, 1, 1), "", 0
  if spec.group == "glass" then
    p.Material, p.Color, p.Transparency = Enum.Material.Glass, Color3.fromHex("BFE6F2"), 0.6
  elseif spec.group == "paint" then
    p.Color = Color3.fromRGB(140, 95, 70)
    -- Overlay lets the Color show where the picture is see-through. A plain TextureID draws black there.
    -- Scripts can't set ColorMap in a live game, so both skins are built here and Rig puts one on.
    local skins = Instance.new("Folder")
    skins.Name = "Skins"
    for _, kind in { "Rusty", "Clean" } do
      local skin = Instance.new("SurfaceAppearance")
      skin.Name, skin.AlphaMode = kind, Enum.AlphaMode.Overlay
      skin.ColorMap = assert(pictures[name .. "_" .. kind:lower()], "missing " .. kind .. " picture")
      skin.Parent = skins
    end
    skins.Parent = p
  else
    p.TextureID = assert(textures[spec.item], "missing texture for " .. spec.item)
  end
  p.Parent = model
  table.insert(rows, { item = spec.item, group = spec.group, mesh = p.MeshId, texture = p.TextureID, initial = { p.MeshSize.X, p.MeshSize.Y, p.MeshSize.Z },
    size = spec.size, offset = spec.offset, color = { p.Color.R, p.Color.G, p.Color.B }, material = p.Material.Name, transparency = p.Transparency,
    skins = p:FindFirstChild("Skins") and { p.Skins.Rusty.ColorMap, p.Skins.Clean.ColorMap } })
end
local old = game.ReplicatedStorage:FindFirstChild("RigModels")
if old then old:Destroy() end
folder.Parent = game.ReplicatedStorage
for _, root in workspace:GetChildren() do if root.Name:match("^RigImport") then root:Destroy() end end
game:GetService("ChangeHistoryService"):SetWaypoint("Built RigModels")
return "ROWS" .. game:GetService("HttpService"):JSONEncode(rows) .. "END"`);
  const rows = JSON.parse(out.slice(out.indexOf("ROWS") + 4, out.lastIndexOf("END")));
  const items = {};
  for (const r of rows.sort((a, b) => (a.item + a.group < b.item + b.group ? -1 : 1))) (items[r.item] ||= []).push({
    Name: r.group, ClassName: "MeshPart",
    Properties: {
      MeshId: r.mesh, TextureID: r.texture, InitialSize: r.initial, Size: r.size, Color: r.color, Material: r.material, Transparency: r.transparency,
      CFrame: [...r.offset, -1, 0, 0, 0, 1, 0, 0, 0, -1], // turned round, as above
      Anchored: true, CanCollide: false, CanTouch: false, CanQuery: false, Massless: true,
    },
    ...(r.skins && { Children: [{ Name: "Skins", ClassName: "Folder", Children: ["Rusty", "Clean"].map((Name, i) => ({
      Name, ClassName: "SurfaceAppearance", Properties: { ColorMap: r.skins[i], AlphaMode: "Overlay" },
    })) }] }),
  });
  fs.writeFileSync(path.join(__dirname, "RigModels.model.json"), JSON.stringify({
    ClassName: "Folder", Children: Object.entries(items).map(([Name, Children]) => ({ Name, ClassName: "Model", Children })),
  }, null, 1));
  console.log("built " + Object.keys(items).join(", "));
}

(async () => {
  const command = { upload, build }[process.argv[2]];
  if (!command || !process.argv[3]) throw new Error("Use: node import.js upload | build <studio id>");
  await send("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "rig-import", version: "1" } });
  child.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n');
  let list = [];
  for (let i = 0; i < 20 && !list.length; i++) { await sleep(500); list = JSON.parse(await call("list_roblox_studios")).studios || []; }
  studio = list.find((s) => s.id === process.argv[3]);
  if (!studio) throw new Error("That Studio window is not open.");
  if (studio.mode !== "Edit") throw new Error("Studio is playing. Wait until it is back in Edit mode.");
  await command();
})().catch((e) => { console.error(e.message); process.exitCode = 1; }).finally(() => { child.kill(); setTimeout(() => process.exit(), 100); });
