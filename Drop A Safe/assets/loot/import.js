#!/usr/bin/env node
/*
  Uploads models/AllLoot.glb to the place owner's Roblox account and builds
  ReplicatedStorage.LootModels in the open Studio (Edit mode). Add "safes" to do the same
  with ../safes/models/AllSafes.glb and ReplicatedStorage.SafeModels, or "pets" for ../pets and PetModels.

    node import.js upload       uploads once and writes the asset id to roblox.json. PERMANENT: ask the owner first.
    node import.js upload safes
    node import.js build        inserts that asset and builds LootModels.<Id>; safe to repeat

  Needs, in Studio: Start Page > Background agents > Permissions, with this folder's `models`
  listed as an upload directory, and asset:read + asset:write allowed.
*/
const { spawn } = require("child_process"), fs = require("fs"), path = require("path");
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
const set = {
  loot: { dir: __dirname, file: "AllLoot", folder: "LootModels", name: "Drop A Safe loot" },
  safes: { dir: path.join(__dirname, "..", "safes"), file: "AllSafes", folder: "SafeModels", name: "Drop A Safe safes" },
  pets: { dir: path.join(__dirname, "..", "pets"), file: "AllPets", folder: "PetModels", name: "Drop A Safe pets" },
}[process.argv[3] || "loot"];
const RECORD = set && path.join(set.dir, "roblox.json");

async function upload() {
  if (fs.existsSync(RECORD)) throw new Error("roblox.json exists: already uploaded. Delete it only to upload a new, separate asset.");
  const user = (await luau("return tostring(game.CreatorType) .. ' ' .. game.CreatorId")).match(/User (\d+)/);
  if (!user) throw new Error("This place is not owned by a user account.");
  const scopes = ["asset:read", "asset:write"];
  const made = await call("open_cloud_invoke", {
    method: "POST", endpoint: "/assets/v1/assets", scopes,
    body: JSON.stringify({ request: { assetType: "Model", displayName: set.name, description: "Models for Drop A Safe", creationContext: { creator: { userId: user[1] } } } }),
    files: [{ name: "fileContent", path: path.join(set.dir, "models", set.file + ".glb") }],
  });
  console.log(made);
  const op = made.match(/operations\/([\w-]+)/);
  if (!op) throw new Error("No operation id in the reply. Check the account's assets before trying again.");
  fs.writeFileSync(RECORD, JSON.stringify({ operation: op[1] }, null, 1));
  for (let i = 0; i < 30; i++) {
    await sleep(4000);
    const state = await call("open_cloud_invoke", { method: "GET", endpoint: "/assets/v1/operations/" + op[1], scopes: ["asset:read"] });
    const id = state.match(/assetId\W+(\d+)/);
    if (id) { fs.writeFileSync(RECORD, JSON.stringify({ operation: op[1], assetId: id[1] }, null, 1)); return console.log(state); }
  }
  throw new Error("Still processing. The operation id is in roblox.json.");
}

async function build() {
  const { assetId } = JSON.parse(fs.readFileSync(RECORD));
  const info = fs.readFileSync(path.join(set.dir, "models", set.file + ".json"), "utf8");
  console.log(await call("insert_asset", { assetId, assetType: "Model", assetName: "LootImport", parentPath: "game.Workspace" }));
  console.log(await luau(`
local info = game:GetService("HttpService"):JSONDecode([==[${info}]==])
local source = workspace:FindFirstChild("LootImport", true)
assert(source, "LootImport was not inserted")
local found, texture = {}, ""
for _, d in source:GetDescendants() do
  if d:IsA("MeshPart") then
    found[d.Name] = d
    local sa = d:FindFirstChildWhichIsA("SurfaceAppearance")
    if d.TextureID ~= "" then texture = d.TextureID elseif sa and sa.ColorMap ~= "" then texture = sa.ColorMap end
  end
end
local neon = { ["8CFF3C"] = "3CDC14" } -- Neon washes light green out to yellow
local missing, folder = {}, Instance.new("Folder")
folder.Name = "${set.folder}"
for name, spec in info do
  local mesh = found[name] or found[name .. "_Node"]
  if not mesh then table.insert(missing, name) continue end
  local model = folder:FindFirstChild(spec.item)
  if not model then
    model = Instance.new("Model"); model.Name = spec.item; model.WorldPivot = CFrame.new(); model.Parent = folder
  end
  local p = mesh:Clone()
  p:ClearAllChildren()
  p.Name = spec.kind == "body" and "Body" or name:sub(#spec.item + 2)
  p.Size = Vector3.new(unpack(spec.size))
  p.CFrame = CFrame.new(unpack(spec.offset)) * CFrame.Angles(0, math.pi, 0) -- the importer turns each mesh to face +Z
  p.Anchored, p.CanCollide, p.CanTouch, p.CanQuery, p.Massless = true, false, false, false, true
  if spec.kind == "body" then
    p.TextureID, p.Color, p.Material = texture, Color3.new(1, 1, 1), Enum.Material.SmoothPlastic
  else
    p.TextureID, p.Color = "", Color3.fromHex(spec.kind == "glow" and neon[spec.color] or spec.color)
    p.Material = spec.kind == "glow" and Enum.Material.Neon or Enum.Material.Glass
    if spec.kind == "glass" then p.Transparency = 0.7 end
  end
  p.Parent = model
end
if #missing > 0 then folder:Destroy() return "NOT BUILT. Missing meshes: " .. table.concat(missing, ", ") end
local old = game.ReplicatedStorage:FindFirstChild("${set.folder}")
if old then old:Destroy() end
folder.Parent = game.ReplicatedStorage
source:Destroy()
game:GetService("ChangeHistoryService"):SetWaypoint("Built ${set.folder}")
return "built " .. #folder:GetChildren() .. " models, texture " .. texture`));
}

(async () => {
  if (!set) throw new Error("Unknown set. Use loot, safes or pets.");
  await send("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "loot-import", version: "1" } });
  child.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n');
  let list = [];
  for (let i = 0; i < 20 && !list.length; i++) { await sleep(500); list = JSON.parse(await call("list_roblox_studios")).studios || []; }
  if (list.length !== 1) throw new Error(list.length + " Studio windows are open, need exactly 1.");
  if (list[0].mode !== "Edit") throw new Error("Studio is playing. Wait until it is back in Edit mode.");
  studio = list[0];
  const command = { upload, build }[process.argv[2]];
  if (!command) throw new Error("Use: node import.js upload | build [safes | pets]");
  await command();
})().catch((e) => { console.error(e.message); process.exitCode = 1; }).finally(() => { child.kill(); setTimeout(() => process.exit(), 100); });
