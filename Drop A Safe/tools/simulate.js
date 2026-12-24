/*
	Economy simulator. Plays the game many times with sensible, imperfect players and prints
	how long things take. Every price, odd and income is read from src/shared/Config.

	  node tools/simulate.js                     full report
	  node tools/simulate.js --quick             timings only
	  node tools/simulate.js --config <folder>   use another copy of Config (to compare)
	  node tools/simulate.js --players 1000
	  node tools/simulate.js --pets              how much each pet in Config/Pets helps, and nothing else
	  node tools/simulate.js --quick --cash 2 --luck 2   everyone owns those passes
	  node tools/simulate.js --quick --gift 600 --boost 5   everyone starts with this cash and minutes of 2x cash

	What the player does is in "Player choices"; what I guessed about people is in GUESS.
*/
const fs = require('fs');
const path = require('path');

const arg = (name, fallback) => {
	const at = process.argv.indexOf('--' + name);
	return at < 0 ? fallback : process.argv[at + 1];
};
const PLAYERS = Number(arg('players', 600));
const PASS = { Cash: Number(arg('cash', 1)), Luck: Number(arg('luck', 1)) }; // Config/Passes multipliers
const GIFT = { Cash: Number(arg('gift', 0)), Boost: Number(arg('boost', 0)) }; // from codes and invites, on arrival
const CONFIG = arg('config', path.join(__dirname, '..', 'src', 'shared', 'Config'));

// ---------------------------------------------------------------- Guesses that are not in Config
const GUESS = {
	Clumsy: [1.05, 1.6], // walking takes this many times the straight-line time
	Horizon: [420, 900], // seconds ahead a player thinks when judging a purchase
	Eager: [0.8, 2], // how much of a purchase's value they see; about 2 plays best, below 1 is a hoarder
	Menu: 4, // seconds of looking around, reading and aiming per trip
	FirstTrip: 12, // extra seconds for working out what to do
	Prompt: 1, // reaction time per button
	LiftHold: 0.4, // MapBuilder
	Gravity: 196.2,
	PropsPerSmash: 1.2, // wrecked props per drop, now that people aim for them (0.7 without aiming)
	AirdropHeight: 650, AirdropGold: 0.2, // EventService
	AirdropSeconds: 14, // detour to reach one
	GrandpaSlots: 5, // PlotService
	Skips: [0, 0.5], // share of cutscenes a player skips
	Robbers: 0.6, // share of players who ever rob Grandpa
	SprintUse: 0.7, // share of the sprinting they could do that people actually do
	ZipUse: 0.45, // share of hauls home that use Zip Home (one takes about 50 seconds)
};

// ---------------------------------------------------------------- Reading the Luau config
const read = (name) => fs.readFileSync(path.join(CONFIG, name + '.luau'), 'utf8')
	.replace(/--\[\[[\s\S]*?\]\]/g, '').replace(/--.*$/gm, '');
const need = (value, what) => {
	if (value === undefined || value === null || Number.isNaN(value)) throw new Error('Could not read ' + what);
	return value;
};
// "a / b", "1_000", "2 ^ 3": plain arithmetic only
const math = (text) => Function('return ' + text.replace(/\^/g, '**'))();
const field = (text, key) => {
	const m = text.match(new RegExp('\\b' + key + '\\s*=\\s*([-\\d._ /*^()]+)'));
	return math(need(m && m[1], key));
};
const str = (text, key) => need((text.match(new RegExp('\\b' + key + '\\s*=\\s*"([^"]*)"')) || [])[1], key);
const block = (text, key) => { // the { ... } after "key ="
	const start = text.search(new RegExp('\\b' + key + '\\s*=\\s*\\{'));
	if (start < 0) throw new Error('Could not find ' + key);
	const open = text.indexOf('{', start);
	for (let i = open, depth = 0; i < text.length; i++) {
		if (text[i] === '{') depth++;
		if (text[i] === '}' && --depth === 0) return text.slice(open + 1, i);
	}
	throw new Error('Unclosed ' + key);
};

