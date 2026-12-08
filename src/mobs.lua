-- Créatures (Mobs Redo, facultatif) : la Fun frite, petite frite vivante, joyeuse et
-- inoffensive, qui vit dans les maisonnettes des hameaux et se déplace en essaim.
-- Sans Mobs Redo, ce fichier n'enregistre rien (le marqueur d'apparition, lui, est
-- toujours enregistré dans nodes.lua).

local S = cavepatate.S
local util = cavepatate.util
local name = util.name

local mobs = rawget(_G, "mobs")
if not (mobs and mobs.register_mob) then
	return
end

local FRY = name("fun_fry")
local EXCITE_RANGE = 6   -- distance d'un joueur qui fait sauter les frites
local FLOCK_NEAR = 4     -- une frite a de la compagnie à cette distance...
local FLOCK_FAR = 12     -- ...sinon elle rejoint celles qui sont à cette distance
local FLEE_RANGE = 8     -- les voisines d'une frite frappée fuient aussi
local HOME_RANGE = 10    -- frites comptées autour d'une maisonnette
local HOME_MIN = 2       -- en dessous, la maisonnette en fait apparaître 2 ou 3

local follow = {}
for _, item in ipairs({ "farming:potato", name("fries") }) do
	if util.item_exists(item) then
		follow[#follow + 1] = item
	end
end

-- Frites (entités) autour de pos, sauf `except`.
local function fries_around(pos, radius, except)
	local list = {}
	for _, obj in ipairs(core.get_objects_inside_radius(pos, radius)) do
		local ent = obj:get_luaentity()
		if ent and ent.name == FRY and ent ~= except then
			list[#list + 1] = ent
		end
	end
	return list
end

local function player_near(pos, radius)
	for _, obj in ipairs(core.get_objects_inside_radius(pos, radius)) do
		if obj:is_player() then
			return true
		end
	end
	return false
end

-- Regard --------------------------------------------------------------------------------
-- Les pupilles (os pupil_r, pupil_l) et les paupières (os lids) du modèle bougent en jeu,
-- par surcharges d'os (Luanti 5.9+) : la frite suit des yeux le joueur le plus proche,
-- jette des coups d'œil quand personne n'est près, cligne à intervalles irréguliers,
-- louche souvent (elle est un peu dérangée), ferme les yeux de joie (^ ^) quand elle
-- saute et les plisse quand on la frappe. Les surcharges sont absolues (position de
-- repos de l'os + décalage) : un client antérieur à 5.9, qui ne connaît que les positions
-- absolues, voit les pupilles au bon endroit, sans interpolation. Rien n'est envoyé
-- quand aucun joueur n'est assez près pour voir les yeux.
-- Positions de repos (par rapport à l'os du corps) et débattements : repris de
-- .claude/models_src/gen_fun_fry.py (FRY_BONES, PUPIL_TRAVEL, LID_HIDE).
local PUPIL_R = vector.new(0.75, 5.125, 1.5)
local PUPIL_L = vector.new(-0.75, 5.125, 1.5)
local LIDS = vector.new(0, 5.375, 1.5)
local PUPIL_TRAVEL, LID_HIDE = 0.25, 0.55
local SEE_RANGE = 16   -- au-delà, personne ne distingue les yeux : rien n'est envoyé
local LOOK_RANGE = 8   -- suit des yeux le joueur le plus proche à cette distance
local EYE_TICK = 0.25

local function clamp(v, lo, hi)
	return math.max(lo, math.min(hi, v))
end

local function quant(v)
	return math.floor(v * 20 + 0.5) / 20
end

-- Décalages des pupilles (rx, lx le long de x, up vers le haut). Le bord du haut des
-- blancs descend vers l'intérieur : une pupille tournée vers l'intérieur ne monte pas.
local function set_gaze(self, rx, lx, up)
	local key = rx .. " " .. lx .. " " .. up
	if self.fry_gaze == key then
		return
	end
	self.fry_gaze = key
	local obj = self.object
	obj:set_bone_override("pupil_r", { position = { absolute = true, interpolation = 0.12,
		vec = vector.new(PUPIL_R.x + rx, PUPIL_R.y + (rx < -0.12 and 0 or up), PUPIL_R.z) } })
	obj:set_bone_override("pupil_l", { position = { absolute = true, interpolation = 0.12,
		vec = vector.new(PUPIL_L.x + lx, PUPIL_L.y + (lx > 0.12 and 0 or up), PUPIL_L.z) } })
end

local function set_lids(self, closed)
	self.object:set_bone_override("lids", { position = { absolute = true, interpolation = 0.04,
		vec = vector.new(LIDS.x, LIDS.y, LIDS.z - (closed and 0 or LID_HIDE)) } })
end

-- Ferme les yeux pendant `duration` secondes (clignement, yeux rieurs, yeux plissés).
local function close_eyes(self, duration)
	if self.object.set_bone_override then
		self.fry_blink = math.max(self.fry_blink or 0, duration)
		set_lids(self, true)
	end
end

local function eyes(self, dtime, pos)
	local obj = self.object
	if not obj.set_bone_override then
		return
	end
	if self.fry_blink then
		self.fry_blink = self.fry_blink - dtime
		if self.fry_blink <= 0 then
			self.fry_blink = nil
			set_lids(self, false)
		end
	end
	self.fry_eye_t = (self.fry_eye_t or 0) + dtime
	if self.fry_eye_t < EYE_TICK then
		return
	end
	local dt = self.fry_eye_t
	self.fry_eye_t = 0
	local nearest, nd
	for _, o in ipairs(core.get_objects_inside_radius(pos, SEE_RANGE)) do
		if o:is_player() then
			local d = vector.distance(pos, o:get_pos())
			if not nd or d < nd then
				nearest, nd = o, d
			end
		end
	end
	if not nearest then
		return
	end
	local t = PUPIL_TRAVEL
	-- clignements irréguliers
	self.fry_next_blink = (self.fry_next_blink or math.random() * 4) - dt
	if self.fry_next_blink <= 0 and not self.fry_blink then
		close_eyes(self, 0.15)
		self.fry_next_blink = 1.5 + math.random() * 4.5
	end
	-- elle louche encore un moment, ou parce que le joueur est sous son nez
	if (self.fry_cross and self.fry_cross > 0) or nd < 1.3 then
		self.fry_cross = (self.fry_cross or 0) - dt
		set_gaze(self, -t, t, 0)
		return
	end
	if nd <= LOOK_RANGE then
		local p = nearest:get_pos()
		local yaw = obj:get_yaw() or 0
		local side = ((p.x - pos.x) * math.cos(yaw) + (p.z - pos.z) * math.sin(yaw)) / nd
		local ox = quant(clamp(side * 1.5, -1, 1) * t)
		local oy = quant(clamp((p.y + 0.75 - pos.y) / nd * 1.5, 0, 1) * t)
		set_gaze(self, ox, ox, oy)
		return
	end
	-- personne tout près : coups d'œil au hasard, et souvent ce regard qui louche
	self.fry_glance = (self.fry_glance or 0) - dt
	if self.fry_glance <= 0 then
		self.fry_glance = 1.5 + math.random() * 3
		local r = math.random(10)
		if r <= 2 then
			set_gaze(self, t, t, 0)
		elseif r <= 4 then
			set_gaze(self, -t, -t, 0)
		elseif r == 5 then
			set_gaze(self, 0, 0, t)
		elseif r <= 8 then
			set_gaze(self, -t, t, 0)
		else
			set_gaze(self, 0, 0, 0)
		end
	end
end

-- Comportement ---------------------------------------------------------------------------

-- Regard à chaque pas ; toutes les 0,5 s, sauts d'excitation à l'approche d'un joueur (plus
-- souvent en groupe) et une frite isolée se tourne vers ses congénères.
local function fry_custom(self, dtime)
	local pos = self.object:get_pos()
	if not pos or self.state == "die" then
		return
	end
	eyes(self, dtime, pos)
	self.fry_timer = (self.fry_timer or 0) + dtime
	if self.fry_timer < 0.5 then
		return
	end
	self.fry_timer = 0
	if self.state == "runaway" or self.following then
		return
	end
	local close = fries_around(pos, FLOCK_NEAR, self)
	local vel = self.object:get_velocity()
	local grounded = self.touching_ground
	if grounded == nil then
		grounded = vel and math.abs(vel.y) < 0.05
	end
	if grounded and vel and player_near(pos, EXCITE_RANGE) and math.random(8) <= 1 + math.min(3, #close) then
		vel.y = self.jump_height
		self.object:set_velocity(vel)
		self:set_animation("jump", true)
		if math.random(4) == 1 then
			self.fry_cross = 0.6        -- un peu dérangée
		else
			close_eyes(self, 0.55)      -- yeux rieurs, comme sur la fiche
		end
		return
	end
	if #close == 0 and math.random(10) == 1 and self.yaw_to_pos then
		local far = fries_around(pos, FLOCK_FAR, self)
		if #far > 0 then
			local c = { x = 0, y = 0, z = 0 }
			for _, ent in ipairs(far) do
				local p = ent.object:get_pos()
				if p then
					c = vector.add(c, p)
				end
			end
			self:yaw_to_pos(vector.divide(c, #far), 0, 4)
			self.state = "walk"
			self:set_animation("walk")
		end
	end
end

-- Frappée, elle plisse les yeux et s'enfuit (runaway, géré par Mobs Redo), et ses voisines
-- aussi, loin du même joueur.
local function fry_punch(self, hitter)
	close_eyes(self, 0.4)
	local pos, from = self.object:get_pos(), hitter and hitter:get_pos()
	if not (pos and from) then
		return
	end
	for _, ent in ipairs(fries_around(pos, FLEE_RANGE, self)) do
		if ent.yaw_to_pos and ent.state ~= "die" then
			ent:yaw_to_pos(from, 3, 4)
			ent.state = "runaway"
			ent.runaway_timer = 5
			ent.following = nil
		end
	end
end

mobs:register_mob(FRY, {
	type = "animal",
	description = S("Fun Fry"),
	passive = true,
	attack_players = false,
	attack_npcs = false,
	runaway = true,
	damage = 0,
	hp_min = 6,
	hp_max = 8,
	armor = 100,
	collisionbox = { -0.25, 0, -0.25, 0.25, 1.1, 0.25 },
	visual = "mesh",
	mesh = "cavepatate_fun_fry.b3d",
	textures = { { "cavepatate_fun_fry.png" } },
	-- plages FRY_ANIMS de .claude/models_src/gen_fun_fry.py
	animation = {
		stand_start = 0, stand_end = 40, stand_speed = 20,
		walk_start = 50, walk_end = 70, walk_speed = 30,
		run_start = 80, run_end = 92, run_speed = 36,
		jump_start = 100, jump_end = 116, jump_speed = 30, jump_loop = false,
		die_start = 120, die_end = 140, die_speed = 25, die_loop = false,
	},
	makes_footstep_sound = true,
	sounds = { damage = "default_dig_crumbly", death = "default_dug_node" },
	walk_velocity = 1.5,
	run_velocity = 3.5,
	walk_chance = 60,
	jump = true,
	jump_height = 4,
	stepheight = 1.1,
	fear_height = 3,
	view_range = 8,
	follow = follow,
	drops = {
		{ name = name("potato_sticks"), chance = 1, min = 1, max = 2 },
	},
	water_damage = 0,
	lava_damage = 4,
	light_damage = 0,
	do_custom = fry_custom,
	do_punch = fry_punch,
	-- Mobs Redo garde les champs de l'entité d'un chargement à l'autre, pas les surcharges
	-- d'os : on oublie l'état du regard pour qu'il soit renvoyé.
	after_activate = function(self)
		self.fry_gaze, self.fry_blink, self.fry_cross, self.fry_eye_t = nil, nil, nil, nil
	end,
	-- les surcharges du regard tombent : l'animation die ferme alors les yeux. Avec on_die,
	-- Mobs Redo retirerait aussitôt le corps : on joue nous-mêmes l'animation die (sans
	-- death_anim, avant Mobs Redo 1.63, le corps est retiré comme avant).
	on_die = function(self)
		if self.object.set_bone_override then
			for _, bone in ipairs({ "pupil_r", "pupil_l", "lids" }) do
				self.object:set_bone_override(bone, nil)
			end
		end
		if self.death_anim then              -- Mobs Redo 1.63 et plus
			return self:death_anim()
		end
	end,
})

mobs:register_egg(FRY, S("Fun Fry"), util.tex("fun_fry_item"), 0)

-- Apparition -----------------------------------------------------------------------------

local HOME_CELLS = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 }, { 1, 1 }, { -1, -1 }, { 1, -1 }, { -1, 1 } }

--- Fait apparaître 2 ou 3 frites autour du marqueur d'une maisonnette, sur des cases
--- distinctes, s'il y en a moins de HOME_MIN à HOME_RANGE nœuds.
function cavepatate.spawn_fun_fries(pos)
	if core.get_node(pos).name ~= name("fun_fry_spawn") then
		return
	end
	local count = #fries_around(pos, HOME_RANGE)
	if count >= HOME_MIN then
		return
	end
	local start, want, placed = math.random(#HOME_CELLS), 2 + math.random(0, 1) - count, 0
	for k = 0, #HOME_CELLS - 1 do
		if placed >= want then
			break
		end
		local cell = HOME_CELLS[(start + k - 1) % #HOME_CELLS + 1]
		local p = { x = pos.x + cell[1], y = pos.y, z = pos.z + cell[2] }
		local def = core.registered_nodes[core.get_node(p).name]
		if def and not def.walkable then
			core.add_entity(p, FRY)
			placed = placed + 1
		end
	end
end

-- Chaque fois que le bloc d'une maisonnette devient actif. Avec le réglage par défaut
-- de Mobs Redo (remove_far_mobs), les frites sont retirées quand leur bloc se décharge :
-- le hameau se repeuple ainsi à chaque visite. Le générateur s'en charge lui-même pour
-- les blocs déjà actifs au moment où il pose le marqueur (mapgen.lua) : Luanti ne
-- garantit pas qu'un LBM voie ce que le générateur produit.
core.register_lbm({
	label = "Cavepatate: Fun Fries of the hamlets",
	name = name("fun_fry_homes"),
	nodenames = { name("fun_fry_spawn") },
	run_at_every_load = true,
	action = cavepatate.spawn_fun_fries,
})
