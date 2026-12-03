-- Builds the test art with Aseprite (batch mode). Run from the project folder:
--
--   Aseprite.exe -b --script-param out="<project>\content\test\assets" --script tools\art\aseprite\build_test_art.lua
--
-- Writes hero.png, sword.png, grunt.png, brute.png, bat.png, boss.png, tiles.png, sky.png,
-- shop.png, campfire.png, forest.png, mountains.png and hills.png (the town skyline layer).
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
    local ink = rgb(8, 10, 20)
    local s1, s2, s3, s4, s5 = rgb(18, 26, 42), rgb(32, 44, 64), rgb(50, 66, 88), rgb(74, 94, 114),
        rgb(112, 136, 150)
    local m1, m2, m3 = rgb(20, 48, 46), rgb(36, 76, 58), rgb(76, 116, 76)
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
    local seeds = { { 3, 4 }, { 12, 3 }, { 8, 11 }, { 0, 12 } }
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

    tile(1, function(x, y) -- a row of capstones over the rubble
        if y < 9 then
            local bx = (x + 3) % 16
            local nx, ny = (bx - 7.5) / 8, (y - 4.5) / 4.8
            local d = nx * nx * nx * nx + ny * ny
            if d > 1 then return ink end
            local light = -0.5 * nx - 0.85 * ny
            if light > 0.55 then return s5 end
            if light > 0.15 then return s4 end
            if light < -0.45 then return s2 end
            return noise(x, y) < 3 and s4 or s3
        end
        return cobble(x, y, { s1, s2, s3, s4 }, ink)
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

local function painter(img, w, h, wrap)
    return function(x, y, c)
        x, y = math.floor(x), math.floor(y)
        if wrap then x = x % w end
        if x >= 0 and x < w and y >= 0 and y < h then img:putPixel(x, y, c) end
    end
end

local function dither(x, y, amount)
    return amount * 16 > BAYER[(y % 4) * 4 + x % 4 + 1] + 0.5
end

-- Deep blue night with slow, curling cloud banks.
local function build_sky()
    local night, deep = rgb(8, 14, 30), rgb(14, 20, 44)
    local c1, c2, c3 = rgb(24, 24, 60), rgb(36, 32, 76), rgb(52, 46, 96)
    local star = rgb(110, 134, 176)
    local spr, img = canvas(256, 216)
    local put = painter(img, 256, 216, true)
    local tau = 2 * math.pi / 256
    for y = 0, 215 do
        for x = 0, 255 do
            put(x, y, dither(x, y, math.min(1, math.max(0, (y - 20) / 110))) and deep or night)
            if y < 70 and (x * 1103 + y * 2741 + (x * y) % 97 * 31 + (x * x) % 53 * 71) % 997 == 0 then
                put(x, y, star)
            end
        end
    end
    -- Each bank: rounded lobes with a lighter upper rim and a curl inside.
    local function lobe(cx, cy, rx, ry)
        for dy = -ry, ry do
            for dx = -rx, rx do
                local d = (dx / rx) ^ 2 + (dy / ry) ^ 2
                if d <= 1 then
                    local c = c1
                    local ring = math.sqrt(d) * 3 + math.atan(dy, dx) * 0.5
                    if d > 0.72 and dy < 0 then c = c3
                    elseif ring % 1 < 0.22 then c = c2 end
                    put(cx + dx, cy + dy, c)
                end
            end
        end
    end
    for _, b in ipairs({ { 10, 44, 34, 11 }, { 40, 52, 26, 10 }, { 70, 46, 18, 8 }, { 128, 70, 30, 9 },
        { 160, 64, 24, 12 }, { 186, 74, 32, 8 }, { 214, 36, 28, 9 }, { 240, 42, 20, 10 } }) do
        lobe(b[1], b[2], b[3], b[4])
    end
    export(spr, "sky.png")
end

-- Snow peaks (256x128, wraps). Left flanks catch the moonlight.
local function build_mountains()
    local dark, body, mid = rgb(16, 28, 58), rgb(26, 46, 84), rgb(40, 70, 114)
    local snow1, snow2, snow3 = rgb(62, 104, 156), rgb(102, 150, 196), rgb(164, 204, 232)
    local spr, img = canvas(256, 128)
    local put = painter(img, 256, 128, true)
    local peaks = { { 40, 8, 1.05 }, { 124, 30, 0.8 }, { 196, 18, 0.95 }, { 244, 46, 0.7 } }
    for x = 0, 255 do
        local top, who, side = 200, 1, 0
        for i, p in ipairs(peaks) do
            local dx = (x - p[1] + 128) % 256 - 128
            local h = p[2] + math.abs(dx) * p[3] + math.sin(x * 0.55 + i) * 1.6 + math.sin(x * 0.23) * 2
            if h < top then top, who, side = h, i, dx end
        end
        top = math.floor(math.min(top, 80))
        local cap = peaks[who][2] + 30
        for y = top, 127 do
            local depth = y - top
            -- Ridges run down and away from each summit.
            local streak = (x * (side < 0 and 1 or -1) + y + who * 7) % 13
            local lit = side < 0
            local c = lit and mid or body
            if streak < 3 then c = lit and body or dark end
            if y < cap + (streak * 2) % 11 and depth < 26 then
                c = lit and snow2 or snow1
                if streak < 3 then c = lit and snow1 or mid end
                if lit and depth < 3 then c = snow3 end
            end
            if y > 66 and dither(x, y, math.min(1, (y - 66) / 30)) then c = dark end
            put(x, y, c)
        end
    end
    export(spr, "mountains.png")
end

-- Pine forest with ground mist (256x80, wraps). The mist lies around row 56.
local function build_forest()
    local p1, p2, p3 = rgb(8, 22, 32), rgb(14, 40, 46), rgb(28, 66, 62)
    local far = rgb(18, 40, 62)
    local m1, m2 = rgb(44, 84, 128), rgb(92, 140, 178)
    local spr, img = canvas(256, 80)
    local put = painter(img, 256, 80, true)
    local function pine(cx, top, half, body, lit)
        for y = top, 79 do
            local row = y - top
            local w = math.floor(math.min(half, row * 0.34 + (row % 6) * 0.9))
            for dx = -w, w do
                local c = body
                if lit and dx < -w // 3 and row % 6 > 2 then c = lit end
                put(cx + dx, y, c)
            end
        end
    end
    for i = 0, 31 do pine(i * 8 + 3, 18 + (i * 13) % 17, 8, far) end
    for i = 0, 21 do
        local top = 22 + (i * 29) % 23
        pine(math.floor(i * 11.7) + (i * 7) % 5, top, 10, (i % 3 == 0) and p1 or p2, (i % 3 == 0) and p2 or p3)
    end
    for y = 58, 79 do
        for x = 0, 255 do put(x, y, p1) end
    end
    -- Mist: thin drifting streaks, densest low down.
    for y = 50, 66 do
        for x = 0, 255 do
            local wave = math.sin(x * 2 * math.pi / 64 + y * 1.9) + math.sin(x * 2 * math.pi / 32 - y * 0.8)
            local strength = 1 - math.abs(y - 59) / 9
            if wave * 0.35 + strength > 0.85 and dither(x, y, strength) then
                put(x, y, (wave > 1.1 and y % 2 == 0) and m2 or m1)
            end
        end
    end
    export(spr, "forest.png")
end

-- ---------------------------------------------------------------------------
-- Buildings. A house is a stone ground floor, jettied timber upper floors and a roof of
-- thatch or tiles. The hero is about 30 pixels tall, so a floor is about 40 and a door 38.
-- ---------------------------------------------------------------------------
local function house(put, pal, x0, w, base, roof_h, style, slots)
    local function stone(x, y, shade)
        local row = y // 7
        local bx = (x + row * 5) % 10
        if y % 7 == 6 or bx == 9 then return pal.stone1 end
        if (y % 7 == 0 or bx == 0) and not shade then return pal.stone3 end
        return shade and pal.stone1 or pal.stone2
    end
    local ground = base - 40
    for y = ground, base - 1 do
        for dx = 0, w - 1 do
            local c = stone(dx, y, dx > w - 14)
            if dx < 3 or dx > w - 4 then c = pal.wood2 end
            if dx == 0 or dx == w - 1 then c = pal.ink end
            put(x0 + dx, y, c)
        end
    end
    local function window(x, y, on)
        for dy = -2, 15 do
            for dx = -2, 11 do
                local c
                if dx < 0 or dx > 9 or dy < 0 or dy > 13 or dx == 4 or dx == 5 or dy == 6 then c = pal.wood2
                elseif on then c = dy < 6 and pal.lamp or pal.glow
                else c = (dx + dy) % 8 < 2 and pal.stone2 or pal.ink end
                put(x + dx, y + dy, c)
            end
        end
        for dx = -3, 12 do put(x + dx, y + 16, pal.wood3) end
    end
    local y0 = ground - 34
    for y = y0, ground - 1 do
        for dx = -4, w + 3 do
            local c = dx > w - 14 and pal.plaster1 or pal.plaster2
            if (dx * 5 + y * 11) % 23 == 0 then c = pal.plaster1 end
            local bay = (dx + 4) % 22
            local brace = (dx < 18 or dx > w - 19) and math.abs((y - y0) * 0.6 - bay) < 2
            if bay < 3 or brace then c = bay == 0 and pal.wood3 or pal.wood2 end
            if y < y0 + 3 or y > ground - 5 then c = (y == y0 or y == ground - 4) and pal.wood3 or pal.wood2 end
            if y > ground - 2 or dx == -4 or dx == w + 3 then c = pal.ink end
            put(x0 + dx, y, c)
        end
    end
    for i, at in ipairs(slots) do window(x0 + at, y0 + 9, i % 2 == 0) end

    local top = y0 - roof_h
    if style == "thatch" then
        for row = 0, roof_h + 3 do
            local half = math.floor(w / 2 - 8 + row * 20 / roof_h)
            local band = row % 11
            for dx = -half, half do
                local strand = (dx + (row // 11) * 3) % 4
                local c = strand == 0 and pal.roof1 or (strand == 1 and pal.roof3 or pal.roof2)
                if dx > half // 2 then c = strand == 1 and pal.roof2 or pal.roof1 end
                if band == 10 then c = pal.ink elseif band == 9 and strand ~= 1 then c = pal.roof1 end
                local ragged = band == 10 and strand > 1
                if not (ragged and row > roof_h) then put(x0 + w // 2 + dx, top + row, c) end
            end
        end
        for dx = -(w // 2 - 8), w // 2 - 8, 5 do
            for y = top - 4, top - 1 do
                put(x0 + w // 2 + dx, y, pal.wood3); put(x0 + w // 2 + dx + 1, y, pal.wood2)
            end
        end
    else
        for row = 0, roof_h + 2 do
            local half = math.floor(w / 2 - 12 + row * 22 / roof_h)
            for dx = -half, half do
                local r, col = row % 8, (dx + (row // 8) * 6) % 12
                local c = pal.tile2
                if r < 2 then c = pal.tile3 end
                if r == 6 then c = pal.tile1 end
                if r == 7 or col == 11 then c = pal.ink elseif col > 8 then c = pal.tile1 end
                put(x0 + w // 2 + dx, top + row, c)
            end
        end
        for dx = -(w // 2 - 12), w // 2 - 12 do
            put(x0 + w // 2 + dx, top - 1, pal.tile3); put(x0 + w // 2 + dx, top - 2, pal.ink)
        end
    end
    for dx = -(w // 2 + 8), w // 2 + 8 do put(x0 + w // 2 + dx, y0 - 1 + 4, pal.ink) end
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

-- A gnarled old tree: a twisting trunk, curling branches and clumps of leaves.
local function old_tree(put, bark1, bark2, leaf1, leaf2, x, base)
    local function stroke(x1, y1, x2, y2, bend, r1, r2)
        for i = 0, 48 do
            local t = i / 48
            local cx = x1 + (x2 - x1) * t + math.sin(t * math.pi * 2) * bend
            local cy = y1 + (y2 - y1) * t
            local r = r1 + (r2 - r1) * t
            for dx = math.floor(-r), math.ceil(r) do
                for dy = -1, 1 do put(cx + dx, cy + dy, dx < -r * 0.3 and bark2 or bark1) end
            end
        end
    end
    local function leaves(cx, cy, rad)
        for dy = -rad, rad do
            for dx = -rad - 3, rad + 3 do
                local d = (dx / (rad + 3)) ^ 2 + (dy / rad) ^ 2
                local grain = (dx * 7 + dy * 13 + dx * dy * 3) % 11
                if d <= 1 and (d < 0.5 or grain < 6) then
                    put(cx + dx, cy + dy, (dy - dx * 0.3 < -rad * 0.2 and grain < 5) and leaf2 or leaf1)
                end
            end
        end
    end
    stroke(x, base, x - 4, base - 62, 6, 7, 4)
    stroke(x + 5, base, x + 12, base - 54, -5, 4, 2)
    stroke(x - 3, base - 46, x - 34, base - 82, 5, 3, 1)
    stroke(x - 4, base - 60, x + 4, base - 108, -7, 3, 1)
    stroke(x + 8, base - 40, x + 40, base - 74, -4, 3, 1)
    stroke(x - 2, base - 30, x - 30, base - 40, 3, 2, 1)
    for _, c in ipairs({ { -34, -86, 11 }, { -20, -96, 9 }, { 4, -112, 13 }, { 20, -102, 9 }, { 42, -78, 11 },
        { 30, -88, 8 }, { -32, -42, 6 } }) do
        leaves(x + c[1], base + c[2], c[3])
    end
    stroke(x - 6, base - 4, x - 18, base, 0, 3, 1)
    stroke(x + 6, base - 4, x + 20, base, 0, 3, 1)
end

-- The village layer (512x160, wraps). Houses stand on row 128; the gaps show the forest.
local function build_town()
    local pal = {
        ink = rgb(8, 9, 18),
        stone1 = rgb(24, 28, 52), stone2 = rgb(40, 46, 74), stone3 = rgb(60, 70, 102),
        plaster1 = rgb(44, 30, 50), plaster2 = rgb(66, 42, 62),
        wood1 = rgb(8, 9, 18), wood2 = rgb(34, 22, 30), wood3 = rgb(66, 44, 40),
        tile1 = rgb(66, 22, 44), tile2 = rgb(102, 34, 56), tile3 = rgb(146, 56, 70),
        lamp = rgb(228, 170, 76), glow = rgb(146, 84, 44),
    }
    pal.roof1, pal.roof2, pal.roof3 = pal.wood2, pal.wood3, rgb(102, 72, 46)
    local spr, img = canvas(512, 160)
    local put = painter(img, 512, 160, true)
    old_tree(put, pal.wood2, pal.wood3, rgb(14, 46, 48), rgb(34, 82, 66), 244, 130)
    house(put, pal, 306, 66, 128, 34, "tile", { 10, 44 })
    house(put, pal, 436, 64, 128, 40, "thatch", { 10, 42 })
    door(put, pal, 352, 128, 9, 32)
    door(put, pal, 468, 128, 9, 32)
    for y = 128, 159 do
        for x = 0, 511 do put(x, y, pal.ink) end
    end
    export(spr, "hills.png")
end

-- The shop (144x144), placed in the world. Its door is centred and its base is the bottom row.
local function build_shop()
    local pal = {
        ink = rgb(10, 9, 16),
        stone1 = rgb(34, 40, 62), stone2 = rgb(60, 70, 96), stone3 = rgb(96, 110, 134),
        plaster1 = rgb(66, 72, 94), plaster2 = rgb(94, 100, 118),
        wood1 = rgb(30, 20, 26), wood2 = rgb(62, 40, 34), wood3 = rgb(114, 74, 44),
        roof1 = rgb(80, 48, 36), roof2 = rgb(128, 82, 40), roof3 = rgb(180, 126, 56),
        lamp = rgb(255, 208, 104), glow = rgb(204, 118, 48),
    }
    local spr, img = canvas(144, 144)
    local put = painter(img, 144, 144, false)
    house(put, pal, 14, 116, 144, 46, "thatch", { 12, 94 })
    door(put, pal, 72, 144, 13, 40)
    for _, x in ipairs({ 28, 100 }) do
        for dy = -3, 19 do
            for dx = -3, 18 do
                local frame = dx < 0 or dx > 15 or dy < 0 or dy > 16 or dx % 8 == 7 or dy == 8
                put(x + dx, 115 + dy, frame and pal.wood2 or (dy < 8 and pal.lamp or pal.glow))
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
    local colours = { o = pal.ink, L = pal.plaster2, M = pal.plaster1, D = pal.wood3, R = pal.roof2, G = pal.lamp }
    for row, line in ipairs(pouch) do
        for col = 1, #line do
            local c = colours[line:sub(col, col)]
            if c then put(65 + col, 83 + row, c) end
        end
    end
    export(spr, "shop.png")
end

-- Campfire: four 24x28 frames side by side, standing on the bottom row.
local function build_campfire()
    local red, orange, yellow, white = rgb(188, 52, 28), rgb(240, 120, 28), rgb(255, 204, 64), rgb(255, 244, 190)
    local log1, log2 = rgb(52, 30, 26), rgb(106, 64, 40)
    local rock1, rock2 = rgb(34, 40, 62), rgb(82, 94, 120)
    local spr, img = canvas(96, 28)
    local put = painter(img, 96, 28, false)
    for f = 0, 3 do
        local ox = f * 24
        for y = 4, 23 do
            local t = (y - 4) / 19 -- 0 at the tip, 1 at the base
            local half = math.sin(t * 2.5) * 5.5 + t
            local sway = math.sin(y * 0.55 + f * math.pi / 2) * (1 - t) * 3.2
            for dx = -8, 8 do
                local d = math.abs(dx - sway) / math.max(0.6, half)
                if d <= 1 then
                    local c = red
                    if d < 0.75 and t > 0.2 then c = orange end
                    if d < 0.48 and t > 0.45 then c = yellow end
                    if d < 0.25 and t > 0.68 then c = white end
                    put(ox + 12 + dx, y, c)
                end
            end
        end
        put(ox + 8 + f * 2, 3 + (f * 3) % 5, yellow)
        for i = -8, 8 do
            put(ox + 12 + i, 23 + i // 4, log2); put(ox + 12 + i, 24 + i // 4, log1)
            put(ox + 12 + i, 23 - i // 4, log2); put(ox + 12 + i, 24 - i // 4, log1)
        end
        for _, r in ipairs({ 2, 7, 12, 17, 22 }) do
            for dx = -2, 2 do
                if math.abs(dx) < 2 then put(ox + r + dx, 25, rock2) end
                put(ox + r + dx, 26, rock1); put(ox + r + dx, 27, rock1)
            end
        end
    end
    export(spr, "campfire.png")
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
build_forest()
build_town()
build_shop()
build_campfire()
