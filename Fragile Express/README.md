# Fragile Express: gameplay scripts

Server-authoritative Luau for the MVP loop: take an order, aim and charge a launcher, fly the package (or yourself), land it in the Drop Zone, get paid, upgrade. System and remote names follow the design doc's "System names for scripting and UI" table. Tuning numbers are the doc's first-pass values. Anything the doc didn't pin down is marked `GUESS` in the code.

## Where each file goes

| File | Studio location | Type |
|---|---|---|
| `src/shared/Config.luau` | ReplicatedStorage › Shared › Config | ModuleScript |
| `src/shared/LaunchMath.luau` | ReplicatedStorage › Shared › LaunchMath | ModuleScript |
| `src/shared/Remotes.luau` | ReplicatedStorage › Shared › Remotes | ModuleScript |
| `src/server/Main.server.luau` | ServerScriptService › Server › Main | Script |
| `src/server/Services/*.luau` | ServerScriptService › Server › Services › (file name) | ModuleScript each |
| `src/client/LauncherController.client.luau` | StarterPlayer › StarterPlayerScripts › Client › LauncherController | LocalScript |
| `src/client/RagdollClient.client.luau` | StarterPlayer › StarterPlayerScripts › Client › RagdollClient | LocalScript |
| `src/client/DevHUD.client.luau` | StarterPlayer › StarterPlayerScripts › Client › DevHUD | LocalScript (debug only) |

The object name is the file name without `.luau`, `.server` or `.client`. With Rojo, `rojo serve default.project.json` maps everything for you.

## Try it in 2 minutes

1. Open a new Baseplate place and add the scripts (Rojo or by hand, as above).
2. Press Play. With nothing tagged `Launcher`, **DevMapBuilder** builds a greybox Depot with an Order Board, a Slingshot, a Cannon, 3 Main Street and 3 Suburbs Drop Zones, and hay bales.
3. Take an order from the DevHUD on the right (or the Order Board prompt), walk to the Slingshot, press **E** to use it.
4. Aim with the camera, hold **click / Space / R2** to charge, release to fire. **F** switches Package and Self launch, **X** leaves.
5. To test saving, turn on Game Settings › Security › Enable Studio Access to API Services.

When the real map is in, set `Config.BuildDevMapIfEmpty = false` and `Config.ShowDevHUD = false`.

## Map setup (for the builder)

| Tag | On | Notes |
|---|---|---|
| `Launcher` | Model with `Base` and `Barrel` parts | Base's front is its -Z. Barrel points along its -Z and turns around its own centre. Attribute `Tier` = `Slingshot`, `Cannon` or `MegaCannon`. |
| `OrderBoard` | BasePart or Model | The server adds the "Orders" prompt. |
| `DropZone` | Invisible upright block at the zone centre | Attributes `Zone` (1 = Main Street, 2 = Suburbs...) and `DestinationName`. Optional `Radius` and `BullseyeRadius`. Don't use a rotated cylinder for this part; put the visible pad next to it. |
| `SoftSurface` | Hay bales, awnings, trampolines, pools | Halves impact damage. Attribute `Soft = true` works too. |

Package art: put a Part, or a welded Model with a PrimaryPart, named after the package id (`Socks`, `Pizza`, `FishTank`, `China`, `EggCrate`, `GrandPiano`) in ServerStorage › Packages. Without one you get a coloured block.

## Server systems

| System | Does |
|---|---|
| DataService | DataStore load/save, the only place data changes. Fires `Changed`. |
| CrewService | Shared crew company: the host's wallet, upgrades and launchers. `JoinCrew`. |
| EconomyService | Delivery Result lookup, payout formula, crew pay, 2x Cash pass. |
| UpgradeService | `BuyUpgrade` for Power, Aim Assist, Bubble Wrap, Reload and launcher tiers. |
| OrderService | 3 orders per crew, accept, timers, resolving deliveries. |
| PackageService + PackageIntegrity | Spawns packages, impact damage, settle/miss detection, carried packages. |
| DropZone | Zone registry and the inside/bullseye check. |
| LauncherSystem | Operating launchers, aim, charge, cooldown, firing. |
| RagdollService | Self-launch ragdoll and recovery after 2 s still. |
| DevMapBuilder | Greybox test map. |

## UI contract

### Remotes (ReplicatedStorage.Remotes)

Use `require(ReplicatedStorage.Shared.Remotes).Get(name)`. "(doc)" means the name comes from the design doc.

**Client to server**

| Remote | Args |
|---|---|
| `AcceptOrder` (doc) | `offerId: string`, or `nil` to drop the active order |
| `JoinCrew` (doc) | `hostUserId: number`, or `nil` to go solo |
| `LaunchRequest` (doc) | `"Charge"`, `"Release", serverTimeAtRelease`, `"Cancel"`, `"Exit"`, `"Mode", "Package"/"Self"` |
| `BuyUpgrade` (doc) | `"Power"`, `"AimAssist"`, `"BubbleWrap"`, `"Reload"`, `"Cannon"`, `"MegaCannon"` (host only) |
| `AimLauncher` (unreliable) | `yaw, pitch` in degrees. Sent by LauncherController only. |

**Server to client**

