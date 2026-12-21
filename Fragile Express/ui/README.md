# Fragile Express UI (MVP)

All UI is built in code by one LocalScript plus ModuleScripts. You don't need to make any ScreenGuis or upload any images, because every icon is text or emoji.

The UI uses the gameplay scripts' real interface in `src/shared/Remotes.luau` and their player attributes. It reads `ReplicatedStorage.Shared.Config` so prices, caps and meter timing always match the server.

## 1. Placing it in Studio

**With Rojo:** `FragileUI/` maps to a LocalScript named `FragileUI` (from `init.client.luau`), and the other files become its ModuleScript children. Map it to `StarterPlayer.StarterPlayerScripts.FragileUI`.

**By hand:**
1. In Explorer, open **StarterPlayer > StarterPlayerScripts** and insert a **LocalScript** named `FragileUI`. Paste in `init.client.luau`.
2. Under that LocalScript, insert one **ModuleScript** per other file, named exactly like the file without `.luau`, and paste each file in.
3. In `ReplicatedStorage.Shared.Config`, set `Config.ShowDevHUD = false` so the gameplay team's temporary debug HUD turns off.
4. Press Play.

```
StarterPlayerScripts
└─ FragileUI (LocalScript)
   ├─ Theme, Util, Remotes, GameConfig, Company, OrderState
   ├─ HUD, OrderCard, PowerMeter, ResultPopup
   ├─ OrderBoard, UpgradeShop, CrewPanel, Shop
   └─ Mock
```

## 2. Preview with no gameplay scripts (Mock mode)

If `ReplicatedStorage.Remotes` doesn't exist when you press Play **in Studio**, the UI waits about 9 seconds and then runs against a fake local server that copies the real remotes and attributes. It never does this in a live game.

- **O** opens the Order Board. Accept an order to fill the order card.
- **L** sits you in (or out of) a fake Slingshot. Hold the LAUNCH button. About 70% power is the mock's sweet spot.
- **R** shows a random delivery result.
- The left-side buttons open **Upgrades** (you start with $250), **Crew** and **Shop**.

## 3. Screens

| ScreenGui | What it shows | Data |
|---|---|---|
| `HUD` | Company name and crew size, company wallet, own Stars, your own wallet while you're a guest, menu buttons, toasts | `CompanyCash`, `CrewHostUserId`, `CrewSize`, `leaderstats.Cash/Stars`, `Notify` |
| `OrderCard` | Active order: package, destination, zone, fragility pips, rule, estimated pay, timer, live integrity in flight | `OrdersUpdated.Active`, `PackageDamaged` |
| `PowerMeter` | Launcher name, barrel angle, bouncing power bar, hold-to-launch button, reload bar, Package/Self toggle, Leave | `OperatingLauncher`, `Charging`, `ChargeStart`, `LauncherReadyAt`, `LaunchMode`, launcher `Tier`/`Pitch` |
| `ResultPopup` | Result title, 0 to 3 stars, condition bar, payout count-up, Bullseye, Crew and 2x tags, guest Paycheck, miss reason | `DeliveryResolved` |
| `OrderBoard` | The crew's 3 offers with Accept, the current order with Drop | `OpenOrderBoard`, `OrdersUpdated.Offers` |
| `UpgradeShop` | Power, Aim Assist, Bubble Wrap, Reload (level pips, MVP cap 5), plus Cannon and Mega Cannon with zone locks. Guests can look but can't buy | `Upgrade_*`, `OwnsLauncher_*`, `ZoneUnlocked`, `Config` |
| `CrewPanel` | Other players' companies with Join, and Go solo | every player's `CrewHostUserId`, `CrewSize` |
| `Shop` | 2x Cash and VIP Depot game passes, 3 launcher skins | `HasDoubleCash`, `Config.Economy.DoubleCashGamePassId` |

**What the client sends:** `AcceptOrder(offerId | nil)`, `JoinCrew(hostUserId | nil)`, `BuyUpgrade(id)`, and `LaunchRequest("Charge")`, `("Release", GetServerTimeNow())`, `("Mode", "Package" | "Self")` and `("Exit")`.

**Launch input:** the PowerMeter buttons are the touch controls. Keyboard, mouse and gamepad charging, aiming and the Trajectory Preview stay in the gameplay team's `LauncherController`. The meter reads the server attributes, so it follows both. The `PowerMeter` ScreenGui also exposes `Mounted` and `Power` attributes.

**Mobile:** each panel has a UIScale that sizes it to the screen (reference 900x500, clamped 0.6 to 1.4). Buttons are at least 40 px at reference size. The order card sits at the top center, and the PowerMeter sits at the bottom center, clear of the thumbstick and jump button.

## 4. Assumptions still open (UI GUESS)

- **Skins and VIP Depot** aren't in the MVP. Their cards show "SOON" until real IDs go into `Shop.luau`. Skin ownership expects a player attribute `OwnedSkins` (comma-separated) and `EquippedSkin`, plus a client-to-server `EquipSkin(skinId)` remote that the server doesn't have yet.
- **Fragility pips** are worked out from a package's max Integrity: 100 = 1 pip, 60 = 2, 40 = 3, 25 = 4, 15 = 5.
- **2x Cash** uses `Config.Economy.DoubleCashGamePassId`, so set the real pass ID once there.

## 5. Known gaps

- The code passes `luau-analyze` syntax and lint checks but hasn't been run in Studio yet.
- There are no image assets yet. An art pass can swap emoji for decals.
- Not built: the Stars-to-next-zone progress bar, a zone-unlock celebration popup, and the Spotter and Catcher role UI.
