#!/usr/bin/env node
/*
  Talks to an open Roblox Studio through its built-in MCP server (no extra installs).
  In Studio, turn on: Assistant > ... > Manage MCP Servers > Enable Studio as MCP server.

    node tools/studio.js list                         open Studio windows and their ids
    node tools/studio.js push [id]                    copy src/ into the place and rebuild the map
    node tools/studio.js run <Edit|Server|Client> <file.luau> [id]
    node tools/studio.js play | stop | log [id]
    node tools/studio.js fresh [id]                   play from zero, silent, without loading or saving (for tests)
    node tools/studio.js saved [id]                   play silent with a separate test save that does load and save
    node tools/studio.js click Shop.Panel.Tabs.CODES  press real buttons in a playtest, one after another
    node tools/studio.js two [id]                     two players against each other; opens extra windows (tests/two.server.lua)
    node tools/studio.js shot <file.png> [id]         picture of the viewport

  Several sessions sharing the one Studio window take turns:
    node tools/studio.js turn take "<your name>"      fails if someone else has it; lapses after 20 minutes
    node tools/studio.js turn done "<your name>"
    STUDIO_TURN="<your name>" node tools/studio.js ...   while a turn is taken, only its holder gets through
    node tools/studio.js push --only src/a.luau src/b    last commit plus just these paths, so nobody
                                                         else's half-finished files are loaded

  push replaces ReplicatedStorage.Shared, ServerScriptService.Server,
  StarterPlayerScripts.Client and Workspace.Map. It touches nothing else.
  The id can be left out when one Studio window is open.
*/
const { spawn, execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const ROOT = path.join(__dirname, "..");
const TARGETS = [
  ["src/shared", 'game:GetService("ReplicatedStorage")', "Shared"],
  ["src/server", 'game:GetService("ServerScriptService")', "Server"],
  ["src/client", 'game:GetService("StarterPlayer").StarterPlayerScripts', "Client"],
];

const TURN = path.join(os.tmpdir(), "mega-magnet-studio.turn"); // outside the repo, so other clones see it too
function holder() {
  if (!fs.existsSync(TURN) || Date.now() - fs.statSync(TURN).mtimeMs > 20 * 60000) return null;
  return fs.readFileSync(TURN, "utf8");
}
function turn(action, name) {
  if (!name || !["take", "done"].includes(action)) throw new Error('Use: turn take "<name>" | turn done "<name>"');
  const now = holder();
  if (now && now !== name) throw new Error("Studio is taken by " + now);
  if (action === "done") return fs.rmSync(TURN, { force: true });
  if (!now) fs.rmSync(TURN, { force: true }); // lapsed
  fs.writeFileSync(TURN, name, { flag: now ? "w" : "wx" }); // wx: two sessions can't both win
  console.log("your turn, " + name);
}
if (process.argv[2] === "turn") {
  try { turn(process.argv[3], process.argv[4]); } catch (error) { console.error(error.message); process.exitCode = 1; }
  return;
}
if (process.argv[2] !== "list" && holder() && holder() !== process.env.STUDIO_TURN) {
  console.error("Studio is taken by " + holder() + ". See: turn, at the top of tools/studio.js");
  process.exitCode = 1;
  return;
}

function findServer() {
  const versions = path.join(process.env.LOCALAPPDATA, "Roblox", "Versions");
  const found = fs.readdirSync(versions).map((v) => path.join(versions, v, "StudioMCP.exe")).filter((f) => fs.existsSync(f));
  if (!found.length) throw new Error("StudioMCP.exe not found. Is Roblox Studio installed?");
  return found.sort((a, b) => fs.statSync(b).mtimeMs - fs.statSync(a).mtimeMs)[0];
}

const child = spawn(findServer(), ["--stdio"], { stdio: ["pipe", "pipe", "ignore"] });
const waiting = {};
let nextId = 0;
let buffer = "";
child.stdout.on("data", (data) => {
  buffer += data;
  let end;
  while ((end = buffer.indexOf("\n")) >= 0) {
    const line = buffer.slice(0, end);
    buffer = buffer.slice(end + 1);
    try {
      const message = JSON.parse(line);
      if (waiting[message.id]) waiting[message.id](message);
    } catch {}
  }
});

function request(method, params) {
  return new Promise((resolve, reject) => {
    const id = ++nextId;
    const timer = setTimeout(() => reject(new Error(method + " timed out")), 240000);
    waiting[id] = (message) => {
      clearTimeout(timer);
      delete waiting[id];
      message.error ? reject(new Error(JSON.stringify(message.error))) : resolve(message.result);
    };
    child.stdin.write(JSON.stringify({ jsonrpc: "2.0", id, method, params }) + "\n");
  });
}

async function call(name, args) {
  const result = await request("tools/call", { name, arguments: args });
  const text = result.content.map((c) => c.text || "").join("\n");
  if (result.isError) throw new Error(text);
  return text;
}

// Longest-bracket Luau string that is safe for any source text
function quote(text) {
  let eq = "";
  while (text.includes("]" + eq + "]") || text.endsWith("]" + eq)) eq += "=";
  return `[${eq}[\n${text}]${eq}]`;
}

function describe(dir, name) {
  const children = fs.readdirSync(dir).sort().map((entry) => {
    const full = path.join(dir, entry);
    if (fs.statSync(full).isDirectory()) return describe(full, entry);
    const match = entry.match(/^(.*?)(\.server|\.client)?\.luau$/);
    if (!match) return null;
    const cls = { ".server": "Script", ".client": "LocalScript" }[match[2]] || "ModuleScript";
    return `{${JSON.stringify(cls)},${JSON.stringify(match[1])},${quote(fs.readFileSync(full, "utf8").replace(/\r\n/g, "\n"))}}`;
  });
  return `{"Folder",${JSON.stringify(name)},nil,{${children.filter(Boolean).join(",")}}}`;
}

// A copy of the last commit's src with only the given paths from the working folder on top
function only(paths) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "mega-magnet-"));
  execFileSync("git", ["archive", "--format=zip", "-o", path.join(dir, "src.zip"), "HEAD", "src"], { cwd: ROOT });
  execFileSync("powershell", ["-NoProfile", "-Command", "$ProgressPreference='SilentlyContinue'; Expand-Archive -LiteralPath $env:ZIP -DestinationPath $env:OUT"], { env: { ...process.env, ZIP: path.join(dir, "src.zip"), OUT: dir } });
  for (const p of paths) {
    const relative = path.relative(ROOT, path.resolve(ROOT, p));
    if (!relative.startsWith("src" + path.sep)) throw new Error("Not inside src: " + p);
    fs.rmSync(path.join(dir, relative), { recursive: true, force: true });
    if (fs.existsSync(path.join(ROOT, relative))) fs.cpSync(path.join(ROOT, relative), path.join(dir, relative), { recursive: true });
  }
  return dir;
}

