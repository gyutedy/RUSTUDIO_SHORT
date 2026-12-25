local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local timing = require(ReplicatedStorage.Generated.timing)
local poses = require(ReplicatedStorage.Generated.poses)
local Town = require(ReplicatedStorage.Town)

local Director = {}
local townBuilt = false
local fps = timing.meta.fps or 30
local totalFrames = #poses
local currentFace = nil

local FACE_PATH = "rbxasset://textures/rustudio/faces/"

local function applyAppearance(character)
    if not character then
        return
    end
    local colors = character:FindFirstChildOfClass("BodyColors")
    if colors then
        local yellow = Color3.fromRGB(245, 205, 48)
        local blue = Color3.fromRGB(13, 105, 172)
        local green = Color3.fromRGB(164, 189, 71)
        colors.HeadColor3 = yellow
        colors.LeftArmColor3 = yellow
        colors.RightArmColor3 = yellow
        colors.TorsoColor3 = blue
        colors.LeftLegColor3 = green
        colors.RightLegColor3 = green
        for _, partName in ipairs({"Head", "Left Arm", "Right Arm", "Torso", "Left Leg", "Right Leg"}) do
            local part = character:FindFirstChild(partName)
            if part and part:IsA("BasePart") then
                local c = (partName == "Torso" and blue)
                    or ((partName == "Left Leg" or partName == "Right Leg") and green)
                    or yellow
                part.Color = c
            end
        end
    end
    local head = character:FindFirstChild("Head")
    if head then
        for _, child in ipairs(head:GetChildren()) do
            if child:IsA("Decal") or child:IsA("Texture") then
                child:Destroy()
            end
        end
        local decal = Instance.new("Decal")
        decal.Name = "ClassicFace"
        decal.Face = Enum.NormalId.Front
        decal.Texture = FACE_PATH .. (currentFace or "smile") .. ".png"
        decal.Parent = head
    end
end

local function setFace(name)
    if currentFace == name then
        return
    end
    currentFace = name
    local character = Players.LocalPlayer and Players.LocalPlayer.Character
    local head = character and character:FindFirstChild("Head")
    local decal = head and head:FindFirstChild("ClassicFace")
    if decal then
        decal.Texture = FACE_PATH .. name .. ".png"
    end
end

local function ensureWorld()
    if townBuilt then
        return
    end
    Town.build()
    townBuilt = true
end

local function applyNow(character)
    if not character then return end
    local colors = character:FindFirstChildOfClass("BodyColors")
    if colors then
        local yellow = Color3.fromRGB(245, 205, 48)
        local blue = Color3.fromRGB(13, 105, 172)
        local green = Color3.fromRGB(164, 189, 71)
        colors.HeadColor3 = yellow
        colors.LeftArmColor3 = yellow
        colors.RightArmColor3 = yellow
        colors.TorsoColor3 = blue
        colors.LeftLegColor3 = green
        colors.RightLegColor3 = green
        for _, partName in ipairs({"Head", "Left Arm", "Right Arm", "Torso", "Left Leg", "Right Leg"}) do
            local part = character:FindFirstChild(partName)
            if part and part:IsA("BasePart") then
                local c = (partName == "Torso" and blue)
                    or ((partName == "Left Leg" or partName == "Right Leg") and green)
                    or yellow
                part.Color = c
            end
        end
    end
    local head = character:FindFirstChild("Head")
    if head then
        for _, child in ipairs(head:GetChildren()) do
            if child:IsA("Decal") or child:IsA("Texture") then
                child:Destroy()
            end
        end
        local decal = Instance.new("Decal")
        decal.Name = "ClassicFace"
        decal.Face = Enum.NormalId.Front
        decal.Texture = FACE_PATH .. (currentFace or "smile") .. ".png"
        decal.Parent = head
    end
end

RenderStepped:Connect(function()
    local frame = math.floor((os.clock() - startClock) * fps + 0.5) + 1
    Director.setFrame(frame)
    local player = Players.LocalPlayer
    if player and player.Character then
        applyNow(player.Character)
    end
end)

local function activeWord(frame)
    local found
    for _, w in ipairs(timing.words) do
        if w.start_frame <= frame and frame <= w.end_frame then
            found = w
        end
    end
    return found
end

function Director.setFrame(frame)
    ensureWorld()
    local player = Players.LocalPlayer
    if player and player.Character then
        applyAppearance(player.Character)
    end
    frame = math.clamp(math.floor(frame), 1, totalFrames)
    local pose = poses[frame]
    local cam = Workspace.CurrentCamera
    if cam then
        cam.CameraType = Enum.CameraType.Scriptable
        cam.CFrame = CFrame.lookAt(
            Vector3.new(pose.position[1], pose.position[2], pose.position[3]),
            Vector3.new(pose.look_at[1], pose.look_at[2], pose.look_at[3])
        )
    end
    local word = activeWord(frame)
    if word and word.is_strong then
        setFace("happy")
    elseif word then
        setFace("smile")
    end
    return word
end

_G.RS_SET_FRAME = Director.setFrame
_G.RS_DURATION = timing.meta.duration_seconds
_G.RS_TOTAL_FRAMES = totalFrames
_G.RS_FPS = fps

local startClock = os.clock()

RunService.RenderStepped:Connect(function()
    local frame = math.floor((os.clock() - startClock) * fps + 0.5) + 1
    Director.setFrame(frame)
end)

Director.setFrame(1)

return Director
