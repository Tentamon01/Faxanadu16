-- Room backdrops for the nine buildings of content/world: 384x224, the walking floor at row 192. They are painted
-- with the same materials and colours as the house fronts (tools/art/build_houses.py): bevelled stone, plaster between
-- timbers, leaded windows, arched stone doorways; each room's cloth takes its house's roof colour. Light falls
-- from lamps and fires and the corners sink into night. At most 15 opaque colours each. All art is original.
--
--   Aseprite.exe -b --script-param out="<project>\content\world\assets" --script tools\art\aseprite\build_interiors.lua
--
-- The exit door covers x 40..88 and the keeper stands around x 256.

local out = app.params["out"]
if not out then error("pass --script-param out=...") end

local function rgb(r, g, b) return Color { r = r, g = g, b = b, a = 255 } end
local function hash(x, y) return (x * 374761 + y * 668265 + x * y * 982451) % 1009 end

local ink = rgb(12, 10, 20)
local s1, s2, s3, s4 = rgb(32, 36, 56), rgb(56, 64, 88), rgb(84, 96, 118), rgb(124, 138, 152)
local p1, p2 = rgb(88, 78, 94), rgb(130, 116, 116)
local w1, w2, w3 = rgb(40, 24, 32), rgb(78, 48, 40), rgb(124, 84, 52)
local lamp, glow = rgb(255, 216, 120), rgb(206, 122, 52)

local RED = { rgb(96, 40, 54), rgb(146, 66, 62) }
local BLUE = { rgb(40, 54, 96), rgb(66, 90, 140) }
local GREEN = { rgb(34, 66, 56), rgb(60, 104, 76) }
local VIOLET = { rgb(60, 36, 90), rgb(100, 62, 134) }
local THATCH = { rgb(112, 82, 44), rgb(162, 128, 62) }
local r2, r3   -- the room's cloth: set per room to its roof colour

-- One step darker for each colour; used where the light does not reach.
local function id(c) return c.red * 65536 + c.green * 256 + c.blue end
local darker = {}
local function shade_map()
    darker = {}
    for _, pair in ipairs({ { s4, s3 }, { s3, s2 }, { s2, s1 }, { s1, ink }, { p2, p1 }, { p1, s1 }, { w3, w2 },
        { w2, w1 }, { w1, ink }, { lamp, glow }, { glow, w3 }, { r3, r2 }, { r2, w1 } }) do
        darker[id(pair[1])] = pair[2]
    end
end

local W, H = 384, 224
local img, lights
local function put(x, y, c)
    x, y = math.floor(x), math.floor(y)
    if x >= 0 and x < img.width and y >= 0 and y < img.height then img:putPixel(x, y, c) end
end
local function rect(x, y, w, h, c) for yy = y, y + h - 1 do for xx = x, x + w - 1 do put(xx, yy, c) end end end
local function disc(cx, cy, r, c)
    for y = -r, r do for x = -r, r do if x * x + y * y <= r * r then put(cx + x, cy + y, c) end end end
end
local function box(x, y, w, h, fill, light, dark)
    rect(x, y, w, h, fill)
    rect(x, y, w, 1, light); rect(x, y, 1, h, light)
    rect(x, y + h - 1, w, 1, dark); rect(x + w - 1, y, 1, h, dark)
