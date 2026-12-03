-- Townsfolk for content/world: 32x48 cells, two idle frames side by side, facing the viewer, feet on the
-- bottom row. At most 15 opaque colours each. All art is original. Run from the project folder:
--
--   Aseprite.exe -b --script-param out="<project>\content\world\assets" --script tools\art\aseprite\build_townsfolk.lua

local out = app.params["out"]
if not out then error("pass --script-param out=...") end

local function rgb(r, g, b) return Color { r = r, g = g, b = b, a = 255 } end
local ink = rgb(12, 10, 20)
local skin1, skin2 = rgb(156, 98, 82), rgb(214, 158, 124)
local boot, leather = rgb(46, 30, 36), rgb(100, 66, 48)
local gold, white, grey = rgb(222, 178, 88), rgb(206, 206, 214), rgb(130, 134, 150)

local CLOTH = {
    brown = { rgb(70, 46, 40), rgb(112, 76, 54), rgb(150, 108, 70) },
    red = { rgb(78, 30, 46), rgb(128, 48, 58), rgb(170, 78, 70) },
    blue = { rgb(32, 42, 82), rgb(52, 72, 124), rgb(84, 112, 164) },
    green = { rgb(28, 56, 50), rgb(46, 88, 68), rgb(78, 124, 90) },
    violet = { rgb(50, 30, 78), rgb(82, 50, 116), rgb(122, 82, 150) },
    slate = { rgb(36, 38, 54), rgb(62, 66, 86), rgb(98, 104, 124) },
}
local HAIR = {
    black = { rgb(28, 22, 34), rgb(60, 50, 64) }, brown = { rgb(70, 42, 30), rgb(116, 74, 44) },
    red = { rgb(116, 46, 30), rgb(176, 84, 42) }, blond = { rgb(160, 116, 58), rgb(214, 172, 88) },
    white = { grey, white },
}

