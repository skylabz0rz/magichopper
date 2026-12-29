# Dirt Town Magic Hopper 0.10

Two Dirt Town mods, coded with OpenAI. Find both machines at the Forward Station under **Vehicles**.

| Edition | Steam Workshop | Release ZIP | Requirements |
| --- | --- | --- | --- |
| Magic Hopper 0.10 | [Subscribe on Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3864883854) | [Download vehicle and material plugin](https://github.com/skylabz0rz/magichopper/releases/download/v0.10.0/Magic-Hopper-0.10.zip) | Dirt Town Mod Loader with Extended Luau, plus the included Magic Hopper Material Feed plugin. Single-player only. Incompatible with multiplayer. |
| Quarry Hopper 0.7 | [Subscribe on Steam](https://steamcommunity.com/sharedfiles/filedetails/?id=3864883337) | [Download vehicle](https://github.com/skylabz0rz/magichopper/releases/download/v0.9.0/Quarry-Hopper-0.7.zip) | Native Dirt Town mod. No external loader required. |

**Workshop subscribers using Magic Hopper** should install the [Dirt Town Mod Loader](https://github.com/veilednet/DirtTownModLoader/releases) separately. Extract only `mods/magic_hopper_materials` from the Magic Hopper ZIP into the game's `mods` folder beside `dirttown.exe`. Enable Extended Luau and restart. Steam supplies the vehicle itself.

The [Quarry Hopper guide](Quarry%20Hopper%20Guide.md) covers drilling, carrying site material, and unloading the bin.

Magic Hopper is a crawler-mounted yard loader with a lifting, swiveling conveyor. It feeds dirt or crushed rock (called gravel in Dirt Town). Selecting a material lowers the spinning auger. When parked, it cuts a shallow depression before loading the belt. When spreading on the move, the bit follows the ground surface. Turning off the feed retracts it.

## Install

Requires Dirt Town build **8bc760ee0dcf** and a compatible [Dirt Town Mod Loader](https://github.com/veilednet/DirtTownModLoader) with Extended Luau enabled. The material feed is available in single-player.

1. From the ZIP, copy **magic_hopper** into the native mods folder shown on Dirt Town's **Mods** page.
2. Copy **mods/magic_hopper_materials** into the loader's **mods** folder next to `dirttown.exe`.
3. Set `extended luau = true` in `mod_configs/mod_loader.ini` next to `dirttown.exe` and restart.
4. Order **Magic Hopper** under **Vehicles** at the station. Set it on a level pad with space beyond the conveyor head.

## Load trucks

Use the two chassis-mounted steps to reach the operator seat under the striped umbrella. In the exterior view, your character sits facing the conveyor with hands on the two levers and boots on the footrests. Park on level ground, choose a height, then swivel the orange discharge chute over the middle of the bed. Raising the conveyor brings the chute closer to the hopper. Leave clearance above the truck's sidewalls when swinging the chute into place.

| Control | Action |
| --- | --- |
| **W / S**, **A / D** | Drive forward or reverse. A / D steers while moving and pivots the tracks at a standstill. |
| **1–6** | Select a travel range. A new hopper starts in range 3. |
| **Space**, **P** | Brake, or toggle the parking brake |
| **I / K** | Raise or lower the conveyor |
| **U / O** | Select the low or tall truck preset |
| **J / L** | Swivel the discharge chute up to 70° either way |
| **Y** | Return the conveyor to the centerline |
| **Left bracket** | Toggle dirt on or off |
| **N** | Toggle crushed rock on or off |
| **F3** and **F4** | Decrease or increase material output by one step. |
| **0** (number row) | Stop the feed and let the conveyor clear |
| **B** | Toggle the yellow warning light |

The six commanded track speeds are **1.5, 3.5, 6, 9, 12 and 15 m/s**. Use range 1 to line up the chute and range 6 for an open run. Ground speed depends on traction and load.

To spread a strip, select **1** or **2**, aim the conveyor and press **Left bracket** for dirt or **N** for crushed rock. You can start the feed while driving forward or in reverse, or start parked and then pull away. Allow the auger to lower and the first material to reach the end of the belt. Shifting up while spreading or rolling faster than **3.85 m/s** stops new feed and lets the belt clear.

Press the active material's button again to stop, or press the other material to switch. Material already on the belt travels to the truck after you stop or switch. The feed continues when you leave the seat. The ground-level panel also has both material buttons, output decrease and increase, stop, both height presets, and center.

On a level pad the nominal outlet height is about **2.3–7.1 m**. Dirt and gravel both start at **360 grains/sec (27 m³/min)**. Use F3 or F4 to adjust by 60 grains/sec, even while feeding. The seven rates are **180, 240, 300, 360, 420, 480 and 540 grains/sec**. The selected rate applies to both materials. Both crawlers have 30 cm more chassis clearance, wider tracks, and an 800 kW engine. Allow about three seconds for material to travel the length of the belt.

## Build from source

Run `python build.py PATH_TO_DIRT_TOWN_SDK` to regenerate the meshes and belt rigs for both editions. Run `native\build.bat PATH_TO_DIRT_TOWN_SDK` to compile the Windows x64 material plugin using the Mod Loader SDK and MSVC.

The material plugin checks the game build before calling its grain simulation. It resolves dirt and gravel by name from the site's materials and feeds loose grains into the belt intake.
