-- Town house fronts for the doors of content/world. Run from the project folder:
--
--   Aseprite.exe -b --script-param out="<project>\content\world\assets" --script tools\art\aseprite\build_houses.lua
--
-- One PNG per building, at most 15 opaque colours each. Every house stands on the bottom row with its
-- 32x48 door in the horizontal centre. Shop signs are pictures, not words. All art is original.
-- (The tavern uses content/showcase/building.png.)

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

local function build(name, o)
    local W, H = o.w, o.h
    local r2, r3 = o.roof[1], o.roof[2]
    local spr = Sprite(W, H, ColorMode.RGB)
    local img = spr.cels[1].image
    local function put(x, y, c)
        x, y = math.floor(x), math.floor(y)
        if x >= 0 and x < W and y >= 0 and y < H then img:putPixel(x, y, c) end
    end
    local function rect(x, y, w, h, c) for yy = y, y + h - 1 do for xx = x, x + w - 1 do put(xx, yy, c) end end end
    local function box(x, y, w, h, fill, light, dark)
        rect(x, y, w, h, fill)
        rect(x, y, w, 1, light); rect(x, y, 1, h, light)
        rect(x, y + h - 1, w, 1, dark); rect(x + w - 1, y, 1, h, dark)
    end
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
            if w > h then put(x + i, y + h // 2, w1) else put(x + w // 2, y + i, w1) end
        end
    end
    local function plaster(x, y, w, h)
        rect(x, y, w, h, p2)
        for yy = y, y + h - 1 do
            for xx = x, x + w - 1 do
                if yy < y + 3 or xx > x + w - 3 or hash(xx, yy) % 29 == 0 then put(xx, yy, p1) end
            end
        end
    end
    local function window(x, y, w, h)
        box(x - 2, y - 3, w + 4, h + 5, w2, w3, w1)
        rect(x, y, w, h, glow)
        for yy = 0, h - 1 do
            for xx = 0, w - 1 do
                if yy + xx < h * 0.8 then put(x + xx, y + yy, lamp) end
                if (xx + yy) % 5 == 0 or (xx - yy) % 5 == 0 then put(x + xx, y + yy, w3) end
            end
        end
        rect(x + w // 2 - 1, y, 2, h, w2)
        box(x - 4, y + h + 2, w + 8, 3, s3, s4, s1)
    end
    local function disc(cx, cy, r, c)
        for y = -r, r do for x = -r, r do if x * x + y * y <= r * r then put(cx + x, cy + y, c) end end end
    end
    -- Sloping roof of shingles (or straw), between two half widths.
    local function roof(cx, top, bottom, half_top, half_bottom, thatch)
        for y = top, bottom do
            local half = math.floor(half_top + (half_bottom - half_top) * (y - top) / math.max(1, bottom - top))
            local row = (y - top) // 6
            for dx = -half, half do
                local u, v = (dx + 512 + (row % 2) * 4) % 8, (y - top) % 6
                local c = r2
                if thatch then
                    if hash(dx + 300, (y - top) // 5) % 4 == 0 then c = r3 end
                    if hash(dx + 300, (y - top) // 4) % 9 == 0 then c = w2 end
                    if v == 5 and hash(dx + 300, row) % 3 > 0 then c = w2 end
                else
                    if v <= 1 then c = r3 end
                    if hash((dx + 512) // 8, row) % 7 == 0 then c = (v <= 1) and r2 or w1 end
                    if (v >= 4 and (u == 0 or u == 7)) or v == 5 or u == 0 then c = ink end
                end
                put(cx + dx, y, c)
            end
            for e = 0, 2 do
                put(cx - half - e, y, e == 2 and ink or w3)
                put(cx + half + e, y, e == 2 and ink or w3)
            end
        end
        rect(cx - half_bottom - 3, bottom + 1, half_bottom * 2 + 7, 2, w3)
        rect(cx - half_bottom - 3, bottom + 3, half_bottom * 2 + 7, 2, w1)
    end

    local cx = W // 2
    local wall_left, wall_w = 12, W - 24
    local ground_top = H - 62
    local upper_top = o.upper and ground_top - 42 or ground_top
    local eave = upper_top - 5

    if o.chimney then
        local x = W - 44
        stonework(x, eave - o.roof_h - 4, 16, o.roof_h)
        box(x - 3, eave - o.roof_h - 8, 22, 6, s3, s4, s1)
    end
    roof(cx, eave - o.roof_h, eave, o.ridge, W // 2 - 5, o.thatch)
    if not o.tower then rect(cx - o.ridge, eave - o.roof_h - 3, o.ridge * 2 + 1, 3, w3) end

    if o.upper then
        plaster(wall_left, upper_top, wall_w, ground_top - upper_top)
        timber(wall_left - 4, upper_top, wall_w + 8, 5)
        for _, x in ipairs({ wall_left, cx - 30, cx + 24, wall_left + wall_w - 6 }) do timber(x, upper_top + 4, 6, 38) end
        for _, x in ipairs({ cx - 56, cx - 7, cx + 42 }) do window(x, upper_top + 13, 14, 18) end
        timber(wall_left - 4, ground_top - 2, wall_w + 8, 7)
    else
        timber(wall_left - 4, ground_top - 2, wall_w + 8, 7)
    end

    if o.stone then
        stonework(wall_left + 4, ground_top + 5, wall_w - 8, H - ground_top - 11)
    else
        plaster(wall_left + 4, ground_top + 5, wall_w - 8, H - ground_top - 11)
        for _, x in ipairs({ wall_left + 4, cx - 28, cx + 23, wall_left + wall_w - 10 }) do timber(x, ground_top + 5, 6, H - ground_top - 11) end
    end
    box(wall_left, H - 8, wall_w, 8, s2, s3, ink)
    for x = wall_left + 8, wall_left + wall_w - 6, 22 do rect(x, H - 7, 1, 7, ink) end

    -- the door: 32 x 48, arched, centred, with a step
    local spring = H - 32
    for y = H - 52, H - 4 do
        for x = cx - 21, cx + 20 do
            local dx, dy = x - cx + 0.5, math.max(0, spring - y)
            local d = math.sqrt(dx * dx + dy * dy)
            if d <= 20 and d > 15.5 then
                put(x, y, (y % 8 == 0) and ink or ((y // 8) % 2 == 0 and s4 or s3))
            elseif d <= 15.5 then
                local c = (math.floor(dx + 600) % 6 == 0 or d > 14) and w1 or (dx < 0 and w3 or w2)
                put(x, y, c)
            end
        end
    end
    for _, y in ipairs({ H - 30, H - 14 }) do rect(cx - 15, y, 20, 2, ink) end
    box(cx + 6, H - 23, 4, 5, s1, s3, ink); put(cx + 7, H - 21, lamp)
    box(cx - 22, H - 4, 44, 4, s3, s4, s1)

    local wx = math.max(wall_left + 12, cx - 58)
    window(wx, H - 40, 18, 18)
    window(W - wx - 18, H - 40, 18, 18)

    if o.dormer and not o.upper then
        local y = eave - o.roof_h // 2
        box(cx - 12, y - 10, 24, 20, p2, p2, p1)
        timber(cx - 15, y - 13, 30, 4)
        window(cx - 5, y - 5, 10, 9)
    end

    if o.tower then
        -- a bell tower with a spire and the tree emblem
        local top = eave - o.roof_h - 6
        stonework(cx - 22, top, 44, eave - top)
        for i = 0, 34 do
            local half = math.floor(i * 28 / 34)
            rect(cx - half, top - 35 + i, half * 2 + 1, 1, i % 6 == 5 and ink or (i % 6 < 2 and r3 or r2))
        end
        rect(cx - 30, top - 1, 61, 3, w3)
        disc(cx, top + 18, 11, s4); disc(cx, top + 18, 9, ink)
        rect(cx - 1, top + 17, 3, 9, glow)
        disc(cx, top + 14, 5, lamp)
    end

    -- the picture sign, hung beside the lintel
    if o.icon then
        local sx, sy = cx + 22, H - 66
        rect(sx - 2, sy - 3, 26, 2, ink)
        box(sx, sy, 22, 20, w1, w3, ink)
        local mx, my = sx + 11, sy + 10
        o.icon(rect, disc, put, mx, my, o.accent or r3)
    end
    if o.extra then o.extra(rect, disc, put, box, W, H, cx, o.accent or r3) end

    spr:saveCopyAs(out .. "/" .. name .. ".png")
    spr:close()
end

local function pouch(rect, disc, put, x, y)
    disc(x, y + 2, 6, w3); rect(x - 3, y - 6, 7, 4, w3); rect(x - 3, y - 3, 7, 1, lamp); disc(x, y + 2, 2, lamp)
end
local function sword(rect, disc, put, x, y)
    for i = -6, 5 do put(x + i, y - i, s4); put(x + i + 1, y - i, s4) end
    for i = -3, 3 do put(x - 3 + i, y + 3 + i, lamp) end
end
local function shield(rect, disc, put, x, y, a)
    rect(x - 6, y - 7, 13, 8, s4)
    for i = 0, 6 do rect(x - 6 + i, y + 1 + i, 13 - i * 2, 1, s4) end
    for i = -4, 4 do local half = 4 - math.abs(i); rect(x - half, y - 1 + i, half * 2 + 1, 1, a) end
end
local function star(rect, disc, put, x, y)
    for i = -7, 7 do put(x + i, y, lamp); put(x, y + i, lamp) end
    for i = -4, 4 do put(x + i, y + i, glow); put(x + i, y - i, glow) end
    disc(x, y, 2, lamp)
end
local function moon(rect, disc, put, x, y)
    disc(x, y, 7, lamp); disc(x + 3, y - 2, 6, w1)
end
local function scroll(rect, disc, put, x, y)
    rect(x - 6, y - 6, 13, 13, p2); rect(x - 8, y - 7, 17, 3, s4); rect(x - 8, y + 5, 17, 3, s4)
    for i = -2, 2, 2 do rect(x - 4, y + i, 9, 1, w1) end
end
local function sprig(rect, disc, put, x, y, a)
    rect(x, y - 5, 1, 13, w3)
    for _, l in ipairs({ { -4, -4 }, { 4, -2 }, { -4, 1 }, { 4, 3 }, { 0, -6 } }) do disc(x + l[1], y + l[2], 2, a) end
end

local leaf = rgb(60, 112, 78)

build("general_store", { w = 176, h = 150, roof = RED, roof_h = 42, ridge = 40, stone = true, upper = true,
    chimney = true, icon = pouch,
    extra = function(rect, disc, put, box, W, H)
        box(14, H - 20, 16, 20, w2, w3, w1); box(18, H - 32, 12, 12, w2, w3, w1); box(W - 30, H - 18, 18, 18, w2, w3, w1)
    end })
build("weapon_smith", { w = 168, h = 128, roof = BLUE, roof_h = 44, ridge = 34, stone = true, chimney = true,
    dormer = true, icon = sword,
    extra = function(rect, disc, put, box, W, H)
        rect(W - 34, H - 16, 22, 4, s4); rect(W - 28, H - 12, 10, 6, s3); rect(W - 32, H - 6, 18, 4, s2)
    end })
build("armorer", { w = 168, h = 128, roof = GREEN, roof_h = 44, ridge = 50, stone = true, chimney = true,
    icon = shield, accent = RED[2] and BLUE[2],
    extra = function(rect, disc, put, box, W, H) disc(24, H - 12, 10, s4); disc(24, H - 12, 7, s2); disc(24, H - 12, 3, s4) end })
build("magic_shop", { w = 144, h = 164, roof = VIOLET, roof_h = 62, ridge = 2, stone = false, upper = false,
    dormer = true, icon = star,
    extra = function(rect, disc, put, box, W, H, cx, a) disc(cx, 36, 5, a); disc(cx - 1, 34, 2, lamp) end })
build("inn", { w = 200, h = 154, roof = BLUE, roof_h = 46, ridge = 56, stone = false, upper = true,
    chimney = true, icon = moon })
build("elder_house", { w = 184, h = 150, roof = GREEN, roof_h = 42, ridge = 30, stone = true, upper = true,
    chimney = true, icon = scroll })
build("church", { w = 160, h = 168, roof = BLUE, roof_h = 36, ridge = 24, stone = true, tower = true })
build("healer", { w = 160, h = 124, roof = THATCH, roof_h = 50, ridge = 22, thatch = true, stone = false,
    chimney = true, icon = sprig, accent = leaf,
    extra = function(rect, disc, put, box, W, H, cx, a)
        for x = 22, 58, 9 do rect(x, H - 62, 1, 5, w1); disc(x, H - 54, 3, a) end
        for x = 14, 36, 4 do disc(x, H - 9, 3, a); put(x, H - 12, lamp) end
        box(12, H - 7, 28, 7, w2, w3, w1)
    end })