async function push(id, root) {
  for (const [dir, parent, name] of TARGETS) {
    const code = `
local function make(spec, parent)
  local i = Instance.new(spec[1]); i.Name = spec[2]
  if spec[3] then i.Source = spec[3] end
  for _, child in spec[4] or {} do make(child, i) end
  i.Parent = parent
end
local parent = ${parent}
local old = parent:FindFirstChild(${JSON.stringify(name)})
if old then old:Destroy() end
make(${describe(path.join(root, dir), name)}, parent)
return "pushed ${name}"`;
    console.log(await call("execute_luau", { studio_id: id, datamodel_type: "Edit", code }));
  }
  console.log(await call("execute_luau", { studio_id: id, datamodel_type: "Edit", code: `
local old = workspace:FindFirstChild("Map")
if old then old:Destroy() end
-- Cloned so an earlier require of the same module is not reused
local shared = game.ReplicatedStorage.Shared
local fresh = shared:Clone(); shared:Destroy(); fresh.Parent = game.ReplicatedStorage
local builder = game.ServerScriptService.Server.World.MapBuilder:Clone()
local map = require(builder).Build()
map.Parent = workspace
return "built the map: " .. #map:GetDescendants() .. " objects"` }));
}

(async () => {
  const [command, ...args] = process.argv.slice(2);
  const paths = args.includes("--only") ? args.splice(args.indexOf("--only")).slice(1) : null;
  await request("initialize", { protocolVersion: "2024-11-05", capabilities: {}, clientInfo: { name: "studio-tool", version: "1" } });
  child.stdin.write(JSON.stringify({ jsonrpc: "2.0", method: "notifications/initialized" }) + "\n");
  let studios = [];
  for (let tries = 0; tries < 30 && !studios.length; tries++) { // the server needs a moment to find Studio
    await new Promise((resolve) => setTimeout(resolve, 500));
    studios = JSON.parse(await call("list_roblox_studios", {})).studios || [];
  }
  if (command === "list") return console.log(studios);

  const id = command !== "click" && args[{ run: 2, shot: 1 }[command] || 0] || (studios.length === 1 && studios[0].id);
  if (!id) throw new Error(studios.length ? "Several Studio windows are open. Pass an id from: list" : "No Studio window is connected.");
  const mode = (studios.find((s) => s.id === id) || {}).mode;
  if (["push", "play", "fresh", "saved", "two"].includes(command) && mode !== "Edit") throw new Error("Studio is playing (" + mode + "). Stop first, in case someone is mid-game.");
  if (command === "push") {
    const root = paths ? only(paths) : ROOT;
    await push(id, root);
    if (paths) fs.rmSync(root, { recursive: true });
  }
  else if (command === "run") console.log(await call("execute_luau", { studio_id: id, datamodel_type: args[0], code: fs.readFileSync(args[1], "utf8") }));
  else if (["play", "fresh", "saved", "stop"].includes(command)) {
    const set = (on) => `local s = game:GetService("ServerStorage") s:SetAttribute("FreshSave", ${on === "fresh" || "nil"}) s:SetAttribute("TestStore", ${on === "saved" ? '"_Test"' : "nil"}) game:GetService("ReplicatedStorage"):SetAttribute("Muted", ${on ? "true" : "nil"})`;
    if (command !== "stop") await call("execute_luau", { studio_id: id, datamodel_type: "Edit", code: set(command === "play" ? null : command) });
    console.log(await call("start_stop_play", { studio_id: id, is_start: command !== "stop" }));
    if (command === "stop") await call("execute_luau", { studio_id: id, datamodel_type: "Edit", code: set(null) }).catch(() => console.log("Could not clear the test settings, run: play"));
  }
  else if (command === "two") {
    // Both scripts are only in the place while the test runs
    const read = (name) => quote(fs.readFileSync(path.join(ROOT, "tests", name), "utf8").replace(/\r\n/g, "\n"));
    console.log(await call("execute_luau", { studio_id: id, datamodel_type: "Edit", code: `
local flags = { [game:GetService("ServerStorage")] = "FreshSave", [game:GetService("ReplicatedStorage")] = "Muted" }
local added = {}
local function add(class, source, parent)
  local s = Instance.new(class); s.Name = "TwoPlayerTest"; s.Source = source; s.Parent = parent
  table.insert(added, s)
end
for service, flag in flags do service:SetAttribute(flag, true) end
add("Script", ${read("two.server.lua")}, game:GetService("ServerScriptService"))
add("LocalScript", ${read("two.client.lua")}, game:GetService("StarterPlayer").StarterPlayerScripts)
local ok, result = pcall(function() return game:GetService("StudioTestService"):ExecuteMultiplayerTestAsync(2, "two") end)
for _, s in added do s:Destroy() end
for service, flag in flags do service:SetAttribute(flag, nil) end
return tostring(result)` }));
  }
  else if (command === "shot") {
    const playing = !JSON.stringify(studios.find((s) => s.id === id)).includes('"mode":"Edit"');
    const result = await request("tools/call", { name: "screen_capture", arguments: { studio_id: id, capture_id: "ScreenCapture_1", datamodel_type: playing ? "Client" : "Edit" } });
    const image = result.content.find((c) => c.type === "image");
    if (!image) throw new Error(JSON.stringify(result.content));
    fs.writeFileSync(args[0], Buffer.from(image.data, "base64"));
    console.log("saved " + args[0]);
  } else if (command === "click") {
    // Inside the game view only: the PC's own mouse does not move
    const actions = args.flatMap((p) => [{ action: "mouseButtonClick", mouse_button: "left", instance_path: "LocalPlayer.PlayerGui." + p }, { action: "wait", wait_time_ms: 700 }]);
    console.log(await call("user_mouse_input", { studio_id: id, datamodel_type: "Client", actions }));
  } else if (command === "log") console.log(await call("get_console_output", { studio_id: id }));
  else throw new Error("Unknown command. See the top of tools/studio.js");
})().catch((error) => { console.error(error.message); process.exitCode = 1; }).finally(() => { child.kill(); setTimeout(() => process.exit(), 100); });
