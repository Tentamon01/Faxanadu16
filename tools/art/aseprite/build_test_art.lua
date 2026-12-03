-- Builds the test art with Aseprite (batch mode). Run from the project folder:
--
--   Aseprite.exe -b --script-param out="<project>\content\test\assets" --script tools\art\aseprite\build_test_art.lua
--
-- Writes hero.png, sword.png, grunt.png, brute.png, bat.png, boss.png, tiles.png, sky.png,
-- shop.png, mountains.png and hills.png (the town skyline layer).
-- The look is 16-bit: volumes lit from the top left in colour ramps, soft gradients, depth layers.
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
-- Shape painter. A cell is a grid of palette keys; shapes are lit from the top left.
-- A ramp is { dark, mid, light }.
-- ---------------------------------------------------------------------------
local function set(g, x, y, key)
    if x >= 0 and x < g.w and y >= 0 and y < g.h then g[y * g.w + x] = key end
end

local function tone(ramp, nx, ny)
    local d = -0.55 * nx - 0.83 * ny
    if d > 0.38 then return ramp[3] end
    if d < -0.22 then return ramp[1] end
    return ramp[2]
end

local function ellipse(g, cx, cy, rx, ry, ramp)
    for y = math.floor(cy - ry), math.ceil(cy + ry) do
        for x = math.floor(cx - rx), math.ceil(cx + rx) do
            local nx, ny = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
            if nx * nx + ny * ny <= 1 then set(g, x, y, tone(ramp, nx, ny)) end
        end
    end
end

-- A rounded limb from (x1,y1) to (x2,y2), radius r1 tapering to r2.
local function limb(g, x1, y1, x2, y2, r1, r2, ramp)
    local vx, vy = x2 - x1, y2 - y1
    local len = vx * vx + vy * vy
    local r = math.max(r1, r2)
    for y = math.floor(math.min(y1, y2) - r), math.ceil(math.max(y1, y2) + r) do
        for x = math.floor(math.min(x1, x2) - r), math.ceil(math.max(x1, x2) + r) do
            local px, py = x + 0.5, y + 0.5
            local t = len > 0 and math.max(0, math.min(1, ((px - x1) * vx + (py - y1) * vy) / len)) or 0
            local radius = r1 + (r2 - r1) * t
            local nx, ny = (px - x1 - vx * t) / radius, (py - y1 - vy * t) / radius
            if nx * nx + ny * ny <= 1 then set(g, x, y, tone(ramp, nx, ny)) end
        end
    end
end

