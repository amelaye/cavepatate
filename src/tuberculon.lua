-- Tuberculon (Mobs Redo, sinon rien) : ver géant de patate et de racines, d'après la planche
-- de l'utilisatrice (« Giant Subterranean Tuber Beast »), revue pour un air de gentil géant.
-- * Il traverse les blocs sans les casser, comme un ver des sables : il rôde dans la roche
--   sous la cave, en sort près des joueurs, rampe sur le sol et replonge.
-- * La cave tremble quand il passe près d'un joueur (secousses de la caméra, poussière).
-- * Pacifique tant qu'on ne l'attaque pas. Frappé, il se fâche : il poursuit son agresseur à
--   travers la roche et le mord, puis se calme.
-- Une tête (l'entité Mobs Redo, qui porte la vie et le butin) suivie de 7 à 10 anneaux (de
-- simples entités qui suivent sa trace et lui renvoient les coups). Rien n'est sauvegardé :
-- il apparaît près des joueurs dans les caves et s'en va quand ils sont loin.
-- Modèles et textures : .claude/models_src/gen_tuberculon.py.

local S = cavepatate.S
local util = cavepatate.util
local cave = cavepatate.cave
local name = util.name

local mobs = rawget(_G, "mobs")
if not (mobs and mobs.register_mob) then
	return
end

local HEAD = name("tuberculon")
local RING = name("tuberculon_ring")
local POTATO = util.item_exists("farming:potato") and "farming:potato" or nil

-- Géométrie (gen_tuberculon.py : GROUND, SPACING_HEAD, SPACING, ring_scale)
local LIFT = 2.0                          -- centre du corps au-dessus du sol
local GAP_HEAD, GAP = 3.5, 3.0            -- tête -> 1er anneau, entre deux anneaux
local TAPER = { 0.45, 0.6, 0.75, 0.88 }   -- les quatre derniers anneaux, depuis la queue
local RINGS_MIN, RINGS_MAX = 7, 10
-- Animations (ANIMS de gen_tuberculon.py) : l'anneau n joue walk(n mod 4), une onde le long du corps
local RING_WALK, RING_DIE = 50, { x = 170, y = 190 }

-- Comportement
local SPEED, CRAWL_SPEED, ANGRY_SPEED = 3.5, 3.0, 5.0   -- nœuds/s
local TURN, ANGRY_TURN = 1.6, 3.0         -- virage maximal (rad/s)
local WIGGLE = 0.35                       -- ondulation de la tête quand il rampe (rad)
local DEPTH = 7                           -- profondeur où il rôde, sous le sol de la cave
local NEAR = 48                           -- il vient vers les joueurs à cette distance
local LEAVE_RANGE, LEAVE_AFTER = 96, 30   -- seul depuis 30 s à 96 nœuds : il s'en va
local BITE_RANGE, BITE_DAMAGE, BITE_EVERY = 3.5, 4, 2.5
local RECOIL = 1.5                        -- après une morsure, il recule avant de revenir
local ANGER_TIME, ANGER_RANGE = 20, 32    -- chaque coup relance sa colère ; il lâche qui s'éloigne
local PASS_BY = { 0.45, 0.7 }             -- il rampe en passant à côté du joueur (angle, rad)
local TICK = 0.25                         -- décisions et effets
local TRAIL_STEP = 0.5                    -- pas de la trace suivie par les anneaux

-- Secousses
local SHAKE = core.settings:get_bool("cavepatate_tuberculon_shake", true)
local SHAKE_RANGE = 24
local SHAKE_MAX = 1.6                     -- décalage de la caméra (en 1/10 de nœud) tout près
local SHAKE_EVERY = 0.1

-- Apparition
local INTERVAL = tonumber(core.settings:get("cavepatate_tuberculon_interval")) or 300
local SPAWN_CHECK = 20
local SPAWN_APART = 160                   -- un seul Tuberculon dans ce rayon (une cave)

local RUMBLE = "default_gravel_dug"
local DUST = util.tex("tuberstone_rubble")

-- Logique pure -----------------------------------------------------------------------------

local tub = {}
cavepatate.tuberculon = tub

--- Taille de l'anneau n sur total : les quatre derniers s'affinent vers la queue.
function tub.ring_scale(n, total)
	local from_tail = total - n + 1
	return TAPER[from_tail] or 1.0
end

