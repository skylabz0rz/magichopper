local belt = machine.belt("main")
local pickup = machine.belt("pickup")
local gate = machine.intake("chute")
local cuttings = machine.intake("cuttings")
local rockChips = machine.intake("rock_chips")
local crusher = machine.jaw("crusher")
local frame = machine.body("frame")
local carriage = machine.body("carriage")
local plunge = machine.ram("plunge_ram")
local motor = machine.ram("rotary_motor")
local rightMotor = machine.ram("right_motor")
local driveBrake = machine.value("drive_brake")
local driveTravel = machine.value("drive_travel")
local driveSteer = machine.value("drive_steer")
local swivel = machine.ram("slew_ram")
local lift = machine.ram("lift_ram")
local material = machine.value("material")
local unloading = machine.value("unloading")
local drillStroke = machine.value("drill_stroke")
local maxStroke = 2.85
local centering = false
local targetAngle = nil
local pickupDrain, beltDrain = 0, 0

function start(how)
    if how ~= "taken" then
        material:set(0)
        unloading:set(0)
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

    local parked = machine.lever("park") > 0.5
    driveBrake:set(if parked then 1 else machine.lever("brake"))
    driveTravel:set(if parked then 0 else machine.lever("travel"))
    driveSteer:set(if parked then 0 else machine.lever("steer"))
    local velocity = frame:velocity()
    local speed = math.sqrt(velocity.x^2 + velocity.z^2)
    local lowRange = machine.lever("range") <= 0.24
    local stopped = speed < 0.35
    local mode = material:get()
    local dirt, rock = machine.pressed("dirt"), machine.pressed("rock")
    local mayDrill = parked and stopped

    if machine.pressed("stop") then
        mode = 0
        unloading:set(0)
    else
        if machine.pressed("unload") then
            if unloading:get() > 0 then
                unloading:set(0)
                machine.toast("Bin outlet closed")
            elseif mayDrill then
                unloading:set(1)
                machine.toast("Unloading bin")
            else
                machine.toast("Stop and set P to unload")
            end
        end
        if dirt or rock then
            if (dirt and (mode == 1 or mode == 3)) or (rock and mode == 2) then
                mode = 0
                machine.toast("Collection stopped")
            elseif mayDrill then
                mode = if rock then 2 else 1
                machine.toast(if rock then "Rock crusher engaged" else "Drilling site dirt")
            elseif dirt and lowRange and not parked then
                mode = 3
                machine.toast("Surface pickup armed - travel in range 1 or 2")
            else
                mode = 0
                machine.toast(if rock then "Stop and set P for rock" else "Set P to drill, or select range 1 or 2 to skim")
            end
        end
    end
    if (mode == 1 or mode == 2) and not mayDrill then
        mode = 0
        machine.toast("Drill retracting - parking interlock")
    elseif mode == 3 and (parked or not lowRange) then
        mode = 0
        machine.toast("Surface pickup off")
    end
    if not mayDrill then unloading:set(0) end

    local stroke = math.clamp(machine.joint("plunge"), 0, maxStroke)
    local clearance = frame:height(vector.create(0, 1.70 - stroke, -3.06))
    local contact = clearance <= 0.055
    local ground = carriage:ground()
    local onDirt = ground == "dirt"
    local onRock = ground == "rock"
    if mode == 1 and contact and not onDirt then
        mode = 0
        machine.toast("Move over dirt or use N on rock")
    end
    if (mode == 1 or mode == 2) and stroke >= maxStroke - 0.01 and not contact then
        mode = 0
        machine.toast("Ground beyond auger reach")
    end
    local skim = mode == 3 and speed > 0.15 and speed <= 3.85 and onDirt
    material:set(mode)
    drillStroke:set(stroke / maxStroke)
    if mode == 1 or mode == 2 then
        plunge:ask(math.clamp((clearance + 0.12) / 0.20, -1, 1), 1)
    elseif skim then
        -- Follow the surface and limit stroke to a shallow scrape under the tracks.
        local demand = math.min(clearance + 0.025, 2.12 - stroke)
        plunge:ask(math.clamp(demand / 0.16, -1, 1), 1)
    else
        plunge:ask(if stroke > 0.005 then -1 else 0, 1)
    end
    local milling = mode == 2 and onRock and clearance <= 0.12
    local drilling = mode == 1 or skim or milling
    motor:ask(if drilling then 1 else 0, 1)
    rightMotor:ask(if drilling then -1 else 0, 1)
    local collectingDirt = (mode == 1 or skim) and onDirt and clearance <= 0.10
    local crushing = mode == 2 and clearance <= 0.70
    cuttings:run(if collectingDirt then 1 else 0)
    rockChips:run(if milling and contact then 1 else 0)
    crusher:run(if crushing then 1 else 0)
    pickupDrain = if collectingDirt or crushing then 2 else math.max(0, pickupDrain - dt)
    pickup:run(if pickupDrain > 0 then 1 else 0)

    local open = unloading:get() > 0
    gate:run(if open then 1 else 0)
    beltDrain = if open then 2.7 else math.max(0, beltDrain - dt)
    belt:run(if beltDrain > 0 then 1 else 0)
end