local function outline(g)
    local edge = {}
    local w, h = g.w, g.h
    for y = 0, h - 1 do
        for x = 0, w - 1 do
            if not g[y * w + x] then
                if (x > 0 and g[y * w + x - 1]) or (x < w - 1 and g[y * w + x + 1])
                    or (y > 0 and g[(y - 1) * w + x]) or (y < h - 1 and g[(y + 1) * w + x]) then
                    edge[#edge + 1] = y * w + x
                end
            end
        end
    end
    for _, i in ipairs(edge) do g[i] = "o" end
end

-- Draws `count` equal cells in one row; paint(grid, index) fills each one.
local function build_sheet(name, w, h, palette, count, paint)
    local spr, img = canvas(w * count, h)
    for index = 0, count - 1 do
        local g = { w = w, h = h }
        paint(g, index)
        outline(g)
        for y = 0, h - 1 do
            for x = 0, w - 1 do
                local key = g[y * w + x]
                if key then
                    local colour = palette[key]
                    if not colour then error(name .. ": no colour for '" .. key .. "'") end
                    img:putPixel(index * w + x, y, colour)
                end
            end
        end
    end
    export(spr, name)
end

-- ---------------------------------------------------------------------------
-- Hero (32x32 cells, 12 poses). The feet stand on row 30, centred on column 16.
-- ---------------------------------------------------------------------------
local function build_hero()
    local palette = {
        o = rgb(32, 18, 34),
        a = rgb(172, 100, 82), b = rgb(224, 152, 112), c = rgb(252, 204, 164),
        d = rgb(34, 48, 112), e = rgb(52, 90, 176), f = rgb(96, 150, 224),
        g = rgb(72, 40, 34), h = rgb(120, 70, 44), i = rgb(170, 112, 66),
        j = rgb(82, 14, 30), k = rgb(146, 30, 40),
        l = rgb(140, 154, 192), m = rgb(236, 242, 255),
        n = rgb(244, 196, 72),
    }
    local skin, tunic, leather = { "a", "b", "c" }, { "d", "e", "f" }, { "g", "h", "i" }
    local hair, steel = { "g", "h", "i" }, { "l", "l", "m" }
    local cloak = { "j", "j", "k" }
    local far_tunic, far_leather = { "d", "d", "e" }, { "g", "g", "h" }

    local function leg(g, hx, hy, kx, ky, fx, fy, far)
        local boot = far and far_leather or leather
        limb(g, hx, hy, kx, ky, 2.3, 1.9, far and { "d", "d", "d" } or { "g", "g", "h" })
        limb(g, kx, ky, fx, fy, 1.9, 1.7, boot)
        limb(g, fx, fy, fx + 2.5, fy + 0.3, 1.6, 1.4, boot)
    end
    local function arm(g, sx, sy, ex, ey, hx, hy, far)
        limb(g, sx, sy, ex, ey, 2.1, 1.7, far and far_tunic or tunic)
        limb(g, ex, ey, hx, hy, 1.6, 1.5, far and far_leather or leather)
        ellipse(g, hx, hy, 1.7, 1.7, far and { "a", "a", "b" } or skin)
    end
    local function sword(g, x1, y1, x2, y2)
        limb(g, x1, y1, x2, y2, 1.1, 0.7, steel)
        local dx, dy = x2 - x1, y2 - y1
        local len = math.sqrt(dx * dx + dy * dy)
        local px, py = -dy / len, dx / len
        limb(g, x1 - px * 2.2, y1 - py * 2.2, x1 + px * 2.2, y1 + py * 2.2, 0.8, 0.8, { "n", "n", "n" })
    end
    local function torso(g, y)
        limb(g, 15.5, y + 15, 15.5, y + 19.5, 4.4, 3.5, tunic)
        limb(g, 12.8, y + 20.5, 18.2, y + 20.5, 1.1, 1.1, leather)
        limb(g, 13.5, y + 22, 18, y + 22, 1.6, 1.6, far_tunic)
        local row = math.floor(y)
        set(g, 17, row + 20, "n"); set(g, 17, row + 14, "f"); set(g, 18, row + 15, "n")
    end
    local function head(g, y, back)
        ellipse(g, 15.5, y + 8, 5.6, 5.4, hair)
        local row = math.floor(y)
        if not back then
            ellipse(g, 17.2, y + 9, 3.9, 4.1, skin)
            ellipse(g, 15.5, y + 5.2, 5.3, 2.7, hair)
            limb(g, 11.5, y + 6, 11.5, y + 12, 1.9, 1.2, hair)
            set(g, 18, row + 8, "o"); set(g, 18, row + 9, "o")
            set(g, 20, row + 10, "b")
            set(g, 17, row + 11, "a"); set(g, 18, row + 11, "a")
        else
            set(g, 14, row + 6, "i"); set(g, 13, row + 9, "i"); set(g, 17, row + 11, "i")
        end
    end

    -- Legs: { knee x, knee y, foot x, foot y } for the far and near leg.
    local legs = {
        stand = { { 13, 25.5, 12, 29 }, { 18, 25.5, 18.5, 29 } },
        stride_a = { { 11, 25, 8.5, 28.5 }, { 20, 25, 21, 29 } },
        passing = { { 14, 25, 12, 27.5 }, { 17, 25.5, 16.5, 29 } },
        stride_b = { { 19, 25, 20.5, 29 }, { 12, 25.5, 9.5, 28.5 } },
        tucked = { { 12, 25, 10, 26 }, { 21, 22.5, 19.5, 27 } },
        spread = { { 11, 25, 9, 28 }, { 20, 25, 21.5, 28.5 } },
        crouch = { { 10, 26, 11, 29 }, { 22, 25.5, 20, 29 } },
        climb_a = { { 13, 25.5, 12.5, 29 }, { 20, 22, 18.5, 26 } },
        climb_b = { { 11, 22, 12.5, 26 }, { 18, 25.5, 18.5, 29 } },
    }
    local function body(g, bob, name)
        local l = legs[name]
        local sway = (name == "stride_a" or name == "stride_b" or name == "tucked") and 3 or 0
        limb(g, 13.5, bob + 15, 9.5 - sway, bob + 25 - sway * 0.6, 3, 3.6, cloak)
        arm(g, 14, bob + 15, 11, bob + 18, 12, bob + 21, true)
        leg(g, 14, bob + 22, l[1][1], l[1][2], l[1][3], l[1][4], true)
        torso(g, bob)
        leg(g, 17, bob + 22, l[2][1], l[2][2], l[2][3], l[2][4], false)
        head(g, bob)
    end
    local function standing(g, bob, name)
        body(g, bob, name)
        sword(g, 23, bob + 18, 27, bob + 6)
        arm(g, 17, bob + 15.5, 19, bob + 19, 22.5, bob + 18.5)
    end

    build_sheet("hero.png", 32, 32, palette, 12, function(g, i)
        if i == 0 then standing(g, 0, "stand")
        elseif i == 1 then standing(g, 1, "stand")
        elseif i == 2 then standing(g, 1, "stride_a")
        elseif i == 3 then standing(g, 0, "passing")
        elseif i == 4 then standing(g, 1, "stride_b")
        elseif i == 5 then standing(g, 0, "passing")
        elseif i == 6 then
            body(g, 0, "tucked")
            sword(g, 23, 11, 29, 2)
            arm(g, 17, 15.5, 21, 15, 22.5, 11.5)
        elseif i == 7 then standing(g, 0, "spread")
        elseif i == 8 then
            body(g, 3, "crouch")
            sword(g, 23, 24, 30, 28)
            arm(g, 17, 18.5, 20, 22, 22.5, 24)
        elseif i == 9 or i == 10 then
            local up = i == 9
            local l = legs[up and "climb_a" or "climb_b"]
            arm(g, 12, 15, 9, up and 10 or 17, 10, up and 4 or 14)
            arm(g, 19, 15, 22, up and 17 or 10, 21, up and 14 or 4)
            leg(g, 14, 22, l[1][1], l[1][2], l[1][3], l[1][4], false)
            leg(g, 17, 22, l[2][1], l[2][2], l[2][3], l[2][4], false)
            torso(g, 0)
            limb(g, 15.5, 15, 15.5, 24, 4.6, 5, cloak)
            head(g, 0, true)
        else
            body(g, 1, "stride_a")
            arm(g, 17, 16.5, 22, 18, 27, 18)
        end
    end)
end

-- ---------------------------------------------------------------------------
-- Enemies face right. Cells 0 and 1 are the moving cycle, cell 2 is the attack.
-- The bottom of a cell sits on the bottom of the enemy's collision box.
-- ---------------------------------------------------------------------------
local function build_grunt()
    local palette = {
        o = rgb(18, 30, 26),
        a = rgb(36, 90, 54), b = rgb(70, 142, 62), c = rgb(150, 204, 86),
        d = rgb(78, 46, 38), e = rgb(128, 82, 48), f = rgb(180, 128, 72),
        y = rgb(255, 222, 70), r = rgb(176, 40, 40), w = rgb(244, 240, 220),
    }
    local hide, far, cloth = { "a", "b", "c" }, { "a", "a", "b" }, { "d", "e", "f" }
    build_sheet("grunt.png", 24, 24, palette, 3, function(g, i)
        local bob = (i == 1) and 1 or 0
        local lunge = (i == 2) and 2 or 0
        local spread = (i == 1) and -2 or 2
        limb(g, 9, 17, 9 - spread, 22, 2.3, 1.7, far)
        limb(g, 8, 14 + bob, 5, 18 + bob, 1.8, 1.4, far)
        ellipse(g, 10 + lunge, 15 + bob, 5, 4.5, hide)
        ellipse(g, 10 + lunge, 17.5 + bob, 4.4, 2.6, cloth)
        limb(g, 12, 18, 12 + spread, 22, 2.4, 1.8, hide)
        local hx, hy = 13 + lunge, 8 + bob
        limb(g, hx - 3, hy - 1, hx - 9, hy - 5, 2, 0.6, hide) -- ear
        ellipse(g, hx, hy, 5.6, 5, hide)
        ellipse(g, hx + 3.5, hy + 2, 3.2, 2.4, hide)
        set(g, hx + 1, hy - 1, "y"); set(g, hx + 2, hy - 1, "r")
        set(g, hx + 4, hy - 1, "y")
        for x = hx + 1, hx + 6, 2 do set(g, x, hy + 3, "w") end
        if i == 2 then
            limb(g, 13, 14, 20, 14, 2, 1.6, hide)
            limb(g, 20, 13, 22, 12, 0.8, 0.5, { "w", "w", "w" })
            limb(g, 20, 15, 22, 16, 0.8, 0.5, { "w", "w", "w" })
        else
            limb(g, 13, 14 + bob, 16, 18 + bob, 1.9, 1.5, hide)
            set(g, 17, 19 + bob, "w"); set(g, 16, 20 + bob, "w")
        end
    end)
end

local function build_brute()
    local palette = {
        o = rgb(40, 18, 20),
        a = rgb(144, 66, 40), b = rgb(200, 112, 56), c = rgb(244, 172, 92),
        d = rgb(56, 44, 52), e = rgb(98, 80, 80), f = rgb(152, 128, 112),
        g = rgb(88, 52, 32), h = rgb(134, 88, 46), i = rgb(188, 134, 72),
        y = rgb(255, 232, 120), w = rgb(240, 232, 212),
    }
    local skin, far = { "a", "b", "c" }, { "a", "a", "b" }
    local iron, wood = { "d", "e", "f" }, { "g", "h", "i" }
    build_sheet("brute.png", 36, 32, palette, 3, function(g, i)
        local bob = (i == 1) and 1 or 0
        local spread = (i == 1) and -2 or 1
        limb(g, 11, 23, 10 - spread, 29.5, 3.4, 2.8, far)
        limb(g, 9, 15 + bob, 5, 23 + bob, 3.4, 2.8, far)
        ellipse(g, 14, 17 + bob, 9, 8, skin)
        ellipse(g, 14, 23 + bob, 7.5, 3.2, iron)
        set(g, 17, 23 + bob, "y"); set(g, 18, 23 + bob, "y")
        limb(g, 17, 24, 18 + spread, 29.5, 3.6, 3, skin)
        limb(g, 10 - spread, 29.5, 12 - spread, 29.8, 2, 1.8, iron)
        limb(g, 18 + spread, 29.5, 21 + spread, 29.8, 2, 1.8, iron)
        local hx, hy = 18 + ((i == 2) and 2 or 0), 9 + bob + ((i == 2) and 2 or 0)
        ellipse(g, hx, hy, 6, 5.5, skin)
        ellipse(g, hx - 1, hy - 3.5, 5.5, 2.5, iron)
        limb(g, hx, hy - 1, hx + 5, hy - 1, 0.6, 0.6, { "a", "a", "a" })
        set(g, hx + 1, hy, "y"); set(g, hx + 4, hy, "y")
        set(g, hx + 1, hy + 3, "w"); set(g, hx + 1, hy + 2, "w")
        set(g, hx + 4, hy + 3, "w"); set(g, hx + 4, hy + 2, "w")
        if i == 2 then
            limb(g, 24, 21, 31, 21, 1.8, 4, wood)
            limb(g, 17, 16, 23, 21, 3.6, 2.8, skin)
        else
            limb(g, 27, 20 + bob, 30, 8 + bob, 1.8, 4, wood)
            limb(g, 19, 16 + bob, 26, 20 + bob, 3.6, 2.8, skin)
        end
    end)
end

local function build_bat()
    local palette = {
        o = rgb(26, 12, 40),
        a = rgb(66, 34, 104), b = rgb(112, 62, 164), c = rgb(174, 114, 220),
        y = rgb(255, 216, 80), w = rgb(244, 240, 255),
    }
    local fur, membrane = { "a", "b", "c" }, { "a", "a", "b" }
    build_sheet("bat.png", 28, 20, palette, 3, function(g, i)
        local lift = (i == 0) and -6 or ((i == 1) and 5 or -8)
        for side = -1, 1, 2 do
            local ex, ey = 14 + side * 8, 9 + lift * 0.5
            local tx, ty = 14 + side * 12, 9 + lift
            for step = 0, 6 do
                local x = 14 + side * (3 + 9 * step / 6)
                limb(g, x, 10, x, 10 + lift * step / 6, 1.3, 1, membrane)
            end
            limb(g, 14 + side * 3, 9, ex, ey - 1, 1.2, 1, fur)
            limb(g, ex, ey - 1, tx, ty, 1, 0.6, fur)
        end
        ellipse(g, 14, 11, 4.4, 5, fur)
        limb(g, 11.5, 8, 10, 3, 1.5, 0.5, fur)
        limb(g, 16.5, 8, 18, 3, 1.5, 0.5, fur)
        set(g, 12, 10, "y"); set(g, 15, 10, "y")
        set(g, 12, 13, "w"); set(g, 15, 13, "w")
        if i == 2 then set(g, 12, 14, "w"); set(g, 15, 14, "w") end
    end)
end

local function build_boss()
    local palette = {
        o = rgb(14, 8, 24),
        a = rgb(48, 48, 84), b = rgb(92, 98, 140), c = rgb(168, 178, 216),
        d = rgb(84, 14, 40), e = rgb(142, 28, 52), f = rgb(206, 62, 60),
        g = rgb(122, 104, 92), h = rgb(188, 170, 134), i = rgb(244, 232, 196),
        y = rgb(255, 204, 48), w = rgb(234, 242, 255),
    }
    local plate, far = { "a", "b", "c" }, { "a", "a", "b" }
    local cape, horn = { "d", "e", "f" }, { "g", "h", "i" }
    build_sheet("boss.png", 48, 40, palette, 3, function(g, i)
        local bob = (i == 1) and 1 or 0
        local spread = (i == 1) and -2 or 2
        limb(g, 17, 18 + bob, 9, 33, 6, 6.5, cape)
        limb(g, 18, 29, 17 - spread, 37, 3.6, 2.8, far)
        limb(g, 16, 20 + bob, 13, 29 + bob, 3, 2.6, far)
        limb(g, 21, 19 + bob, 21, 28 + bob, 7, 4.5, plate)
        limb(g, 23, 20 + bob, 23, 26 + bob, 2.6, 1.8, cape)
        limb(g, 17, 29 + bob, 25, 29 + bob, 1.4, 1.4, horn)
        set(g, 22, 29 + bob, "y"); set(g, 23, 29 + bob, "y")
        limb(g, 24, 30, 24 + spread, 37, 3.8, 3, plate)
        limb(g, 17 - spread, 37.4, 20 - spread, 37.6, 1.8, 1.6, far)
        limb(g, 24 + spread, 37.4, 28 + spread, 37.6, 1.8, 1.6, plate)
        local hx, hy = 23 + ((i == 2) and 2 or 0), 11 + bob + ((i == 2) and 1 or 0)
        for side = -1, 1, 2 do
            limb(g, hx + side * 4, hy - 2, hx + side * 9, hy - 5, 2.2, 1.5, horn)
            limb(g, hx + side * 9, hy - 5, hx + side * 9, hy - 10, 1.5, 0.5, horn)
        end
        ellipse(g, hx, hy, 6.2, 6.2, plate)
        limb(g, hx - 1, hy, hx + 5, hy, 1.1, 1.1, { "o", "o", "o" })
        set(g, hx + 1, hy, "y"); set(g, hx + 4, hy, "y")
        for x = hx, hx + 4, 2 do set(g, x, hy + 3, "a"); set(g, x, hy + 4, "a") end
        ellipse(g, 15, 18 + bob, 4.6, 3.8, plate)
        local function blade(x1, y1, x2, y2, gx, gy)
            limb(g, x1, y1, x2, y2, 2.4, 0.8, { "b", "c", "w" })
            limb(g, x1 - gx, y1 - gy, x1 + gx, y1 + gy, 1.2, 1.2, { "y", "y", "y" })
        end
        if i == 2 then
            blade(35, 26, 46, 27, 0, 4)
            limb(g, 27, 20, 33, 26, 3.2, 2.8, plate)
        else
            blade(37, 22 + bob, 42, 3 + bob, 4, 1)
            limb(g, 27, 20 + bob, 36, 25 + bob, 3.2, 2.8, plate)
        end
    end)
end

-- Sword drawn in front of the thrusting hand (18x7, points right).
local function build_sword()
    build_sheet("sword.png", 18, 7, {
        o = rgb(32, 18, 34), l = rgb(140, 154, 192), m = rgb(236, 242, 255), n = rgb(244, 196, 72),
        h = rgb(120, 70, 44),
    }, 1, function(g)
        limb(g, 1.5, 3.5, 4, 3.5, 1, 1, { "h", "h", "h" })
        limb(g, 4.5, 1.5, 4.5, 5.5, 0.9, 0.9, { "n", "n", "n" })
        for x = 6, 14 do
            set(g, x, 2, "m"); set(g, x, 3, "m"); set(g, x, 4, "l")
        end
        set(g, 15, 2, "m"); set(g, 15, 3, "m"); set(g, 15, 4, "l"); set(g, 16, 3, "m")
    end)
end

-- ---------------------------------------------------------------------------
-- Tiles (16x16, 8 per row). Numbers match content/test/maps: 1 floor stone, 2 deep stone,
-- 3 brick, 4 dark brick, 5-7 water, 8 weeds, 9 ladder, 10 rock, 11 one-way ledge.
-- ---------------------------------------------------------------------------
local function build_tiles()
    local ink = rgb(8, 7, 14)
    local s1, s2, s3, s4, s5 = rgb(18, 20, 30), rgb(30, 34, 46), rgb(46, 54, 66), rgb(68, 80, 86),
        rgb(106, 120, 112)
    local m1, m2, m3 = rgb(22, 46, 36), rgb(42, 76, 42), rgb(94, 122, 58)
    local b1, b2, b3, b4 = rgb(40, 22, 28), rgb(70, 40, 34), rgb(104, 64, 42), rgb(142, 100, 62)
    local w1, w2 = rgb(14, 30, 66), rgb(34, 70, 112)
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

    -- Rounded cobbles that wrap at the tile edges. ramp = { shadow, body, lit, highlight }.
    local seeds = { { 3, 3 }, { 11, 2 }, { 7, 8 }, { 15, 9 }, { 2, 12 }, { 11, 13 } }
    local function cobble(x, y, ramp, gap)
        local best, second, bx, by = 1e9, 1e9, 0, 0
        for _, s in ipairs(seeds) do
            local dx, dy = (x - s[1] + 8) % 16 - 8, (y - s[2] + 8) % 16 - 8
            local d = math.sqrt(dx * dx + dy * dy * 1.35)
            if d < best then
                second, best, bx, by = best, d, dx, dy
            elseif d < second then
                second = d
            end
        end
        if second - best < 1.1 then return gap end
        local light = -0.6 * bx - 0.8 * by
        if second - best < 2.4 then
            if light > 1 then return ramp[3] end
            if light < -1 then return ramp[1] end
            return ramp[2]
        end
        if light > 2.2 then return ramp[4] end
        if light > 0 then return ramp[3] end
        return ramp[2]
    end

    tile(1, function(x, y)
        local fringe = ({ 5, 4, 4, 6, 5, 3, 4, 5, 7, 5, 4, 4, 6, 4, 3, 4 })[x + 1]
        if y == 0 then return m3 end
        if y == 1 then return noise(x, y) < 11 and m3 or m2 end
        if y < fringe then return noise(x, y) < 4 and m1 or m2 end
        if y == fringe then return m1 end
        if y == fringe + 1 then return ink end
        return cobble(x, y, { s2, s3, s4, s5 }, s1)
    end)
    tile(2, function(x, y) return cobble(x, y, { s1, s1, s2, s3 }, ink) end)

    local function brick(x, y, ramp, mortar)
        local row = y // 4
        local bx, by = (x + row * 4) % 8, y % 4
        if by == 3 or bx == 7 then return mortar end
        if by == 0 then return ramp[3] end
        if by == 2 or bx == 6 then return ramp[1] end
        return ramp[2]
    end
    tile(3, function(x, y) return brick(x, y, { b2, b3, b4 }, b1) end)
    tile(4, function(x, y) return brick(x, y, { b1, b2, b3 }, ink) end)

    for phase = 0, 2 do
        tile(5 + phase, function(x, y)
            local wave = math.floor(y + math.sin((x + phase * 5.33) * math.pi / 8) * 1.5 + 0.5) % 8
            if wave == 0 then return s5 end
            if wave <= 2 then return w2 end
            return w1
        end)
    end

    tile(8, function(x, y) -- weeds
        local blades = { [2] = 11, [3] = 9, [5] = 7, [6] = 10, [8] = 8, [9] = 11, [10] = 5, [12] = 10, [13] = 12 }
        local top = blades[x]
        if top and y >= top then
            if y == top then return m3 end
            return y < 13 and m2 or m1
        end
        return nil
    end)
    tile(9, function(x, y) -- ladder
        if x == 3 or x == 12 then return b4 end
        if x == 4 or x == 13 then return b2 end
        if x == 2 or x == 14 then return ink end
        if x > 4 and x < 12 then
            if y % 5 == 1 then return b3 end
            if y % 5 == 2 then return b2 end
            if y % 5 == 3 then return ink end
        end
        return nil
    end)
    tile(10, function(x, y) -- rock
        local nx, ny = (x - 7.5) / 7.5, (y - 10) / 6
        local d = nx * nx + ny * ny
        if d > 1 then return nil end
        if d > 0.8 then return ink end
        local light = -0.6 * nx - 0.8 * ny
        if light > 0.5 then return s5 end
        if light > 0.15 then return s4 end
        return light > -0.35 and s3 or s2
    end)
    tile(11, function(x, y) -- one-way ledge with hanging moss
        if y == 0 then return m3 end
        if y < 3 then return noise(x, y) < 6 and m3 or m2 end
        if y == 3 then return m1 end
        if y < 8 then
            if y == 7 or x == 15 then return ink end
            if y == 4 or x == 0 then return s4 end
            return y == 6 and s2 or s3
        end
        if y < 8 + (noise(x, 3) % 5) and x % 2 == 0 then return m1 end
        return nil
    end)
    export(spr, "tiles.png")
end

-- ---------------------------------------------------------------------------
-- Dusk sky: a smooth gradient (dithered only between close colours), stars and a moon.
-- ---------------------------------------------------------------------------
local BAYER = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 }

