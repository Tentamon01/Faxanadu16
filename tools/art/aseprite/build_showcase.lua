-- Test art. The hero sheets and layers are used by the game (content/test/player/hero_look.json). Run from the project folder:
--
--   Aseprite.exe -b --script-param out="<project>\content\showcase"
--       --script-param src="<project>\tools\art\aseprite\showcase_source"
--       --script tools\art\aseprite\build_showcase.lua
--
-- Writes each PNG to `out` and the matching .aseprite source (one flattened layer) to `src`,
-- overwriting both. Every image has at most 15 opaque colours. All art is original.

local out, src = app.params["out"], app.params["src"]
if not out or not src then error("pass --script-param out=... and src=...") end

local function rgb(r, g, b) return Color { r = r, g = g, b = b, a = 255 } end

local function canvas(w, h)
    local spr = Sprite(w, h, ColorMode.RGB)
    local layer = spr:newLayer()
    layer.name = "art"
    local cel = spr:newCel(layer, spr.frames[1])
    cel.image:clear(Color { r = 0, g = 0, b = 0, a = 0 })
    spr:deleteLayer(spr.layers[1])
    return spr, cel.image
end

local function export(spr, name)
    spr:saveCopyAs(src .. "/" .. name .. ".aseprite")
    spr:saveCopyAs(out .. "/" .. name .. ".png")
    spr:close()
end

local function painter(img, w, h, wrap)
    return function(x, y, c)
        x, y = math.floor(x), math.floor(y)
        if wrap then x = x % w end
        if c and x >= 0 and x < w and y >= 0 and y < h then img:putPixel(x, y, c) end
    end
end

local function hash(x, y) return (x * 374761 + y * 668265 + x * y * 982451) % 1009 end

local BAYER = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 }
local function dither(x, y, amount) return amount * 16 > BAYER[(y % 4) * 4 + x % 4 + 1] + 0.5 end

-- ---------------------------------------------------------------------------
-- Part painter for sprites. A part is a mask; it is filled with a flat middle tone, then given
-- a lit edge (top left), a shadow edge (bottom right) and a dark line where it overlaps others.
-- ---------------------------------------------------------------------------
local W, H = 48, 48

local function key(x, y) return y * 256 + x end

local function limb(mask, x1, y1, x2, y2, r1, r2)
    local vx, vy = x2 - x1, y2 - y1
    local len = vx * vx + vy * vy
    local r = math.max(r1, r2)
    for y = math.floor(math.min(y1, y2) - r), math.ceil(math.max(y1, y2) + r) do
        for x = math.floor(math.min(x1, x2) - r), math.ceil(math.max(x1, x2) + r) do
            local px, py = x + 0.5, y + 0.5
            local t = len > 0 and math.max(0, math.min(1, ((px - x1) * vx + (py - y1) * vy) / len)) or 0
            local rad = r1 + (r2 - r1) * t
            if (px - x1 - vx * t) ^ 2 + (py - y1 - vy * t) ^ 2 <= rad * rad and x >= 0 and y >= 0 then
                mask[key(x, y)] = true
            end
        end
    end
    return mask
end

local function poly(mask, pts)
    for y = 0, H - 1 do
        for x = 0, W - 1 do
            local px, py, inside = x + 0.5, y + 0.5, false
            local j = #pts
            for i = 1, #pts do
                local a, b = pts[i], pts[j]
                if (a[2] > py) ~= (b[2] > py)
                    and px < (b[1] - a[1]) * (py - a[2]) / (b[2] - a[2]) + a[1] then
                    inside = not inside
                end
                j = i
            end
            if inside then mask[key(x, y)] = true end
        end
    end
    return mask
end

local function paint(g, mask, ramp)
    for y = 0, H - 1 do
        for x = 0, W - 1 do
            if not mask[key(x, y)] and g[key(x, y)]
                and (mask[key(x - 1, y)] or mask[key(x + 1, y)] or mask[key(x, y - 1)] or mask[key(x, y + 1)]) then
                g[key(x, y)] = ramp[1]
            end
        end
    end
    for k in pairs(mask) do
        local x, y = k % 256, k // 256
        local c = ramp[2]
        if not mask[key(x + 1, y)] or not mask[key(x, y + 1)] or not mask[key(x + 2, y + 1)] then c = ramp[1]
        elseif not mask[key(x - 1, y)] or not mask[key(x, y - 1)] then c = ramp[3] end
        if x < W and y < H then g[k] = c end
    end
end

-- Hand-drawn pixel rows; "." leaves the pixel alone.
local function stamp(g, rows, ox, oy)
    ox, oy = math.floor(ox + 0.5), math.floor(oy + 0.5)
    for r, line in ipairs(rows) do
        for c = 1, #line do
            local ch = line:sub(c, c)
            local x, y = ox + c - 1, oy + r - 1
            if ch ~= "." and x >= 0 and x < W and y >= 0 and y < H then g[key(x, y)] = ch end
        end
    end
end

local function set(g, x, y, ch)
    x, y = math.floor(x + 0.5), math.floor(y + 0.5)
    if x >= 0 and x < W and y >= 0 and y < H then g[key(x, y)] = ch end
end

