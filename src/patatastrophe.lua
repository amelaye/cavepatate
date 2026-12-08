-- Patatastrophe (Mobs Redo, sinon rien) : patate mutante de cave, absurde, imprévisible,
-- un peu maudite mais mignonne, d'après la planche de l'utilisatrice. Inoffensive : sa
-- « charge » est une charge d'énergie (étincelles violettes), jamais contre le joueur.
-- * Marche erratique : elle trottine, s'arrête net, fait volte-face, sautille.
-- * Alerte : quand un joueur approche, « ! » et elle se tourne vers lui, tous les yeux braqués.
-- * Confuse : frappée ou cognée contre un mur, « ? », elle tourne sur elle-même ; frappée,
--   elle s'enfuit ensuite en zigzag.
-- * Loterie de mutation : une patate donnée ressort, après une charge, en dérivé au hasard.
-- * Explosion de germes : de temps en temps, elle sème des Germes luisants et des Fleurs de
--   tubercule autour d'elle et fait pousser d'un stade les plants de patate voisins.
-- Elle vit près des potagers des hameaux, dans les champs de la cave et les silos effondrés
-- (marqueur cavepatate:patatastrophe_spawn, enregistré dans nodes.lua même sans Mobs Redo).
-- Modèle et texture : .claude/models_src/gen_patatastrophe.py.

local S = cavepatate.S
local util = cavepatate.util
local name = util.name

local mobs = rawget(_G, "mobs")
if not (mobs and mobs.register_mob) then
	return
end

local PAT = name("patatastrophe")
local SPAWN = name("patatastrophe_spawn")
local POTATO = util.item_exists("farming:potato") and "farming:potato" or nil
local SPARK = util.tex("patatastrophe_spark")

local ALERT_RANGE = 8      -- un joueur à cette distance la fait sursauter...
local ALERT_PAUSE = 20     -- ...au plus une fois toutes les 20 à 40 s
local CHARGE_TIME = 3      -- loterie : durée de la charge avant le résultat (s)
local BURST_CHARGE = 2.5   -- explosion de germes : durée de la charge
local BURST_EVERY = 240    -- une explosion de germes toutes les 4 à 8 minutes
local BURST_RADIUS = 4
local CONFUSED_TIME = 2.5
local FLEE_TIME = 5
local HOME_RANGE = 16      -- un foyer en fait apparaître une s'il n'y en a aucune ici
local TICK = 0.25
local GRIEFING = core.settings:get_bool("mobs_griefing") ~= false

-- Animations jouées par l'API (plages ANIMS de .claude/models_src/gen_patatastrophe.py)
local ANIM_TIME = { alert = 0.6, burst = 0.6 }

