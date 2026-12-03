-- Room backdrops for the nine buildings of content/world: 384x192, drawn behind the people, floor line at the
-- bottom edge. At most 15 opaque colours each. Also the inside of the exit door. All art is original.
--
--   Aseprite.exe -b --script-param out="<project>\content\world\assets" --script tools\art\aseprite\build_interiors.lua
--
-- The exit door covers x 40..88 and the keeper stands around x 256.

local out = app.params["out"]
if not out then error("pass --script-param out=...") end

local function rgb(r, g, b) return Color { r = r, g = g, b = b, a = 255 } end
local function hash(x, y) return (x * 374761 + y * 668265 + x * y * 982451) % 1009 end

local ink = rgb(12, 10, 20)
local w1, w2, w3 = rgb(40, 24, 32), rgb(72, 44, 40), rgb(116, 78, 52)
local s1, s2, s3 = rgb(44, 48, 68), rgb(72, 80, 102), rgb(116, 130, 148)
local lamp, glow = rgb(255, 216, 120), rgb(206, 112, 48)
local pale = rgb(190, 180, 170)

local rect, put, disc, box

local function canvas(w, h, name, draw)
    local spr = Sprite(w, h, ColorMode.RGB)
    local img = spr.cels[1].image
    put = function(x, y, c)
        x, y = math.floor(x), math.floor(y)
        if x >= 0 and x < w and y >= 0 and y < h then img:putPixel(x, y, c) end
    end
    rect = function(x, y, rw, rh, c) for yy = y, y + rh - 1 do for xx = x, x + rw - 1 do put(xx, yy, c) end end end
    disc = function(cx, cy, r, c)
        for y = -r, r do for x = -r, r do if x * x + y * y <= r * r then put(cx + x, cy + y, c) end end end
    end
    box = function(x, y, bw, bh, fill, light, dark)
        rect(x, y, bw, bh, fill)
        rect(x, y, bw, 1, light); rect(x, y, 1, bh, light)
        rect(x, y + bh - 1, bw, 1, dark); rect(x + bw - 1, y, 1, bh, dark)
    end
    draw()
    spr:saveCopyAs(out .. "/" .. name .. ".png")
    spr:close()
end

-- walls ----------------------------------------------------------------------
local function beams()
    rect(0, 0, 384, 14, w1)
    box(0, 14, 384, 7, w2, w3, w1)
    for _, x in ipairs({ 16, 112, 208, 304, 362 }) do box(x, 20, 7, 172, w2, w3, w1) end
    box(0, 178, 384, 6, w2, w3, w1)
    rect(0, 184, 384, 8, w1)
    for x = 10, 384, 26 do rect(x, 185, 1, 7, ink) end
end
local function stonewall()
    rect(0, 0, 384, 192, ink)
    for row = 0, 23 do
        local x = -(row * 11) % 24 - 24
        while x < 384 do
            local bw = 18 + hash(x + 500, row) % 10
            rect(x, row * 8, bw - 1, 7, hash(x + 500, row + 3) % 4 == 0 and s2 or s1)
            rect(x, row * 8, bw - 1, 1, s2)
            x = x + bw
        end
    end
    beams()
end
local function plankwall()
    rect(0, 0, 384, 192, w2)
    for x = 0, 383, 12 do
        rect(x, 0, 1, 192, w1)
        for y = 30, 170, 47 do put(x + 5 + hash(x, y) % 4, y + hash(x, 3) % 20, w1) end
    end
    beams()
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
    box(x - 4, floor - 34, w + 8, 5, w3, pale, w1)
    for px = x + 6, x + w - 14, 18 do box(px, floor - 24, 12, 18, w1, ink, w3) end