--- Distance de chaque anneau derrière le centre de la tête, le long de sa trace.
function tub.ring_offsets(total)
	local out, prev = {}, 1.0
	for n = 1, total do
		local s = tub.ring_scale(n, total)
		out[n] = n == 1 and GAP_HEAD or out[n - 1] + GAP * (prev + s) / 2
		prev = s
	end
	return out
end

--- Tourne le vecteur unitaire dir vers want d'au plus max_angle radians.
function tub.steer(dir, want, max_angle)
	local dot = math.max(-1, math.min(1, vector.dot(dir, want)))
	local angle = math.acos(dot)
	if angle <= max_angle then
		return want
	end
	local perp = vector.subtract(want, vector.multiply(dir, dot))
	if vector.length(perp) < 1e-6 then                  -- demi-tour : par le côté
		perp = vector.new(-dir.z, 0, dir.x)
		if vector.length(perp) < 1e-6 then
			perp = vector.new(1, 0, 0)
		end
	end
	perp = vector.normalize(perp)
	return vector.normalize(vector.add(vector.multiply(dir, math.cos(max_angle)),
		vector.multiply(perp, math.sin(max_angle))))
end

--- Point à la distance d derrière head le long de la trace (la plus récente en premier) ;
--- au-delà de la trace, on prolonge son dernier segment.
function tub.trail_point(head, trail, d)
	local prev = head
	for i = 1, #trail do
		local p = trail[i]
		local len = vector.distance(prev, p)
		if len >= d and len > 0 then
			return vector.add(prev, vector.multiply(vector.subtract(p, prev), d / len))
		end
		d = d - len
		prev = p
	end
	local before = trail[#trail - 1] or head
	local dir = vector.direction(before, prev)
	return vector.add(prev, vector.multiply(dir, d))
end

--- Force des secousses (décalage de la caméra) à la distance dist du ver.
function tub.shake_amount(dist)
	if dist >= SHAKE_RANGE then
		return 0
	end
	return SHAKE_MAX * (1 - dist / SHAKE_RANGE) ^ 1.5
end

-- Monde ------------------------------------------------------------------------------------

local function node_at(pos)
	return core.get_node_or_nil(vector.round(pos))
end

--- Plein (ou pas encore chargé) ?
local function solid(pos)
	local node = node_at(pos)
	if not node then
		return true
	end
	local def = core.registered_nodes[node.name]
	return not def or def.walkable ~= false
end

--- Surface du sol dans la colonne de pos : au-dessus si pos est dans la roche, au-dessous
--- sinon (à 10 nœuds au plus). nil si rien.
local function surface(pos)
	local p = vector.round(pos)
	if solid(p) then
		for dy = 1, 10 do
			if not solid(vector.offset(p, 0, dy, 0)) then
				return p.y + dy - 0.5
			end
		end
		return nil
	end
	for dy = 1, 10 do
		if solid(vector.offset(p, 0, -dy, 0)) then
			return p.y - dy + 0.5
		end
	end
	return nil
end

--- Un point du sol de la cave (assez haut de plafond) entre rmin et rmax de center.
local function floor_near(center, rmin, rmax)
	for _ = 1, 8 do
		local a = math.random() * 2 * math.pi
		local r = rmin + math.random() * (rmax - rmin)
		local x, z = math.floor(center.x + r * math.cos(a) + 0.5), math.floor(center.z + r * math.sin(a) + 0.5)
		for y = math.floor(center.y + 8), math.floor(center.y - 12), -1 do
			local p = { x = x, y = y, z = z }
			local node = core.get_node_or_nil(p)
			if not node then
				break
			end
			if solid(p) and not solid(vector.offset(p, 0, 1, 0)) and not solid(vector.offset(p, 0, 3, 0))
			and not solid(vector.offset(p, 0, 4, 0)) then
				return vector.new(x, y + 0.5, z)
			end
		end
	end
	return nil
end

local function nearest_player(pos, range)
	local best, best_d = nil, range
	for _, player in ipairs(core.get_connected_players()) do
		local d = vector.distance(pos, player:get_pos())
		if d < best_d then
			best, best_d = player, d
		end
	end
	return best, best_d
end

local function debris(pos, node_name, amount, spread)
	if not node_name or node_name == "air" or not core.registered_nodes[node_name] then
		return
	end
	core.add_particlespawner({
		amount = amount,
		time = 0.3,
		minpos = vector.offset(pos, -spread, -0.5, -spread),
		maxpos = vector.offset(pos, spread, 0.5, spread),
		minvel = { x = -2, y = 1.5, z = -2 },
		maxvel = { x = 2, y = 4.5, z = 2 },
		minacc = { x = 0, y = -9, z = 0 },
		maxacc = { x = 0, y = -9, z = 0 },
		minexptime = 0.6,
		maxexptime = 1.4,
		minsize = 1,
		maxsize = 2.5,
		collisiondetection = true,
		node = { name = node_name },
	})
end

local function rumble(pos, gain)
	core.sound_play(RUMBLE, { pos = pos, gain = gain, pitch = 0.4 + math.random() * 0.15,
		max_hear_distance = 40 }, true)
end

-- Le ver ------------------------------------------------------------------------------------
-- État de chaque tête active, hors de l'entité (Mobs Redo sérialise ses champs) :
-- mode « lurk » (rôde dans la roche), « rise » (remonte vers le sol), « crawl » (rampe dans
-- la cave), « dive » (replonge), « angry » (poursuit qui l'a frappé).

local worms = {}

local function underground_near(center)
	local a = math.random() * 2 * math.pi
	local r = 10 + math.random() * 18
	local p = vector.new(center.x + r * math.cos(a), center.y, center.z + r * math.sin(a))
	local y = surface(p)
	p.y = (y or center.y) - DEPTH
	return p
end

local function spawn_rings(self, st, pos)
	local total = math.random(RINGS_MIN, RINGS_MAX)
	st.scales, st.offsets, st.rings = {}, tub.ring_offsets(total), {}
	for n = 1, total do
		st.scales[n] = tub.ring_scale(n, total)
	end
	st.trail = {}
	local back = vector.multiply(st.dir, -TRAIL_STEP)
	for i = 1, math.ceil((st.offsets[total] + GAP) / TRAIL_STEP) + 4 do
		st.trail[i] = vector.add(pos, vector.multiply(back, i))
	end
	st.trail_max = #st.trail + 8
	for n = 1, total do
		local s = st.scales[n]
		local p = tub.trail_point(pos, st.trail, st.offsets[n])
		local obj = core.add_entity(p, RING)
		local ent = obj and obj:get_luaentity()
		if ent then
			ent.head = self.object
			obj:set_properties({
				visual_size = { x = s, y = s, z = s },
				selectionbox = { -2 * s, -2 * s, -1.5 * s, 2 * s, 2 * s, 1.5 * s },
			})
			local k = (n % 4) * 30
			obj:set_animation({ x = RING_WALK + k, y = RING_WALK + 20 + k }, 25, 0, true)
			st.rings[n] = obj
		end
	end
end

local function update_rings(st, pos)
	for n, obj in ipairs(st.rings) do
		local d = st.offsets[n]
		local p = tub.trail_point(pos, st.trail, d)
		local dir = vector.direction(tub.trail_point(pos, st.trail, d + 1), tub.trail_point(pos, st.trail, d - 1))
		p.y = p.y - (1 - st.scales[n]) * LIFT
		obj:move_to(p, true)
		if vector.length(dir) > 0.5 then
			obj:set_rotation(vector.dir_to_rotation(dir))
		end
	end
end

local function remove_worm(self)
	local st = worms[self]
	worms[self] = nil
	if st then
		for _, obj in ipairs(st.rings) do
			obj:remove()
		end
	end
	self.object:remove()
end

local function start(self)
	local obj = self.object
	obj:set_properties({ physical = false, collide_with_objects = false, static_save = false })
	obj:set_acceleration(vector.zero())
	local pos = obj:get_pos()
	local st = {
		mode = "lurk", t = 0, tick = 0, alone = 0, lurk = 4 + math.random() * 6, bite = 0, lock = 0,
		dir = core.yaw_to_dir(obj:get_yaw() or 0), sound = 0,
	}
	st.target = underground_near(pos)
	worms[self] = st
	spawn_rings(self, st, pos)
	return st
end

--- Position de la tête, ou nil si elle a été déchargée (ses anneaux s'en vont seuls).
local function alive(self)
	local p = self.object:get_pos()
	if not p then
		worms[self] = nil
	end
	return p
end

local function anim(self, st, which, lock)
	self:set_animation(which, true)
	st.lock = lock or 0
end

local function calm(st, pos)
	st.anger, st.foe = nil, nil
	st.mode = "dive"
	st.target = vector.offset(pos, 0, -DEPTH - 2, 0)
end

local function plan_surfacing(st, player_pos)
	local f1 = floor_near(player_pos, 10, 22)
	if not f1 then
		return false
	end
	local across = vector.direction(f1, player_pos)
	across.y = 0
	local side = (math.random(2) == 1 and 1 or -1) * (PASS_BY[1] + math.random() * (PASS_BY[2] - PASS_BY[1]))
	across = vector.normalize(vector.rotate_around_axis(across, vector.new(0, 1, 0), side))
	local reach = 18 + math.random() * 14
	local f2 = vector.add(f1, vector.multiply(across, reach))
	local y = surface(vector.new(f2.x, f1.y + 1, f2.z))
	if not y then
		return false
	end
	f2.y = y
	st.mode, st.exit = "rise", f2
	st.target = vector.offset(f1, 0, LIFT, 0)
	return true
end

local function bite(self, st, pos, foe, fpos)
	anim(self, st, "bite", 0.55)
	foe:punch(self.object, 1.0, { full_punch_interval = 1.0, damage_groups = { fleshy = BITE_DAMAGE } },
		vector.direction(pos, fpos))
	core.sound_play("default_dig_choppy", { pos = pos, gain = 1.0, pitch = 0.55, max_hear_distance = 24 }, true)
	st.bite, st.recoil = BITE_EVERY, RECOIL
end

-- Décisions, quatre fois par seconde
local function think(self, st, pos, dt)
	local player, pdist = nearest_player(pos, LEAVE_RANGE)
	if not player and not st.anger then
		st.alone = st.alone + dt
		if st.alone > LEAVE_AFTER then
			remove_worm(self)
			return false
		end
	else
		st.alone = 0
	end

	st.bite = math.max(0, st.bite - dt)
	if st.anger then
		st.anger = st.anger - dt
		local foe = core.get_player_by_name(st.foe or "")
		local fpos = foe and foe:get_pos()
		if not fpos or st.anger <= 0 or foe:get_hp() <= 0 or vector.distance(pos, fpos) > ANGER_RANGE then
			calm(st, pos)
		else
			fpos = vector.offset(fpos, 0, 1, 0)
			st.mode, st.target = "angry", fpos
			st.recoil = math.max(0, (st.recoil or 0) - dt)
			if st.recoil > 0 then                   -- recule, puis revient à la charge
				st.target = vector.add(pos, vector.multiply(vector.direction(fpos, pos), 8))
			elseif vector.distance(pos, fpos) <= BITE_RANGE and st.bite <= 0 then
				bite(self, st, pos, foe, fpos)
			end
		end
	elseif st.mode == "lurk" then
		st.lurk = st.lurk - dt
		local near = player and pdist <= NEAR
		if st.lurk <= 0 and near and plan_surfacing(st, player:get_pos()) then
			st.crawl = 25
		elseif vector.distance(pos, st.target) < 2.5 then
			st.target = underground_near(near and player:get_pos() or pos)
		end
	elseif st.mode == "rise" then
		if vector.distance(pos, st.target) < 2.5 then
			st.mode, st.target = "crawl", vector.offset(st.exit, 0, LIFT, 0)
		end
	elseif st.mode == "crawl" then
		st.crawl = st.crawl - dt
		st.floor = surface(pos) or st.floor
		local flat = vector.new(st.target.x - pos.x, 0, st.target.z - pos.z)
		if vector.length(flat) < 2.5 or st.crawl <= 0 then
			local ahead = vector.normalize(vector.new(st.dir.x, 0, st.dir.z))
			st.mode = "dive"
			st.target = vector.add(vector.offset(pos, 0, -DEPTH - 1, 0), vector.multiply(ahead, 6))
		end
	elseif st.mode == "dive" then
		if vector.distance(pos, st.target) < 2.5 then
			st.mode, st.lurk = "lurk", 10 + math.random() * 15
			st.target = underground_near(player and player:get_pos() or pos)
		end
	end
	return true
end

-- Débris quand la tête perce le sol ou y replonge, sol qui frémit quand il passe juste
-- dessous, grondement.
local function effects(st, pos, dt)
	local front = vector.add(pos, vector.multiply(st.dir, 2.4))
	local in_rock = solid(front)
	if st.in_rock ~= nil and in_rock ~= st.in_rock then
		local node = node_at(in_rock and front or pos)
		local under = node_at(vector.offset(pos, 0, -LIFT - 0.5, 0))
		local hole = node and node.name ~= "air" and node.name or under and under.name
		debris(front, hole, 40, 1.5)
		core.sound_play("default_dug_node", { pos = front, gain = 1.0, pitch = 0.5, max_hear_distance = 32 }, true)
		st.hole, st.hole_node, st.hole_t = front, hole, (st.offsets[#st.offsets] + 2) / SPEED
	end
	st.in_rock = in_rock
	if st.hole_t then                                   -- le corps passe encore par le trou
		st.hole_t = st.hole_t - dt
		debris(st.hole, st.hole_node, 8, 1.2)
		if st.hole_t <= 0 then
			st.hole_t = nil
		end
	end
	if solid(pos) then
		for dy = 3, 6 do
			local p = vector.offset(pos, 0, dy, 0)
			if not solid(p) then
				local ground = node_at(vector.offset(p, 0, -1, 0))
				debris(vector.offset(p, 0, -0.3, 0), ground and ground.name, 4, 1.5)
				break
			end
		end
	end
	st.sound = st.sound - dt
	if st.sound <= 0 then
		rumble(pos, 0.9)
		st.sound = 0.7 + math.random() * 0.3
	end
end

local function head_custom(self, dtime)
	local obj = self.object
	local pos = obj:get_pos()
	if not pos or self.state == "die" then
		return false
	end
	local st = worms[self] or start(self)
	st.t = st.t + dtime
	st.tick = st.tick + dtime
	if st.tick >= TICK then
		if not think(self, st, pos, st.tick) then
			return false
		end
		effects(st, pos, st.tick)
		st.tick = 0
	end
	if st.lock > 0 then
		st.lock = st.lock - dtime
		if st.lock <= 0 then
			self:set_animation("walk", true)
		end
	end

	-- direction : vers la cible, en virant peu à peu ; il ondule en rampant
	local want = vector.direction(pos, st.target)
	local speed, turn = SPEED, TURN
	if st.mode == "crawl" then
		want.y = 0
		local yaw = WIGGLE * math.sin(st.t * 1.8)
		want = vector.normalize(vector.rotate_around_axis(want, vector.new(0, 1, 0), yaw))
		speed = CRAWL_SPEED
	elseif st.mode == "angry" then
		speed, turn = ANGRY_SPEED, ANGRY_TURN
	end
	if vector.length(want) > 0 then
		st.dir = tub.steer(st.dir, want, turn * dtime)
	end
	local vel = vector.multiply(st.dir, speed)
	if st.mode == "crawl" and st.floor then           -- il épouse le sol
		vel.y = math.max(-5, math.min(5, (st.floor + LIFT - pos.y) * 3))
	end
	if st.lock > 0 then
		vel = vector.multiply(vel, 0.3)
	end
	obj:set_velocity(vel)
	if vector.length(vel) > 0.1 then
		obj:set_rotation(vector.dir_to_rotation(vector.normalize(vel)))
	end

	-- trace et anneaux
	if vector.distance(pos, st.trail[1]) >= TRAIL_STEP then
		table.insert(st.trail, 1, vector.copy(pos))
		st.trail[st.trail_max + 1] = nil
	end
	update_rings(st, pos)
	return false
end

local function head_punch(self, hitter)
	if not (hitter and hitter:is_player()) then
		return
	end
	local st = worms[self]
	if not st then
		return
	end
	if not st.anger then
		anim(self, st, "angry", 1.2)
		rumble(self.object:get_pos(), 1.0)
	end
	st.anger, st.foe = ANGER_TIME, hitter:get_player_name()
end

-- Butin : lâché par on_die à l'air libre (Mobs Redo le lâcherait là où est la tête, parfois dans la roche)
local drops = {
	{ name = name("potato_peel"), chance = 1, min = 2, max = 5 },
	{ name = name("strong_root"), chance = 1, min = 1, max = 3 },
	{ name = name("glow_sprout"), chance = 1, min = 1, max = 3 },
	{ name = name("mighty_potato"), chance = 3, min = 1, max = 1 },
}
if POTATO then
	drops[#drops + 1] = { name = POTATO, chance = 1, min = 2, max = 4 }
end

--- Premier nœud libre au-dessus de pos (la tête a pu mourir dans la roche).
local function open_air(pos)
	local p = vector.round(pos)
	for dy = 0, 16 do
		local q = vector.offset(p, 0, dy, 0)
		if not solid(q) and not solid(vector.offset(q, 0, 1, 0)) then
			return q
		end
	end
	return p
end

local function drop_loot(pos)
	for _, d in ipairs(drops) do
		if math.random(d.chance) == 1 then
			local obj = core.add_item(pos, d.name .. " " .. math.random(d.min, d.max))
			if obj then
				obj:set_velocity({ x = math.random() * 2 - 1, y = 3, z = math.random() * 2 - 1 })
			end
		end
	end
end

mobs:register_mob(HEAD, {
	type = "animal",
	description = S("Tuberculon"),
	passive = true,                        -- Mobs Redo ne le fait pas attaquer : head_punch s'en charge
	attack_players = false,
	attack_npcs = false,
	damage = 0,
	hp_min = 120,
	hp_max = 150,
	armor = 100,
	collisionbox = { -2.2, -2, -2, 2.2, 2, 2 },
	visual = "mesh",
	mesh = "cavepatate_tuberculon_head.b3d",
	textures = { { util.tex("tuberculon_head") } },
	-- plages HEAD_ANIMS de .claude/models_src/gen_tuberculon.py
	animation = {
		stand_start = 0, stand_end = 40, stand_speed = 15,
		walk_start = 50, walk_end = 70, walk_speed = 20,
		bite_start = 80, bite_end = 96, bite_speed = 30, bite_loop = false,
		angry_start = 100, angry_end = 140, angry_speed = 30, angry_loop = false,
		die_start = 150, die_end = 180, die_speed = 20, die_loop = false,
	},
	sounds = { damage = "default_dig_crumbly", death = "default_dug_node" },
	-- il traverse la roche : ni gravité, ni étouffement, ni recul, ni dégâts du milieu
	fly = true,
	fly_in = { "air" },
	jump = false,
	jump_height = 0,
	fear_height = 0,
	stepheight = 0,
	knock_back = false,
	pushable = false,
	suffocation = 0,
	fall_damage = false,
	water_damage = 0,
	lava_damage = 0,
	fire_damage = 0,
	light_damage = 0,
	air_damage = 0,
	node_damage = false,
	floats = 0,
	lifetimer = 20000,                     -- il part de lui-même quand les joueurs sont loin
	view_range = 16,
	drops = {},
	do_custom = head_custom,
	do_punch = head_punch,
	after_activate = function(self)
		start(self)
		self:set_animation("walk", true)
	end,
	on_die = function(self, pos)
		local p = open_air(pos or self.object:get_pos())
		self.object:set_velocity(vector.zero())
		self.object:set_pos(vector.offset(p, 0, LIFT - 0.5, 0))
		drop_loot(p)
		local st = worms[self]
		worms[self] = nil
		if st then
			for _, obj in ipairs(st.rings) do
				obj:set_velocity(vector.zero())
				obj:set_animation(RING_DIE, 20, 0, false)
				core.after(1.6, function()
					local rp = obj:get_pos()
					if rp then
						debris(rp, name("tuberstone"), 20, 1.5)
						obj:remove()
					end
				end)
			end
			st.rings = {}
		end
		if self.death_anim then              -- Mobs Redo 1.63 et plus
			return self:death_anim()
		end
	end,
})

mobs:register_egg(HEAD, S("Tuberculon"), util.tex("tuberculon_item"), 0)

-- Anneaux : suivent la tête, lui renvoient les coups, disparaissent sans elle.
core.register_entity(RING, {
	initial_properties = {
		visual = "mesh",
		mesh = "cavepatate_tuberculon_ring.b3d",
		textures = { util.tex("tuberculon_ring") },
		physical = false,
		collide_with_objects = false,
		pointable = true,
		static_save = false,
		selectionbox = { -2, -2, -1.5, 2, 2, 1.5 },
	},
	on_step = function(self)
		local head = self.head
		local ent = head and head:get_luaentity()
		if not ent or (ent.state ~= "die" and not worms[ent]) then
			self.object:remove()
		end
	end,
	on_punch = function(self, puncher, tflp, caps, dir)
		local head = self.head
		local ent = head and head:get_luaentity()
		if ent and ent.state ~= "die" and puncher then
			head:punch(puncher, tflp, caps, dir)
		end
		return true
	end,
})

-- Secousses -------------------------------------------------------------------------------
-- Le point de vue des joueurs proches tressaute (décalage de la caméra, rendu ensuite) et
-- de la poussière tombe autour d'eux.

local shaken = {}                         -- nom -> décalages d'origine

local function distance_to_worm(pos)
	local best = math.huge
	for self, st in pairs(worms) do
		local hp = alive(self)
		if hp then
			best = math.min(best, vector.distance(pos, hp))
			for n = 2, #st.rings, 2 do
				local rp = st.rings[n]:get_pos()
				if rp then
					best = math.min(best, vector.distance(pos, rp))
				end
			end
		end
	end
	return best
end

local function restore(player)
	local pname = player:get_player_name()
	local base = shaken[pname]
	if base then
		player:set_eye_offset(base[1], base[2], base[3])
		shaken[pname] = nil
	end
end

local function jolt(v, amount)
	return vector.offset(v or vector.zero(), (math.random() * 2 - 1) * amount, (math.random() * 2 - 1) * amount, 0)
end

local shake_t, dust_t = 0, 0
if SHAKE then
	core.register_globalstep(function(dtime)
		shake_t = shake_t + dtime
		if shake_t < SHAKE_EVERY then
			return
		end
		shake_t = 0
		dust_t = dust_t + SHAKE_EVERY
		local dusty = dust_t >= 0.5
		if dusty then
			dust_t = 0
		end
		for _, player in ipairs(core.get_connected_players()) do
			local pos = player:get_pos()
			local amount = next(worms) and tub.shake_amount(distance_to_worm(pos)) or 0
			if amount < 0.05 or player:get_attach() then
				restore(player)
			else
				local pname = player:get_player_name()
				if not shaken[pname] then
					shaken[pname] = { player:get_eye_offset() }
				end
				local base = shaken[pname]
				local side = amount * 0.6
				player:set_eye_offset(jolt(base[1], amount), jolt(base[2], side), base[3] and jolt(base[3], side))
				if dusty and amount > 0.5 then
					core.add_particlespawner({
						amount = math.ceil(8 * amount),
						time = 0.5,
						minpos = vector.offset(pos, -5, 4, -5),
						maxpos = vector.offset(pos, 5, 7, 5),
						minvel = { x = 0, y = -1, z = 0 },
						maxvel = { x = 0, y = -2, z = 0 },
						minacc = { x = 0, y = -6, z = 0 },
						maxacc = { x = 0, y = -6, z = 0 },
						minexptime = 1,
						maxexptime = 1.6,
						minsize = 0.6,
						maxsize = 1.4,
						collisiondetection = true,
						collision_removal = true,
						texture = DUST,
						playername = pname,
					})
				end
			end
		end
	end)
	core.register_on_leaveplayer(function(player)
		shaken[player:get_player_name()] = nil
	end)
end

-- Apparition ------------------------------------------------------------------------------
-- Toutes les 20 s, pour chaque joueur dans une cave sans Tuberculon, une chance (moyenne :
-- le réglage, 300 s) qu'il en vienne un, dans la roche sous le sol, à 25-40 nœuds.

local function in_cave(pos)
	if pos.y < cave.YMIN or pos.y > cave.YMAX then
		return false
	end
	local cav = cave.get(cave.cell_of(pos.x, pos.z))
	return cav ~= nil and cave.norm_dist(cav, pos) < 1.0
end

local function worm_near(pos, range)
	for self in pairs(worms) do
		local p = alive(self)
		if p and vector.distance(p, pos) < range then
			return true
		end
	end
	return false
end

local function spawn_near(player)
	local ppos = player:get_pos()
	for _ = 1, 6 do
		local a = math.random() * 2 * math.pi
		local r = 25 + math.random() * 15
		local p = vector.round(vector.new(ppos.x + r * math.cos(a), ppos.y, ppos.z + r * math.sin(a)))
		local y = core.get_node_or_nil(p) and surface(p)
		if y then
			p.y = y - DEPTH
			if core.get_node_or_nil(vector.round(p)) then
				return core.add_entity(p, HEAD)
			end
		end
	end
end

if INTERVAL > 0 then
	local timer = 0
	core.register_globalstep(function(dtime)
		timer = timer + dtime
		if timer < SPAWN_CHECK then
			return
		end
		timer = 0
		for _, player in ipairs(core.get_connected_players()) do
			local pos = player:get_pos()
			if in_cave(pos) and not worm_near(pos, SPAWN_APART) and math.random() < SPAWN_CHECK / INTERVAL then
				spawn_near(player)
			end
		end
	end)
end