-- Loterie de mutation : { objet, poids } ; seuls les objets enregistrés comptent.
local MUTATIONS = {}
for _, m in ipairs({
	{ name("potato_peel") .. " 2", 20 }, { name("potato_sticks") .. " 2", 18 },        -- banal
	{ name("fries"), 10 }, { name("hash_brown"), 8 }, { name("glow_sprout") .. " 2", 8 },
	{ "farming:baked_potato", 6 },                                                      -- bon
	{ name("blighted_potato"), 12 }, { name("blighted_slice") .. " 2", 6 },            -- mauvais
	{ name("mighty_potato"), 2 }, { name("potato_block"), 2 },                           -- gros lot
}) do
	if util.item_exists(ItemStack(m[1]):get_name()) then
		MUTATIONS[#MUTATIONS + 1] = m
	end
end
local CONFUSED_ODDS = 10   -- une fois sur 10, elle est confuse et rend la patate

local function lottery()
	local total = 0
	for _, m in ipairs(MUTATIONS) do
		total = total + m[2]
	end
	local r = math.random() * total
	for _, m in ipairs(MUTATIONS) do
		r = r - m[2]
		if r <= 0 then
			return m[1]
		end
	end
	return MUTATIONS[#MUTATIONS][1]
end

-- Effets -----------------------------------------------------------------------------------

local function bubble(pos, tex)
	core.add_particle({
		pos = vector.offset(pos, 0, 1.6, 0),
		velocity = { x = 0, y = 0.6, z = 0 },
		expirationtime = 1.2,
		size = 6,
		texture = util.tex(tex),
		glow = 10,
	})
end

local function sparks(pos, color, amount, spread)
	core.add_particlespawner({
		amount = amount,
		time = TICK,
		minpos = vector.offset(pos, -spread, 0.3, -spread),
		maxpos = vector.offset(pos, spread, 1.2, spread),
		minvel = { x = -1, y = 0.5, z = -1 },
		maxvel = { x = 1, y = 2, z = 1 },
		minexptime = 0.3,
		maxexptime = 0.7,
		minsize = 1,
		maxsize = 2,
		texture = SPARK .. "^[multiply:" .. color,
		glow = 12,
	})
end

local function toss(pos, item)
	local obj = core.add_item(vector.offset(pos, 0, 1, 0), item)
	if obj then
		obj:set_velocity({ x = math.random() * 2 - 1, y = 4, z = math.random() * 2 - 1 })
	end
end

-- États ------------------------------------------------------------------------------------
-- pat_state : nil (vit sa vie, Mobs Redo la mène), "alert", "charging" (loterie),
-- "gathering" (avant l'explosion de germes), "bursting", "confused". Hors de nil, do_custom
-- arrête Mobs Redo et mène la danse.

local function enter(self, state, time, anim)
	self.pat_state, self.pat_timer, self.pat_anim = state, time, anim
	self.state, self.following = "stand", nil
	self:set_velocity(0)
	self:set_animation(anim, true)
end

local function leave(self)
	self.pat_state, self.pat_timer, self.pat_anim = nil, nil, nil
	self:set_animation("stand", true)
end

local function confuse(self, pos, flee_from)
	enter(self, "confused", CONFUSED_TIME, "confused")
	self.pat_flee_from = flee_from
	bubble(pos, "patatastrophe_confused")
end

-- Explosion de germes : plantes sur la terre libre alentour (pas en zone protégée, pas
-- sur les terres labourées), plants de patate qui gagnent un stade.
local function plant_spot(pos)
	for dy = 2, -3, -1 do
		local p = vector.offset(pos, 0, dy, 0)
		local below = core.get_node(vector.offset(p, 0, -1, 0)).name
		if core.get_node(p).name == "air" and core.get_item_group(below, "soil") > 0
				and core.get_item_group(below, "field") == 0 then
			return p
		end
	end
end

local function burst(pos)
	core.sound_play("default_dig_snappy", { pos = pos, gain = 1, max_hear_distance = 16 }, true)
	sparks(pos, "#ffe040", 40, 1.5)
	core.add_particlespawner({
		amount = 24, time = 0.3,
		minpos = vector.offset(pos, -0.5, 1, -0.5), maxpos = vector.offset(pos, 0.5, 1.5, 0.5),
		minvel = { x = -3, y = 2, z = -3 }, maxvel = { x = 3, y = 5, z = 3 },
		minacc = { x = 0, y = -9, z = 0 }, maxacc = { x = 0, y = -9, z = 0 },
		minexptime = 0.8, maxexptime = 1.4, minsize = 2, maxsize = 3,
		texture = util.tex("glow_sprout"),
	})
	if not GRIEFING then
		return
	end
	local base = vector.round(pos)
	for _ = 1, math.random(4, 7) do
		local p = plant_spot(vector.offset(base, math.random(-BURST_RADIUS, BURST_RADIUS), 0,
			math.random(-BURST_RADIUS, BURST_RADIUS)))
		if p and not core.is_protected(p, "") then
			core.set_node(p, { name = math.random(10) <= 7 and name("glow_sprout") or name("tuber_flower") })
		end
	end
	local farming = rawget(_G, "farming")
	local r = vector.new(BURST_RADIUS, 2, BURST_RADIUS)
	for _, p in ipairs(core.find_nodes_in_area(vector.subtract(base, r), vector.add(base, r),
			{ "farming:potato_1", "farming:potato_2", "farming:potato_3" })) do
		if not core.is_protected(p, "") then
			local node = core.get_node(p)
			local stage = tonumber(node.name:sub(-1))
			core.set_node(p, { name = "farming:potato_" .. (stage + 1), param2 = node.param2 })
			if stage + 1 < 4 and farming and farming.start_seed_timer then
				farming.start_seed_timer(p)
			end
		end
	end
end

local function nearest_player(pos, radius)
	local best, bd
	for _, obj in ipairs(core.get_objects_inside_radius(pos, radius)) do
		if obj:is_player() then
			local d = vector.distance(pos, obj:get_pos())
			if not bd or d < bd then
				best, bd = obj, d
			end
		end
	end
	return best
end

-- Fin d'un état
local function finish(self, pos)
	local state = self.pat_state
	if state == "charging" then
		local item = self.pat_item
		self.pat_item = nil
		if math.random(CONFUSED_ODDS) == 1 or #MUTATIONS == 0 then
			toss(pos, item)                                 -- confuse : elle rend la patate
			confuse(self, pos)
			return
		end
		toss(pos, lottery())
		sparks(pos, "#c070ff", 16, 0.6)
		core.sound_play("default_dug_node", { pos = pos, gain = 0.8, max_hear_distance = 12 }, true)
		enter(self, "bursting", ANIM_TIME.burst, "burst")
	elseif state == "gathering" then
		burst(pos)
		enter(self, "bursting", ANIM_TIME.burst, "burst")
	elseif state == "confused" and self.pat_flee_from then
		-- frappée : elle s'enfuit (runaway, Mobs Redo), en zigzag (do_custom)
		local from = self.pat_flee_from
		self.pat_flee_from = nil
		leave(self)
		if self.yaw_to_pos then
			self:yaw_to_pos(from, 3)
		end
		self.state, self.runaway_timer = "runaway", FLEE_TIME
		self.pat_zigzag = FLEE_TIME
	else
		leave(self)
	end
end

-- Vie de tous les jours : sursauts, lubies, murs, explosion de germes
local function whims(self, pos, dt)
	self.pat_alert = (self.pat_alert or 0) - dt
	if self.pat_alert <= 0 then
		local player = nearest_player(pos, ALERT_RANGE)
		if player then
			self.pat_alert = ALERT_PAUSE + math.random() * ALERT_PAUSE
			enter(self, "alert", ANIM_TIME.alert, "alert")
			if self.yaw_to_pos then
				self:yaw_to_pos(player:get_pos(), 0)
			end
			bubble(pos, "patatastrophe_alert")
			return
		end
	end
	self.pat_burst = (self.pat_burst or BURST_EVERY * (0.5 + math.random())) - dt
	if self.pat_burst <= 0 then
		self.pat_burst = BURST_EVERY * (1 + math.random())
		enter(self, "gathering", BURST_CHARGE, "charge")
		return
	end
	-- elle s'est cognée : elle marche mais n'avance plus
	local v = self.object:get_velocity()
	if self.state == "walk" and v and v.x * v.x + v.z * v.z < 0.04 then
		self.pat_stuck = (self.pat_stuck or 0) + dt
		if self.pat_stuck > 1.5 then
			self.pat_stuck = nil
			confuse(self, pos)
			return
		end
	else
		self.pat_stuck = nil
	end
	-- lubies : s'arrêter net, volte-face, sautiller
	local r = math.random(100)
	local yaw = self.object:get_yaw() or 0
	if r <= 4 then
		self.state = "stand"
		self:set_velocity(0)
		self:set_animation("stand")
	elseif r <= 11 then
		-- tourne ou fait volte-face ; Mobs Redo ne recalcule la vitesse qu'une fois par
		-- seconde : sans cela, elle marcherait un moment à reculons ou en crabe
		self.object:set_yaw(yaw + (r <= 9 and (math.random() - 0.5) * 3 or math.pi))
		if self.state == "walk" then
			self:set_velocity(self.walk_velocity)
		end
	elseif r <= 13 and v and math.abs(v.y) < 0.05 then
		self.object:set_velocity({ x = v.x, y = 3.5, z = v.z })
	end
end

local function pat_custom(self, dtime)
	local pos = self.object:get_pos()
	if not pos or self.state == "die" then
		return
	end
	self.pat_t = (self.pat_t or 0) + dtime
	local tick = self.pat_t >= TICK
	local dt = self.pat_t
	if tick then
		self.pat_t = 0
	end
	if self.pat_state then
		-- le recul d'un coup (Mobs Redo) remet l'animation de marche : on rétablit la sienne
		if self.pat_anim and self.animation_current ~= self.pat_anim then
			self:set_animation(self.pat_anim, true)
		end
		if self.pat_state == "confused" then
			self.object:set_yaw((self.object:get_yaw() or 0) + dtime * 4)  -- tourne sur elle-même
		end
		if tick and (self.pat_state == "charging" or self.pat_state == "gathering") then
			sparks(pos, "#b060ff", 6, 0.5)
		end
		local v = self.object:get_velocity()
		if v then
			self.object:set_velocity({ x = 0, y = v.y, z = 0 })
		end
		self.pat_timer = self.pat_timer - dtime
		if self.pat_timer <= 0 then
			finish(self, pos)
		end
		return false
	end
	if self.pat_zigzag then
		self.pat_zigzag = self.pat_zigzag - dtime
		if self.pat_zigzag <= 0 then
			self.pat_zigzag = nil
		elseif tick and math.random(3) == 1 then
			self.object:set_yaw((self.object:get_yaw() or 0) + (math.random() - 0.5) * 2)
		end
		return
	end
	if tick then
		whims(self, pos, dt)
		if self.pat_state then
			return false
		end
	end
end

-- Frappée : confuse, puis elle fuit en zigzag loin de qui l'a frappée
local function pat_punch(self, hitter)
	local pos = self.object:get_pos()
	if not pos or self.pat_state == "confused" then
		return
	end
	if self.pat_item then                                   -- elle lâche la patate en cours
		toss(pos, self.pat_item)
		self.pat_item = nil
	end
	confuse(self, pos, hitter and hitter:get_pos() or pos)
end

-- Loterie : une patate donnée
local function pat_rightclick(self, clicker)
	if not (clicker and clicker:is_player()) or self.pat_state or not POTATO then
		return
	end
	local item = clicker:get_wielded_item()
	if item:get_name() ~= POTATO then
		return
	end
	local pname = clicker:get_player_name()
	if not mobs.is_creative(pname) then
		item:take_item()
		clicker:set_wielded_item(item)
	end
	self.pat_item = POTATO
	enter(self, "charging", CHARGE_TIME, "charge")
	core.sound_play("default_dig_crumbly", { object = self.object, gain = 0.8, max_hear_distance = 12 }, true)
end

local function pat_drops()
	local list = { { name = name("potato_peel"), chance = 1, min = 1, max = 3 },
		{ name = name("glow_sprout"), chance = 2, min = 1, max = 1 },
		{ name = name("tuber_flower"), chance = 3, min = 1, max = 1 } }
	if POTATO then
		list[#list + 1] = { name = POTATO, chance = 1, min = 1, max = 2 }
	end
	return list
end

mobs:register_mob(PAT, {
	type = "animal",
	description = S("Patatastrophe"),
	passive = true,
	attack_players = false,
	attack_npcs = false,
	runaway = true,
	damage = 0,
	hp_min = 14,
	hp_max = 18,
	armor = 100,
	collisionbox = { -0.55, 0, -0.45, 0.55, 0.95, 0.45 },
	visual = "mesh",
	mesh = "cavepatate_patatastrophe.b3d",
	textures = { { util.tex("patatastrophe") } },
	animation = {
		stand_start = 0, stand_end = 40, stand_speed = 15,
		walk_start = 50, walk_end = 70, walk_speed = 30,
		run_start = 80, run_end = 92, run_speed = 36,
		alert_start = 100, alert_end = 116, alert_speed = 28, alert_loop = false,
		charge_start = 120, charge_end = 136, charge_speed = 30,
		burst_start = 140, burst_end = 156, burst_speed = 28, burst_loop = false,
		confused_start = 160, confused_end = 200, confused_speed = 20,
		die_start = 210, die_end = 230, die_speed = 20, die_loop = false,
	},
	makes_footstep_sound = true,
	sounds = { damage = "default_dig_crumbly", death = "default_dug_node" },
	walk_velocity = 1.2,
	run_velocity = 3,
	walk_chance = 70,
	jump = true,
	jump_height = 4,
	stepheight = 1.1,
	fear_height = 3,
	view_range = 10,
	drops = pat_drops,
	water_damage = 0,
	lava_damage = 4,
	light_damage = 0,
	do_custom = pat_custom,
	do_punch = pat_punch,
	on_rightclick = pat_rightclick,
	-- Mobs Redo garde les champs de l'entité, pas son état du moment : elle se réveille
	-- tranquille (une patate en cours de mutation est rendue)
	after_activate = function(self)
		if self.pat_item then
			local pos = self.object:get_pos()
			if pos then
				toss(pos, self.pat_item)
			end
		end
		self.pat_state, self.pat_timer, self.pat_item, self.pat_t, self.pat_anim = nil, nil, nil, nil, nil
		self.pat_flee_from, self.pat_zigzag, self.pat_stuck = nil, nil, nil
	end,
	-- avec on_die, Mobs Redo retirerait aussitôt le corps : on joue l'animation die
	on_die = function(self)
		if self.death_anim then              -- Mobs Redo 1.63 et plus
			return self:death_anim()
		end
	end,
})

mobs:register_egg(PAT, S("Patatastrophe"), util.tex("patatastrophe_item"), 0)

-- Apparition -----------------------------------------------------------------------------

local CELLS = { { 0, 0 }, { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }

local function free(p)
	local def = core.registered_nodes[core.get_node(p).name]
	return def and not def.walkable
end

--- Fait apparaître une Patatastrophe près d'un foyer s'il n'y en a aucune à HOME_RANGE nœuds.
function cavepatate.spawn_patatastrophes(pos)
	if core.get_node(pos).name ~= SPAWN then
		return
	end
	for _, obj in ipairs(core.get_objects_inside_radius(pos, HOME_RANGE)) do
		local ent = obj:get_luaentity()
		if ent and ent.name == PAT then
			return
		end
	end
	for _, cell in ipairs(CELLS) do
		local p = { x = pos.x + cell[1], y = pos.y, z = pos.z + cell[2] }
		if free(p) and free(vector.offset(p, 0, 1, 0)) then
			core.add_entity(p, PAT)
			return
		end
	end
end

-- Chaque fois que le bloc d'un foyer devient actif (comme pour les Fun frites et les
-- Germinators ; le générateur s'en charge pour les blocs déjà actifs, voir mapgen.lua).
core.register_lbm({
	label = "Cavepatate: Patatastrophes of the fields",
	name = name("patatastrophe_homes"),
	nodenames = { SPAWN },
	run_at_every_load = true,
	action = cavepatate.spawn_patatastrophes,
})
