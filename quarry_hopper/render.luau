local outer = machine.part("drill_outer")
local inner = machine.part("drill_inner")
local beacon = machine.part("beacon_rotor")
local material = machine.value("material")
local drillStroke = machine.value("drill_stroke")
local beaconAngle = 0

function render(dt)
    local feeding = material:get() > 0
    local extension = drillStroke:get()
    if feeding then
        beaconAngle = (beaconAngle + dt * 210) % 360
    end
    outer:slide(vector.create(0, -0.875 * extension, 0))
    inner:slide(vector.create(0, -1.6875 * extension, 0))
    beacon:turn(beaconAngle)
end
