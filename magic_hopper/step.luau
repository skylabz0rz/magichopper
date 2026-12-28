local belt = machine.belt("main")
local chute = machine.intake("chute")
local lift = machine.ram("lift_ram")
local swivel = machine.ram("slew_ram")
local frame = machine.body("frame")
local material = machine.value("material")
local drillStroke = machine.value("drill_stroke")

local dirtGrainsPerSecond = 120
local gravelGrainsPerSecond = 3 * dirtGrainsPerSecond
local beltTravelSeconds = 2.7
local grainIndex = 0
local gravelCell = 0
local carry = 0
local remaining = 0
local targetAngle = nil
local centering = false
local maxStroke = 2.40
local strokeRate = 1.0
local boreRadius = 0.46
local boreDepth = 0.12
local borePoint = nil
local groundBeforeCut = nil
local waitForCut = 0
local contactTime = 0
local spreading = false

local function retractDrill(dt)
    spreading = false
    borePoint = nil
    groundBeforeCut = nil
    waitForCut = 0
    contactTime = 0
    drillStroke:set(math.max(0, drillStroke:get() - dt * strokeRate / maxStroke))
end

local function terrainAvailable()
    return terrain and terrain.height and terrain.dig
end

local function drillReady(dt)
    local up = frame:up()
    local velocity = frame:velocity()
    local speedSquared = velocity.x^2 + velocity.z^2
    local lowRange = machine.lever("range") <= 0.24
    if up.y < 0.5 then return false, "Hopper too steep to feed" end
    if speedSquared > 3.85^2 or (not lowRange and (spreading or speedSquared > 0.35^2)) then
        return false, "Select range 1 or 2 and slow down to spread"
    end
    local rest = frame:position() - 3.06 * frame:forward() + 1.70 * up
    local distance = drillStroke:get() * maxStroke
    local tip = rest - distance * up
    local height = terrain.height(tip.x, tip.z)
    if not height then return false, "Ground unavailable at the auger" end

    local target = math.clamp(distance + (tip.y - height) / up.y, 0, maxStroke)
    distance += math.clamp(target - distance, -dt * strokeRate, dt * strokeRate)
    drillStroke:set(distance / maxStroke)
    tip = rest - distance * up
    height = terrain.height(tip.x, tip.z)
    if not height then return false, "Ground unavailable at the auger" end
    local leftBore = borePoint and (tip.x - borePoint.x)^2 + (tip.z - borePoint.z)^2 > 0.28^2
    if lowRange and (speedSquared > 0.12^2 or leftBore) then
        spreading = true
        borePoint = nil
        groundBeforeCut = nil
    elseif leftBore then
        return false, "Select range 1 or 2 to spread while moving"
    end
    if spreading then
        -- Follow the passing surface. Only a stationary bore edits the terrain.
        if tip.y - height > 0.045 and distance >= maxStroke - 0.001 then
            return false, "Ground beyond auger reach"
        end
        if math.abs(tip.y - height) > 0.045 then
            contactTime = 0
            return false
        end
        contactTime += dt
        return contactTime >= 0.18
    end
    if tip.y > height + 0.006 then
        contactTime = 0
        if distance >= maxStroke - 0.001 then
            return false, "Ground beyond auger reach"
        end
        return false
    end

    if not borePoint then
        -- Sample outside the cut so restarting in the same bore does not deepen it.
        local r = boreRadius + 0.25
        local east, west = terrain.height(tip.x+r, tip.z), terrain.height(tip.x-r, tip.z)
        local north, south = terrain.height(tip.x, tip.z+r), terrain.height(tip.x, tip.z-r)
        if not (east and west and north and south) then return false, "Ground unavailable at the auger" end
        local rim = (east + west + north + south) * 0.25
        local depth = math.min(boreDepth, height - rim + boreDepth, (maxStroke - distance) * up.y - 0.015)
        borePoint = tip
        if depth > 0.025 then
            groundBeforeCut = height
            terrain.dig(tip.x, tip.z, boreRadius, depth)
        end
        return false
    end

    -- Terrain edits take effect on a later tick. The mesh and feed both use this stroke.
    if groundBeforeCut then
        if height > groundBeforeCut - 0.002 then
            waitForCut += dt
            if waitForCut > 4 then return false, "Auger could not cut this ground" end
            return false
        end
        groundBeforeCut = nil
    end
    contactTime += dt
    return contactTime >= 0.18
