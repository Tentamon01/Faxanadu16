-- Builds the test art with Aseprite (batch mode). Run from the project folder:
--
--   Aseprite.exe -b --script-param out="<project>\content\test\assets" --script tools\art\aseprite\build_test_art.lua
--
-- Writes hero.png, sword.png, grunt.png, brute.png, bat.png, boss.png, tiles.png, sky.png
-- and hills.png (the town skyline layer).
-- Sprites face right. Cell order must match content/test/spritesheets/*.json.
-- Every image stays under the engine's limit of 15 opaque colours. All art is original.

local out = app.params["out"]
if not out or out == "" then
    error("pass the output folder with --script-param out=\"...\"")
end

local CLEAR = Color { r = 0, g = 0, b = 0, a = 0 }

local function rgb(r, g, b)
    return Color { r = r, g = g, b = b, a = 255 }
end

-- A sprite with one transparent drawing layer (the default layer is removed).
local function canvas(w, h)
    local spr = Sprite(w, h, ColorMode.RGB)
    local layer = spr:newLayer()
    layer.name = "art"
    local cel = spr:newCel(layer, spr.frames[1])
    cel.image:clear(CLEAR)
    spr:deleteLayer(spr.layers[1])
    return spr, cel.image
end

local function export(spr, name)
    spr:saveCopyAs(out .. "/" .. name)
    spr:close()
end

-- ---------------------------------------------------------------------------
-- Character-grid drawing: a part is a list of strings; "." is transparent.
-- ---------------------------------------------------------------------------
local function stamp(grid, w, h, part, ox, oy)
    for row, line in ipairs(part) do
        for col = 1, #line do
            local ch = line:sub(col, col)
            local x, y = ox + col - 1, oy + row - 1
            if ch ~= "." and x >= 0 and x < w and y >= 0 and y < h then
                grid[y * w + x] = ch
            end
        end
    end
end

-- Dark outline around every shape, inside the cell.
local function outline(grid, w, h)
    local edge = {}
    for y = 0, h - 1 do
        for x = 0, w - 1 do
            if not grid[y * w + x] then
                if (x > 0 and grid[y * w + x - 1]) or (x < w - 1 and grid[y * w + x + 1])
                    or (y > 0 and grid[(y - 1) * w + x]) or (y < h - 1 and grid[(y + 1) * w + x]) then
                    edge[#edge + 1] = y * w + x
                end
            end
        end
    end
    for _, i in ipairs(edge) do grid[i] = "o" end
end

-- Draws a sheet of equal cells in one row. Each pose is a list of { part, x, y }.
local function build_sheet(name, w, h, palette, poses)
    local spr, img = canvas(w * #poses, h)
    for index, pose in ipairs(poses) do
        local grid = {}
        for _, item in ipairs(pose) do stamp(grid, w, h, item[1], item[2], item[3]) end
        outline(grid, w, h)
        for y = 0, h - 1 do
            for x = 0, w - 1 do
                local ch = grid[y * w + x]
                if ch then
                    local colour = palette[ch]
                    if not colour then error(name .. ": no colour for '" .. ch .. "'") end
                    img:putPixel((index - 1) * w + x, y, colour)
                end
            end
        end
    end
    export(spr, name)
end

-- ---------------------------------------------------------------------------
-- Hero (24x24 cells, 11 poses)
-- ---------------------------------------------------------------------------
local function build_hero()
    local palette = {
        o = rgb(24, 16, 32), s = rgb(244, 196, 152), S = rgb(196, 134, 104), e = rgb(32, 40, 72),
        h = rgb(120, 62, 28), H = rgb(184, 108, 44), t = rgb(56, 112, 208), T = rgb(34, 66, 140),
        k = rgb(104, 92, 112), K = rgb(70, 60, 82), b = rgb(110, 68, 40), g = rgb(240, 192, 64),
        w = rgb(224, 232, 248),
    }
    local head = {
        "..hhhhh...",
        ".hHHHHhh..",
        "hHHhhhhhh.",
        "hhhsssshs.",
        "hhssssess.",
        "hhsssssss.",
        ".hSsssss..",
        "...SSS....",
    }
    local head_back = {
        "..hhhhhh..",
        ".hHHHHHhh.",
        "hHHHhhhhhh",
        "hHhhhhhhhh",
        "hhhhhhhhhh",
        ".hhhhhhhh.",
        "..hhhhhh..",
        "...SSSS...",
    }
    local torso = {
        ".tttttt.",
        "TttttttT",
        "TtttttT.",
        "TtttttT.",
        "bbbgbbb.",
        "TttttttT",
    }
    local stand = {
        "...KK..kk...",
        "...KK..kk...",
        "...KK..kk...",
        "...bb..bb...",
        "...bb..bb...",
        "...bbb.bbb..",
    }
    local stride_a = {
        "...kk.KK....",
        "..kk...KK...",
        ".kk.....KK..",
        ".bb.....bb..",
        "bb.......bb.",
        "b........bbb",
    }
    local stride_b = {
        "...KK.kk....",
        "..KK...kk...",
        ".KK.....kk..",
        ".bb.....bb..",
        "bb.......bb.",
        "b........bbb",
    }
    local passing = {
        "....Kkkk....",
        "....Kkk.....",
        "....Kkk.....",
        "....bbb.....",
        "....bb......",
        "....bbbb....",
    }
    local tucked = {
        "...KK..kk...",
        "..KKK..kkk..",
        "..bbb...kk..",
        "..bb...bbb..",
    }
    local spread = {
        "...KK..kk...",
        "..KK....kk..",
        "..KK....kk..",
        ".KK......kk.",
        ".bb......bb.",
        ".bbb.....bbb",
    }
    local crouch = {
        "..KKKK.kkkk.",
        "..bb.....bb.",
        "..bbb....bbb",
    }
    local climb_a = {
        "...kk..kk...",
        "...kk..bb...",
        "...kk..bbb..",
        "...bb.......",
        "...bb.......",
        "...bbb......",
    }
    local climb_b = {
        "...kk..kk...",
        "...bb..kk...",
        "..bbb..kk...",
        ".......bb...",
        ".......bb...",
        "......bbb...",
    }
    local sword_rest = {
        "....w.",
        "....w.",
        "....w.",
        "....w.",
        "....w.",
        "....w.",
        "...ggg",
        "ss.sg.",
        ".sss..",
    }
    local sword_high = {
        "....w.",
        "....w.",
        "....w.",
        "....w.",
        "...ggg",
        "....s.",
        "...ss.",
        "..ss..",
        ".ss...",
        "ss....",
    }
    local sword_low = {
        "ss......",
        ".ssg....",
        "..sgwwww",
        "...g....",
    }
    local arm_high = { "ss", "ss", "TT", "tT", "tt", "tt", "tt", "tt" }
    local arm_mid = { "ss", "ss", "TT", "tt" }
    local arm_thrust = { "TTtss", "ttTss" }

    -- Upper body shifted down by `bob` pixels.
    local function standing(bob, legs)
        return { { legs, 6, 17 }, { torso, 8, 11 + bob }, { head, 7, 3 + bob }, { sword_rest, 14, 6 + bob } }
    end

    local poses = {
        standing(0, stand),     -- 0 idle
        standing(1, stand),     -- 1 idle, breathing
        standing(1, stride_a),  -- 2 walk
        standing(0, passing),   -- 3 walk
        standing(1, stride_b),  -- 4 walk
        standing(0, passing),   -- 5 walk
        { { tucked, 6, 17 }, { torso, 8, 11 }, { head, 7, 3 }, { sword_high, 14, 2 } },   -- 6 jump
        standing(0, spread),    -- 7 fall
        { { crouch, 6, 20 }, { torso, 8, 14 }, { head, 7, 6 }, { sword_low, 14, 16 } },   -- 8 land
        { { climb_a, 6, 17 }, { torso, 8, 11 }, { head_back, 7, 3 }, { arm_high, 15, 4 }, { arm_mid, 7, 10 } },
        { { climb_b, 6, 17 }, { torso, 8, 11 }, { head_back, 7, 3 }, { arm_mid, 15, 10 }, { arm_high, 7, 4 } },
        { { stride_a, 6, 17 }, { torso, 8, 12 }, { head, 8, 4 }, { arm_thrust, 14, 13 } }, -- 11 thrust
    }
    build_sheet("hero.png", 24, 24, palette, poses)
end

-- ---------------------------------------------------------------------------
-- Enemies. Each sheet: cells 0 and 1 are the moving cycle, cell 2 is the attack.
-- The bottom row of a cell sits on the bottom of the enemy's collision box.
-- ---------------------------------------------------------------------------
local function build_grunt()
    local palette = {
        o = rgb(20, 28, 20), g = rgb(104, 184, 72), G = rgb(64, 128, 52), y = rgb(255, 224, 64),
        r = rgb(176, 32, 32), n = rgb(132, 92, 52), N = rgb(92, 60, 36), w = rgb(240, 240, 224),
    }
    local head = {
        "....gggggg.....",
        ".G.gggggggg....",
        ".GGggggggggg...",
        "..Gggggyrggyr..",
        "...ggggggggggg.",
        "...GggggwGwGw..",
        "....GGggggg....",
    }
    local body = { "nnnnnnn", "NnnnnnN", "NNNNNNN", "NnnnnnN" }
    local legs_a = { "GG...GG..", "GG...GG..", "GGG..GGG." }
    local legs_b = { "..GGGG...", "..GG.GG..", "..GGGGGG." }
    local arm = { "gg.", ".gg", "..w" }
    local claw = { "......w", "gggggww", "......w" }
    build_sheet("grunt.png", 16, 16, palette, {
        { { legs_a, 4, 13 }, { body, 4, 9 }, { head, 0, 2 }, { arm, 10, 9 } },
        { { legs_b, 4, 13 }, { body, 4, 9 }, { head, 0, 3 }, { arm, 10, 10 } },
        { { legs_a, 4, 13 }, { body, 4, 9 }, { head, 1, 3 }, { claw, 9, 9 } },
    })
end

local function build_brute()
    local palette = {
        o = rgb(36, 20, 16), a = rgb(224, 140, 60), A = rgb(168, 92, 40), y = rgb(255, 232, 120),
        n = rgb(112, 84, 72), N = rgb(76, 56, 52), c = rgb(150, 104, 60), C = rgb(104, 68, 40),
        w = rgb(236, 228, 208),
    }
    local head = {
        "..aaaaaa..",
        ".aaaaaaaa.",
        "AaaaaAAAAa",
        "Aaaaaayaya",
        "Aaaaaaaaaa",
        ".AaaawAAw.",
        "..AAAAAA..",
    }
    local body = {
        "..aaaaaaaaa..",
        ".aaaaaaaaaaa.",
        "AaaaaaaaaaaaA",
        "AAaaaaaaaaaAA",
        "AAnnnnnnnnnAA",
        "AA.nnnNnnn.AA",
        "aa.NNNNNNN.aa",
    }
    local legs_a = { "AAA....AAA.", "AAA....AAA.", "NNNN...NNNN" }
    local legs_b = { "..AAA.AAA..", "..AAA.AAA..", "..NNNNNNNN." }
    local club_up = { ".ccc", "cccc", "cccc", ".cc.", ".CC.", ".CC.", ".CC." }
    local club_out = { "......ccc.", "CCCCCCcccc", "......cccc", "......ccc." }
    build_sheet("brute.png", 20, 24, palette, {
        { { legs_a, 4, 21 }, { body, 2, 14 }, { head, 5, 7 }, { club_up, 15, 9 } },
        { { legs_b, 4, 21 }, { body, 2, 15 }, { head, 5, 8 }, { club_up, 15, 10 } },
        { { legs_a, 4, 21 }, { body, 2, 15 }, { head, 6, 9 }, { club_out, 10, 15 } },
    })
end

local function build_bat()
    local palette = {
        o = rgb(24, 12, 36), p = rgb(150, 88, 208), P = rgb(100, 52, 152), y = rgb(255, 216, 80),
        w = rgb(244, 240, 255),
    }
    local body = { "P....P", "pPppPp", "pyppyp", "pppppp", ".pwpw.", "..PP.." }
    local wing_up_l = { "P....", "PP...", "PpP..", "PppP.", ".PpPP", "..PPP" }
    local wing_up_r = { "....P", "...PP", "..PpP", ".PppP", "PPpP.", "PPP.." }
    local wing_down_l = { "..PPP", ".PpPP", "PppP.", "PpP..", "PP...", "P...." }
    local wing_down_r = { "PPP..", "PPpP.", ".PppP", "..PpP", "...PP", "....P" }
    build_sheet("bat.png", 16, 12, palette, {
        { { wing_up_l, 1, 1 }, { wing_up_r, 10, 1 }, { body, 5, 3 } },
        { { wing_down_l, 1, 4 }, { wing_down_r, 10, 4 }, { body, 5, 2 } },
        { { wing_up_l, 0, 0 }, { wing_up_r, 11, 0 }, { body, 5, 4 }, { { "w..w", ".ww." }, 6, 9 } },
    })
end

local function build_boss()
    local palette = {
        o = rgb(12, 8, 20), m = rgb(88, 92, 128), M = rgb(56, 56, 88), l = rgb(148, 156, 192),
        r = rgb(184, 40, 56), R = rgb(120, 20, 44), y = rgb(255, 208, 48), h = rgb(224, 212, 176),
        H = rgb(160, 140, 108), w = rgb(232, 240, 255),
    }
    local helm = {
        "h............h",
        "hh..........hh",
        ".Hh.llllll.hH.",
        "..HlmmmmmmlH..",
        "...mmmmmmmmm..",
        "...MMyyMMyyM..",
        "...mmmmmmmmm..",
        "...MmMmMmMmM..",
        "....MMMMMMM...",
    }
    local torso = {
        ".llll.mmmmmm.llll.",
        "lmmmmlmmmmmmlmmmml",
        "mmmmMmmrrrrmmMmmmm",
        "MMMM.mmrRRrmm.MMMM",
        ".mm..mmmrrmmm..mm.",
        ".mm..MmmmmmmM..mm.",
        ".ll..MMMyyMMM..ll.",
        ".....rrrrrrrr.....",
    }
    local cape = {
        "RRRR", "RRRRR", "RRRRR", "RrRRR", "RrRRR", "RrRRRR", "RrRRRR", "RrRRRR", "RRRRRR", "RRrRRR",
        "RRrRRR", "R.RR.R",
    }
    local legs_a = { "mmm....mmm", "mmm....mmm", "MMM....MMM", "llll...llll", "MMMM...MMMM" }
    local legs_b = { "..mmm.mmm.", "..mmm.mmm.", "..MMM.MMM.", "..llllllll", "..MMMMMMMM" }
    local blade_up = {
        "..w..", ".wwl.", ".wwl.", ".wwl.", ".wwl.", ".wwl.", ".wwl.", ".wwl.", ".wwl.", ".wwl.",
        "yyyyy", "..H..", "..H..",
    }
    local blade_out = { "..y............", "HHyllllllllll..", "HHywwwwwwwwwww.", "..y............" }
    build_sheet("boss.png", 32, 32, palette, {
        { { cape, 3, 14 }, { legs_a, 10, 27 }, { torso, 6, 19 }, { helm, 8, 10 }, { blade_up, 25, 9 } },
        { { cape, 3, 15 }, { legs_b, 10, 27 }, { torso, 6, 20 }, { helm, 8, 11 }, { blade_up, 25, 10 } },
        { { cape, 2, 15 }, { legs_a, 10, 27 }, { torso, 6, 20 }, { helm, 10, 12 }, { blade_out, 16, 22 } },
    })
end

-- ---------------------------------------------------------------------------
-- Sword drawn in front of the thrusting hand (14x5, points right).
-- ---------------------------------------------------------------------------
local function build_sword()
    build_sheet("sword.png", 14, 5, {
        o = rgb(24, 16, 32), w = rgb(232, 240, 255), l = rgb(160, 176, 208), g = rgb(240, 192, 64),
    }, { { { { ".g..........", "ggwwwwwwwww.", ".gllllllll.." }, 1, 1 } } })
end

-- ---------------------------------------------------------------------------
-- Tiles (16x16, 8 per row). Numbers match content/test/maps: 1 floor stone, 2 deep stone,
-- 3 brick, 4 dark brick, 5-7 water, 8 weeds, 9 ladder, 10 rock, 11 one-way ledge.
-- ---------------------------------------------------------------------------
local function build_tiles()
    local ink = rgb(10, 10, 14)
    local s1, s2, s3 = rgb(20, 70, 74), rgb(40, 124, 120), rgb(196, 214, 148)
    local d1, d2 = rgb(30, 44, 30), rgb(58, 76, 40)
    local b1, b2, b3 = rgb(92, 40, 12), rgb(160, 82, 16), rgb(224, 146, 40)
    local w1, w2, w3 = rgb(24, 48, 128), rgb(48, 96, 200), rgb(150, 200, 255)
    local spr, img = canvas(128, 64)

    local function tile(index, fn)
        local ox, oy = (index % 8) * 16, (index // 8) * 16
        for y = 0, 15 do
            for x = 0, 15 do
                local c = fn(x, y)
                if c then img:putPixel(ox + x, oy + y, c) end
            end
        end
    end
    local function noise(x, y) return (x * 37 + y * 91 + x * y * 13) % 17 end

    -- Bevelled blocks, two rows of 8 pixels, joints staggered.
    local function block(x, y, dark, mid, light)
        local row = y // 8
        local bx, by = (x + row * 8) % 16, y % 8
        if by == 7 or bx == 15 then return ink end
        if by == 0 or bx == 0 then return light end
        if by == 6 or bx == 14 then return dark end
        if by <= 2 and bx <= 5 and (bx + by) % 2 == 0 then return light end
        return noise(x, y) < 3 and dark or mid
    end
    tile(1, function(x, y) return block(x, y, s1, s2, s3) end)
    tile(2, function(x, y) return block(x, y, ink, d1, d2) end)

    local function brick(x, y, dark, mid, light)
        local row = y // 4
        local bx, by = (x + row * 4) % 8, y % 4
        if by == 3 or bx == 7 then return ink end
        if by == 0 and noise(x, y) < 11 then return light end
        return noise(x, y) < 4 and dark or mid
    end
    tile(3, function(x, y) return brick(x, y, b1, b2, b3) end)
    tile(4, function(x, y) return brick(x, y, ink, b1, b2) end)

    for phase = 0, 2 do
        tile(5 + phase, function(x, y)
            local wave = (y + (x + phase * 4) // 4) % 4
            if wave == 0 then return w3 end
            return wave == 3 and w1 or w2
        end)
    end

    tile(8, function(x, y) -- weeds
        local blades = { [3] = 10, [5] = 7, [6] = 11, [8] = 9, [10] = 6, [12] = 11 }
        local top = blades[x]
        if top and y >= top then return y == top and s3 or s2 end
        return nil
    end)
    tile(9, function(x, y) -- ladder
        if x == 3 or x == 12 then return b3 end
        if x == 4 or x == 13 then return b1 end
        if x > 4 and x < 12 and y % 5 == 1 then return b2 end
        if x > 4 and x < 12 and y % 5 == 2 then return ink end
        return nil
    end)
    tile(10, function(x, y) -- rock
        local dx, dy = x - 7.5, y - 9.5
        local d = dx * dx / 56 + dy * dy / 40
        if d > 1 then return nil end
        if d > 0.75 then return ink end
        if dx + dy < -4 then return s3 end
        return noise(x, y) < 6 and d1 or d2
    end)
    tile(11, function(x, y) -- one-way ledge with hanging moss
        if y < 8 then return block(x, y, s1, s2, s3) end
        if y < 8 + (noise(x, 3) % 5) and x % 2 == 0 then return d2 end
        return nil
    end)
    export(spr, "tiles.png")
end

-- ---------------------------------------------------------------------------
-- Night sky: black-blue with an ordered speckle that thickens towards the horizon.
-- ---------------------------------------------------------------------------
local function build_sky()
    local base, speck, glow = rgb(6, 6, 12), rgb(30, 34, 24), rgb(60, 62, 30)
    local spr, img = canvas(256, 216)
    for y = 0, 215 do
        for x = 0, 255 do
            local c = base
            local n = (x * 5 + y * 3) % 16
            if y % 2 == 0 and ((y < 60 and n == 0 and x % 4 == 0) or (y >= 60 and n < 2) or (y >= 130 and n < 5)) then
                c = speck
            end
            if y >= 100 and (x * 73 + y * 151) % 397 == 0 then c = glow end
            img:putPixel(x, y, c)
        end
    end
    export(spr, "sky.png")
end

-- ---------------------------------------------------------------------------
-- Town skyline (256x128, wraps horizontally). Buildings stand on row 76.
-- ---------------------------------------------------------------------------
local function build_town()
    local ink = rgb(10, 8, 8)
    local wall, wall_dark, wall_light = rgb(78, 48, 14), rgb(46, 28, 10), rgb(120, 76, 20)
    local roof, roof_light = rgb(64, 24, 12), rgb(108, 44, 16)
    local green = rgb(40, 66, 28)
    local spr, img = canvas(256, 128)
    local function put(x, y, c)
        if y >= 0 and y < 128 then img:putPixel(x % 256, y, c) end
    end
    local function masonry(x, y)
        local row = y // 4
        if y % 4 == 3 or (x + row * 4) % 8 == 7 then return wall_dark end
        if (x * 31 + y * 17) % 13 == 0 then return wall_light end
        return wall
    end
    local function house(x0, w, top, kind)
        for y = top, 127 do
            for dx = 0, w - 1 do
                put(x0 + dx, y, (dx == 0 or dx == w - 1) and ink or masonry(x0 + dx, y))
            end
        end
        if kind == "peak" then
            local h = w // 2
            for row = 0, h do
                local half = row
                for dx = -half, half do
                    local c = (math.abs(dx) >= half - 1) and roof_light or ((row % 3 == 0) and ink or roof)
                    put(x0 + w // 2 + dx, top - h + row, c)
                end
            end
        elseif kind == "flat" then
            for dx = -2, w + 1 do
                put(x0 + dx, top - 3, roof_light)
                put(x0 + dx, top - 2, roof)
                put(x0 + dx, top - 1, ink)
            end
        else -- tower with battlements
            for dx = -2, w + 1 do
                for y = top - 4, top - 1 do
                    if y >= top - 1 or (dx + 2) % 6 < 3 then put(x0 + dx, y, wall_light) end
                end
            end
            for y = top + 6, 60, 12 do
                for dx = -1, 1 do
                    for dy = 0, 3 do put(x0 + w // 2 + dx, y + dy, ink) end
                end
            end
        end
        -- Arched door.
        if w >= 24 then
            local cx = x0 + w // 2
            for y = 58, 76 do
                for dx = -5, 5 do
                    if y >= 63 or dx * dx + (y - 63) * (y - 63) <= 25 then
                        put(cx + dx, y, (math.abs(dx) == 5 or dx == 0) and wall_light or ink)
                    end
                end
            end
        end
    end
    house(4, 14, 30, "tower")
    house(22, 36, 44, "peak")
    house(64, 14, 22, "tower")
    house(86, 44, 50, "flat")
    house(138, 30, 36, "peak")
    house(180, 12, 40, "tower")
    house(200, 40, 48, "flat")
    -- Creeping moss along the foot of the town.
    for x = 0, 255 do
        local h = (x * 29 % 7) + ((x // 9) % 3) * 2
        for y = 76 - h, 127 do put(x, y, (y + x) % 3 == 0 and ink or green) end
    end
    export(spr, "hills.png")
end

build_hero()
build_grunt()
build_brute()
build_bat()
build_boss()
build_sword()
build_tiles()
build_sky()
build_town()