local function build(name, o)
    local spr = Sprite(64, 48, ColorMode.RGB)
    local img = spr.cels[1].image
    local c1, c2, c3 = CLOTH[o.cloth][1], CLOTH[o.cloth][2], CLOTH[o.cloth][3]
    local h1, h2 = HAIR[o.hair][1], HAIR[o.hair][2]
    for frame = 0, 1 do
        local g = {}
        local b = frame            -- breathing: head and shoulders sink one pixel
        local function put(x, y, c) if x >= 1 and x < 31 and y >= 1 and y < 48 then g[y * 32 + x] = c end end
        local function rect(x, y, w, h, c) for yy = y, y + h - 1 do for xx = x, x + w - 1 do put(xx, yy, c) end end end
        -- a vertical tapered shape, lit from the left
        local function body(top, bottom, half_top, half_bottom, a, m, l)
            for y = top, bottom do
                local half = math.floor(half_top + (half_bottom - half_top) * (y - top) / math.max(1, bottom - top) + 0.5)
                for x = 16 - half, 15 + half do
                    put(x, y, x < 16 - half + 2 and l or (x > 15 + half - 3 and a or m))
                end
            end
        end
        local wide = o.wide and 2 or 0
        if o.robe then
            rect(11, 45, 4, 3, boot); rect(17, 45, 4, 3, boot)
            body(19 + b, 45, 6 + wide, 9 + wide, c1, c2, c3)
            for y = 32, 44 do put(16, y, c1); put(11, y + 1, c1) end
        else
            rect(11, 36, 4, 9, CLOTH.slate[2]); rect(17, 36, 4, 9, CLOTH.slate[1])
            rect(10, 43, 5, 5, boot); rect(17, 43, 5, 5, boot); rect(10, 43, 5, 1, leather); rect(17, 43, 5, 1, leather)
            body(19 + b, 36, 7 + wide, 6 + wide, c1, c2, c3)
        end
        if o.apron then body(25 + b, 41, 4, 5, grey, white, white); rect(13, 21 + b, 1, 5, grey); rect(18, 21 + b, 1, 5, grey) end
        rect(9 - wide, 31, 14 + wide * 2, 2, o.robe and gold or leather)
        rect(15, 31, 2, 2, gold)
        -- arms and hands
        for _, side in ipairs({ { 6 - wide, c3, c2 }, { 23 + wide, c2, c1 } }) do
            rect(side[1], 21 + b, 3, 11, side[2]); rect(side[1] + 1, 21 + b, 2, 11, side[3])
            rect(side[1], 32, 3, 3, skin2); rect(side[1], 34, 3, 1, skin1)
        end
        -- head
        rect(13, 17 + b, 6, 3, skin1)
        for y = 7, 17 do
            local half = (y == 7 or y == 17) and 3 or ((y == 8 or y == 16) and 4 or 5)
            for x = 16 - half, 15 + half do put(x, y + b, x > 18 and skin1 or skin2) end
        end
        put(13, 12 + b, ink); put(18, 12 + b, ink); put(16, 14 + b, skin1); rect(14, 15 + b, 3, 1, skin1)
        -- hair
        if not o.bald then
            rect(12, 6 + b, 8, 2, h2); rect(11, 7 + b, 10, 2, h2); rect(13, 5 + b, 6, 1, h2)
            rect(11, 9 + b, 2, o.long and 12 or 5, h2); rect(19, 9 + b, 2, o.long and 12 or 5, h1)
            rect(13, 9 + b, 4, 1, h2); rect(18, 7 + b, 3, 2, h1)
        else
            rect(11, 11 + b, 1, 3, h2); rect(20, 11 + b, 1, 3, h1)
        end
        if o.beard then
            rect(12, 15 + b, 8, 3, h2); rect(13, 18 + b, 6, o.beard, h2); rect(18, 16 + b, 2, 2 + o.beard, h1)
            rect(14, 15 + b, 4, 1, skin1)
        end
        if o.hat == "point" then
            for i = 0, 8 do rect(15 - i // 2, i + b, 2 + (i // 2) * 2, 1, i % 4 == 3 and c1 or c2) end
            rect(8, 8 + b, 16, 2, c1); rect(8, 8 + b, 8, 1, c3); put(15, 4 + b, gold)
        elseif o.hat == "hood" then
            rect(12, 4 + b, 8, 2, c2); rect(10, 6 + b, 12, 3, c2)
            rect(9, 8 + b, 3, 12, c3); rect(20, 8 + b, 3, 12, c1); rect(12, 8 + b, 8, 1, c1)
        elseif o.hat == "cap" then
            rect(12, 4 + b, 9, 3, c2); rect(11, 7 + b, 11, 1, c1); rect(20, 5 + b, 3, 2, c3)
        end
        if o.item then o.item(rect, put, b, c1, c2, c3) end
        -- dark outline around the whole figure
        for y = 0, 47 do
            for x = 0, 31 do
                local c = g[y * 32 + x]
                if not c and (g[y * 32 + x - 1] or g[y * 32 + x + 1] or g[(y - 1) * 32 + x] or g[(y + 1) * 32 + x]) then c = ink end
                if c then img:putPixel(frame * 32 + x, y, c) end
            end
        end
    end
    spr:saveCopyAs(out .. "/npc_" .. name .. ".png")
    spr:close()
end

build("storekeeper", { cloth = "brown", hair = "brown", apron = true, wide = true })
build("smith", { cloth = "slate", hair = "black", beard = 3, bald = true, wide = true,
    item = function(rect) rect(25, 31, 2, 10, leather); rect(23, 39, 7, 4, grey) end })
build("armorer", { cloth = "green", hair = "red", long = true, apron = true })
build("mage", { cloth = "violet", hair = "white", robe = true, long = true, hat = "point" })
build("innkeeper", { cloth = "red", hair = "blond", robe = true, long = true, apron = true })
build("barkeep", { cloth = "green", hair = "brown", beard = 2, apron = true, wide = true })
build("elder", { cloth = "blue", hair = "white", robe = true, beard = 9,
    item = function(rect) rect(26, 14, 2, 33, leather); rect(25, 11, 4, 4, gold) end })
build("priest", { cloth = "slate", hair = "brown", robe = true, hat = "hood" })
build("herbalist", { cloth = "green", hair = "white", robe = true, long = true, apron = true, hat = "cap" })
build("woman", { cloth = "blue", hair = "red", robe = true, long = true })
build("man", { cloth = "red", hair = "black", hat = "cap" })
build("child", { cloth = "brown", hair = "blond" })
