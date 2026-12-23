# Publishing Drop A Safe

Checked against Roblox's own pages on 2026-12-22. The rules changed several times in 2026, so if Creator Hub shows a different number, trust Creator Hub. Account checks, payments, the questionnaire and pressing Publish are the owner's to do.

## The short version

Going public is two steps. **16+ is free** and quick. **All ages** also needs ID or a face check, 2-step verification, a subscription or a 1,000 Robux refundable fee, and 100 plays by "highly engaged" 16+ players within 60 days. Source: [Kids and Select](https://create.roblox.com/docs/production/publishing/kids-and-select).

## Checklist

Everything starts at [Creator Hub > Creations](https://create.roblox.com/dashboard/creations): click the game.

**Before going public**
1. Test with 2 or more players, and check that saving works in the published place. Neither has been done yet (see [DESIGN.md](DESIGN.md)).
2. Set max players to 6: Configurations > Places > start place. The map has 6 player bases.
3. Create the game passes (below), if they should be there at launch.
4. Upload the icon and thumbnails: Configurations > Places > start place > Icon, then Thumbnails. The files are in `assets/store/final`: `icon_b.png` is the icon (`icon_c.png` is a spare), then the four thumbnails in number order.
5. Paste the description below into Publish settings > Game details, and pick the genre there. Genre can only change every 30 days.

**Public for 16+** (free)

6. Do the [age check](https://about.roblox.com/age-estimation). The account must be at least 2 days old.
7. In Studio, File > Publish. Answer the one question about age-restricted content.

**All ages**

8. Verify: ID if you are 18 or older, face check if you are younger. See what is missing on [publishing permissions](https://create.roblox.com/settings/eligibility/publishing-permissions).
9. Turn on [2-step verification](https://en.help.roblox.com/hc/en-us/articles/212459863).
10. Fill in the whole questionnaire: Publish settings > Content ratings. Minimal or Mild reaches ages 5 and up, Moderate reaches 9 and up.
11. Either have Roblox Plus or Premium for 2 months in a row, or pay the [1,000 Robux fee](https://create.roblox.com/docs/production/publishing/publish-games-and-places#optional-fees) under Audience > Reach. Roblox's pages disagree on how the refund works (after 90 days, or after keeping 25 engaged players for 60 days). It is lost if the game is taken down for breaking the rules.
12. Get 100 plays by highly engaged 16+ players within 60 days. They must be age-checked, spend time in this game and have bought something on Roblox lately, so quick visits and new accounts don't count. Progress is under Publish settings > Manage Audience. (There is a 50,000 Robux way to skip the wait. Not worth it for a new game.)

## Game passes

Created on 2026-12-23 at the owner's request: 2x Cash (2132437103) and VIP (2132485551) are passes on sale. 2x Luck is a developer product instead, see step 4. Managed pricing and free trials are off. The steps below are for making more.

1. [Creator Hub > Creations](https://create.roblox.com/dashboard/creations) > the game > Monetization > Passes > Create pass. Pictures are in `assets/store/final`.

| Pass | Picture | Price | Description to paste |
|---|---|---|---|
| 2x Cash | `pass_cash.png` | 199 Robux | Double cash from your loot, sales and wreckage. Forever. |
| 2x Luck | `pass_luck.png` | 249 Robux | 2x luck on every safe you drop. Does not affect airdrops. See the odds of every item in the in-game shop under PASSES. |
| VIP | `pass_vip.png` | 299 Robux | Gold Frying Pan, gold name on your base, [VIP] in chat, and 2x the cash you earn while away. |

2. Put each one on sale at its price. The owner approved these prices on 2026-12-23. Roblox keeps 30%.
3. On each pass: ⋯ > Copy Asset ID. Put it in `Id` in `src/shared/Config/Passes.luau`, push, and publish. Until then the pass is hidden from players.
4. **2x Luck is a developer product, not a pass** (3750527694, 249 Robux, unlisted), at the owner's choice. Roblox always lists passes, so a pass could be bought outside the game, where nobody sees the odds and the game can't hide it from players who may not have it. KeptService saves who owns it. The old 2x Luck pass (2130073267) must stay off sale: buying it gives nothing.
5. Prices in the game follow Creator Hub by themselves.

## The vault

Created on 2026-12-23 and in `src/shared/Config/Vault.luau`: eight developer products, all unlisted, with managed pricing off. All of them together cost 343 Robux. The vault stays hidden from players until all eight have an id. Leave them unlisted, because they are meant to be opened in order.

| Box | Name | Price | Description to paste |
|---|---|---|---|
| 1 | (free, no product) | 0 | 5 minutes of 2x cash |
| 2 | Vault Box 2 | 7 | 10 minutes of 2x cash while you play. |
| 3 | Vault Box 3 | 12 | The Pizza Pan, a new look for your Frying Pan. |
| 4 | Vault Box 4 | 19 | 25 minutes of 2x cash while you play. |
| 5 | Vault Box 5 | 29 | The Ice Pan, a new look for your Frying Pan. |
| 6 | Vault Box 6 | 39 | 60 minutes of 2x cash while you play. |
| 7 | Vault Box 7 | 59 | The Lava Pan, a new look for your Frying Pan. |
| 8 | Vault Box 8 | 79 | 2 hours of 2x cash while you play. |
| 9 | Vault Box 9 | 99 | The Void Pan, a new look for your Frying Pan. |

## The pets

Created on 2026-12-23 and in `src/shared/Config/Pets.luau`: four developer products, unlisted, with managed pricing off, at the prices the owner approved that day. Products instead of passes because the owner wants pets sold only inside the game, and Roblox always lists passes. Their icons are `assets/store/final/pet_*.png`, cropped from `assets/pets/renders`. The vault boxes still have Roblox's plain icon.

The pet models are only in the place, in `ReplicatedStorage.PetModels`, so save the place after importing them.

## Promo codes, invites and alerts

- **Codes** are in `src/server/Codes.luau`. Add one per video, post or creator, push and publish. How often each was used: Creator Hub > the game > Analytics > Custom events > CodeUsed, split by its custom field. New events can take a day to show.
- **Invite banner** (once the game has been live for a day): Creator Hub > the game > Engagement > Referral Rewards > Add Reward Details. Name: `5 minutes of 2x cash`. Description: `For each friend who is new to the game and plays for a minute. Your friend starts with $500.` Limit: 5 per inviter. It must match `Config/Friends`.
- **Alerts**: players can say yes in the CODES tab. Sending one needs 100 visits, a message made in Creator Hub and an API key, which is not set up ([Roblox's guide](https://create.roblox.com/docs/production/promotion/experience-notifications)).
- Don't put signs in the game that send players to TikTok or Discord. Roblox only allows those as Social Links on the game or group page.

## Facts for the questionnaire

These describe the game as it is now. The owner picks the answers; retake it if a change alters one.

- Violence: a Frying Pan knocks players over for 2 seconds, and a falling safe flattens whoever is under it for a moment. Cartoon style, against other players, happens often. No blood, injuries, death or real weapons. Roblox counts slapping as direct violence.
- Stealing: players take silly loot from each other's bases. Cartoonish, no real crime shown.
- Random loot: each smashed safe rolls an item. Safes cost cash earned in the game.
- Gambling: no slots, cards, dice or betting.
- Spending: three game passes and eight vault boxes for Robux, once they have their ids. 2x Cash, VIP and the vault are not random. 2x Luck changes the odds of random loot, which Roblox counts as a [paid random item](https://create.roblox.com/docs/production/monetization/paid-random-items), so answer yes to that. The game shows the odds of every item before it can be bought, and hides the pass where Roblox restricts it. Roblox Plus and Premium members get a free safe a day; its loot is random too, so its odds are shown and it is swapped for 2x cash where Roblox restricts it. Cash itself is never sold.
- Chat: only Roblox's own chat.
- One item is a toilet and another is Grandpa's false teeth, in case it asks about crude humor.

## Name

"Drop A Safe". A Roblox search on 2026-12-22 found no game with exactly this name in the first 40 results. Close ones: Pull a Safe, Smash Safes For Treasure, Crack A Safe!, Steal A Safe. The closest game loop was Drop An Egg To The Core.

## Description

Under Roblox's 1,000 characters. The first line matters most, since it is what people see before opening the rest.

> Haul a safe up the tower, shove it off the edge, and take home whatever falls out.
>
> Higher drops are luckier. You might get a lost sock. You might get a solid gold toilet.
>
> - Drop safes from 7 floors, up to 600 studs
> - Find 30 kinds of loot, from Common to Secret
> - Put it on show in your base and earn cash every second, even while you're away
> - Rob your neighbours, then lock your own base
> - Buy better safes: Steel, Gold, Diamond, Lava, Void
> - Look out below. Seriously.
>
> Roblox Plus and Premium members get +10% cash, a free safe every day and a gold nametag.
>
> Plays on computer, phone, tablet and controller. Your progress saves.

Test real phones before keeping the last line. Don't add other games' names or lists of keywords: Roblox forbids it.

## Pictures: the rules

- Icon: square, 512 x 512 or larger, checked at 150 x 150 ([source](https://create.roblox.com/docs/production/publishing/experience-icons)).
- Thumbnails: 1920 x 1080, under 3 MB, up to 10. With 2 to 5 active, Roblox shows each player the one most likely to interest them ([source](https://create.roblox.com/docs/production/publishing/thumbnails)). At least one is needed to be recommended on the home page.
- Not allowed: violent contact, gambling, anything that is not in the game. Keep important things off the bottom edge.
- Roblox reviews every picture before it shows. No official rule about AI-made pictures was found.
