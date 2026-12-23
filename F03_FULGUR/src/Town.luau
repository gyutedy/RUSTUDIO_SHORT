local Workspace = game:GetService("Workspace")
local Lighting = game:GetService("Lighting")

local Town = {}

local COLORS = {
    Color3.fromRGB(255, 230, 82),
    Color3.fromRGB(118, 230, 255),
    Color3.fromRGB(255, 181, 104),
    Color3.fromRGB(207, 153, 251),
    Color3.fromRGB(255, 246, 215),
}
local ROOFS = {
    Color3.fromRGB(255, 50, 61),
    Color3.fromRGB(24, 110, 224),
    Color3.fromRGB(154, 79, 38),
    Color3.fromRGB(37, 57, 81),
}

local function part(name, size, cframe, color, parent)
    local p = Instance.new("Part")
    p.Name = name
    p.Size = size
    p.CFrame = cframe
    p.Color = color
    p.Material = Enum.Material.SmoothPlastic
    p.TopSurface = Enum.SurfaceType.Smooth
    p.BottomSurface = Enum.SurfaceType.Smooth
    p.Anchored = true
    p.Parent = parent or Workspace
    return p
end

function Town.build()
    local root = Instance.new("Folder")
    root.Name = "Town"
    root.Parent = Workspace

    part("Ground", Vector3.new(180, 1, 180), CFrame.new(0, -0.5, 0), Color3.fromRGB(101, 222, 68), root)
    part("Road", Vector3.new(10, 0.08, 120), CFrame.new(0, 0.04, 0), Color3.fromRGB(65, 76, 97), root)

    for i = -16, 16 do
        part("Lane_" .. i, Vector3.new(0.16, 0.02, 1.6), CFrame.new(0, 0.09, i * 3.4),
            Color3.fromRGB(255, 224, 29), root)
    end

    for side = -1, 1, 2 do
        for j = -3, 3 do
            local idx = (j + 4) + (side > 0 and 1 or 0)
            local color = COLORS[(idx % #COLORS) + 1]
            local roof = ROOFS[(idx % #ROOFS) + 1]
            local x = side * 10
            local z = j * 11
            local yaw = side > 0 and -math.pi / 2 or math.pi / 2
            local base = CFrame.new(x, 0, z) * CFrame.Angles(0, yaw, 0)

            local house = Instance.new("Model")
            house.Name = "House_" .. side .. "_" .. j
            house.Parent = root

            part("Body", Vector3.new(9, 6.4, 5.4), base * CFrame.new(0, 3.2, -1),
                color, house)
            part("Roof", Vector3.new(9.6, 0.5, 6), base * CFrame.new(0, 6.6, -1),
                roof, house)
            part("Door", Vector3.new(1.9, 2.9, 0.2), base * CFrame.new(0, 1.45, 1.76),
                roof, house)
            for wy = 2, 4.8, 2.4 do
                for wx = -2.8, 2.8, 2.8 do
                    part("Window", Vector3.new(1.5, 1.7, 0.14),
                        base * CFrame.new(wx, wy, 1.72),
                        Color3.fromRGB(155, 244, 255), house)
                end
            end
            part("Lamp", Vector3.new(0.2, 4.2, 0.2),
                CFrame.new(side * 6.4, 2.1, z + 4),
                Color3.fromRGB(33, 28, 43), house)
            part("LampTop", Vector3.new(0.7, 0.3, 0.7),
                CFrame.new(side * 6.4, 4.35, z + 4),
                Color3.fromRGB(255, 244, 207), house)
        end
    end

    local car = Instance.new("Model")
    car.Name = "BlueCar"
    car.Parent = root
    part("Body", Vector3.new(2.0, 0.95, 3.6), CFrame.new(-2.1, 0.7, -4),
        Color3.fromRGB(0, 133, 255), car)
    part("Cabin", Vector3.new(1.75, 0.75, 2.1), CFrame.new(-2.1, 1.52, -4.1),
        Color3.fromRGB(95, 133, 163), car)
    for sx = -1, 1, 2 do
        for sz = -1, 1, 2 do
            part("Wheel", Vector3.new(0.85, 0.2, 0.85),
                CFrame.new(-2.1 + sx * 0.93, 0.46, -4 + sz * 1.16)
                    * CFrame.Angles(0, 0, math.pi / 2),
                Color3.fromRGB(33, 28, 43), car)
        end
    end

    Lighting.Ambient = Color3.fromRGB(120, 130, 160)
    Lighting.OutdoorAmbient = Color3.fromRGB(150, 160, 190)
    Lighting.Brightness = 2.4
    local sun = Instance.new("DirectionalLight")
    sun.Name = "KeyLight"
    sun.Color = Color3.fromRGB(255, 243, 218)
    sun.Brightness = 2.1
    sun.Parent = Lighting

    return root
end

return Town
