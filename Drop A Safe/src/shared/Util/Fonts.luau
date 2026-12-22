-- The two fonts everything uses, for the FontFace property. Title: capitals for headings, prices,
-- buttons and signs. Body: small text and names.
return {
	Title = Font.new("rbxasset://fonts/families/Oswald.json", Enum.FontWeight.Bold),
	Body = Font.fromEnum(Enum.Font.BuilderSansBold),
}