const PET_KEYS = ['HaulSpeed', 'EmptySpeed', 'LootSpeed', 'Income', 'IncomeLeast']; // the boosts that matter here
function load() {
	const [game, loot, safes, tower, upgrades, world, reveal] = ['Game', 'Loot', 'Safes', 'Tower', 'Upgrades', 'World', 'Reveal'].map(read);
	const G = {};
	for (const key of ['WalkSpeed', 'SafeSpeedMin', 'SafeSpeedMax', 'LootSpeed', 'StolenSpeed', 'SprintSpeed', 'TopSpeed', 'StaminaSeconds', 'StaminaRefill', 'StealHoldSeconds', 'SellSeconds',
		'NpcRestockSeconds', 'PropCash', 'LuckyEvery', 'LuckySeconds', 'LuckyMultiplier', 'AirdropEvery']) G[key] = field(game, key);
	const rarities = [...block(loot, 'Loot\\.Rarities').matchAll(/\{ Id[^\n]*/g)].map((m) => ({ Id: str(m[0], 'Id'), OneIn: field(m[0], 'OneIn') }));
	const items = [...block(loot, 'Loot\\.Items').matchAll(/\{ Id = [^\n]*/g)].map((m) => ({ Id: str(m[0], 'Id'), Rarity: str(m[0], 'Rarity'), Income: field(m[0], 'Income') }));
	const tables = {};
	for (const m of upgrades.matchAll(/local (\w+) = \{([\d_,\s]*)\}/g)) tables[m[1]] = [undefined, ...m[2].split(',').filter((s) => s.trim()).map(math)];
	const costOf = (body) => {
		const m = need(body.match(/Cost\s*=\s*function\((\w+)\)\s*return\s+(.+?)\s+end/), 'a Cost function');
		return Function(...Object.keys(tables), 'return (' + m[1] + ') => ' + m[2].replace(/\^/g, '**').replace(/math\.(\w+)/g, 'Math.$1'))(...Object.values(tables));
	};
	const U = {};
	const order = [...block(upgrades, 'Order').matchAll(/"(\w+)"/g)].map((m) => m[1]);
	for (const id of order) {
		const body = block(upgrades, id);
		U[id] = { Start: field(body, 'Start'), Max: field(body, 'Max'), Cost: costOf(body), Ability: /Ability = true/.test(body) };
		for (const key of ['Each', 'Chance']) if (new RegExp('\\b' + key + '\\s*=').test(body)) U[id][key] = field(body, key);
	}
	U.Order = order;
	// The tree: which level of what opens each node (Util/Tree.luau)
	const reached = {};
	U.Nodes = [...upgrades.matchAll(/\{ Id = "\w+", Stat = [^\n]*/g)].map((m) => {
		const node = { Id: str(m[0], 'Id'), Stat: str(m[0], 'Stat'), To: field(m[0], 'To'), After: str(m[0], 'After') };
		node.From = reached[node.Stat] ?? U[node.Stat].Start;
		reached[node.Stat] = node.To;
		return node;
	});
	for (const node of U.Nodes) node.Before = U.Nodes.find((n) => n.Id === node.After);
	const rebirth = block(upgrades, 'Rebirth');
	U.Rebirth = { Cost: costOf(rebirth), IncomeBonus: field(rebirth, 'IncomeBonus') };
	const T = { Heights: block(tower, 'Heights').split(',').map(math) };
	for (const key of ['Size', 'LiftOffset', 'ThrowForward', 'ThrowUp', 'LuckPerStud']) T[key] = field(tower, key);
	const W = { PlotCount: field(world, 'PlotCount'), PlotRadius: field(world, 'PlotRadius'), YardZ: field(world, 'YardZ') };
	const S = [...safes.matchAll(/\{ Id = [^\n]*/g)].map((m) => ({ Id: str(m[0], 'Id'), Cost: field(m[0], 'Cost'), Luck: field(m[0], 'Luck'), Rebirths: /Rebirths =/.test(m[0]) ? field(m[0], 'Rebirths') : 0 }));
	if (!S.length || !rarities.length || rarities.some((r) => !items.some((i) => i.Rarity === r.Id))) throw new Error('Every rarity needs an item');
	const boost = (row, key) => (new RegExp('\\b' + key + '\\s*=').test(row) ? field(row, key) : 0);
	const pets = [...read('Pets').matchAll(/(\w+) = (\{ Id = [^\n]*)/g)].map((m) => ({ Id: m[1], ...Object.fromEntries(PET_KEYS.map((key) => [key, boost(m[2], key)])) }));
	const R = {};
	for (const key of ['LandSeconds', 'TeaseSeconds', 'LaunchRank', 'LaunchSeconds', 'FlickSeconds', 'HoldSeconds', 'HoldPerRank']) R[key] = field(reveal, key);
	R.Hops = block(reveal, 'Hops').split(',').map(math);
	return { G, S, T, U, W, R, rarities, items, pets };
}
const { G, S, T, U, W, R, rarities, items, pets } = load();
const NO_PET = { Id: 'none', ...Object.fromEntries(PET_KEYS.map((key) => [key, 0])) };
// Seconds the drop cutscene lasts after the smash, for loot worth this much
const cutscene = (income) => {
	const rank = rarities.findIndex((r) => r.Id === items.find((i) => i.Income === income).Rarity) + 1;
	return R.LandSeconds + R.Hops.slice(0, rank).reduce((a, b) => a + b) + R.TeaseSeconds + R.FlickSeconds + R.HoldSeconds + R.HoldPerRank * rank + (rank >= R.LaunchRank ? R.LaunchSeconds : 0);
};
const pools = rarities.map((r) => items.filter((i) => i.Rarity === r.Id).map((i) => i.Income));

// ---------------------------------------------------------------- Loot (same rules as Util/Luck.luau)
const forFall = (studs) => 1 + studs * T.LuckPerStud;
function chances(luck) {
	const out = [];
	let left = 1;
	for (let i = rarities.length - 1; i >= 0; i--) {
		out[i] = left * (i ? Math.min(1, luck / rarities[i].OneIn) : 1);
		left -= out[i];
	}
	return out;
}
function roll(luck, rng) {
	for (let i = rarities.length - 1; ; i--) {
		if (rng() * rarities[i].OneIn < luck || i === 0) return pools[i][Math.floor(rng() * pools[i].length)];
	}
}
// Average income gained by one roll when anything up to `worst` is not worth keeping, and how often it is kept
function outlook(luck, worst) {
	const c = chances(luck);
	let gain = 0, keep = 0;
	for (let i = 0; i < c.length; i++) {
		const each = c[i] / pools[i].length;
		for (const income of pools[i]) if (income > worst) { gain += each * (income - worst); keep += each; }
	}
	return { gain, keep };
}

// ---------------------------------------------------------------- Getting around
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const plotAt = (i) => [Math.sin(i / W.PlotCount * 2 * Math.PI) * W.PlotRadius, Math.cos(i / W.PlotCount * 2 * Math.PI) * W.PlotRadius];
const yard = [0, W.YardZ];
const safeSpeed = (strength) => G.WalkSpeed * (G.SafeSpeedMin + (G.SafeSpeedMax - G.SafeSpeedMin) * Math.min(1, strength / U.Strength.Max));
const trips = new Map(); // pet, plot, strength, floor -> times
function trip(plot, lv, floor, pet) {
	const strength = lv.Strength;
	const key = [pet.Id, plot, floor, strength, lv.Shoes, lv.Stamina, lv.Express, lv.Zip].join();
	let t = trips.get(key);
	if (!t) {
		const home = plotAt(plot);
		const height = T.Heights[floor - 1];
		const fall = (T.ThrowUp + Math.sqrt(T.ThrowUp ** 2 + 2 * GUESS.Gravity * height)) / GUESS.Gravity;
		const side = floor % 2 ? 1 : -1;
		const landing = [side * (T.LiftOffset + 4 + T.ThrowForward * fall), 0];
		const lift = [0, T.Size / 2 + 8];
		// Every floor but the last is crossed, around the core, to the next lift
		const rides = lv.Express ? 1 : floor;
		const haul = dist(yard, lift) - 6 + (rides - 1) * (2 * T.LiftOffset + 4) + 3;
		t = {
			// walking parts get multiplied by how clumsy the player is
			fromHome: dist(home, yard) / G.WalkSpeed,
			up: haul / (safeSpeed(strength) * (1 + pet.HaulSpeed)),
			toLoot: Math.max(0, T.ThrowForward * fall - 8) / G.WalkSpeed,
			back: Math.max(0, dist(landing, home) - 23) / (G.WalkSpeed * G.LootSpeed * (1 + pet.LootSpeed)), // counts from the edge of the base
			again: dist(landing, yard) / G.WalkSpeed,
			fixed: GUESS.Prompt * 3 + rides * (GUESS.LiftHold + GUESS.Prompt) + fall * 2 + GUESS.Menu,
			toBase: dist(home, plotAt(W.PlotCount - 1)) / G.WalkSpeed,
			fromBase: Math.max(0, dist(home, plotAt(W.PlotCount - 1)) - 23) / (G.WalkSpeed * G.StolenSpeed),
		};
		if (lv.Zip) t.back *= 1 - GUESS.ZipUse;
		// Shoes speed up every walk. Sprinting covers part of each one: at most a full meter for each
		// of the four walks in a trip, and no more than refills during it.
		const shoes = 1 + lv.Shoes * U.Shoes.Each;
		const walk = (t.fromHome + t.up + t.toLoot + t.back) * 1.3 / shoes;
		const meter = G.StaminaSeconds + lv.Stamina * U.Stamina.Each;
		const refilled = G.StaminaRefill * (walk + t.fixed) / (1 + G.StaminaRefill);
		const sprint = GUESS.SprintUse * Math.min(walk / G.SprintSpeed, refilled, meter * 4);
		const pace = (1 - sprint * (G.SprintSpeed - 1) / walk) / shoes;
		for (const leg of ['fromHome', 'toLoot', 'back', 'again', 'toBase', 'fromBase']) t[leg] *= pace;
		for (const leg of ['fromHome', 'toLoot', 'again', 'toBase']) t[leg] /= 1 + pet.EmptySpeed;
		t.up = Math.max(t.up * pace, haul / G.TopSpeed);
		trips.set(key, t);
	}
	return t;
}

// Every safe from every floor, remembering outlooks already worked out
const dropsAt = Array.from({ length: U.Luck.Max + 1 }, (_, luckLevel) => T.Heights.map((height) => S.map((safe) => {
	const known = new Map();
	const luck = safe.Luck * forFall(height) * PASS.Luck * (1 + luckLevel * U.Luck.Each);
	return { safe, luck, outlook: (worst) => {
		let o = known.get(worst);
		if (!o) known.set(worst, o = outlook(luck, worst));
		return o;
	} };
})));

// ---------------------------------------------------------------- One player
function random(seed) { // mulberry32
	return () => {
		seed = (seed + 0x6D2B79F5) | 0;
		let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
		t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
		return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
	};
}

/*
	opts: ban = { Gold: true } safes never bought; cap = { Lift: 3, ... } highest level bought
	      gift = { at, income } an item handed over at that time; rebirths = stop after this many
	      pet = a row of Config/Pets, out from the first second
*/
function play(seed, opts) {
	const traits = random(seed * 7919 + 1), rng = random(seed * 104729 + 2);
	const between = ([a, b]) => a + traits() * (b - a);
	const clumsy = between(GUESS.Clumsy), patience = between(GUESS.Horizon), eager = between(GUESS.Eager);
	const plot = Math.floor(traits() * (W.PlotCount - 1));
	const others = Math.floor(traits() * (W.PlotCount - 1)); // other people on the server, 0 to 5
	const robber = traits() < GUESS.Robbers;
	const skips = between(GUESS.Skips); // how often they skip the cutscene
	const caps = { ...Object.fromEntries(U.Order.map((id) => [id, U[id].Max])), ...opts.cap };
	const ban = opts.ban || {};
	const pet = opts.pet || NO_PET;
	const limit = opts.limit || 12 * 3600;

	const log = { first: {}, buys: [], upgrades: [], rebirths: [], uses: {} };
	const mark = (what) => { if (log.first[what] === undefined) log.first[what] = now; };
	let now = GUESS.FirstTrip, cash = 0, rebirths = 0, shelf = [], level, nextAirdrop = G.AirdropEvery;
	let lucky = G.LuckyEvery * traits(), gifted = false;
	const grandpa = Array.from({ length: GUESS.GrandpaSlots }, () => roll(1, rng));
	let grandpaAt = 0;
	const cashTimes = () => PASS.Cash * (now < GIFT.Boost * 60 ? 2 : 1);
	const reset = () => { level = Object.fromEntries(U.Order.map((id) => [id, U[id].Ability && level ? level[id] : U[id].Start])); shelf = []; cash = 0; };
	reset();
	cash = GIFT.Cash;

	const bonus = () => (1 + rebirths * U.Rebirth.IncomeBonus) * (1 + level.Payday * U.Payday.Each) * cashTimes();
	const income = () => {
		const loot = shelf.reduce((a, b) => a + b, 0) * bonus();
		return loot + Math.max(loot * pet.Income, pet.IncomeLeast);
	};
	const wait = (seconds) => { cash += income() * seconds; now += seconds; };
	const luckNow = () => ((now + lucky) % (G.LuckyEvery + G.LuckySeconds) >= G.LuckyEvery ? G.LuckyMultiplier : 1);
	const worst = () => (shelf.length < level.Slots ? 0 : shelf[shelf.length - 1]);
	const keep = (item) => { // sell the worst one if it is full, like walking in with a full base
		if (shelf.length >= level.Slots) cash += shelf.pop() * G.SellSeconds * cashTimes();
		shelf.push(item);
		shelf.sort((a, b) => b - a);
	};

	// ------------------------------------------------ Player choices
	// Nothing bought now is worth more than what it earns before the next rebirth wipes it
	const horizon = () => {
		const rate = income();
		return rate > 0 ? Math.min(patience, Math.max(30, (U.Rebirth.Cost(rebirths) - cash) / rate)) : patience;
	};
	// Best drop: value per second of hauling this safe to this floor. budget = most to spend on it.
	function bestDrop(lv, budget, ahead) {
		let best = { value: -Infinity };
		const bar = shelf.length < lv.Slots ? 0 : shelf[shelf.length - 1];
		for (let floor = Math.max(1, lv.Lift - 2); floor <= lv.Lift; floor++) {
			const t = trip(plot, lv, floor, pet);
			const rolls = 1 + lv.Twin * U.Twin.Chance;
			for (const { safe, luck, outlook: look } of dropsAt[lv.Luck][floor - 1]) {
				if (safe.Cost > budget || ban[safe.Id] || safe.Rebirths > rebirths) continue;
				const { gain, keep: kept } = look(bar);
				const seconds = t.fixed + clumsy * (t.up + t.toLoot + kept * (t.fromHome + t.back) + (1 - kept) * t.again);
				const earned = eager * gain * rolls * bonus() * ahead / 2 + (kept * bar * G.SellSeconds + GUESS.PropsPerSmash * G.PropCash * luck) * cashTimes();
				const value = (earned - safe.Cost) / seconds;
				if (value > best.value) best = { value, safe, floor, luck, ratio: safe.Cost ? earned / safe.Cost : Infinity };
			}
		}
		return best;
	}
	const owned = (node) => !node || level[node.Stat] >= node.To;
	const opens = (id) => { // is the next level of this for sale yet
		const node = U.Nodes.find((n) => n.Stat === id && level[id] >= n.From && level[id] < n.To);
		return level[id] > node.From || owned(node.Before);
	};
	function bestUpgrade(ahead) {
		const budget = Math.max(cash, income() * 90); // safes the player could pay for from now on
		const base = bestDrop(level, budget, ahead);
		let best = null;
		for (const id of U.Order) {
			if (level[id] >= caps[id] || !opens(id)) continue;
			const cost = U[id].Cost(level[id]);
			let benefit;
			if (id === 'Slots') {
				if (shelf.length < level.Slots) continue;
				benefit = eager * shelf[Math.floor(shelf.length / 2)] * bonus() * ahead;
			} else if (id === 'Payday') {
				benefit = eager * income() / (1 + level.Payday * U.Payday.Each) * U.Payday.Each * ahead;
			} else {
				const next = { ...level, [id]: level[id] + 1 };
				benefit = (bestDrop(next, budget, ahead).value - base.value) * ahead;
			}
			const ratio = benefit / cost;
			// Cheap ones get bought just because they are there
			if ((ratio > 1 || cost < cash * 0.08) && (!best || ratio > best.ratio)) best = { id, cost, ratio };
		}
		return best;
	}
	function buyUpgrades() {
		for (;;) {
			const pick = bestUpgrade(horizon());
			if (!pick || pick.cost > cash) return pick;
			cash -= pick.cost;
			level[pick.id]++;
			log.buys.push(now);
			log.upgrades.push(now);
			mark(pick.id + level[pick.id]);
		}
	}

	while (now < limit) {
		if (cash >= U.Rebirth.Cost(rebirths)) {
			rebirths++;
			log.rebirths.push(now);
			if (rebirths >= (opts.rebirths || 1)) break;
			reset();
			now += 5;
		}
		if (opts.gift && !gifted && now >= opts.gift.at) { gifted = true; keep(opts.gift.income); }

		const goal = buyUpgrades();
		const ahead = horizon();
		// Saving up: only a safe with a better return may eat into it
		let drop = bestDrop(level, cash, ahead);
		if (goal && drop.safe.Cost > cash * 0.25 && drop.ratio < goal.ratio) drop = bestDrop(level, cash * 0.25, ahead);

		// Grandpa's best item, when it beats a drop
		while (grandpaAt < now) {
			grandpaAt += G.NpcRestockSeconds;
			if (grandpa.length < GUESS.GrandpaSlots) grandpa.push(roll(1, rng));
			if (grandpa.length && rng() < others * 0.12) grandpa.splice(Math.floor(rng() * grandpa.length), 1); // someone else got one
		}
		const prize = Math.max(0, ...grandpa);
		const t = trip(plot, level, drop.floor, pet);
		if (robber && prize > worst() && log.first.smash !== undefined) {
			const seconds = clumsy * (t.toBase + t.fromBase) + G.StealHoldSeconds + GUESS.Prompt;
			if (eager * (prize - worst()) * bonus() * ahead / 2 / seconds > drop.value) {
				wait(seconds);
				grandpa.splice(grandpa.indexOf(prize), 1);
				keep(prize);
				mark('rob');
				continue;
			}
		}

		// Haul and drop
		cash -= drop.safe.Cost;
		if (drop.safe.Cost) log.buys.push(now);
		log.uses[drop.safe.Id] = (log.uses[drop.safe.Id] || 0) + 1;
		mark(drop.safe.Id);
		wait(t.fixed + clumsy * ((log.away ? t.again : t.fromHome) + t.up));
		mark('smash');
		const luck = drop.luck * luckNow();
		cash += Math.floor(rng() * 2 * GUESS.PropsPerSmash + 0.5) * Math.floor(G.PropCash * luck * cashTimes());
		let item = roll(luck, rng);
		wait((rng() < skips ? 0 : cutscene(item)) + clumsy * t.toLoot);

		const twin = level.Twin && rng() < U.Twin.Chance ? roll(luck, rng) : 0;

		// An airdrop landed meanwhile: whoever is closest gets it
		let extra = 0;
		if (now >= nextAirdrop) {
			nextAirdrop += G.AirdropEvery * Math.ceil((now - nextAirdrop + 1) / G.AirdropEvery);
			if (rng() < 0.8 / (others + 1)) {
				extra = roll(S[rng() < GUESS.AirdropGold ? 2 : 1].Luck * forFall(GUESS.AirdropHeight) * luckNow(), rng);
			}
		}
		log.away = true;
		for (const [found, detour] of [[item, 0], [twin, clumsy * t.back], [extra, GUESS.AirdropSeconds]]) {
			if (found > worst()) { // anything else stays on the ground
				wait(detour + clumsy * t.back);
				keep(found);
				log.away = false;
			}
		}
		if (shelf.length >= U.Slots.Max) mark('shelfFull');
	}
	return log;
}

// ---------------------------------------------------------------- Reports
const run = (opts = {}, count = PLAYERS) => Array.from({ length: count }, (_, i) => play(i + 1, opts));
const pick = (list, q) => { const s = [...list].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(q * s.length))]; };
const clock = (s) => (s === undefined || !Number.isFinite(s) ? '-' : s < 36000 ? `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}` : (s / 3600).toFixed(1) + ' h');
const line = (...cells) => console.log(cells.map((c, i) => (i ? String(c).padStart(10) : String(c).padEnd(26))).join(''));

function timing(label, logs, get) {
	const all = logs.map((l) => { const v = get(l); return v === undefined ? Infinity : v; });
	line(label, clock(pick(all, 0.1)), clock(pick(all, 0.5)), clock(pick(all, 0.9)), Math.round(100 * all.filter(Number.isFinite).length / all.length) + '%');
}
const longestGap = (times, end) => {
	let last = 0, gap = 0;
	for (const at of [...times.filter((x) => x < end), end]) { gap = Math.max(gap, at - last); last = at; }
	return gap;
};

const started = Date.now();
if (process.argv.includes('--pets')) {
	const LIVES = 6;
	const plain = run({ rebirths: LIVES });
	const median = (logs, i) => pick(logs.map((l) => l.rebirths[i] || Infinity), 0.5);
	console.log(`Median time to each rebirth with a pet from the first second, ${PLAYERS} players\n`);
	line('', 'Gold Safe', ...Array.from({ length: LIVES }, (_, i) => 'Rebirth ' + (i + 1)));
	for (const pet of [NO_PET, ...pets]) {
		const logs = run({ rebirths: LIVES, pet });
		line(pet.Id, clock(pick(logs.map((l) => l.first.Gold || Infinity), 0.5)), ...Array.from({ length: LIVES }, (_, i) => clock(median(logs, i))));
		if (pet !== NO_PET) line('  time saved', '', ...Array.from({ length: LIVES }, (_, i) => Math.round(100 * (1 - median(logs, i) / median(plain, i))) + '%'));
	}
	console.log('\nThe simulator has no thieves among players, so a guard pet shows nothing here.');
	process.exit();
}
console.log(`${PLAYERS} players, ${items.length} items, config: ${CONFIG}\n`);
const LIFES = 4;
const logs = run({ rebirths: LIFES });
line('Time to (min:sec)', 'fast 10%', 'median', 'slow 10%', 'got there');
timing('First smash', logs, (l) => l.first.smash);
for (let i = 2; i <= T.Heights.length; i++) timing('Floor ' + i, logs, (l) => l.first['Lift' + i]);
for (const safe of S.slice(1)) timing(safe.Id + ' Safe', logs, (l) => l.first[safe.Id]);
timing(`All ${U.Slots.Max} pedestals`, logs, (l) => l.first['Slots' + U.Slots.Max]);
timing('Strength ' + Math.round(U.Strength.Max / 2), logs, (l) => l.first['Strength' + Math.round(U.Strength.Max / 2)]);
timing('Strength ' + U.Strength.Max, logs, (l) => l.first['Strength' + U.Strength.Max]);
for (const id of U.Order.slice(3)) for (const n of U[id].Ability ? [1] : [1, U[id].Max / 2, U[id].Max]) timing(id + ' ' + n, logs, (l) => l.first[id + n]);
for (let i = 0; i < LIFES; i++) timing('Rebirth ' + (i + 1), logs, (l) => l.rebirths[i]);
const hour = (l) => Math.min(3600, l.rebirths[0] || 3600);
timing('Longest wait to buy, hr 1', logs, (l) => longestGap(l.buys, hour(l)));
timing('  counting upgrades only', logs, (l) => longestGap(l.upgrades, hour(l)));

console.log('\nBought before the first rebirth, share of players, and hauls per player over ' + LIFES + ' lives');
for (const safe of S) line(safe.Id, Math.round(100 * logs.filter((l) => l.first[safe.Id] < l.rebirths[0]).length / logs.length) + '%', (logs.reduce((a, l) => a + (l.uses[safe.Id] || 0), 0) / logs.length).toFixed(1));

if (!process.argv.includes('--quick')) {
	const end = (l, n) => l.rebirths[n - 1] || 12 * 3600;
	const mean = (list) => list.reduce((a, b) => a + b, 0) / list.length;

	// A lucky start: the same players, handed one item 3 minutes in
	console.log('\nHanded one item at 3:00: median time to the first rebirth');
	line('(nothing)', clock(pick(logs.map((l) => end(l, 1)), 0.5)));
	rarities.forEach((r, i) => {
		if (i < 3) return;
		const lucky = run({ rebirths: 1, gift: { at: 180, income: mean(pools[i]) } });
		line(r.Id, clock(pick(lucky.map((l) => end(l, 1)), 0.5)));
	});

	// Is it worth buying? The same players again, but never allowed to buy it
	const goals = [['Floor 3', (l) => l.first.Lift3], ['Floor 5', (l) => l.first.Lift5], ['Rebirth 1', (l) => l.rebirths[0]], ['Rebirth ' + LIFES, (l) => l.rebirths[LIFES - 1]]];
	console.log('\nWithout it, getting there takes this much longer (1 to 2% either way is noise)');
	line('', ...goals.map((g) => g[0]));
	const useless = [];
	const without = (label, opts) => {
		const logs2 = run({ rebirths: LIFES, ...opts });
		const slower = goals.map(([, get]) => {
			const ratios = [];
			logs2.forEach((l, i) => { if (get(l) && get(logs[i])) ratios.push(Math.log(get(l) / get(logs[i]))); });
			return ratios.length < logs2.length / 2 ? NaN : Math.exp(mean(ratios)) - 1;
		});
		line(label, ...slower.map((x) => (Number.isNaN(x) ? '-' : (x * 100).toFixed(1) + '%')));
		if (!slower.some((x) => x >= 0.015)) useless.push(label);
	};
	for (const safe of S.slice(1)) without(safe.Id + ' Safe', { ban: { [safe.Id]: true } });
	for (let i = 2; i <= U.Lift.Max; i++) without(i < U.Lift.Max ? `Floors ${i} and up` : `Floor ${i}`, { cap: { Lift: i - 1 } });
	for (let i = U.Slots.Start; i < U.Slots.Max; i++) without(`Pedestals past ${i}`, { cap: { Slots: i } });
	for (let i = 0; i < U.Strength.Max; i += 3) without(`Strength past ${i}`, { cap: { Strength: i } });
	for (const id of U.Order.slice(3)) without('No ' + id, { cap: { [id]: 0 } });
	console.log('\nNot worth it as far as this can tell: ' + (useless.join(', ') || 'nothing'));
}
console.log(`\n${((Date.now() - started) / 1000).toFixed(1)} s`);