local function outline(g)
    local edge = {}
    for y = 0, H - 1 do
        for x = 0, W - 1 do
            if not g[key(x, y)] and ((x > 0 and g[key(x - 1, y)]) or (x < W - 1 and g[key(x + 1, y)])
                    or (y > 0 and g[key(x, y - 1)]) or (y < H - 1 and g[key(x, y + 1)])) then
                edge[#edge + 1] = key(x, y)
            end
        end
    end
    for _, k in ipairs(edge) do g[k] = "o" end
end

-- Draws a one-row sheet. `clips` is { { name, count, paint(g, i) }, ... } in cell order.
local function sheet(name, palette, clips)
    local total = 0
    for _, clip in ipairs(clips) do total = total + clip[2] end
    local spr, img = canvas(W * total, H)
    local cell = 0
    for _, clip in ipairs(clips) do
        for i = 0, clip[2] - 1 do
            local g = {}
            clip[3](g, i)
            outline(g)
            if clip[4] then clip[4](g, i) end
            for y = 0, H - 1 do
                for x = 0, W - 1 do
                    local ch = g[key(x, y)]
                    if ch then
                        if not palette[ch] then error(name .. ": no colour for " .. ch) end
                        img:putPixel(cell * W + x, y, palette[ch])
                    end
                end
            end
            cell = cell + 1
        end
    end
    export(spr, name)
end

-- Two-bone leg or arm: returns the joint and end points from two angles (0 = straight down).
local function chain(x, y, a1, l1, a2, l2)
    local jx, jy = x + math.sin(a1) * l1, y + math.cos(a1) * l1
    return jx, jy, jx + math.sin(a2) * l2, jy + math.cos(a2) * l2
end

-- ---------------------------------------------------------------------------
-- Hero: 64x48, facing right, soles on row 46, body centred near column 26.
-- ---------------------------------------------------------------------------
local function build_hero()
    local palette = {
        o = rgb(20, 12, 28),
        a = rgb(150, 82, 74), b = rgb(214, 138, 106), c = rgb(250, 196, 154),
        d = rgb(28, 36, 90), e = rgb(44, 72, 146), f = rgb(82, 126, 200),
        g = rgb(62, 32, 36), h = rgb(112, 64, 44), i = rgb(172, 108, 58),
        j = rgb(88, 16, 38), k = rgb(156, 36, 48),
        l = rgb(112, 128, 166), m = rgb(232, 238, 250),
        n = rgb(240, 190, 72),
    }
    -- Layered hero, about 5 heads tall, in 64x48 cells. Drawn back to front:
    -- cloak, back arm, body, collar, head, weapon, front arm. Armor changes the arms and body.
    -- All coordinates below are relative to (ox, oy); the soles rest on row 45 with the outline on 46.
    local ox, oy = 12, 3
    local tunic, leather = { "d", "e", "f" }, { "g", "h", "i" }
    local skin, steel = { "a", "b", "c" }, { "l", "l", "m" }
    local head_rows = {
        "...........iiii",
        ".........iihhhhii",
        "........ihhhhhhhhh",
        "........ghnnnnnnnn",
        "........ghhhcccggc",
        "........ghhbccmocc",
        "........gghbccccccc",
        "........ggg.bcaabb",
        ".........g..abbbb",
        ".............abb",
        "....................",
        ".......................",
        "........................",
        ".........................",
        "..........................",
        "........................",
        "........................",
        "........................",
        "........................",
        "..........................",
        "...........................",
        "............................",
        "............................",
        "...................",
        "....................",
        "....................",
        "...................",
        "...................",
        "...................",
        "...................",
        "....................",
        "...................",
        ".....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        ".....................",
        ".......................",
        "........................",
    }
    local body_plate = {
        "...............",
        ".................",
        "..................",
        "..................",
        "..................",
        "..................",
        "...................",
        "..................",
        ".................",
        "................",
        "..........deonbbnoed",
        "........deeennnnnn.....",
        "..........olmmmmml......",
        "..........olmmmmllo......",
        "..........olmmllllo.......",
        "..........oollllllo.....",
        "..........eoolllleo.....",
        "..........deoolleeo.....",
        "..........ddeeoeedo.....",
        "..........dddddddoo.......",
        "..........hhhhhhhoo........",
        "..........ggnnnggo..........",
        "..........eeoooddo..........",
        "..........eeedddeeo",
        ".......odeeedoddeeeo",
        ".......odeedoooddeeo",
        "........odde...odee",
        "........odde...odee",
        "........odde....dee",
        "........odde....dee",
        "........ohii....hiii",
        "........ogh.....ghi",
        "........ghhh....hiiii",
        "........oggg....ohhh",
        "........ogh......hhi",
        "........ogh......hhi",
        "........ogh......hhi",
        "........ogg......hhi",
        "........ogg......ghi",
        "........ogg......ghi",
        "........oggh.....ghhi",
        "........ogghhh...ghhhii",
        "........ogggggg..ggggggg",
    }
    local body_leather = {
        "...............",
        ".................",
        "..................",
        "..................",
        "..................",
        "..................",
        "...................",
        "..................",
        ".................",
        "................",
        "..........deonbbnoed",
        "........deeennnnnn.....",
        "..........oghhhhhg......",
        "..........oghiihggo......",
        "..........oghhogggo.......",
        "..........oogiigggo.....",
        "..........eoogoggeo.....",
        "..........deooigeeo.....",
        "..........ddeeoeedo.....",
        "..........dddddddoo.......",
        "..........hhhhhhhoo........",
        "..........ggnnnggo..........",
        "..........eeoooddo..........",
        "..........eeedddeeo",
        ".......odeeedoddeeeo",
        ".......odeedoooddeeo",
        "........odde...odee",
        "........odde...odee",
        "........odde....dee",
        "........odde....dee",
        "........ohii....hiii",
        "........ogh.....ghi",
        "........ghhh....hiiii",
        "........oggg....ohhh",
        "........ogh......hhi",
        "........ogh......hhi",
        "........ogh......hhi",
        "........ogg......hhi",
        "........ogg......ghi",
        "........ogg......ghi",
        "........oggh.....ghhi",
        "........ogghhh...ghhhii",
        "........ogggggg..ggggggg",
    }
    local back_plate = {
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        ".....olmmmm",
        "....olmmmml",
        "....olllllo",
        "....oodddoo",
        "....odeeeo",
        "...odeeeo",
        "...odeeeo",
        "...odeeo",
        "...ohiio",
        "...ohhiio",
        "...ohhio",
        "...onnno",
        "...obcco",
        "...obbco",
        "....ooo",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
    }
    local back_leather = {
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        ".....odeeee",
        "....oghhhhg",
        "....odddddo",
        "....oodddoo",
        "....odeeeo",
        "...odeeeo",
        "...odeeeo",
        "...odeeo",
        "...ohiio",
        "...ohhiio",
        "...ohhio",
        "...onnno",
        "...obcco",
        "...obbco",
        "....ooo",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
    }
    local front_plate = {
        "...............",
        ".................",
        "..................",
        "..................",
        "..................",
        "..................",
        "...................",
        "..................",
        ".................",
        "................",
        "....................",
        "..................olmml",
        "..................olmmml",
        "...................olmmll",
        "...................dollllo",
        "...................doooo",
        "...................dfeeo",
        "...................dfeeo",
        "...................deeeo",
        "...................iiihhoo",
        "...................hhhhhicc",
        "...................oggghnccb",
        ".........................abb",
        "...................",
        "....................",
        "....................",
        "...................",
        "...................",
        "...................",
        "...................",
        "....................",
        "...................",
        ".....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        ".....................",
        ".......................",
        "........................",
    }
    local front_leather = {
        "...............",
        ".................",
        "..................",
        "..................",
        "..................",
        "..................",
        "...................",
        "..................",
        ".................",
        "................",
        "....................",
        "..................odeed",
        "..................oghhhg",
        "...................odeedd",
        "...................doddddo",
        "...................doooo",
        "...................dfeeo",
        "...................dfeeo",
        "...................deeeo",
        "...................iiihhoo",
        "...................hhhhhicc",
        "...................oggghnccb",
        ".........................abb",
        "...................",
        "....................",
        "....................",
        "...................",
        "...................",
        "...................",
        "...................",
        "....................",
        "...................",
        ".....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        ".....................",
        ".......................",
        "........................",
    }

    local function slice(t, first, last)
        local part = {}
        for r = first, last do part[#part + 1] = t[r] end
        return part
    end
    local torso = { plate = slice(body_plate, 1, 25), leather = slice(body_leather, 1, 25) }
    local standing_legs = slice(body_plate, 26, 43)
    local back_rows = { plate = back_plate, leather = back_leather }
    local front_rows = { plate = front_plate, leather = front_leather }

    -- Hip, knee and ankle from two angles (0 = straight down, positive = forward).
    local function leg_points(hx, hy, a)
        local kx, ky, fx, fy = chain(hx, hy, a[1], 9, a[2], 9)
        return { hx, hy, kx, ky, fx, fy }
    end
    local function draw_leg(g, q, far)
        local hx, hy, kx, ky, fx, fy = ox + q[1], oy + q[2], ox + q[3], oy + q[4], ox + q[5], oy + q[6]
        local cloth, boot = tunic, leather
        if far then cloth, boot = { "d", "d", "e" }, { "g", "g", "h" } end
        paint(g, limb({}, hx, hy, kx, ky, 2.4, 1.9), cloth)
        paint(g, limb({}, kx, ky, fx, fy, 2.0, 1.7), boot)
        paint(g, limb({}, fx, fy + 0.4, fx + 3, fy + 0.6, 1.6, 1.3), boot)
        for k = -1, 1 do set(g, kx + k, ky + 1, boot[3]) end
    end

    -- Fills in the pose: where the body, legs, arms and sword are for one frame.
    local function solve(p)
        p.dx, p.dy = p.dx or 0, p.dy or 0
        p.headx, p.heady = p.headx or p.dx, p.heady or p.dy
        if p.legs then
            local far = leg_points(11.5 + p.dx * 0.5, 25, p.legs[2])
            local near = leg_points(16 + p.dx * 0.5, 25, p.legs[1])
            -- Keep the lower foot on the ground unless the frame is airborne.
            local shift = p.air and p.dy or (41 - math.max(near[6], far[6]))
            for _, q in ipairs({ near, far }) do
                for i = 2, 6, 2 do q[i] = q[i] + shift end
            end
            p.near, p.far = near, far
            p.heady = p.heady - p.dy + shift
            p.dy = shift
        end
        p.hand = p.hand or { 25.5 + p.dx, 21 + p.dy }
        p.blade = p.blade or 0.5
        return p
    end

    -- The cloak hangs from both shoulders and shows on both sides of the body. Moving sweeps
    -- it backwards: the hem travels further than the cloth near the shoulders.
    local function cloak_layer(g, p)
        local x, y = ox + p.dx, oy + p.dy
        local t, w = p.trail or 0, p.wave or 0
        local function at(px, py)
            local f = math.max(0, (py - 11) / 27) -- 0 at the shoulders, 1 at the hem
            return { x + px - t * 1.3 * f ^ 1.3 + w * f * f, math.min(y + py - t * 0.8 * f * f, 45) }
        end
        local function shape(list)
            local pts = {}
            for _, q in ipairs(list) do pts[#pts + 1] = at(q[1], q[2]) end
            return poly({}, pts)
        end
        local cape = shape({ { 8, 10 }, { 17, 10 }, { 20, 13 }, { 21, 22 }, { 22, 30 }, { 23, 37 },
            { 19, 36 }, { 15, 38 }, { 11, 36 }, { 7, 39 }, { 3, 37 }, { 0, 38 }, { 1, 30 }, { 3, 21 },
            { 5, 13 } })
        local function tone(mask, ch)
            for k in pairs(mask) do
                if cape[k] and k % 256 < W and k // 256 < H then g[k] = ch end
            end
        end
        tone(cape, "k")
        -- Broad folds, widening towards the hem, and the shaded lining behind the legs.
        tone(shape({ { 7, 15 }, { 8, 15 }, { 6, 38 }, { 3, 37 } }), "j")
        tone(shape({ { 9, 13 }, { 18, 13 }, { 19, 37 }, { 15, 38 }, { 11, 36 }, { 9, 38 } }), "j")
        tone(shape({ { 13, 24 }, { 14, 24 }, { 16, 38 }, { 13, 37 } }), "j")
    end
    -- A narrow collar and clasp where the cloak is fastened.
    local function collar_layer(g, p)
        local x, y = ox + p.dx, oy + p.dy
        for k = 7, 10 do set(g, x + k, y + 10, "k"); set(g, x + k, y + 11, "j") end
        set(g, x + 11, y + 11, "n")
    end

    local function rig_arm(g, sx, sy, hand, armor)
        local hx, hy = ox + hand[1], oy + hand[2]
        local ex, ey = (sx + hx) / 2 - 1.5, (sy + hy) / 2 + 2
        paint(g, limb({}, sx, sy, ex, ey, 2.2, 1.9), tunic)
        paint(g, limb({}, ex, ey, hx, hy, 2.0, 1.7), leather)
        local vx, vy = hx - ex, hy - ey
        local len = math.max(1, math.sqrt(vx * vx + vy * vy))
        vx, vy = vx / len, vy / len
        for k = -1, 1 do set(g, hx - vx * 2 - vy * k, hy - vy * 2 + vx * k, "n") end
        paint(g, limb({}, hx, hy, hx + vx, hy + vy, 1.7, 1.6), skin)
        if armor == "plate" then
            paint(g, limb({}, sx - 0.5, sy - 0.5, sx + 1, sy + 0.5, 2.8, 2.3), steel)
        else
            paint(g, limb({}, sx - 0.5, sy - 0.5, sx + 0.5, sy, 2.3, 2.0), tunic)
            for k = -1, 1 do set(g, sx + k, sy - 1, "h") end
        end
    end
    local function back_arm_layer(armor)
        return function(g, p)
            if p.backhand then
                rig_arm(g, ox + 9 + p.dx, oy + 13 + p.dy, p.backhand, armor)
            else
                stamp(g, back_rows[armor], ox + p.dx, oy + p.dy)
            end
        end
    end
    local function front_arm_layer(armor)
        return function(g, p)
            if p.swing then
                rig_arm(g, ox + 20 + p.dx, oy + 13 + p.dy, p.hand, armor)
            else
                stamp(g, front_rows[armor], ox + p.dx, oy + p.dy)
            end
        end
    end
    local function body_layer(armor)
        return function(g, p)
            if p.legs then
                draw_leg(g, p.far, true); draw_leg(g, p.near)
            else
                stamp(g, standing_legs, ox, oy + 25)
            end
            stamp(g, torso[armor], ox + p.dx, oy + p.dy)
        end
    end
    local function head_layer(g, p)
        local x, y = ox + p.headx, oy + p.heady
        stamp(g, head_rows, x, y)
        if p.hurt then set(g, x + 14, y + 5, "o"); set(g, x + 15, y + 5, "o") end
    end
    -- The head layer has no outline below the chin, so no line cuts across the neck.
    local function open_neck(g, p)
        for y = oy + 10 + p.heady, H - 1 do
            for x = 0, W - 1 do g[key(x, y)] = nil end
        end
    end
    local function sword_layer(long)
        return function(g, p)
            if p.sheathed then return end
            local hx, hy = ox + p.hand[1], oy + p.hand[2]
            local dx, dy = math.sin(p.blade), -math.cos(p.blade)
            local px, py = -dy, dx
            local length, guard = long and 20 or 14, long and 5 or 3
            for step = 4, length * 2 do
                local d = step / 2
                local x, y = hx + dx * d, hy + dy * d
                set(g, x + px, y + py, "l")
                if long and d < length - 1 then set(g, x - px, y - py, "m") end
                set(g, x, y, "m")
            end
            for t = -guard, guard do
                set(g, hx + dx * 2 + px * t, hy + dy * 2 + py * t, (long and math.abs(t) < 3) and "l" or "n")
            end
            set(g, hx - dx * 2, hy - dy * 2, "h"); set(g, hx - dx * 3, hy - dy * 3, "n")
        end
    end

    local function idle(i)
        return { dy = ({ 0, 0, 1, 1 })[i + 1], wave = ({ 0, 1, 1, 0 })[i + 1] }
    end
    local function stride(phase, reach, bend)
        local thigh = math.sin(phase) * reach
        return { thigh, thigh - math.max(0, math.cos(phase)) * bend }
    end
    local function walk(i)
        local t = i / 8 * 2 * math.pi
        return { dx = 1, trail = 3, wave = math.sin(t * 2),
            legs = { stride(t, 0.5, 0.9), stride(t + math.pi, 0.5, 0.9) },
            backhand = { 7 + math.sin(t) * 4, 23 - math.abs(math.sin(t)) } }
    end
    local function run(i)
        local t = i / 8 * 2 * math.pi
        local lift = ({ 0, 0, 2, 1 })[i % 4 + 1]
        local p = { dx = 3, headx = 4, trail = 9, wave = math.sin(t * 2) * 2,
            legs = { stride(t, 0.85, 1.5), stride(t + math.pi, 0.85, 1.5) },
            backhand = { 10 + math.sin(t) * 7, 20 - math.abs(math.sin(t)) * 2 }, swing = true,
            hand = { 28 - math.sin(t) * 3, 20 }, blade = 0.8 }
        solve(p)
        if lift > 0 then -- both feet leave the ground
            p.dy, p.heady, p.hand[2] = p.dy - lift, p.heady - lift, p.hand[2] - lift
            p.backhand[2] = p.backhand[2] - lift
            for _, q in ipairs({ p.near, p.far }) do
                for k = 2, 6, 2 do q[k] = q[k] - lift end
            end
        end
        p.solved = true
        return p
    end
    local jump_poses = {
        -- rise, apex, fall
        { dx = 1, dy = -2, air = true, legs = { { 0.7, -0.4 }, { -0.2, -0.7 } }, trail = 2, swing = true,
            hand = { 27, 12 }, blade = 0.3, backhand = { 3, 17 } },
        { dx = 1, dy = -4, air = true, legs = { { 1.1, -0.2 }, { 0.5, -1.0 } }, trail = 6, swing = true,
            hand = { 28, 11 }, blade = 0.7, backhand = { 2, 14 } },
        { dy = -2, air = true, legs = { { 0.45, 0.0 }, { -0.35, -0.6 } }, trail = 7, wave = -2, swing = true,
            hand = { 28, 13 }, blade = 0.9, backhand = { 2, 11 } },
    }
    -- anticipation, raise, slash, extend, follow through, recover
    local attack_poses = {
        { dx = -1, legs = { { 0.35, 0.05 }, { -0.35, -0.2 } }, hand = { 15, 19 }, blade = -2.0,
            backhand = { 4, 21 } },
        { dx = -2, legs = { { 0.45, 0.05 }, { -0.4, -0.3 } }, hand = { 29, 8 }, blade = -0.8, trail = 1,
            backhand = { 5, 20 } },
        { dx = 3, legs = { { 0.75, 0.1 }, { -0.55, -0.55 } }, hand = { 31, 9 }, blade = 0.7, trail = 6,
            backhand = { 3, 19 } },
        { dx = 4, legs = { { 0.9, 0.15 }, { -0.65, -0.65 } }, hand = { 31, 26 }, blade = 1.57, trail = 7,
            backhand = { 2, 17 } },
        { dx = 3, legs = { { 0.8, 0.1 }, { -0.55, -0.55 } }, hand = { 29, 24 }, blade = 2.2, trail = 4,
            backhand = { 4, 20 } },
        { dx = 1, legs = { { 0.4, 0.05 }, { -0.35, -0.25 } }, hand = { 27, 21 }, blade = 1.1, trail = 2,
            backhand = { 6, 22 } },
    }
    local hurt_poses = {
        { dx = -2, headx = -3, legs = { { 0.5, -0.1 }, { -0.25, -0.7 } }, hand = { 24, 20 }, blade = 1.9,
            backhand = { -1, 15 }, hurt = true },
        { dx = -3, headx = -5, legs = { { 0.7, -0.1 }, { -0.25, -0.95 } }, hand = { 23, 19 }, blade = 2.1,
            backhand = { -3, 12 }, trail = -1, hurt = true },
        { dx = -1, headx = -2, legs = { { 0.35, -0.1 }, { -0.2, -0.5 } }, hand = { 25, 21 }, blade = 1.7,
            backhand = { 2, 20 }, hurt = true },
    }
    local land_poses = {
        { legs = { { 0.9, -0.5 }, { 0.1, -1.0 } }, hand = { 27, 25 }, blade = 1.2, backhand = { 4, 23 },
            trail = 2 },
    }
    -- Side view with the sword put away, hands and feet alternating.
    local climb_poses = {
        { air = true, legs = { { 1.1, -0.3 }, { 0.1, -0.1 } }, hand = { 27, 7 }, backhand = { 4, 14 },
            sheathed = true },
        { air = true, legs = { { 0.1, -0.1 }, { 1.1, -0.3 } }, hand = { 27, 15 }, backhand = { 4, 6 },
            sheathed = true },
    }
    local function listed(poses)
        return function(i)
            local p = {}
            for k, v in pairs(poses[i + 1]) do p[k] = type(v) == "table" and { table.unpack(v) } or v end
            p.swing = true
            return p
        end
    end
    local clips = { { "idle", 4, idle }, { "walk", 8, walk }, { "attack", 6, listed(attack_poses) },
        { "hurt", 3, listed(hurt_poses) }, { "run", 8, run }, { "jump", 3, listed(jump_poses) },
        { "land", 1, listed(land_poses) }, { "climb", 2, listed(climb_poses) } }

    local layers = {
        { "cloak", cloak_layer },
        { "arm_back_plate", back_arm_layer("plate") }, { "arm_back_leather", back_arm_layer("leather") },
        { "body_plate", body_layer("plate") }, { "body_leather", body_layer("leather") },
        { "collar", collar_layer },
        { "head", head_layer, open_neck },
        { "weapon_short_sword", sword_layer(false) }, { "weapon_long_sword", sword_layer(true) },
        { "arm_front_plate", front_arm_layer("plate") }, { "arm_front_leather", front_arm_layer("leather") },
    }
    local narrow = W
    W = 64
    for _, layer in ipairs(layers) do
        local sheet_clips = {}
        for _, clip in ipairs(clips) do
            local poses = {}
            local function pose(i)
                if not poses[i] then
                    local p = clip[3](i)
                    poses[i] = p.solved and p or solve(p)
                end
                return poses[i]
            end
            sheet_clips[#sheet_clips + 1] = { clip[1], clip[2],
                function(g, i) layer[2](g, pose(i)) end,
                layer[3] and function(g, i) layer[3](g, pose(i)) end }
        end
        sheet("layers/" .. layer[1], palette, sheet_clips)
    end
    -- The default combination, flattened: every frame, and the first one alone.
    local default = { "cloak", "arm_back_plate", "body_plate", "collar", "head", "weapon_short_sword",
        "arm_front_plate" }
    local total = 0
    for _, clip in ipairs(clips) do total = total + clip[2] end
    for _, target in ipairs({ { "hero", W * total }, { "hero_proportions", W } }) do
        local spr, img = canvas(target[2], H)
        for _, name in ipairs(default) do
            img:drawImage(Image { fromFile = out .. "/layers/" .. name .. ".png" })
        end
        export(spr, target[1])
    end
    W = narrow
end

-- ---------------------------------------------------------------------------
-- Enemy: a goblin raider with a cleaver and a round shield. 48x48, facing right.
-- ---------------------------------------------------------------------------
local function build_enemy()
    local palette = {
        o = rgb(14, 18, 24),
        a = rgb(36, 76, 52), b = rgb(66, 124, 60), c = rgb(130, 180, 78),
        g = rgb(54, 32, 34), h = rgb(98, 62, 44), i = rgb(150, 104, 62),
        l = rgb(66, 70, 92), m = rgb(120, 130, 152), n = rgb(206, 214, 224),
        j = rgb(98, 22, 36), k = rgb(160, 48, 46),
        y = rgb(255, 214, 64), w = rgb(236, 228, 196),
    }
    local hide, far_hide = { "a", "b", "c" }, { "a", "a", "b" }
    local leather, iron, cloth = { "g", "h", "i" }, { "l", "m", "n" }, { "j", "j", "k" }
    local head = {
        "....ccccc......",
        "..ccbbbbbcc....",
        ".cbbbbbbbbbc...",
        ".bbbbbbaaabbc..",
        "bbabbbbyyabyy..",
        "bbaabbbyobbyocc",
        ".baabbbbbbcbbbc",
        "..aabbbbbbccbbb",
        "...aabwowowowa.",
        "....aaoooooooa.",
        ".....abwbbwba..",
        "......aaaaaa...",
    }
    local function draw(g, p)
        local bob, lean = p.bob or 0, p.lean or 0
        local hipx, hipy = 21, 35 + bob
        local chx, chy = 22 + lean, 28 + bob
        local function leg(a1, a2, skin_ramp, dx)
            local kx, ky, fx, fy = chain(hipx + dx, hipy, a1, 6, a2, 5)
            paint(g, limb({}, hipx + dx, hipy, kx, ky, 3.0, 2.2), skin_ramp)
            paint(g, limb({}, kx, ky, fx, fy, 2.2, 1.7), skin_ramp)
            paint(g, limb({}, fx, fy + 0.3, fx + 3.5, fy + 0.8, 1.9, 1.3), leather)
        end
        local sx, sy = chx + (p.shieldx or -7), chy + 3
        leg(p.far1, p.far2, far_hide, -2)
        paint(g, limb({}, chx - 3, chy, sx, sy, 2.4, 1.9), far_hide)
        paint(g, limb({}, chx - 1, chy, hipx, hipy, 6.2, 4.8), hide)
        leg(p.near1, p.near2, hide, 2)
        paint(g, poly({}, { { hipx - 6, hipy - 4 }, { hipx + 6, hipy - 4 }, { hipx + 6, hipy + 4 },
            { hipx + 3, hipy + 1 }, { hipx + 1, hipy + 5 }, { hipx - 2, hipy + 1 }, { hipx - 6, hipy + 3 } }), cloth)
        paint(g, poly({}, { { hipx - 6, hipy - 5 }, { hipx + 6, hipy - 5 }, { hipx + 6, hipy - 2 },
            { hipx - 6, hipy - 2 } }), leather)
        set(g, hipx + 1, hipy - 4, "y"); set(g, hipx + 2, hipy - 4, "y")
        for s = 0, 6 do set(g, chx - 5 + s, chy - 4 + s, "h"); set(g, chx - 5 + s, chy - 3 + s, "g") end

        local headx, heady = chx - 5 + (p.headx or 0), chy - 15
        paint(g, poly({}, { { headx + 4, heady + 4 }, { headx - 7, heady - 1 }, { headx - 2, heady + 6 },
            { headx + 4, heady + 9 } }), hide)
        stamp(g, head, headx, heady)
        paint(g, poly({}, { { headx + 1, heady + 3 }, { headx + 4, heady - 2 }, { headx + 9, heady - 1 },
            { headx + 12, heady + 3 } }), iron)
        set(g, headx + 6, heady - 3, "n"); set(g, headx + 6, heady - 2, "m")

        -- shield on the far arm
        paint(g, limb({}, sx - 1, sy, sx - 1, sy + 1, 6.2, 6.2), iron)
        paint(g, limb({}, sx - 1, sy, sx - 1, sy + 1, 4.2, 4.2), leather)
        paint(g, limb({}, sx - 1, sy + 0.5, sx - 1, sy + 0.6, 1.6, 1.6), iron)

        local hx, hy = chx + p.handx, chy + p.handy
        local dx, dy = math.sin(p.blade), -math.cos(p.blade)
        local nx, ny = -dy, dx
        paint(g, limb({}, hx - dx * 3, hy - dy * 3, hx + dx * 4, hy + dy * 4, 1.1, 1.1), leather)
        paint(g, poly({}, {
            { hx + dx * 3 - nx * 1.5, hy + dy * 3 - ny * 1.5 }, { hx + dx * 14 - nx * 2, hy + dy * 14 - ny * 2 },
            { hx + dx * 12 + nx * 5, hy + dy * 12 + ny * 5 }, { hx + dx * 4 + nx * 3, hy + dy * 4 + ny * 3 } }), iron)
        paint(g, limb({}, chx + 3, chy - 1, (chx + 3 + hx) / 2, (chy + hy) / 2 + 2, 2.8, 2.2), hide)
        paint(g, limb({}, (chx + 3 + hx) / 2, (chy + hy) / 2 + 2, hx, hy, 2.2, 2.0), hide)
        paint(g, limb({}, chx + 2, chy - 2, chx + 4, chy - 1, 2.8, 2.4), leather)
        set(g, chx + 3, chy - 4, "w")
    end
    local function idle(g, i)
        local bob = ({ 0, 0, 1, 1 })[i + 1]
        draw(g, { bob = bob, far1 = -0.5, far2 = 0.1, near1 = 0.55, near2 = -0.1, handx = 10, handy = 4 - bob,
            blade = 0.5 })
    end
    local function walk(g, i)
        local t = i / 6 * 2 * math.pi
        local function stride(phase)
            local thigh = math.sin(phase) * 0.7
            return thigh, thigh - math.max(0, math.cos(phase)) * 0.9
        end
        local n1, n2 = stride(t)
        local f1, f2 = stride(t + math.pi)
        draw(g, { bob = (i % 3 == 0) and 1 or 0, lean = 2, near1 = n1, near2 = n2, far1 = f1, far2 = f2,
            handx = 9, handy = 3 + math.sin(t) * 1.5, blade = 0.6 + math.sin(t) * 0.15 })
    end
    local poses = {
        { lean = -2, handx = 1, handy = -4, blade = -0.6 },
        { lean = -3, handx = -2, handy = -9, blade = -1.0 },
        { lean = 3, handx = 9, handy = -5, blade = 0.8, headx = 1 },
        { lean = 5, handx = 11, handy = 5, blade = 1.9, headx = 2 },
        { lean = 2, handx = 10, handy = 6, blade = 1.4 },
    }
    local function attack(g, i)
        local p = poses[i + 1]
        p.near1, p.near2, p.far1, p.far2 = 0.7, 0.0, -0.6, -0.1
        draw(g, p)
    end
    local function hurt(g, i)
        draw(g, { bob = 1, lean = -4 - i, headx = -2, near1 = 0.8, near2 = 0.1, far1 = -0.2, far2 = -0.8,
            handx = 8, handy = 5, blade = 2.3, shieldx = -9 })
    end
    sheet("enemy", palette, { { "idle", 4, idle }, { "walk", 6, walk }, { "attack", 5, attack },
        { "hurt", 2, hurt } })
end

-- ---------------------------------------------------------------------------
-- Building: a tavern, 208x176, standing on the bottom row, door near the middle.
-- ---------------------------------------------------------------------------
local function build_building()
    local ink = rgb(12, 10, 20)
    local s1, s2, s3, s4 = rgb(32, 36, 56), rgb(56, 64, 88), rgb(84, 96, 118), rgb(124, 138, 152)
    local p1, p2 = rgb(88, 78, 94), rgb(130, 116, 116)
    local w1, w2, w3 = rgb(40, 24, 32), rgb(78, 48, 40), rgb(124, 84, 52)
    local r2, r3 = rgb(96, 40, 54), rgb(146, 66, 62)
    local lamp, glow = rgb(255, 216, 120), rgb(206, 122, 52)
    local leaf = rgb(46, 90, 64)
    local spr, img = canvas(208, 176)
    local put = painter(img, 208, 176, false)

    local function rect(x, y, w, h, c) for yy = y, y + h - 1 do for xx = x, x + w - 1 do put(xx, yy, c) end end end
    local function box(x, y, w, h, fill, light, dark)
        rect(x, y, w, h, fill)
        rect(x, y, w, 1, light); rect(x, y, 1, h, light)
        rect(x, y + h - 1, w, 1, dark); rect(x + w - 1, y, 1, h, dark)
    end
    -- Ashlar wall: staggered blocks of varied width, each bevelled, a few weathered.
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
                    local fill = shade == 0 and s1 or s2
                    box(left, y, right - left, bh - 1, fill, shade == 0 and s2 or s3, s1)
                    if shade == 3 then put(left + 2, y + 2, s4); put(left + 3, y + 2, s3) end
                    if shade == 1 then put(right - 3, y + 3, s1); put(right - 4, y + 4, s1) end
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
                if yy < y + 3 or xx > x + w - 3 or hash(xx, yy) % 29 == 0 then put(xx, yy, p1) end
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
    -- Leaded window with a frame, sill and open shutters.
    local function window(x, y, w, h, lit, shutters)
        box(x - 2, y - 3, w + 4, h + 5, w2, w3, w1)
        rect(x, y, w, h, lit and glow or ink)
        for yy = 0, h - 1 do
            for xx = 0, w - 1 do
                if lit and yy + xx < h * 0.8 then put(x + xx, y + yy, lamp) end
                if (xx + yy) % 5 == 0 or (xx - yy) % 5 == 0 then put(x + xx, y + yy, lit and w3 or s2) end
            end
        end
        rect(x + w // 2 - 1, y, 2, h, w2)
        box(x - 4, y + h + 2, w + 8, 3, s3, s4, s1)
        if shutters then
            for _, sx in ipairs({ x - 10, x + w + 3 }) do
                box(sx, y - 2, 7, h + 3, r2, r3, ink)
                for yy = y, y + h - 2, 3 do rect(sx + 1, yy, 5, 1, ink) end
            end
        end
    end
    -- Roof of overlapping scalloped shingles between two sloping edges.
    local function shingles(cx, top, bottom, half_top, half_bottom)
        for y = top, bottom do
            local t = (y - top) / (bottom - top)
            local half = math.floor(half_top + (half_bottom - half_top) * t)
            local row = (y - top) // 6
            for dx = -half, half do
                local u = (dx + 512 + (row % 2) * 4) % 8
                local v = (y - top) % 6
                local lit = true -- one plane: the whole roof faces the viewer
                local c = lit and r2 or w1
                if v <= 1 then c = lit and r3 or r2 end
                if hash((dx + 512) // 8, row) % 7 == 0 then c = (v <= 1) and r2 or w1 end
                if (v >= 4 and (u == 0 or u == 7)) or (v == 5) or u == 0 then c = ink end
                put(cx + dx, y, c)
            end
            for e = 0, 3 do
                put(cx - half - e, y, e == 3 and ink or w3)
                put(cx + half + e, y, e == 3 and ink or w3)
            end
        end
        rect(cx - half_top, top, half_top * 2 + 1, 2, w1)
        rect(cx - half_bottom, bottom - 1, half_bottom * 2 + 1, 2, w1)
        rect(cx - half_bottom - 4, bottom + 1, half_bottom * 2 + 9, 2, w3)
        rect(cx - half_bottom - 4, bottom + 3, half_bottom * 2 + 9, 2, w1)
    end

    -- chimney (behind the roof)
    stonework(150, 12, 18, 60)
    box(147, 8, 24, 6, s3, s4, s1)
    rect(153, 3, 5, 5, w2); rect(161, 4, 5, 4, w2)

    -- main roof
    shingles(104, 18, 70, 46, 94)
    rect(56, 15, 97, 3, w3); rect(56, 18, 97, 2, w1)
    for x = 58, 150, 12 do rect(x, 12, 3, 3, w3) end

    -- upper floor, jettied out over the stone ground floor
    plaster(18, 74, 172, 36)
    timber(14, 72, 180, 5)
    timber(14, 108, 180, 7)
    for _, x in ipairs({ 18, 54, 82, 120, 148, 184 }) do timber(x, 76, 6, 33) end
    brace(26, 106, 48, 78); brace(179, 106, 157, 78)
    window(62, 83, 14, 18, true, false)
    window(97, 83, 14, 18, true, false)
    window(132, 83, 14, 18, true, false)
    -- corbels under the jetty
    for _, x in ipairs({ 22, 54, 147, 179 }) do
        for i = 0, 6 do rect(x + i // 2, 115 + i, 8 - i, 1, i == 0 and w3 or w2) end
    end

    -- ground floor
    stonework(26, 115, 156, 55)
    box(22, 168, 164, 8, s2, s3, ink)
    for x = 30, 176, 22 do rect(x, 169, 1, 7, ink) end
    -- corner quoins
    for y = 116, 160, 11 do
        box(24, y, 12, 10, s3, s4, s1); box(172, y, 12, 10, s3, s4, s1)
    end

    -- arched door with voussoirs, planks and iron hinges
    local cx, spring = 104, 142
    for y = 118, 170 do
        for x = cx - 22, cx + 22 do
            local dx, dy = x - cx, math.max(0, spring - y)
            local d = math.sqrt(dx * dx + dy * dy)
            if d <= 21 and d > 15 then
                local a = (dy > 0) and math.floor(math.atan(dy, dx) * 4.2) or (y // 8)
                local seam = (dy > 0) and (math.atan(dy, dx) * 4.2) % 1 < 0.16 or y % 8 == 0
                put(x, y, seam and ink or ((a % 2 == 0) and s4 or s3))
            elseif d <= 15 then
                local c = (dx % 6 == 0) and w1 or (dx < 0 and w3 or w2)
                if d > 13 then c = w1 end
                put(x, y, c)
            end
        end
    end
    for _, y in ipairs({ 144, 160 }) do
        rect(cx - 14, y, 20, 2, ink)
        for x = cx - 12, cx + 4, 5 do put(x, y, s4) end
    end
    box(cx + 6, 151, 4, 6, s1, s3, ink); put(cx + 7, 154, lamp)
    box(cx - 22, 170, 44, 3, s3, s4, s1); box(cx - 26, 173, 52, 3, s2, s3, ink)

    window(44, 134, 18, 18, true, false)
    window(147, 134, 18, 18, true, false)

    -- hanging tankard sign on a wrought bracket
    rect(127, 116, 20, 2, ink); rect(129, 118, 1, 4, ink); rect(143, 118, 1, 4, ink)
    box(126, 122, 21, 17, w1, w3, ink)
    box(131, 126, 9, 10, s3, s4, s1); rect(140, 128, 3, 1, s4); rect(142, 128, 1, 6, s4); rect(140, 133, 3, 1, s4)
    rect(130, 125, 11, 2, p2); rect(132, 124, 3, 1, p2)

    -- wall lantern
    rect(72, 128, 6, 1, ink)
    box(73, 130, 7, 10, glow, w1, w1); rect(75, 132, 3, 6, lamp)

    -- dormer window on the roof
    for i = 0, 15 do
        rect(104 - i - 2, 32 + i, i * 2 + 5, 1, i % 5 == 4 and ink or r2)
        put(104 - i - 3, 32 + i, w3); put(104 - i - 2, 32 + i, w3); put(104 + i + 2, 32 + i, w2); put(104 + i + 3, 32 + i, ink)
    end
    plaster(92, 48, 25, 16)
    timber(90, 47, 29, 3); timber(90, 48, 3, 18); timber(116, 48, 3, 18); timber(88, 64, 33, 3)
    window(99, 53, 11, 9, true, false)

    -- barrel by the door
    for y = 152, 175 do
        local half = 8 + math.floor(math.sin((y - 152) / 23 * math.pi) * 2.5)
        for dx = -half, half do
            local c = (dx < -3) and w3 or ((dx > 4) and w1 or w2)
            if dx % 4 == 0 then c = w1 end
            if y == 156 or y == 170 then c = (dx < 0) and s4 or s2 end
            put(12 + dx, y, c)
        end
    end
    rect(5, 151, 15, 1, w3)

    -- ivy climbing the right corner, in clumps
    for i = 0, 150 do
        local y = 170 - (i * 7) % 76
        local x = 182 - hash(i, 5) % math.max(2, 16 - (170 - y) // 6)
        put(x, y, leaf); put(x + 1, y, leaf); put(x, y + 1, leaf)
        if i % 3 == 0 then put(x - 1, y, s4) end
        if i % 4 == 0 then put(x + 1, y + 1, ink) end
    end
    -- flower box under the upper window
    box(94, 105, 20, 4, w2, w3, w1)
    for x = 95, 112, 2 do put(x, 104, leaf); put(x + 1, 103 + x % 3, leaf); if x % 3 == 0 then put(x, 103, r3) end end
    export(spr, "building")
end

-- ---------------------------------------------------------------------------
-- Ground: 16x16 tiles in one row. 0-3 are surface variants; 4,5 over 6,7 form a 32x32 block of
-- rubble stone that tiles in both directions.
-- ---------------------------------------------------------------------------
local function build_ground()
    local ink = rgb(8, 10, 20)
    local s1, s2, s3, s4, s5 = rgb(18, 24, 40), rgb(32, 42, 62), rgb(52, 66, 88), rgb(80, 98, 118),
        rgb(124, 146, 158)
    local d1 = rgb(30, 22, 30)
    local m1, m2, m3 = rgb(24, 56, 50), rgb(44, 92, 60), rgb(98, 142, 76)
    local spr, img = canvas(128, 16)
    local put = painter(img, 128, 16, false)

    -- 32x32 rubble: each pixel belongs to its nearest stone centre (wrapping), shaded by direction.
    local stones = { { 4, 4 }, { 15, 3 }, { 26, 6 }, { 9, 12 }, { 21, 14 }, { 31, 17 }, { 3, 21 }, { 14, 22 },
        { 25, 25 }, { 7, 29 }, { 18, 31 }, { 30, 30 } }
    local function rubble(x, y)
        local best, second, bx, by, id = 1e9, 1e9, 0, 0, 0
        for n, s in ipairs(stones) do
            local dx, dy = (x - s[1] + 16) % 32 - 16, (y - s[2] + 16) % 32 - 16
            local d = math.sqrt(dx * dx + dy * dy * 1.3)
            if d < best then second, best, bx, by, id = best, d, dx, dy, n
            elseif d < second then second = d end
        end
        if second - best < 0.9 then return ink end
        if second - best < 1.8 then return (by + bx * 0.5 < 0) and s3 or d1 end
        local light = -0.55 * bx - 0.83 * by
        local tone = id % 3 == 0 and 0 or 1
        if light > 2.6 then return tone == 1 and s4 or s3 end
        if light > -0.5 then
            if hash(x, y) % 19 == 0 then return s4 end
            return tone == 1 and s3 or s2
        end
        return (hash(x, y) % 11 == 0) and s1 or s2
    end
    for q = 0, 3 do
        for y = 0, 15 do
            for x = 0, 15 do put((4 + q) * 16 + x, y, rubble(x + (q % 2) * 16, y + (q // 2) * 16)) end
        end
    end

    -- Surface: worn flagstones with grass and moss spilling over the lip.
    for v = 0, 3 do
        local ox = v * 16
        local seam = ({ 11, 6, 13, 3 })[v + 1]
        for y = 0, 15 do
            for x = 0, 15 do
                local c
                if y == 0 then c = nil
                elseif y == 1 then c = s5
                elseif y == 2 then c = (x == seam) and s2 or s5
                elseif y < 8 then
                    c = (hash(x + v * 16, y) % 13 == 0) and s3 or s4
                    if y == 7 then c = s3 end
                    if x == seam then c = ink elseif x == (seam + 1) % 16 then c = s5 end
                elseif y == 8 then c = s2
                elseif y == 9 then c = ink
                else c = rubble(x + v * 7, y) end
                put(ox + x, y, c)
            end
        end
        -- grass tufts and moss; edges stay low so variants join cleanly
        for x = 1, 14 do
            local n = hash(x, v * 31)
            if (v == 1 or v == 3) and n % 3 ~= 0 then
                put(ox + x, 1, m3); put(ox + x, 0, n % 2 == 0 and m3 or nil)
                for y = 2, 2 + n % 4 do put(ox + x, y, y < 4 and m2 or m1) end
            elseif n % 7 == 0 then
                put(ox + x, 0, m2); put(ox + x, 1, m3); put(ox + x, 2, m2)
            end
        end
        if v == 2 then for i = 0, 5 do put(ox + 3 + i // 2, 3 + i, ink) end end
    end
    export(spr, "ground")
end

-- ---------------------------------------------------------------------------
-- Background layers. All wrap horizontally at 384 pixels.
-- ---------------------------------------------------------------------------
local BW = 384
local TAU = 2 * math.pi / BW

local function build_sky()
    local ramp = { rgb(5, 7, 22), rgb(8, 12, 32), rgb(12, 18, 44), rgb(17, 26, 58), rgb(24, 36, 72),
        rgb(32, 48, 86), rgb(42, 62, 100) }
    local star1, star2, star3 = rgb(84, 104, 150), rgb(150, 170, 208), rgb(238, 244, 255)
    local moon1, moon2, moon3 = rgb(156, 168, 190), rgb(206, 214, 220), rgb(242, 242, 232)
    local spr, img = canvas(BW, 216)
    local put = painter(img, BW, 216, true)
    for y = 0, 215 do
        for x = 0, BW - 1 do
            local level = math.min(1, y / 170) * (#ramp - 1)
            local low = math.floor(level)
            put(x, y, ramp[math.min(#ramp, low + (dither(x, y, level - low) and 2 or 1))])
        end
    end
    for i = 0, 210 do
        local x, y = hash(i, 17) % BW, hash(i, 91) % 120
        local kind = hash(i, 3) % 12
        put(x, y, kind < 7 and star1 or (kind < 11 and star2 or star3))
        if kind == 11 then
            put(x - 1, y, star1); put(x + 1, y, star1); put(x, y - 1, star1); put(x, y + 1, star1)
        end
    end
    local mx, my, r = 302, 42, 17
    for dy = -30, 30 do
        for dx = -30, 30 do
            local d = math.sqrt(dx * dx + dy * dy)
            if d <= r then
                local c = moon3
                if (dx + dy) > r * 0.55 then c = moon2 end
                if (dx + dy) > r * 1.05 then c = moon1 end
                for _, crater in ipairs({ { -6, 3, 4 }, { 4, -6, 3 }, { 6, 6, 2 }, { -3, -7, 1.5 }, { 1, 9, 2 } }) do
                    local cd = math.sqrt((dx - crater[1]) ^ 2 + (dy - crater[2]) ^ 2)
                    if cd <= crater[3] then c = (dx - crater[1] + dy - crater[2] < 0) and moon1 or moon2 end
                end
                put(mx + dx, my + dy, c)
            elseif d <= r + 3 and dither(dx + 64, dy + 64, 0.5) then put(mx + dx, my + dy, ramp[7])
            elseif d <= r + 10 and dither(dx + 64, dy + 64, 0.25) then put(mx + dx, my + dy, ramp[6]) end
        end
    end
    export(spr, "sky")
end

local function build_clouds()
    local c1, c2, c3, c4 = rgb(20, 28, 60), rgb(32, 44, 80), rgb(54, 70, 108), rgb(94, 112, 148)
    local spr, img = canvas(BW, 96)
    local put = painter(img, BW, 96, true)
    -- A bank is a cluster of discs: lit crown, flat dark belly.
    local function bank(cx, base, parts)
        local mask = {}
        for _, p in ipairs(parts) do
            for dy = -p[3], p[3] do
                for dx = -p[3], p[3] do
                    if dx * dx + dy * dy <= p[3] * p[3] and p[2] + dy <= 0 then
                        mask[(p[2] + dy + 64) * 1024 + p[1] + dx + 512] = true
                    end
                end
            end
        end
        for k in pairs(mask) do
            local x, y = k % 1024 - 512, k // 1024 - 64
            local function has(dx, dy) return mask[(y + dy + 64) * 1024 + x + dx + 512] end
            local c = c2
            if not has(0, -2) or not has(-2, -1) then c = c3 end
            if not has(0, -1) and x < 8 then c = c4 end
            if y > -4 then c = dither(x + 512, y + 64, (y + 4) / 4) and c1 or c2 end
            put(cx + x, base + y, c)
        end
        for i = -40, 40 do
            if hash(i + 64, base) % 3 ~= 0 then put(cx + i, base + 2, c1) end
            if math.abs(i) < 26 and hash(i + 64, base + 1) % 2 == 0 then put(cx + i + 9, base + 5, c1) end
        end
    end
    bank(56, 40, { { -30, 0, 8 }, { -16, -4, 13 }, { 3, -8, 17 }, { 21, -2, 11 }, { 33, 0, 7 } })
    bank(168, 66, { { -22, 0, 6 }, { -8, -3, 10 }, { 9, -1, 8 }, { 22, 0, 5 } })
    bank(300, 52, { { -36, 0, 7 }, { -20, -3, 11 }, { -2, -2, 9 }, { 14, -7, 14 }, { 32, 0, 9 } })
    export(spr, "clouds")
end

-- Distant range: faceted rock with snow, lit from the left.
local function build_peaks()
    local rock1, rock2, rock3 = rgb(18, 30, 60), rgb(28, 46, 82), rgb(40, 64, 104)
    local snow1, snow2, snow3, snow4 = rgb(56, 90, 136), rgb(86, 128, 172), rgb(132, 174, 208), rgb(198, 224, 240)
    local haze = rgb(36, 56, 90)
    local spr, img = canvas(BW, 128)
    local put = painter(img, BW, 128, true)
    local function mountain(px, py, slope)
        for dx = -110, 110 do
            local jag = math.sin(dx * 0.31 + px) * 2.2 + math.sin(dx * 0.13) * 3 + hash(dx + 200, px) % 3
            local top = math.floor(py + math.abs(dx) * slope + (math.abs(dx) > 2 and jag or 0))
            for y = top, 127 do
                local depth = y - py
                -- the main ridge wanders down from the summit and splits light from shadow
                local ridge = math.floor(math.sin(depth * 0.19 + px) * 5 + math.sin(depth * 0.07) * 7)
                local lit = dx < ridge
                local gully = (dx * (lit and 2 or -2) + y * 1 + math.floor(math.sin(y * 0.2 + dx * 0.05) * 3)) % 17
                local snowline = 26 + (hash((dx + 200) // 3, px) % 9) + (gully < 5 and 14 or 0)
                local c
                if depth < snowline then
                    c = lit and snow3 or snow1
                    if gully < 3 then c = lit and snow2 or rock3 end
                    if lit and (y - top < 3) then c = snow4 end
                else
                    c = lit and rock3 or rock2
                    if gully < 4 then c = lit and rock2 or rock1 end
                    if gully == 4 and lit and depth < 56 then c = snow1 end
                end
                if y > 82 and dither(dx + 512, y, math.min(1, (y - 82) / 22)) then c = haze end
                put(px + dx, y, c)
            end
        end
    end
    mountain(40, 34, 0.78)
    mountain(318, 40, 0.66)
    mountain(128, 10, 0.9)
    mountain(232, 28, 0.84)
    export(spr, "peaks")
end

-- Middle distance: a wooded ridge with a ruined castle.
local function build_ridge()
    local body, dark, rim = rgb(17, 32, 56), rgb(12, 24, 44), rgb(40, 70, 100)
    local window = rgb(230, 180, 90)
    local spr, img = canvas(BW, 96)
    local put = painter(img, BW, 96, true)
    local function height(x) return math.floor(48 + math.sin(x * TAU * 2) * 11 + math.sin(x * TAU * 5 + 1) * 5) end
    local function tower(x, w, top, spire)
        for y = top, height(x) + 8 do
            for dx = 0, w - 1 do put(x + dx, y, dx == 0 and rim or (dx > w - 4 and dark or body)) end
        end
        if spire then
            for i = 0, w do
                local half = i / 2 + 0.5
                for dx = math.floor(-half), math.ceil(half) - 1 do
                    put(x + w // 2 + dx, top - w - 1 + i, dx < -half + 2 and rim or dark)
                end
            end
        else
            for dx = 0, w - 1 do
                if dx % 4 < 2 then for y = top - 3, top - 1 do put(x + dx, y, dx == 0 and rim or body) end end
            end
        end
        put(x + w // 2, top + 6, window); put(x + w // 2, top + 7, window)
    end
    tower(236, 12, 16, true)
    tower(250, 30, 30, false)
    tower(282, 10, 22, false)
    tower(222, 14, 34, false)
    for x = 0, BW - 1 do
        local h = height(x)
        local tree = math.floor(math.abs((x % 9) - 4) * 1.6) + hash(x // 9, 4) % 4
        for y = h + tree - 8, 95 do
            local c = body
            if y > h + 14 then c = dark end
            if y < h + tree - 6 and x % 9 < 4 then c = rim end
            put(x, y, c)
        end
    end
    export(spr, "ridge")
end

-- Near forest: individual pines with branch tiers, and low mist.
local function build_woods()
    local p1, p2, p3, p4 = rgb(6, 16, 26), rgb(10, 30, 36), rgb(18, 48, 50), rgb(38, 78, 70)
    local trunk = rgb(24, 18, 28)
    local m1, m2 = rgb(42, 74, 112), rgb(80, 120, 158)
    local spr, img = canvas(BW, 112)
    local put = painter(img, BW, 112, true)
    local function pine(cx, top, half, front)
        for y = top, 111 do
            local row = y - top
            local tier = row % 9
            local w = math.min(half, row * 0.26 + tier * 0.9 - 1)
            for dx = -math.floor(math.max(0, w)), math.floor(math.max(0, w)) do
                local ragged = math.abs(dx) > w - 2 and hash(cx + dx + 99, y) % 3 == 0
                if not ragged then
                    local c = front and p2 or p1
                    if dx < -w * 0.25 and tier > 4 then c = front and p3 or p2 end
                    if front and dx < -w * 0.45 and tier >= 7 and (dx + y) % 3 ~= 0 then c = p4 end
                    if tier < 2 and row > 9 then c = p1 end
                    put(cx + dx, y, c)
                end
            end
        end
        put(cx, top - 1, front and p4 or p2); put(cx, top - 2, front and p3 or p1)
    end
    for i = 0, 39 do pine(i * 10 + hash(i, 1) % 6, 34 + hash(i, 2) % 22, 9, false) end
    for y = 88, 111 do for x = 0, BW - 1 do put(x, y, p1) end end
    for _, c in ipairs({ { 14, 22 }, { 34, 40 }, { 62, 12 }, { 96, 46 }, { 196, 30 }, { 214, 50 }, { 238, 18 },
        { 266, 44 }, { 330, 26 }, { 352, 8 }, { 372, 38 } }) do
        pine(c[1], c[2], 14, true)
        for y = 100, 111 do put(c[1], y, trunk); put(c[1] + 1, y, trunk) end
    end
    for y = 80, 102 do
        for x = 0, BW - 1 do
            local wave = math.sin(x * TAU * 5 + y * 0.9) + math.sin(x * TAU * 11 - y * 0.55)
            local strength = 1 - math.abs(y - 92) / 12
            if strength * 1.5 + wave * 0.4 > 1.15 and dither(x, y, math.min(1, strength + 0.1)) then
                put(x, y, (wave > 0.9 and y % 3 == 0) and m2 or m1)
            end
        end
    end
    export(spr, "woods")
end

-- Foreground silhouettes that pass in front of the actors' feet.
local function build_front()
    local a, b = rgb(5, 9, 18), rgb(14, 32, 36)
    local spr, img = canvas(BW, 24)
    local put = painter(img, BW, 24, true)
    for _, clump in ipairs({ 18, 112, 131, 244, 340 }) do
        for i = 0, 13 do
            local base = clump + i * 2 - 13
            local len = 6 + hash(i, clump) % 12
            local bend = (i - 6) * 0.07
            for s = 0, len do put(base + bend * s * s * 0.18, 23 - s, i % 3 == 0 and b or a) end
        end
        for y = 19, 23 do for dx = -14, 14 do if dx * dx / 196 + (23 - y) ^ 2 / 20 <= 1 then put(clump + dx, y, a) end end end
    end
    export(spr, "front")
end

-- ---------------------------------------------------------------------------
-- Animated object: an iron brazier on a carved pedestal, 32x56, 8 frames.
-- ---------------------------------------------------------------------------
local function build_brazier()
    local ink = rgb(12, 10, 20)
    local s1, s2, s3 = rgb(40, 48, 70), rgb(70, 82, 106), rgb(118, 132, 150)
    local i1, i2 = rgb(30, 26, 38), rgb(92, 84, 96)
    local f1, f2, f3, f4, f5 = rgb(120, 28, 36), rgb(196, 58, 28), rgb(244, 128, 30), rgb(255, 206, 66),
        rgb(255, 246, 200)
    local spr, img = canvas(32 * 8, 56)
    local put = painter(img, 32 * 8, 56, false)
    for f = 0, 7 do
        local ox, t = f * 32, f / 8 * 2 * math.pi
        local function rect(x, y, w, h, c) for yy = y, y + h - 1 do for xx = x, x + w - 1 do put(ox + xx, yy, c) end end end
        -- pedestal
        rect(7, 52, 18, 4, s2); rect(7, 52, 18, 1, s3); rect(7, 55, 18, 1, ink)
        rect(11, 38, 10, 14, s2); rect(11, 38, 2, 14, s3); rect(18, 38, 3, 14, s1)
        rect(14, 42, 4, 6, s1); rect(15, 43, 2, 4, ink)
        rect(9, 35, 14, 3, s3); rect(9, 37, 14, 1, s1)
        -- bowl
        for y = 27, 34 do
            local half = 12 - math.floor((y - 27) ^ 2 / 7)
            for x = 16 - half, 15 + half do
                put(ox + x, y, (y == 27 or x < 16 - half + 2) and i2 or i1)
            end
        end
        for x = 6, 25, 5 do put(ox + x, 29, f3); put(ox + x, 30, f1) end
        -- flames: three tongues that lick upward and wander
        for y = 3, 26 do
            for x = 2, 29 do
                local heat = 0
                for _, tongue in ipairs({ { 16, 22, 7.5, 0 }, { 11, 14, 4.5, 2.1 }, { 21, 16, 4.5, 4.2 } }) do
                    local tall = tongue[2] + math.sin(t + tongue[4]) * 2.5
                    local u = (26 - y) / tall
                    if u >= 0 and u < 1 then
                        local centre = tongue[1] + math.sin(u * 5 - t + tongue[4]) * u * 3.5
                        local width = tongue[3] * (1 - u) ^ 0.7 * (0.75 + 0.35 * math.sin(math.min(1, u * 3) * 1.6))
                        local d = 1 - math.abs(x + 0.5 - centre) / math.max(0.4, width)
                        if d > 0 then heat = math.max(heat, d * (1.15 - u * 0.75)) end
                    end
                end
                if heat > 0.05 then
                    local c = heat > 0.9 and f5 or (heat > 0.68 and f4 or (heat > 0.42 and f3 or (heat > 0.2 and f2 or f1)))
                    put(ox + x, y, c)
                end
            end
        end
        -- rising sparks
        for s = 0, 2 do
            local rise = (f + s * 3) % 8
            put(ox + 10 + s * 6 + math.floor(math.sin(rise + s) * 2), 14 - rise * 2 + s, rise < 5 and f4 or f2)
        end
    end
    export(spr, "brazier")
end

build_hero()
build_enemy()
build_building()
build_ground()
build_sky()
build_clouds()
build_peaks()
build_ridge()
build_woods()
build_front()
build_brazier()