end
local function window(x, y, w, h)
    box(x - 3, y - 3, w + 6, h + 6, w3, pale, w1)
    rect(x, y, w, h, s1)
    for i = 0, 11 do put(x + hash(i, 7) % w, y + hash(7, i) % h, pale) end
    rect(x + w // 2 - 1, y, 2, h, w2); rect(x, y + h // 2 - 1, w, 2, w2)
end
local function hearth(x, floor, w)
    box(x, floor - 54, w, 54, s2, s3, ink)
    box(x - 4, floor - 60, w + 8, 7, s3, pale, s1)
    rect(x + 8, floor - 34, w - 16, 34, ink)
    for i = 0, w - 21 do
        local h = 5 + hash(i, 9) % 13
        rect(x + 10 + i, floor - 4 - h, 1, h, glow)
        rect(x + 10 + i, floor - 4 - h // 2, 1, h // 2, lamp)
    end
    rect(x + 8, floor - 5, w - 16, 5, w1)
end
local function candle(x, y) rect(x, y - 7, 3, 7, pale); put(x + 1, y - 9, lamp); put(x + 1, y - 10, glow); put(x + 1, y - 8, lamp) end
local function lantern(x)
    rect(x + 4, 20, 1, 18, ink)
    box(x, 38, 9, 12, glow, w3, ink); rect(x + 3, 41, 3, 6, lamp)
end
local function table_(x, floor, w)
    box(x, floor - 22, w, 5, w3, pale, w1)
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
local function sword(x, y) rect(x, y, 3, 30, s3); put(x + 1, y - 1, pale); rect(x - 4, y + 30, 11, 3, w3); rect(x, y + 33, 3, 8, w1) end
local function shield(x, y, field, mark)
    rect(x - 10, y - 12, 21, 14, s3)
    for i = 0, 9 do rect(x - 10 + i, y + 2 + i, 21 - i * 2, 1, s3) end
    rect(x - 7, y - 9, 15, 11, field)
    for i = 0, 6 do rect(x - 7 + i, y + 2 + i, 15 - i * 2, 1, field) end
    for i = -5, 5 do local half = 5 - math.abs(i); rect(x - half, y - 2 + i, half * 2 + 1, 1, mark) end
end
local function jar(c) return function(x, y, i) box(x, y - 9 - i % 2 * 2, 8, 9 + i % 2 * 2, i % 3 == 0 and c or s2, pale, ink); rect(x + 2, y - 11 - i % 2 * 2, 4, 2, w3) end end

local red, blue, green, violet = rgb(134, 52, 60), rgb(60, 82, 134), rgb(62, 112, 78), rgb(104, 66, 140)

-- rooms ----------------------------------------------------------------------
local rooms = {}
rooms.general_store = function()
    plankwall(); lantern(190)
    shelf(126, 70, 76, jar(red)); shelf(126, 108, 76, jar(green)); shelf(282, 62, 74, jar(green)); shelf(282, 98, 74, jar(red))
    counter(288, 62, 184); barrel(130, 184); barrel(156, 184); crate(176, 184, 22); crate(182, 162, 16)
end
rooms.weapon_smith = function()
    stonewall(); lantern(190)
    box(122, 54, 78, 5, w3, w3, w1); box(122, 104, 78, 5, w3, w3, w1)
    for x = 132, 188, 14 do sword(x, 62) end
    hearth(292, 184, 60); box(300, 20, 44, 104, s1, s2, ink)
    rect(190, 160, 34, 7, s3); rect(198, 167, 18, 10, s2); rect(192, 177, 30, 7, s1)
    barrel(138, 184)
end
rooms.armorer = function()
    stonewall(); lantern(190)
    shield(138, 66, blue, pale); shield(172, 66, red, lamp); shield(328, 66, green, pale)
    for _, x in ipairs({ 146, 182, 332 }) do
        rect(x - 2, 142, 4, 42, w3); rect(x - 10, 181, 20, 3, w2)
        box(x - 11, 118, 22, 28, s2, s3, ink); rect(x - 15, 118, 6, 9, s3); rect(x + 10, 118, 6, 9, s2)
        box(x - 7, 103, 14, 14, s3, pale, ink); rect(x - 5, 109, 10, 2, ink)
    end
    counter(284, 30, 184)
end
rooms.magic_shop = function()
    plankwall()
    books(122, 56, 76, 128, { violet, blue, red, pale })
    disc(236, 62, 20, w3); disc(236, 62, 16, s1); disc(236, 62, 7, pale); disc(239, 60, 6, s1)
    books(318, 80, 40, 104, { violet, green, blue })
    table_(278, 184, 34); disc(295, 152, 10, violet); disc(292, 148, 3, pale); box(288, 160, 15, 3, w3, lamp, w1)
    candle(280, 162); candle(306, 162)
    for _, p in ipairs({ { 214, 100 }, { 262, 40 }, { 200, 44 } }) do put(p[1], p[2], lamp); put(p[1] - 1, p[2], violet); put(p[1] + 1, p[2], violet) end
end
rooms.inn = function()
    plankwall(); lantern(214)
    window(138, 58, 34, 32)
    for _, x in ipairs({ 116, 174 }) do
        box(x, 150, 6, 34, w3, pale, w1); box(x + 4, 164, 46, 12, red, pale, w1); box(x + 6, 158, 14, 8, pale, pale, s3)
        rect(x + 44, 160, 5, 24, w3); rect(x + 4, 176, 42, 8, w1)
    end
    hearth(294, 184, 58); candle(302, 124); candle(340, 124)
end
rooms.tavern = function()
    plankwall(); lantern(214); lantern(130)
    for _, y in ipairs({ 74, 104 }) do shelf(276, y, 80, function(x, yy, i) box(x, yy - 14, 6, 14, i % 3 == 0 and red or green, pale, ink); rect(x + 2, yy - 19, 2, 5, s3) end) end
    for _, p in ipairs({ { 136, 146 }, { 162, 146 }, { 149, 122 } }) do barrel(p[1], p[2] + (p[2] == 146 and 38 or 26)) end
    counter(284, 68, 184)
    table_(184, 184, 44); box(192, 152, 8, 10, s3, pale, s1); box(210, 154, 7, 8, w3, pale, w1)
end
rooms.elder_house = function()
    stonewall()
    books(120, 62, 66, 122, { red, green, blue, pale })
    window(210, 52, 40, 40)
    box(278, 58, 64, 42, pale, pale, w3)
    for i = 0, 50 do rect(284 + i, 78 + math.floor(math.sin(i / 7) * 8), 1, 2, w3) end
    disc(324, 70, 3, red)
    table_(286, 184, 54); rect(296, 158, 20, 4, pale); candle(326, 162)
    rect(190, 182, 100, 2, red)
end
rooms.church = function()
    stonewall()
    for _, x in ipairs({ 128, 176, 332 }) do
        disc(x + 10, 60, 13, s3); rect(x - 3, 60, 27, 56, s3)
        disc(x + 10, 60, 10, blue); rect(x, 60, 21, 53, blue)
        rect(x + 9, 50, 2, 63, ink); rect(x, 72, 21, 2, ink); rect(x, 94, 21, 2, ink)
        disc(x + 5, 66, 3, violet); disc(x + 15, 84, 3, lamp)
    end
    -- the tree emblem above the altar
    disc(282, 66, 24, s3); disc(282, 66, 21, ink)
    rect(280, 66, 5, 18, w3); disc(282, 60, 10, green); disc(273, 66, 6, green); disc(291, 66, 6, green); disc(282, 54, 3, lamp)
    box(258, 156, 50, 28, s2, pale, ink); box(254, 152, 58, 6, pale, pale, s3); rect(274, 158, 18, 22, red)
    for _, x in ipairs({ 262, 300 }) do candle(x, 152) end
    for _, x in ipairs({ 122, 168 }) do box(x, 160, 34, 6, w3, pale, w1); box(x, 140, 5, 44, w2, w3, w1); rect(x + 28, 166, 4, 18, w1) end
end
rooms.healer = function()
    plankwall()
    box(108, 34, 170, 4, w3, pale, w1)
    for x = 120, 266, 21 do
        rect(x, 38, 1, 10, pale)
        for i = 0, 18 do disc(x - 5 + hash(i, x) % 11, 48 + hash(x, i) % 20, 2, i % 6 == 0 and violet or green) end
    end
    shelf(120, 106, 74, jar(green)); shelf(120, 138, 74, jar(violet))
    hearth(298, 184, 56)
    disc(326, 168, 11, ink); rect(314, 158, 25, 3, s3); rect(325, 130, 2, 28, ink)
    for _, x in ipairs({ 132, 162 }) do
        box(x, 168, 16, 16, red, pale, w1)
        for i = 0, 12 do disc(x + 2 + hash(i, x) % 13, 155 + hash(x, i) % 12, 2, green) end
    end
    table_(216, 184, 28); box(224, 154, 10, 8, s3, pale, s1)
end

for name, draw in pairs(rooms) do canvas(384, 192, "room_" .. name, draw) end

canvas(48, 60, "room_exit", function()
    disc(24, 24, 23, w3); rect(1, 24, 47, 36, w3)
    disc(24, 24, 18, w2); rect(6, 24, 37, 36, w2)
    for x = 12, 40, 7 do rect(x, 10, 1, 50, w1) end
    rect(6, 22, 26, 3, ink); rect(6, 46, 26, 3, ink)
    box(34, 34, 5, 7, s2, s3, ink); put(36, 37, lamp)
end)