end
local function light(x, y, radius) lights[#lights + 1] = { x, y, radius } end

-- materials, as on the house fronts ------------------------------------------
local function stonework(x0, y0, w, h)
    rect(x0, y0, w, h, ink)
    local y, row = y0, 0
    while y < y0 + h do
        local bh = math.min(8, y0 + h - y)
        local x = x0 - (row * 7) % 11
        while x < x0 + w do
            local bw = 10 + hash(x + 300, y) % 8
            local left, right = math.max(x, x0), math.min(x + bw - 1, x0 + w)
            if right - left > 1 then
                local shade = hash(x + 300, row) % 5
                box(left, y, right - left, bh - 1, shade == 0 and s1 or s2, shade == 0 and s2 or s3, s1)
                if shade == 3 then put(left + 2, y + 2, s4) end
            end
            x = x + bw
        end
        y, row = y + 8, row + 1
    end
end
local function timber(x, y, w, h)
    box(x, y, w, h, w2, w3, w1)
    for i = 3, math.max(w, h) - 3, 5 do
        if w > h then put(x + i, y + h // 2, w1); put(x + i + 1, y + h // 2, w1)
        else put(x + w // 2, y + i, w1); put(x + w // 2, y + i + 1, w1) end
    end
end
local function plaster(x, y, w, h)
    rect(x, y, w, h, p2)
    for yy = y, y + h - 1 do
        for xx = x, x + w - 1 do
            if yy < y + 3 or xx > x + w - 3 or hash(xx, yy) % 23 == 0 then put(xx, yy, p1) end
        end
    end
end
local function brace(x1, y1, x2, y2)
    local steps = math.max(math.abs(x2 - x1), math.abs(y2 - y1))
    for i = 0, steps do
        local x, y = x1 + (x2 - x1) * i / steps, y1 + (y2 - y1) * i / steps
        put(x, y, w3); put(x + 1, y, w2); put(x + 2, y, w2); put(x + 3, y, w1)
    end
end

-- The shell of every room: ceiling joists, timber-framed plaster above, stone below, boards underfoot.
local function room_shell(stone_from)
    plaster(0, 0, W, stone_from)
    stonework(0, stone_from, W, 192 - stone_from)
    timber(0, 8, W, 9)
    for x = 22, W, 44 do box(x, 17, 9, 7, w2, w3, w1); rect(x + 2, 24, 5, 2, w1) end
    timber(0, stone_from - 4, W, 7)
    for _, x in ipairs({ 8, 104, 200, 296, 370 }) do timber(x, 17, 7, stone_from - 20) end
    brace(15, stone_from - 6, 37, 26); brace(366, stone_from - 6, 344, 26)
    -- stone side walls
    stonework(0, 0, 14, 192); stonework(370, 0, 14, 192)
    -- floorboards, seen slightly from above
    rect(0, 192, W, 32, w2)
    rect(0, 192, W, 2, w3); rect(0, 194, W, 1, w1)
    for row = 0, 3 do
        local y = 195 + row * 7
        rect(0, y + 6, W, 1, ink); rect(0, y, W, 1, w3)
        for x = (row * 31) % 52, W, 52 do rect(x, y, 1, 6, ink); put(x + 3, y + 3, w1); put(x + 48, y + 3, w1) end
    end
end

-- A leaded window with the night outside, framed like the ones in the street.
local function window(x, y, w, h)
    box(x - 2, y - 3, w + 4, h + 5, w2, w3, w1)
    rect(x, y, w, h, s1)
    for i = 0, 9 do put(x + hash(i, x) % w, y + hash(x, i) % (h // 2 + 1), s4) end
    for i = 0, w - 1 do rect(x + i, y + h - 3 - hash(i // 3, x) % 5, 1, 3 + hash(i // 3, x) % 5, ink) end
    for yy = 0, h - 1 do
        for xx = 0, w - 1 do
            if (xx + yy) % 5 == 0 or (xx - yy) % 5 == 0 then put(x + xx, y + yy, s2) end
        end
    end
    rect(x + w // 2 - 1, y, 2, h, w2)
    box(x - 4, y + h + 2, w + 8, 3, s3, s4, s1)
end
-- A rounded stone arch, as around the street doors.
local function arch(cx, spring, radius, bottom)
    for y = spring - radius - 5, bottom do
        for x = cx - radius - 5, cx + radius + 4 do
            local dx, dy = x - cx + 0.5, math.max(0, spring - y)
            local d = math.sqrt(dx * dx + dy * dy)
            if d <= radius + 5 and d > radius then
                put(x, y, (y % 8 == 0) and ink or ((y // 8) % 2 == 0 and s4 or s3))
            end
        end
    end
end

-- furniture ------------------------------------------------------------------
local function shelf(x, y, w, goods)
    box(x, y, w, 4, w3, w3, w1)
    rect(x + 3, y + 4, 2, 4, w1); rect(x + w - 5, y + 4, 2, 4, w1)
    if goods then
        local px, i = x + 3, 0
        while px < x + w - 9 do
            goods(px, y, i)
            px, i = px + 11, i + 1
        end
    end
end
local function barrel(x, floor)
    for y = floor - 26, floor - 1 do
        local half = 10 + math.floor(math.sin((y - floor + 26) / 25 * math.pi) * 3)
        for dx = -half, half do
            local c = (dx < -4) and w3 or ((dx > 5) and w1 or w2)
            if dx % 5 == 0 then c = w1 end
            if y == floor - 21 or y == floor - 5 then c = s2 end
            put(x + dx, y, c)
        end
    end
    rect(x - 10, floor - 27, 21, 2, w3)
end
local function crate(x, floor, size)
    box(x, floor - size, size, size, w2, w3, w1)
    for i = 2, size - 3 do put(x + i, floor - size + i, w3); put(x + size - 1 - i, floor - size + i, w1) end
end
local function counter(x, w, floor)
    box(x, floor - 30, w, 30, w2, w3, w1)
    box(x - 4, floor - 34, w + 8, 5, w3, p2, w1)
    for px = x + 6, x + w - 14, 18 do box(px, floor - 24, 12, 18, w1, ink, w3) end
end
local function hearth(x, floor, w)
    light(x + w // 2, floor - 18, 96)
    box(x, floor - 54, w, 54, s2, s3, ink)
    box(x - 4, floor - 60, w + 8, 7, s3, p2, s1)
    rect(x + 8, floor - 34, w - 16, 34, ink)
    for i = 0, w - 21 do
        local h = 5 + hash(i, 9) % 13
        rect(x + 10 + i, floor - 4 - h, 1, h, glow)
        rect(x + 10 + i, floor - 4 - h // 2, 1, h // 2, lamp)
    end
    rect(x + 8, floor - 5, w - 16, 5, w1)
end
local function candle(x, y) light(x + 1, y - 9, 34); rect(x, y - 7, 3, 7, p2); put(x + 1, y - 9, lamp); put(x + 1, y - 10, glow); put(x + 1, y - 8, lamp) end
local function lantern(x)
    light(x + 4, 44, 105)
    rect(x + 4, 24, 1, 14, ink)
    box(x, 38, 9, 12, glow, w3, ink); rect(x + 3, 41, 3, 6, lamp)
end
local function table_(x, floor, w)
    box(x, floor - 22, w, 5, w3, p2, w1)
    rect(x + 4, floor - 17, 4, 17, w1); rect(x + w - 8, floor - 17, 4, 17, w1)
end
local function books(x, y, w, h, colours)
    box(x, y, w, h, w1, w3, ink)
    local row = y + 4
    while row + 16 < y + h do
        local px, i = x + 4, 0
        while px < x + w - 7 do
            local bw, bh = 3 + hash(px, row) % 3, 11 + hash(row, px) % 4
            rect(px, row + 15 - bh, bw - 1, bh, colours[1 + hash(px, row + i) % #colours])
            px, i = px + bw, i + 1
        end
        box(x + 2, row + 15, w - 4, 3, w3, w3, w1)
        row = row + 19
    end
end
local function sword(x, y) rect(x, y, 3, 30, s3); put(x + 1, y - 1, p2); rect(x - 4, y + 30, 11, 3, w3); rect(x, y + 33, 3, 8, w1) end
local function shield(x, y, field, mark)
    rect(x - 10, y - 12, 21, 14, s3)
    for i = 0, 9 do rect(x - 10 + i, y + 2 + i, 21 - i * 2, 1, s3) end
    rect(x - 7, y - 9, 15, 11, field)
    for i = 0, 6 do rect(x - 7 + i, y + 2 + i, 15 - i * 2, 1, field) end
    for i = -5, 5 do local half = 5 - math.abs(i); rect(x - half, y - 2 + i, half * 2 + 1, 1, mark) end
end
local function jar(c) return function(x, y, i) box(x, y - 9 - i % 2 * 2, 8, 9 + i % 2 * 2, i % 3 == 0 and c or s2, p2, ink); rect(x + 2, y - 11 - i % 2 * 2, 4, 2, w3) end end


-- rooms ----------------------------------------------------------------------
local function banner(x, y, h)
    rect(x - 2, y - 2, 22, 3, w3)
    for i = 0, h do
        local cut = math.max(0, i - (h - 9))
        rect(x, y + i, 9 - cut, 1, r2); rect(x + 9 + cut, y + i, 9 - cut, 1, r2)
        if cut == 0 then put(x + 1, y + i, r3); put(x + 16, y + i, w1) end
    end
    disc(x + 9, y + h // 3, 4, r3); disc(x + 9, y + h // 3, 2, lamp)
end
local function rug(x, w)
    rect(x, 196, w, 12, r2); rect(x + 3, 198, w - 6, 8, r3); rect(x + 8, 200, w - 16, 4, r2)
    for i = x, x + w - 1, 3 do put(i, 208, p2); put(i, 195, p2) end
end

local rooms = {}
rooms.general_store = { RED, 100, function()
    lantern(188)
    window(40, 52, 22, 26)
    for _, y in ipairs({ 56, 86 }) do shelf(118, y, 76, jar(r3)); shelf(282, y - 6, 78, jar(s3)) end
    barrel(124, 192); barrel(150, 192); crate(168, 192, 24); crate(174, 168, 17)
    shelf(112, 134, 66, jar(w3))
    counter(288, 62, 192); candle(296, 158)
    for _, x in ipairs({ 222, 236, 250 }) do rect(x, 24, 1, 14, w1); disc(x, 44, 6, w3); rect(x - 2, 36, 5, 4, w2) end
    rug(224, 72)
end }
rooms.weapon_smith = { BLUE, 40, function()
    lantern(110)
    window(38, 54, 22, 26)
    box(120, 56, 80, 6, w3, w3, w1); box(120, 108, 80, 6, w3, w3, w1)
    for x = 130, 186, 14 do sword(x, 66) end
    banner(224, 48, 52)
    box(298, 17, 48, 118, s2, s3, ink); for y = 24, 128, 9 do rect(299, y, 46, 1, s1) end
    hearth(292, 192, 60)
    rect(190, 168, 36, 7, s4); rect(180, 169, 10, 3, s3); rect(199, 175, 18, 10, s2); rect(192, 185, 32, 7, s1)
    barrel(134, 192); for x = 126, 142, 6 do rect(x, 146, 2, 20, s3) end
end }
rooms.armorer = { GREEN, 70, function()
    lantern(110); lantern(226)
    window(38, 48, 22, 26)
    shield(142, 54, r3, p2); shield(176, 54, s2, lamp); shield(344, 54, r3, p2)
    banner(286, 36, 58)
    for _, x in ipairs({ 144, 184, 346 }) do
        rect(x - 2, 150, 4, 42, w3); rect(x - 10, 189, 20, 3, w2)
        box(x - 11, 126, 22, 28, s3, s4, ink); rect(x, 128, 1, 22, s1)
        box(x - 17, 125, 7, 10, s3, s4, ink); box(x + 10, 125, 7, 10, s2, s3, ink)
        box(x - 7, 110, 14, 15, s3, s4, ink); rect(x - 5, 117, 10, 2, ink); rect(x - 1, 105, 3, 5, r3)
    end
    counter(284, 34, 192); rug(220, 72)
end }
rooms.magic_shop = { VIOLET, 54, function()
    books(112, 66, 78, 126, { r2, r3, s3, p2 })
    arch(238, 70, 18, 90); disc(238, 70, 18, s1); box(218, 88, 40, 4, s3, s4, s1)
    disc(240, 66, 7, p2); disc(244, 63, 6, s1); for i = 0, 8 do put(224 + hash(i, 3) % 28, 56 + hash(3, i) % 30, s4) end
    banner(38, 40, 60)
    books(322, 84, 42, 108, { r2, s2, w3 })
    table_(278, 192, 34); disc(295, 160, 10, r2); disc(295, 160, 7, r3); disc(292, 156, 3, lamp); box(288, 168, 15, 3, w3, lamp, w1)
    light(295, 160, 80); light(238, 70, 54)
    candle(280, 170); candle(307, 170); candle(196, 192); candle(202, 188)
    rug(208, 96)
end }
rooms.inn = { BLUE, 96, function()
    lantern(214)
    window(46, 48, 22, 28); window(138, 46, 34, 34); window(250, 46, 22, 28)
    for _, x in ipairs({ 110, 170 }) do
        box(x, 154, 6, 38, w3, p2, w1); box(x + 4, 172, 46, 12, r2, r3, ink); rect(x + 20, 173, 2, 10, r3)
        box(x + 6, 165, 15, 8, p2, p2, p1); rect(x + 44, 166, 5, 26, w3); rect(x + 4, 184, 42, 8, w1)
    end
    box(306, 17, 44, 116, s2, s3, ink); for y = 24, 128, 9 do rect(307, y, 42, 1, s1) end
    hearth(298, 192, 60); candle(306, 132); candle(346, 132)
    rug(226, 66)
end }
rooms.tavern = { RED, 98, function()
    lantern(136); lantern(232)
    window(40, 48, 22, 26); window(170, 48, 26, 30)
    for _, y in ipairs({ 54, 84 }) do
        shelf(278, y, 82, function(x, yy, i) box(x, yy - 14, 6, 14, i % 3 == 0 and r3 or s2, p2, ink); rect(x + 2, yy - 19, 2, 5, s3) end)
    end
    barrel(114, 192); barrel(140, 192); barrel(127, 166)
    counter(286, 70, 192); candle(292, 158)
    for _, x in ipairs({ 300, 316, 334 }) do box(x, 148, 8, 10, s3, s4, s1); rect(x + 8, 151, 2, 4, s3) end
    table_(184, 192, 46); box(192, 160, 8, 10, s3, s4, s1); candle(214, 170)
    for _, x in ipairs({ 166, 232 }) do box(x, 178, 14, 4, w3, p2, w1); rect(x + 2, 182, 2, 10, w1); rect(x + 10, 182, 2, 10, w1) end
end }
rooms.elder_house = { GREEN, 84, function()
    lantern(190)
    books(106, 52, 66, 140, { r2, r3, s3, p2 })
    window(206, 42, 40, 40); rect(202, 36, 8, 52, r2); rect(242, 36, 8, 52, r2); rect(203, 36, 2, 52, r3); rect(243, 36, 2, 52, r3)
    box(276, 30, 66, 44, p2, p2, w3); rect(274, 28, 70, 3, w3); rect(274, 73, 70, 3, w3)
    for i = 0, 50 do rect(282 + i, 52 + math.floor(math.sin(i / 7) * 8), 1, 2, w3) end
    disc(322, 42, 3, r3)
    table_(286, 192, 56); rect(296, 167, 22, 4, p2); candle(326, 170); candle(332, 170)
    hearth(180, 192, 40)
    banner(38, 38, 62); rug(236, 90)
end }
rooms.church = { BLUE, 44, function()
    for _, x in ipairs({ 122, 172, 336 }) do
        arch(x + 11, 58, 12, 118); disc(x + 11, 58, 12, r2); rect(x - 1, 58, 24, 60, r2)
        for y = 48, 114, 8 do for xx = x, x + 20, 7 do
            if (y + xx) % 3 == 0 then rect(xx, y, 5, 6, r3) elseif hash(xx, y) % 5 == 0 then rect(xx, y, 5, 6, glow) end
        end end
        rect(x + 10, 46, 2, 72, ink); for y = 62, 106, 22 do rect(x - 1, y, 24, 2, ink) end
        box(x - 6, 119, 34, 4, s3, s4, s1)
        light(x + 11, 84, 46)
    end
    disc(282, 72, 26, s4); disc(282, 72, 23, s2); disc(282, 72, 20, ink)
    rect(280, 72, 5, 18, w3); disc(282, 66, 10, w3); disc(273, 72, 6, w3); disc(291, 72, 6, w3); disc(282, 60, 3, lamp)
    light(282, 72, 70)
    box(258, 164, 50, 28, s3, s4, ink); box(254, 160, 58, 6, s4, p2, s2); rect(272, 166, 22, 26, r2); rect(274, 166, 2, 26, r3)
    for _, x in ipairs({ 260, 266, 298, 304 }) do candle(x, 160) end
    for _, x in ipairs({ 116, 168 }) do box(x, 168, 36, 6, w3, p2, w1); box(x, 148, 6, 44, w2, w3, w1); rect(x + 30, 174, 4, 18, w1) end
    rug(236, 96)
end }
rooms.healer = { THATCH, 112, function()
    lantern(88)
    window(40, 52, 22, 26); window(286, 44, 26, 30)
    box(108, 34, 164, 5, w3, p2, w1)
    for x = 118, 262, 21 do
        rect(x, 39, 1, 10, p2)
        for i = 0, 22 do disc(x - 5 + hash(i, x) % 11, 49 + hash(x, i) % 22, 2, i % 5 == 0 and r3 or (i % 2 == 0 and r2 or w3)) end
    end
    shelf(112, 134, 74, jar(r3)); shelf(112, 164, 74, jar(r2))
    box(306, 80, 40, 56, s2, s3, ink)
    hearth(298, 192, 56)
    disc(326, 176, 11, ink); rect(314, 166, 25, 3, s4); rect(325, 138, 2, 28, ink)
    for _, x in ipairs({ 190, 340 }) do
        box(x, 176, 16, 16, w3, p2, w1)
        for i = 0, 14 do disc(x + 2 + hash(i, x) % 13, 162 + hash(x, i) % 12, 2, i % 2 == 0 and r2 or r3) end
    end
    table_(212, 192, 30); box(220, 160, 10, 10, s3, s4, s1); candle(234, 170)
    rug(236, 58)
end }

-- Dim what the light does not reach, dithered so the steps blend.
local BAYER = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 }
local function shade()
    for y = 0, H - 1 do
        for x = 0, W - 1 do
            local lit = 0
            for _, l in ipairs(lights) do
                local d = math.sqrt((x - l[1]) ^ 2 + (y - l[2]) ^ 2) / l[3]
                if d < 1 then lit = lit + (1 - d) end
            end
            local dim = math.max(0, math.min(2, 1.3 - lit * 2.4))        -- 0 to 2 steps darker
            local steps = math.floor(dim + (BAYER[(y % 4) * 4 + x % 4 + 1] + 0.5) / 16 * 0.7 + 0.15)
            local pixel = img:getPixel(x, y)
            local c = Color(pixel)
            for _ = 1, steps do c = darker[id(c)] or c end
            if steps > 0 then img:putPixel(x, y, c) end
        end
    end
end

local function canvas(w, h, name, draw)
    local spr = Sprite(w, h, ColorMode.RGB)
    img = spr.cels[1].image
    lights = {}
    draw()
    spr:saveCopyAs(out .. "/" .. name .. ".png")
    spr:close()
end

for name, room in pairs(rooms) do
    r2, r3 = room[1][1], room[1][2]
    shade_map()
    canvas(W, H, "room_" .. name, function()
        room_shell(192 - room[2])
        light(64, 150, 70)             -- a little spill by the door
        -- soft fill along the floor, so furniture does not vanish into the stone
        for _, x in ipairs({ 140, 200, 260, 330 }) do light(x, 172, 62) end
        room[3]()
        shade()
    end)
end

r2, r3 = RED[1], RED[2]
canvas(48, 60, "room_exit", function()
    arch(24, 28, 16, 59)
    for y = 12, 59 do
        for x = 8, 39 do
            local dx, dy = x - 24 + 0.5, math.max(0, 28 - y)
            local d = math.sqrt(dx * dx + dy * dy)
            if d <= 16 then put(x, y, (math.floor(dx + 600) % 6 == 0 or d > 14.5) and w1 or (dx < 0 and w3 or w2)) end
        end
    end
    rect(9, 30, 20, 2, ink); rect(9, 48, 20, 2, ink)
    box(30, 38, 4, 6, s1, s3, ink); put(31, 40, lamp)
end)
