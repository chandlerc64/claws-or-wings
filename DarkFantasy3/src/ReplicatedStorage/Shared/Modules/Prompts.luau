--[[
	Prompts — the one ProximityPrompt-on-a-tagged-thing helper (was copied per system: Fuse, Collect's upgrade stand...).
	Server side puts the prompt on (everyone sees it); the client listens for its name and opens / does the thing.
	  Prompts.Tag(tag, spec)                 a prompt on every instance tagged `tag` (a BasePart, or a Model's PrimaryPart),
	                                         now and as more appear. spec = { Name, Action, Object, Distance, HoldDuration,
	                                         Key? } (Key = a KeyCode name; nil = Roblox's default E. Keep it OFF a key the
	                                         game binds itself near that stand, e.g. an egg card's E / R / T)
	  Prompts.Host(prompt, tag) -> Instance  the tagged instance a prompt sits on (the part, or the model above it)
	  Prompts.On(tag, name, fn(host, prompt))   client: runs when the local player triggers a prompt of that name
]]
local CollectionService = game:GetService("CollectionService")
local ProximityPromptService = game:GetService("ProximityPromptService")

local Prompts = {}

local function add(host: Instance, spec)
	local part = if host:IsA("Model") then host.PrimaryPart else host
	assert(part and part:IsA("BasePart"), `{host:GetFullName()}: a prompt needs a BasePart or a Model with a PrimaryPart`)
	if part:FindFirstChild(spec.Name) then
		return
	end
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name, prompt.ActionText, prompt.ObjectText = spec.Name, spec.Action, spec.Object
	prompt.MaxActivationDistance, prompt.HoldDuration, prompt.RequiresLineOfSight = spec.Distance, spec.HoldDuration, false
	if spec.Key then
		prompt.KeyboardKeyCode = Enum.KeyCode[spec.Key]
	end
	prompt.Parent = part
end

function Prompts.Tag(tag: string, spec)
	CollectionService:GetInstanceAddedSignal(tag):Connect(function(host)
		add(host, spec)
	end)
	for _, host in CollectionService:GetTagged(tag) do
		add(host, spec)
	end
end

function Prompts.Host(prompt: ProximityPrompt, tag: string): Instance
	local part = prompt.Parent :: Instance
	return if CollectionService:HasTag(part, tag) then part else part.Parent :: Instance
end

function Prompts.On(tag: string, name: string, fn: (Instance, ProximityPrompt) -> ())
	ProximityPromptService.PromptTriggered:Connect(function(prompt)
		if prompt.Name == name then
			fn(Prompts.Host(prompt, tag), prompt)
		end
	end)
end

return Prompts
