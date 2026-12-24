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

local function ensureWorld()
    if townBuilt then
        return
    end
    Town.build()
    townBuilt = true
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
    return activeWord(frame)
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