end

function start(how)
    if how ~= "taken" then
        material:set(0)
        drillStroke:set(0)
    end
end

function step(dt)
    if machine.pressed("home") then
        centering = true
    end
    local swing = machine.lever("swing")
    if math.abs(swing) > 0.05 then
        centering = false
        swivel:ask(swing, 1)
    elseif centering then
        local yaw = machine.joint("slew")
        if math.abs(yaw) < 0.08 then
            centering = false
        else
            swivel:ask(math.clamp(-yaw / (12 * math.max(dt, 0.001)), -1, 1), 1)
        end
    end
    if machine.pressed("low") then
        targetAngle = 4.75
    elseif machine.pressed("high") then
        targetAngle = 30
    end
    local command = machine.lever("lift")
    if math.abs(command) > 0.05 then
        targetAngle = nil
        lift:ask(command, 1)
    elseif targetAngle then
        local error = targetAngle - machine.joint("lift")
        if math.abs(error) < 0.08 then
            targetAngle = nil
        else
            lift:ask(math.clamp(error / (4 * math.max(dt, 0.001)), -1, 1), 1)
        end
    end

    local selection = material:get()
    local dirtPressed, rockPressed = machine.pressed("dirt"), machine.pressed("rock")
    if machine.pressed("stop") then
        selection = 0
    elseif dirtPressed or rockPressed then
        local requested = if rockPressed then 2 else 1
        if selection == requested then
            selection = 0
            machine.toast("Feed off - clearing belt")
        elseif magic_hopper and magic_hopper.available() and terrainAvailable() then
            selection = requested
            machine.toast(if selection == 2 then "Crushed rock selected" else "Dirt selected")
        else
            machine.toast("Material feed needs the Magic Hopper plugin in single-player")
        end
    end

    local ready = false
    if selection > 0 then
        if magic_hopper and magic_hopper.available() and terrainAvailable() then
            local reason
            ready, reason = drillReady(dt)
            if reason then
                selection = 0
                machine.toast(reason)
            end
        else
            selection = 0
        end
    end
    if selection == 0 then retractDrill(dt) end
    material:set(selection)
    local spin = if ready or remaining > 0 then 1 else 0
    belt:run(spin)
    chute:run(spin)

    if ready then
        local up, forward = frame:up(), frame:forward()
        local right = vector.cross(up, forward)
        local mouth = frame:position() + 2.55 * up + 1.15 * forward
        local velocity = frame:velocity()
        local grainsPerSecond = if selection == 2 then gravelGrainsPerSecond else dirtGrainsPerSecond
        carry += math.clamp(dt, 0, 0.05) * grainsPerSecond
        local count = math.floor(carry)
        carry -= count
        local fed = 0
        -- Spread gravel over the chute cross-section so a fresh grain has room.
        -- A full grain pool must never leave a backlog for the next tick.
        local tries = if selection == 2 then 3 * count else count
        for _ = 1, tries do
            local offset, depth, height
            if selection == 2 then
                -- Visit all 7 x 5 x 4 cells before reusing a position.
                gravelCell = (gravelCell + 47) % 140
                offset = (gravelCell % 7 - 3) * 0.125
                depth = (math.floor(gravelCell / 7) % 5 - 2) * 0.14
                height = math.floor(gravelCell / 35) * 0.16 - 0.31
            else
                grainIndex = (grainIndex + 1) % 24
                offset = ((grainIndex % 6) - 2.5) * 0.125
                depth = (math.floor(grainIndex / 6) - 1.5) * 0.125
                height = 0
            end
            local p = mouth + offset * right + depth * forward + height * up
            if magic_hopper.feed(selection, p.x, p.y, p.z, velocity.x, velocity.y, velocity.z) then
                fed += 1
                if fed == count then break end
            end
        end
        remaining = beltTravelSeconds
    else
        carry = 0
        remaining = math.max(0, remaining - dt)
    end
end
