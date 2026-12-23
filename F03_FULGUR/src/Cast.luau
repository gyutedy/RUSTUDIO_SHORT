local Cast = {}

local SHIRTS = {
    Color3.fromRGB(0, 133, 255),
    Color3.fromRGB(255, 50, 61),
    Color3.fromRGB(255, 224, 29),
}
local SKIN = Color3.fromRGB(255, 204, 152)
local PANTS = Color3.fromRGB(34, 59, 112)
local INK = Color3.fromRGB(33, 28, 43)
local WHITE = Color3.fromRGB(255, 255, 255)

local function part(name, size, color, parent)
    local p = Instance.new("Part")
    p.Name = name
    p.Size = size
    p.Color = color
    p.Material = Enum.Material.SmoothPlastic
    p.TopSurface = Enum.SurfaceType.Smooth
    p.BottomSurface = Enum.SurfaceType.Smooth
    p.Anchored = true
    p.Parent = parent
    return p
end

function Cast.make(name, shirt, rootCFrame)
    local model = Instance.new("Model")
    model.Name = name
    model.Parent = game:GetService("Workspace")

    local root = part("Root", Vector3.new(0.01, 0.01, 0.01), INK, model)
    root.CFrame = rootCFrame

    local torso = part("Torso", Vector3.new(1.05, 1.16, 0.64), shirt, model)
    part("Belt", Vector3.new(1.06, 0.08, 0.65), INK, model)
    local head = part("Head", Vector3.new(0.9, 0.9, 0.9), SKIN, model)
    part("Hair", Vector3.new(0.95, 0.28, 0.95), Color3.fromRGB(101, 53, 30), model)

    local face = Instance.new("SurfaceGui")
    face.Name = "Face"
    face.Face = Enum.NormalId.Front
    face.Parent = head
    local text = Instance.new("TextLabel")
    text.Size = UDim2.new(1, 0, 0.55, 0)
    text.Position = UDim2.new(0, 0, 0.22, 0)
    text.BackgroundTransparency = 1
    text.Text = ":)"
    text.TextColor3 = INK
    text.TextScaled = true
    text.Font = Enum.Font.GothamBold
    text.Parent = face

    local leftArm = part("LeftArm", Vector3.new(0.42, 0.82, 0.6), shirt, model)
    local rightArm = part("RightArm", Vector3.new(0.42, 0.82, 0.6), shirt, model)
    local leftLeg = part("LeftLeg", Vector3.new(0.5, 1.0, 0.58), PANTS, model)
    local rightLeg = part("RightLeg", Vector3.new(0.5, 1.0, 0.58), PANTS, model)

    return {
        model = model,
        root = root,
        torso = torso,
        head = head,
        leftArm = leftArm,
        rightArm = rightArm,
        leftLeg = leftLeg,
        rightLeg = rightLeg,
    }
end

function Cast.pose(char, t, opts)
    opts = opts or {}
    local base = char.root.CFrame
    local walk = opts.walk or 0
    local wave = opts.wave or false
    local swing = math.sin(t * 9) * 0.4 * walk
    local bob = math.abs(math.sin(t * 9)) * 0.08 * walk + math.sin(t * 3) * 0.02

    char.torso.CFrame = base * CFrame.new(0, 1.7 + bob, 0)
    char.head.CFrame = base * CFrame.new(0, 2.72 + bob, 0) * CFrame.Angles(0, math.sin(t * 2) * 0.04, 0)
    char.leftLeg.CFrame = base * CFrame.new(-0.27, 1.0 + bob, 0) * CFrame.Angles(swing, 0, 0)
    char.rightLeg.CFrame = base * CFrame.new(0.27, 1.0 + bob, 0) * CFrame.Angles(-swing, 0, 0)
    local armL = wave and (2.6 + math.sin(t * 14) * 0.22) or -swing * 0.8
    local armR = -swing * 0.8
    char.leftArm.CFrame = base * CFrame.new(-0.74, 2.07 + bob, 0) * CFrame.Angles(armL, 0, 0.08)
    char.rightArm.CFrame = base * CFrame.new(0.74, 2.07 + bob, 0) * CFrame.Angles(armR, 0, -0.08)
end

return Cast
