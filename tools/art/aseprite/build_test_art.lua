-- Builds the test art with Aseprite (batch mode). Run from the project folder:
--
--   Aseprite.exe -b --script-param out="<project>\content\test\assets" --script tools\art\aseprite\build_test_art.lua
--
-- Writes hero.png, grunt.png, brute.png, bat.png, boss.png, sky.png and hills.png.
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
-- Sky: dusk bands with a dithered edge between them, and a few stars.
-- ---------------------------------------------------------------------------
local function build_sky()
    local bands = {
        rgb(30, 22, 58), rgb(52, 32, 82), rgb(86, 44, 100), rgb(124, 56, 112),
        rgb(166, 74, 114), rgb(204, 100, 116), rgb(234, 138, 118), rgb(250, 184, 138),
    }
    local star = rgb(255, 244, 220)
    local width, height = 256, 216
    local spr, img = canvas(width, height)
    local band_height = height // #bands
    for y = 0, height - 1 do
        local index = math.min(#bands, y // band_height + 1)
        local into = y - (index - 1) * band_height
        for x = 0, width - 1 do
            local colour = bands[index]
            if index < #bands then
                -- Last 8 rows of a band: sparse, then checkerboard dithering into the next one.
                local left = band_height - into
                if (left <= 4 and (x + y) % 2 == 0) or (left > 4 and left <= 8 and x % 4 == (y % 2) * 2 and y % 2 == 0) then
                    colour = bands[index + 1]
                end
            end
            img:putPixel(x, y, colour)
        end
    end
    local stars = {
        { 14, 9 }, { 47, 31 }, { 73, 6 }, { 101, 22 }, { 128, 44 }, { 152, 12 }, { 177, 37 },
        { 199, 4 }, { 221, 27 }, { 243, 16 }, { 33, 52 }, { 214, 55 },
    }
    for _, s in ipairs(stars) do img:putPixel(s[1], s[2], star) end
    export(spr, "sky.png")
end

-- ---------------------------------------------------------------------------
-- Hills with pine trees. Every curve uses a whole number of waves across 256 px,
-- and tree columns wrap, so the layer tiles horizontally without a seam.
-- ---------------------------------------------------------------------------
local function build_hills()
    local width, height = 256, 128
    local spr, img = canvas(width, height)
    local far, far_light = rgb(66, 40, 96), rgb(92, 56, 118)
    local near, near_light, tree = rgb(34, 24, 62), rgb(52, 36, 84), rgb(24, 16, 46)
    local tau = 2 * math.pi

    local function far_ridge(x)
        return math.floor(34 + 14 * math.sin(x * tau * 2 / width) + 6 * math.sin(x * tau * 5 / width))
    end
    local function near_ridge(x)
        return math.floor(62 + 8 * math.sin(x * tau * 3 / width + 2) + 3 * math.sin(x * tau * 7 / width))
    end

    for x = 0, width - 1 do
        local f, n = far_ridge(x), near_ridge(x)
        for y = f, height - 1 do
            img:putPixel(x, y, (y < f + 2) and far_light or far)
        end
        for y = n, height - 1 do
            img:putPixel(x, y, (y < n + 2) and near_light or near)
        end
    end

    for _, t in ipairs({ { 12, 14 }, { 22, 10 }, { 70, 12 }, { 118, 16 }, { 127, 11 }, { 188, 13 }, { 236, 15 }, { 252, 9 } }) do
        local cx, size = t[1], t[2]
        local base = near_ridge(cx) + 3
        for row = 0, size - 1 do
            local half = row // 3 + ((row % 3 == 2) and 1 or 0)
            for dx = -half, half do
                img:putPixel((cx + dx) % width, base - size + row, tree)
            end
        end
    end
    export(spr, "hills.png")
end

build_hero()
build_grunt()
build_brute()
build_bat()
build_boss()
build_sky()
build_hills()