local function build_sky()
    local ramp = {
        rgb(5, 5, 14), rgb(8, 8, 22), rgb(12, 11, 30), rgb(18, 14, 38), rgb(26, 17, 44),
        rgb(36, 20, 48), rgb(48, 22, 50), rgb(62, 26, 50), rgb(78, 32, 48),
    }
    local star, moon, shade, haze = rgb(150, 156, 190), rgb(226, 208, 190), rgb(178, 142, 140), rgb(84, 44, 66)
    local spr, img = canvas(256, 216)
    for y = 0, 215 do
        for x = 0, 255 do
            local level = math.min(1, y / 150) * (#ramp - 1)
            local low = math.floor(level)
            local up = (level - low) * 16 > BAYER[(y % 4) * 4 + x % 4 + 1] + 0.5
            img:putPixel(x, y, ramp[math.min(#ramp, low + (up and 2 or 1))])
            if y < 80 and ((x * 1103 + y * 2741 + (x * y) % 97 * 31 + (x * x) % 53 * 71) % 701) == 0 then
                img:putPixel(x, y, star)
            end
        end
    end
    for dy = -14, 14 do
        for dx = -14, 14 do
            local d = dx * dx + dy * dy
            if d <= 100 then
                local crater = (dx + 3) ^ 2 + (dy - 2) ^ 2 <= 6 or (dx - 4) ^ 2 + (dy + 4) ^ 2 <= 3
                img:putPixel(206 + dx, 46 + dy, (crater or dx + dy > 6) and shade or moon)
            elseif d <= 196 and (dx + dy) % 2 == 0 then
                img:putPixel(206 + dx, 46 + dy, haze)
            end
        end
    end
    -- Long ragged clouds, one crossing the moon.
    for _, c in ipairs({ { 214, 51, 34 }, { 60, 38, 46 }, { 130, 70, 38 }, { 20, 90, 30 } }) do
        for x = -c[3], c[3] do
            local thick = math.floor((1 - (x / c[3]) ^ 2) * 3 + math.sin(x * 0.7) * 0.8 + 0.5)
            for y = 0, thick - 1 do img:putPixel((c[1] + x) % 256, c[2] + y, y == 0 and haze or ramp[4]) end
        end
    end
    export(spr, "sky.png")
end

-- Two mountain ridges (256x128, wraps horizontally).
local function build_mountains()
    local far_lit, far = rgb(52, 32, 58), rgb(36, 24, 48)
    local near_lit, near, near_dark = rgb(30, 24, 44), rgb(20, 17, 34), rgb(13, 11, 24)
    local spr, img = canvas(256, 128)
    local function ridge(x, a, b, c)
        local t = x * 2 * math.pi / 256
        return math.sin(t * a) * b + math.sin(t * c + 1.7) * b * 0.5 + math.sin(t * 11) * 2
    end
    for x = 0, 255 do
        local f = math.floor(34 + ridge(x, 3, 13, 7))
        local n = math.floor(62 + ridge(x + 70, 2, 11, 5))
        local f_slope = ridge(x + 1, 3, 13, 7) - ridge(x - 1, 3, 13, 7)
        local n_slope = ridge(x + 71, 2, 11, 5) - ridge(x + 69, 2, 11, 5)
        for y = math.max(0, f), 127 do
            img:putPixel(x, y, (f_slope < 0 and y - f < 12 + (x % 5)) and far_lit or far)
        end
        for y = math.max(0, n), 127 do
            local c = near
            if n_slope < 0 and y - n < 8 + (x % 3) then c = near_lit end
            if y - n > 24 + (x % 2) * 2 then c = near_dark end
            img:putPixel(x, y, c)
        end
    end
    export(spr, "mountains.png")
end

-- ---------------------------------------------------------------------------
-- Buildings. A house is a stone ground floor, jettied timber upper floors and a steep roof.
-- Scale: the hero is about 30 pixels tall, so a floor is about 40 and a door about 38.
-- ---------------------------------------------------------------------------
local function painter(img, w, h, wrap)
    return function(x, y, c)
        if wrap then x = x % w end
        if x >= 0 and x < w and y >= 0 and y < h then img:putPixel(x, y, c) end
    end
end

local function house(put, pal, x0, w, base, floors, roof_h, lit, slots)
    local function stone(x, y, edge)
        local row = y // 6
        if y % 6 == 5 or (x + row * 5) % 11 == 0 then return pal.stone1 end
        if y % 6 == 0 then return pal.stone3 end
        return edge and pal.stone1 or pal.stone2
    end
    -- Ground floor.
    local ground = base - 40
    for y = ground, base - 1 do
        for dx = 0, w - 1 do
            put(x0 + dx, y, (dx == 0 or dx == w - 1) and pal.ink or stone(dx, y, dx > w - 10))
        end
    end
    local function window(x, y, on)
        for dy = -2, 17 do
            for dx = -2, 11 do
                local c
                if dx < 0 or dx > 9 or dy < 0 or dy > 15 then
                    c = pal.wood1
                elseif dx == 4 or dx == 5 or dy == 7 then
                    c = pal.wood1
                elseif on then
                    c = dy < 7 and pal.lamp or pal.glow
                else
                    c = (dx + dy) % 9 == 0 and pal.stone1 or pal.ink
                end
                put(x + dx, y + dy, c)
            end
        end
        for dx = -3, 12 do put(x + dx, y + 18, pal.wood3) end
    end
    -- Upper floors overhang by 4 pixels on each side.
    local top = ground
    for floor = 1, floors do
        local y0 = top - 34
        for y = y0, top - 1 do
            for dx = -4, w + 3 do
                local c = dx > w - 12 and pal.plaster1 or pal.plaster2
                if (dx * 7 + y * 13) % 31 == 0 then c = pal.plaster1 end
                local bay = (dx + 4) % 20
                local diagonal = (dx < 16 or dx > w - 17) and math.abs((y - y0) // 2 - bay) < 2
                if bay < 3 or diagonal then c = bay == 0 and pal.wood3 or pal.wood2 end
                if y < y0 + 3 or y > top - 5 then c = (y == y0 or y == top - 4) and pal.wood3 or pal.wood2 end
                if y > top - 2 then c = pal.wood1 end
                if dx == -4 or dx == w + 3 then c = pal.ink end
                put(x0 + dx, y, c)
            end
        end
        local count = math.max(1, w // 28)
        for i = 1, slots and #slots or count do
            local at = slots and slots[i] or math.floor(w * i / (count + 1)) - 5
            window(x0 + at, y0 + 8, (i + floor + lit) % 3 == 0)
        end
        top = y0
    end
    -- Steep shingled roof.
    for row = 0, roof_h do
        local half = math.floor((w / 2 + 9) * row / roof_h)
        local y = top - roof_h + row
        for dx = -half, half do
            local left = dx < 0
            local c = left and pal.roof2 or pal.roof1
            if row % 5 == 4 or (dx + (row // 5) * 4) % 8 == 0 then c = left and pal.roof1 or pal.ink end
            if row % 5 == 0 and left and (dx + row) % 3 ~= 0 then c = pal.roof3 end
            if math.abs(dx) >= half - 2 or row >= roof_h - 2 then c = left and pal.wood3 or pal.wood1 end
            put(x0 + w // 2 + dx, y, c)
        end
        put(x0 + w // 2 - half - 1, y, pal.ink)
        put(x0 + w // 2 + half + 1, y, pal.ink)
    end
    -- Chimney.
    local cx = x0 + w * 3 // 4
    for y = top - roof_h + 4, top - roof_h // 2 + 2 do
        for dx = 0, 8 do put(cx + dx, y, (dx == 0 or dx == 8) and pal.ink or stone(dx, y, dx > 5)) end
    end
end

local function door(put, pal, cx, base, half, height)
    for y = base - height - 3, base - 1 do
        for dx = -half - 3, half + 3 do
            local rise = base - height + half - y
            local function inside(r)
                if rise <= 0 then return math.abs(dx) <= r end
                return dx * dx + rise * rise <= r * r
            end
            if inside(half) then
                local c = (dx % 5 == 0) and pal.wood1 or (dx < 0 and pal.wood3 or pal.wood2)
                if y == base - 8 or y == base - height + half + 2 then c = pal.stone1 end
                put(cx + dx, y, c)
            elseif inside(half + 3) then
                put(cx + dx, y, dx < 0 and pal.stone3 or pal.stone2)
            end
        end
    end
    put(cx + half - 4, base - 17, pal.lamp); put(cx + half - 4, base - 16, pal.glow)
end

-- A bare tree: forked branches.
local function tree(put, ink, x, y, angle, length, width)
    local ex, ey = x + math.sin(angle) * length, y - math.cos(angle) * length
    for i = 0, math.floor(length) do
        local t = i / length
        for dx = 0, math.max(0, math.floor(width) - 1) do
            put(math.floor(x + (ex - x) * t) + dx, math.floor(y + (ey - y) * t), ink)
        end
    end
    if length > 7 then
        tree(put, ink, ex, ey, angle - 0.6, length * 0.7, width * 0.65)
        tree(put, ink, ex, ey, angle + 0.5, length * 0.66, width * 0.65)
    end
end

-- Distant street (512x160, wraps horizontally): dim and hazy. Houses stand on row 128.
local function build_town()
    local pal = {
        ink = rgb(9, 8, 16),
        stone1 = rgb(22, 20, 34), stone2 = rgb(34, 30, 46), stone3 = rgb(48, 42, 58),
        plaster1 = rgb(40, 34, 48), plaster2 = rgb(56, 46, 58),
        wood1 = rgb(18, 13, 22), wood2 = rgb(30, 21, 30), wood3 = rgb(50, 34, 40),
        roof1 = rgb(30, 16, 32), roof2 = rgb(48, 22, 40), roof3 = rgb(68, 32, 48),
        lamp = rgb(232, 176, 82), glow = rgb(156, 86, 46),
    }
    local spr, img = canvas(512, 160)
    local put = painter(img, 512, 160, true)
    tree(put, pal.ink, 100, 128, -0.1, 30, 4)
    house(put, pal, 12, 64, 128, 1, 40, 0)
    house(put, pal, 128, 52, 128, 1, 52, 1)
    tree(put, pal.ink, 222, 128, 0.15, 34, 5)
    house(put, pal, 254, 76, 128, 1, 46, 2)
    house(put, pal, 354, 46, 128, 1, 30, 1)
    tree(put, pal.ink, 432, 128, -0.2, 28, 4)
    house(put, pal, 452, 44, 128, 1, 34, 0)
    door(put, pal, 44, 128, 9, 32)
    door(put, pal, 292, 128, 9, 32)
    for y = 128, 159 do
        for x = 0, 511 do put(x, y, pal.ink) end
    end
    export(spr, "hills.png")
end

-- The shop (144x144), placed in the world. Its door is centred and its base is the bottom row.
local function build_shop()
    local pal = {
        ink = rgb(10, 8, 14),
        stone1 = rgb(42, 40, 52), stone2 = rgb(72, 66, 74), stone3 = rgb(108, 98, 98),
        plaster1 = rgb(98, 82, 72), plaster2 = rgb(134, 112, 90),
        wood1 = rgb(36, 22, 24), wood2 = rgb(66, 40, 32), wood3 = rgb(108, 68, 44),
        roof1 = rgb(60, 24, 34), roof2 = rgb(94, 32, 38), roof3 = rgb(132, 54, 44),
        lamp = rgb(255, 208, 104), glow = rgb(204, 118, 48),
    }
    local spr, img = canvas(144, 144)
    local put = painter(img, 144, 144, false)
    house(put, pal, 14, 116, 144, 1, 48, 2, { 12, 94 })
    door(put, pal, 72, 144, 13, 40)
    -- Lit ground-floor windows either side of the door.
    for _, x in ipairs({ 28, 100 }) do
        for dy = -3, 19 do
            for dx = -3, 18 do
                local frame = dx < 0 or dx > 15 or dy < 0 or dy > 16 or dx % 8 == 7 or dy == 8
                put(x + dx, 115 + dy, frame and pal.wood1 or (dy < 8 and pal.lamp or pal.glow))
            end
        end
    end
    -- Hanging lantern.
    for y = 104, 110 do put(94, y, pal.ink) end
    for dy = 0, 7 do
        for dx = -3, 3 do
            put(94 + dx, 111 + dy, (math.abs(dx) == 3 or dy == 0 or dy == 7) and pal.ink or pal.lamp)
        end
    end
    -- Trade sign: a coin pouch on a round-cornered board, hung from an iron bar above the door.
    for x = 60, 84 do put(x, 77, pal.ink) end
    for y = 78, 80 do put(65, y, pal.ink); put(79, y, pal.ink) end
    for y = 0, 18 do
        for x = 0, 20 do
            local corner = (x < 2 or x > 18) and (y < 2 or y > 16) and (x == 0 or x == 20 or y == 0 or y == 18)
            if not corner then
                local edge = x == 0 or x == 20 or y == 0 or y == 18
                local rim = x == 1 or x == 19 or y == 1 or y == 17
                put(62 + x, 81 + y, edge and pal.ink or (rim and pal.wood3 or pal.wood1))
            end
        end
    end
    local pouch = {
        "....o...o....",
        "...oLo.oLo...",
        "....oLLLo....",
        "....oRRRo....",
        "...oLLMMMo...",
        "..oLLMMMMMo..",
        ".oLLMGGGMMDo.",
        ".oLMMGMMMMDo.",
        ".oLMMGGGMMDo.",
        ".oMMMMMGMDDo.",
        ".oMMMGGGMDDo.",
        "..oDDDDDDDo..",
        "...ooooooo...",
    }
    local colours = { o = pal.ink, L = pal.plaster2, M = pal.plaster1, D = pal.wood3, R = pal.roof3, G = pal.lamp }
    for row, line in ipairs(pouch) do
        for col = 1, #line do
            local c = colours[line:sub(col, col)]
            if c then put(65 + col, 83 + row, c) end
        end
    end
    export(spr, "shop.png")
end

build_hero()
build_grunt()
build_brute()
build_bat()
build_boss()
build_sword()
build_tiles()
build_sky()
build_mountains()
build_town()
build_shop()
