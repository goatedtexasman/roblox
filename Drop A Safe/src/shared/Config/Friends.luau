-- Rewards for bringing friends. The banner text in Creator Hub (docs/PUBLISHING.md) must match these.
return {
	Boost = 5, -- minutes of 2x cash for whoever sent the invite, per friend
	Max = 5, -- friends that pay, ever
	FriendCash = 500, -- for the friend, the first time they play
	StaySeconds = 60, -- the friend has to play this long before the invite counts
	AskRank = 5, -- offer to invite someone after loot this rare (5 = Legendary)...
	AskEvery = 300, -- ...but not more often than this
}
