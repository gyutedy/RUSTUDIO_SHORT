local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local timing = require(ReplicatedStorage.Generated.timing)
local poses = require(ReplicatedStorage.Generated.poses)
local Town = require(ReplicatedStorage.Town)
local Cast = require(ReplicatedStorage.Cast)

local Director = {}
local townBuilt = false
local hero
local masked

local function ensureWorld()
    if townBuilt then
        return
    end
    Town.build()
    hero = Cast.make("Hero", Color3.fromRGB(0, 133, 255), CFrame.new(-0.8, 0, 1.5) * CFrame.Angles(0, math.pi, 0))
    masked = Cast.make("Masked", Color3.fromRGB(255, 50, 61), CFrame.new(1.6, 0, -2.2) * CFrame.Angles(0, math.pi * 0.85, 0))
    townBuilt = true
end

local function lerp(a, b, f)
    return a + (b - a) * f
end

local function ease(x)
    x = math.clamp(x, 0, 1)
    return x * x * (3 - 2 * x)
end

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
    frame = math.clamp(math.floor(frame), 1, #poses)
    local pose = poses[frame]
    local cam = Workspace.CurrentCamera
    if cam then
        cam.CFrame = CFrame.lookAt(Vector3.new(pose.position[1], pose.position[2], pose.position[3]),
            Vector3.new(pose.look_at[1], pose.look_at[2], pose.look_at[3]))
    end
    local t = (frame - 1) / timing.meta.fps
    local word = activeWord(frame)
    local strong = word and word.is_strong or false
    Cast.pose(hero, t, { walk = strong and 0.35 or 0, wave = strong and (frame % 60 < 30) })
    Cast.pose(masked, t, { walk = 0.25 })
    return word
end

_G.RS_SET_FRAME = Director.setFrame
_G.RS_DURATION = timing.meta.duration_seconds
_G.RS_TOTAL_FRAMES = timing.meta.total_frames
_G.RS_FPS = timing.meta.fps

Director.setFrame(1)

return Director
