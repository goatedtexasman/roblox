-- Gold [VIP] in front of a VIP's name in the chat.
local Players = game:GetService("Players")
local TextChatService = game:GetService("TextChatService")
local Passes = require(game:GetService("ReplicatedStorage").Shared.Util.Passes)

local ChatController = {}

function ChatController.Start()
	TextChatService.OnIncomingMessage = function(message)
		local sender = message.TextSource and Players:GetPlayerByUserId(message.TextSource.UserId)
		if not (sender and Passes.Has(sender, "Vip")) then
			return nil
		end
		local look = Instance.new("TextChatMessageProperties")
		look.PrefixText = '<font color="#FFCD3C"><b>[VIP]</b></font> ' .. message.PrefixText
		return look
	end
end

return ChatController