| Remote | Payload |
|---|---|
| `DeliveryResolved` (doc) | `{ OrderId, Result, Reason?, PackageName, DestinationName, IntegrityFraction, Bullseye, Stars, Payout?, Paid, Position, OrderContinues }`. `Result` is Perfect, Good, Dented, Broken or Missed. `Reason` is OutsideZone, DidNotSettle, Lost, UpsideDown, TimeUp or CarrierLeft. `Payout` = `{ Base, ZoneMultiplier, ResultPay, Bullseye, CrewBonus, DoubleCash, Total }`. `Paid[tostring(userId)] = { Cash, Stars }`. |
| `OrdersUpdated` | `{ HostUserId, Offers = { OrderInfo }, Active = OrderInfo? }`. OrderInfo = `{ Id, PackageType, PackageName, Integrity, Weight, Rule, Zone, ZoneName, DestinationName, DropZonePosition, BasePay, EstimatedPay, TimeLimit, Deadline, Attempts }` |
| `OpenOrderBoard` | none. The player used the board prompt. |
| `PackageDamaged` | `{ PackageId, OrderId, Integrity, MaxIntegrity, Damage, Position }`, sent to all clients |
| `Launched` | `{ Launcher, UserId, Mode, Power, Velocity, PackageId? }`, sent to all clients (for VFX/SFX) |
| `Notify` | `text, kind` where kind is `"info"`, `"good"` or `"bad"` |

### Player attributes (read only)

- **Personal:** `Cash`, `Stars`, `Deliveries`, `DataLoaded`, `HasDoubleCash`
- **Crew company (the host's):** `CrewHostUserId`, `CrewSize`, `CompanyCash`, `ZoneUnlocked`, `Upgrade_Power`, `Upgrade_AimAssist`, `Upgrade_BubbleWrap`, `Upgrade_Reload`, `OwnsLauncher_Slingshot`, `OwnsLauncher_Cannon`, `OwnsLauncher_MegaCannon`
- **Order:** `OrderId`, `OrderPackage`, `OrderDestination`, `OrderDeadline` (server time, 0 = none)
- **Launcher:** `OperatingLauncher` (LauncherId or ""), `LaunchMode`, `Charging`, `ChargeStart`, `LaunchMaxSpeed`, `PreviewFraction`, `LauncherReadyAt`
- **Ragdoll:** `Ragdolled`

Power meter: `LaunchMath.PowerAt(workspace:GetServerTimeNow() - player:GetAttribute("ChargeStart"))`. The server uses the same function, so what the bar shows is what fires.

Upgrade prices: `Config.UpgradeCost(id, currentLevel)` returns nil at max (MVP cap: level 5).

**Package parts** (Workspace.Packages): `PackageId`, `OrderId`, `PackageType`, `Integrity`, `MaxIntegrity`, `Broken`, `Carried`
**Launcher models:** `LauncherId`, `Tier`, `OperatorUserId`, `Yaw`, `Pitch`, `ReadyAt`
**Drop Zone parts:** `ActiveForOrders` (comma list of active order ids), for target markers

## Rules as built, and guesses

- Damage = (impact speed - 20) × 1.5. Impact speed = sudden velocity change in one physics step. Soft surfaces ×0.5, carried by a self-launching player ×0.5.
- Drop Zone: 12 studs across, 3-stud bullseye (+20%). "12-stud circle" was read as the diameter (GUESS). The package must come to rest inside within 5 s of first touch. Misses despawn after 10 s.
- **Missed:** the order stays active and the next launch gets a fresh package. The doc says it "goes back on the board". This has the same effect with one less click (GUESS).
- **Pizza:** 60 s timer from accepting the order. The doc says "of launch", but a flight never lasts 60 s (GUESS).
- **Broken** pays 10% of base pay × zone multiplier (no bullseye or crew bonus, 0 Stars), decided by gtxm.
- **Fish Tank:** at rest upside down counts as Broken.
- **Crew:** the host's wallet gets the full payout plus the crew bonus (+10% per extra member, max +30%). Each guest gets a 25% Paycheck and their own Stars. Only the host can spend the wallet (GUESS). One shared order per crew; any member can launch it.
- **Zone unlocks** use the host's Stars. Zone 2 at 30.
- **Self-launch while the crew's order is waiting:** you carry the package (Courier). It drops at your feet when you recover after 2 s still, then the normal landing check runs.
- **Aim:** looking level with the camera gives a 30° launch (GUESS, `CAMERA_PITCH_OFFSET`). Pitch is clamped 10 to 75°, yaw ±80° (GUESS).
- **Launch speed** is derived from the doc's range: speed = √(range × gravity), and Power scales range by +8% per level.

## Not built yet

Catch Net, Spotter Flag, Mystery Box, ZoneService gates (only zone-locked orders exist), ShopService beyond the 2x Cash check, soft-surface VFX/SFX, Zones 3 to 5 content.

## Known risks to check in playtest

- Carried-package damage is read from the player's client-simulated body, so it can be jumpier than server-owned packages.
- Ragdoll joint limits (60° cone) are a first guess and may look stiff or floppy on R15 vs R6.
- These scripts have not been run in Studio yet. The first Play session is the real test.
