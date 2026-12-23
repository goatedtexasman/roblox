-- True in the silent Studio playtests that tools/studio.js starts ("fresh", "saved", "two").
-- Those make no sound and buy everything for pretend. Always false in the live game.
return game:GetService("RunService"):IsStudio() and game:GetService("ReplicatedStorage"):GetAttribute("Muted") == true
