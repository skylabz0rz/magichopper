local drill = machine.part("auger")
local outer = machine.part("drill_outer")
local inner = machine.part("drill_inner")
local beacon = machine.part("beacon_rotor")
local material = machine.value("material")
local drillStroke = machine.value("drill_stroke")
local angle = 0
local beaconAngle = 0

function render(dt)
    local feeding = material:get() > 0
    local extension = drillStroke:get()
    if feeding or extension > 0 then
        angle = (angle + dt * 300) % 360
    end
    if feeding then
        beaconAngle = (beaconAngle + dt * 210) % 360
    end
    outer:slide(vector.create(0, -0.70 * extension, 0))
    inner:slide(vector.create(0, -1.35 * extension, 0))
    drill:slide(vector.create(0, -2.00 * extension, 0))
    drill:turn(angle)
    beacon:turn(beaconAngle)
end
