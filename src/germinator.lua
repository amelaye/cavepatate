-- Germinator (Mobs Redo, sinon rien) : créature-patate de cave inoffensive et trouillarde,
-- d'après la planche de l'utilisatrice. Il a l'air inquiétant mais fait le mort quand on
-- arrive trop vite. On le tond (Germes luisants) et il digère les patates vénéneuses en
-- sève toxique : la première source renouvelable de l'une et des autres. Apprivoisé avec
-- des Patates vigoureuses, il se reproduit. Il vit dans les terriers du Bosquet et près
-- des autels des germes (marqueur cavepatate:germinator_spawn, enregistré dans nodes.lua
-- même sans Mobs Redo). Modèle et textures : .claude/models_src/gen_germinator.py.

local S = cavepatate.S
local util = cavepatate.util
local name = util.name

local mobs = rawget(_G, "mobs")
if not (mobs and mobs.register_mob) then
	return
end

local GERM = name("germinator")
local SPAWN = name("germinator_spawn")
local TEX = util.tex("germinator")
local SPROUTS = "^" .. util.tex("germinator_sprouts")
local EYES_OFF = "^" .. util.tex("germinator_eyes_off")

local SHEARS, NET, LASSO = "mobs:shears", "mobs:net", "mobs:lasso"
local BLIGHTED = name("blighted_potato")
local MIGHTY = name("mighty_potato")
local GLOW_SPROUT = name("glow_sprout")
local SAP = name("toxic_sap")
local POTATO = util.item_exists("farming:potato") and "farming:potato" or nil

local SCARE_RANGE = 5    -- un joueur debout qui bouge à cette distance le fait se figer...
local SCARE_SPEED = 1.5  -- ...s'il va plus vite que ça (nœuds/s ; on marche à 4)
local CALM_RANGE = 7     -- il se relève quand plus aucun joueur debout n'est à cette distance...
local CALM_DELAY = 2     -- ...depuis 2 à 4 s
local RISE_TIME = 0.5    -- durée de l'animation rise (12 images à 24 par seconde)
local FLEE_TIME = 6      -- frappé, il fuit sans faire le mort pendant ce temps
local REGROW = 300       -- repousse des germes après la tonte (s)
local DIGEST = 60        -- digestion d'une patate vénéneuse (s)
local TAME_FEED = 2      -- Patates vigoureuses pour l'apprivoiser, puis pour la reproduction
local HOME_RANGE = 12    -- un terrier fait apparaître des Germinators s'il n'y en a aucun ici
local TICK = 0.25

-- Textures superposées : corps, germes (sauf s'il est tondu), yeux éteints (quand il fait
-- le mort). germ_tex mémorise la dernière envoyée ; Mobs Redo remet base_texture à
-- l'activation et quand un petit grandit : on l'oublie alors (after_activate, on_grown).
local function look(self)
	local tex = TEX .. (self.germ_shorn and "" or SPROUTS) .. (self.germ_dead == "hidden" and EYES_OFF or "")
	if self.germ_tex ~= tex then
		self.germ_tex = tex
		self.object:set_properties({ textures = { tex } })
	end
end

-- Un joueur accroupi, qui tient de quoi le nourrir, ou son propriétaire ne l'effraie pas.
local function harmless(self, player)
	if player:get_player_control().sneak then
		return true
	end
	local item = player:get_wielded_item():get_name()
	if item == MIGHTY or item == BLIGHTED then
		return true
	end
	return self.tamed and self.owner == player:get_player_name()
end

local function play_dead(self)
	self.germ_dead, self.germ_calm = "hidden", nil
	self.state, self.following = "stand", nil
	self:set_velocity(0)
	self:set_animation("hide", true)
	look(self)
end

local function get_up(self)
	self.germ_dead, self.germ_rise, self.germ_calm = "rising", RISE_TIME, nil
	self:set_animation("rise", true)
	look(self)
end

-- Fait le mort si un joueur debout arrive trop vite ; se relève quand on l'a laissé.
local function fear(self, pos, dt)
	if self.germ_dead == "rising" then
		self.germ_rise = self.germ_rise - dt
		if self.germ_rise <= 0 then
			self.germ_dead, self.germ_rise = nil, nil
		end
		return
	end
	local scared, watched = false, false
	for _, obj in ipairs(core.get_objects_inside_radius(pos, CALM_RANGE)) do
		if obj:is_player() and not harmless(self, obj) then
			watched = true
			local v = obj:get_velocity()
			if v and v.x * v.x + v.z * v.z > SCARE_SPEED * SCARE_SPEED
					and vector.distance(pos, obj:get_pos()) <= SCARE_RANGE then
				scared = true
				break
			end
		end
	end
	if self.germ_dead ~= "hidden" then
		if scared then
			play_dead(self)
		end
	elseif watched then
		self.germ_calm = nil
	else
		self.germ_calm = (self.germ_calm or CALM_DELAY + math.random() * 2) - dt
		if self.germ_calm <= 0 then
			get_up(self)
		end
	end
end

local function toss(pos, item)
	local obj = core.add_item(vector.offset(pos, 0, 0.8, 0), item)
	if obj then
		obj:set_velocity({ x = math.random() - 0.5, y = 3.5, z = math.random() - 0.5 })
	end
end

-- Fin de la digestion : il rend une sève toxique, avec un petit bruit et des bulles vertes.
local function digested(pos)
	toss(pos, SAP)
	mobs:effect(vector.offset(pos, 0, 0.7, 0), 10, util.tex("toxic_sap"), 0.6, 1.2, 0.8, -3, 0, false)
	core.sound_play("default_dug_node", { pos = pos, gain = 0.5, max_hear_distance = 12 }, true)
end

-- Apprivoisé et sur l'ordre « suis-moi », il marche derrière son propriétaire : pour un
-- animal, Mobs Redo ne suit que qui tient sa nourriture (au-delà de 16 nœuds, il le
-- téléporte). Renvoie vrai quand il le mène.
local function follow_owner(self, pos)
	if not (self.tamed and self.order == "follow" and self.owner) then
		return false
	end
	local owner = core.get_player_by_name(self.owner)
	local target = owner and owner:get_pos()
	if not target or vector.distance(pos, target) > 16 then
		return false
	end
	if vector.distance(pos, target) > 3 then
		self:yaw_to_pos(target, 0)
		self:set_velocity(self.walk_velocity)
		self:set_animation("walk")
	else
		self:set_velocity(0)
		self:set_animation("stand")
	end
	return true
end

local function germ_custom(self, dtime)
	local pos = self.object:get_pos()
	if not pos or self.state == "die" then
		return
	end
	if self.germ_shorn then
		self.germ_shorn = self.germ_shorn - dtime
		if self.germ_shorn <= 0 then
			self.germ_shorn = nil
			look(self)
		end
	end
	if self.germ_digest then
		self.germ_digest = self.germ_digest - dtime
		if self.germ_digest <= 0 then
			self.germ_digest = nil
			digested(pos)
		end
	end
	if self.germ_flee then
		self.germ_flee = self.germ_flee - dtime
		if self.germ_flee <= 0 then
			self.germ_flee = nil
		end
	end
	self.germ_t = (self.germ_t or 0) + dtime
	if self.germ_t >= TICK then
		if not self.germ_flee then
			fear(self, pos, self.germ_t)
		end
		self.germ_t = 0
		self.germ_follow = not self.germ_dead and not self.germ_flee and follow_owner(self, pos)
	end
	if self.germ_follow and not self.germ_dead then
		return false
	end
	if self.germ_dead then
		-- figé : Mobs Redo ne le fait plus marcher (la gravité, elle, agit toujours)
		local v = self.object:get_velocity()
		if v then
			self.object:set_velocity({ x = 0, y = v.y, z = 0 })
		end
		return false
	end
end

-- Frappé, il se relève d'un bond s'il faisait le mort, et s'enfuit (runaway, Mobs Redo).
local function germ_punch(self)
	if self.germ_dead then
		self.germ_dead, self.germ_rise, self.germ_calm = nil, nil, nil
		look(self)
	end
	self.germ_flee = FLEE_TIME
end

local function take(clicker, pname, item)
	if not mobs.is_creative(pname) then
		item:take_item()
		clicker:set_wielded_item(item)
	end
end

local function germ_rightclick(self, clicker)
	if not (clicker and clicker:is_player()) then
		return
	end
	local pname = clicker:get_player_name()
	local item = clicker:get_wielded_item()
	local iname = item:get_name()
	local pos = self.object:get_pos()
	local allowed = not self.tamed or self.owner == pname or core.check_player_privs(pname, "protection_bypass")
	-- tonte : 1 à 3 Germes luisants, repousse en REGROW secondes
	if iname == SHEARS then
		if self.child or self.germ_shorn or not allowed then
			return
		end
		toss(pos, GLOW_SPROUT .. " " .. math.random(1, 3))
		if not mobs.is_creative(pname) then
			item:add_wear(650)                -- comme la tonte d'un mouton : une centaine de tontes
			clicker:set_wielded_item(item)
		end
		core.sound_play("default_dig_snappy", { pos = pos, gain = 0.8, max_hear_distance = 12 }, true)
		self.germ_shorn = REGROW
		look(self)
		return
	end
	-- repas : une Patate vénéneuse à la fois, digérée en DIGEST secondes
	if iname == BLIGHTED then
		if self.child or self.germ_digest then
			return
		end
		take(clicker, pname, item)
		core.sound_play("default_dig_crumbly", { object = self.object, gain = 0.8, max_hear_distance = 12 }, true)
		self.germ_digest = DIGEST
		return
	end
	-- Patate vigoureuse (apprivoiser, reproduction), étiquette : Mobs Redo
	if mobs:feed_tame(self, clicker, TAME_FEED, true, true) then
		return
	end
	if mobs:protect(self, clicker) then
		return
	end
	if iname == NET or iname == LASSO then
		mobs:capture_mob(self, clicker, 0, 25, 80, false, nil)
		return
	end
	-- son propriétaire, main vide : suis-moi / reste ici
	if self.tamed and self.owner == pname and item:is_empty() then
		if self.order == "follow" then
			self.order, self.state = "stand", "stand"
			self:set_velocity(0)
			core.chat_send_player(pname, S("The Germinator stays here."))
		else
			self.order = "follow"
			core.chat_send_player(pname, S("The Germinator follows you."))
		end
	end
end

-- Butin (Mobs Redo ne fait rien lâcher aux petits) : des pelures, des racines une fois sur
-- deux, ses germes s'il n'a pas été tondu, la sève qu'il digérait, et parfois une patate.
local function germ_drops(self)
	local list = { { name = name("potato_peel"), chance = 1, min = 1, max = 3 } }
	list[#list + 1] = { name = name("strong_root"), chance = 2, min = 1, max = 2 }
	if not self.germ_shorn then
		list[#list + 1] = { name = GLOW_SPROUT, chance = 1, min = 1, max = 2 }
	end
	if self.germ_digest then
		list[#list + 1] = { name = SAP, chance = 1, min = 1, max = 1 }
	end
	if POTATO then
		list[#list + 1] = { name = POTATO, chance = 2, min = 1, max = 1 }
	end
	return list
end

mobs:register_mob(GERM, {
	type = "animal",
	description = S("Germinator"),
	passive = true,
	attack_players = false,
	attack_npcs = false,
	runaway = true,
	damage = 0,
	hp_min = 12,
	hp_max = 16,
	armor = 100,
	collisionbox = { -0.4, 0, -0.4, 0.4, 0.75, 0.4 },
	selectionbox = { -0.55, 0, -0.55, 0.55, 1.0, 0.55 },
	visual = "mesh",
	mesh = "cavepatate_germinator.b3d",
	visual_size = { x = 0.8, y = 0.8 },
	textures = { { TEX .. SPROUTS } },
	-- plages ANIMS de .claude/models_src/gen_germinator.py
	animation = {
		stand_start = 0, stand_end = 40, stand_speed = 15,
		walk_start = 50, walk_end = 70, walk_speed = 25,
		run_start = 80, run_end = 92, run_speed = 30,
		hide_start = 100, hide_end = 112, hide_speed = 24, hide_loop = false,
		rise_start = 120, rise_end = 132, rise_speed = 24, rise_loop = false,
		die_start = 140, die_end = 160, die_speed = 20, die_loop = false,
	},
	makes_footstep_sound = true,
	sounds = { damage = "default_dig_crumbly", death = "default_dug_node" },
	walk_velocity = 1,
	run_velocity = 3,
	walk_chance = 40,
	jump = true,
	jump_height = 3,
	stepheight = 1.1,
	fear_height = 3,
	view_range = 8,
	follow = { MIGHTY, BLIGHTED },
	drops = germ_drops,
	water_damage = 0,
	lava_damage = 4,
	light_damage = 0,
	do_custom = germ_custom,
	do_punch = germ_punch,
	on_rightclick = germ_rightclick,
	-- Mobs Redo garde les champs de l'entité d'un chargement à l'autre (tonte, digestion),
	-- pas sa pose : il se réveille debout
	after_activate = function(self)
		self.germ_dead, self.germ_rise, self.germ_calm, self.germ_t, self.germ_tex = nil, nil, nil, nil, nil
		self.germ_follow = nil
		look(self)
	end,
	-- un petit qui grandit reprend la texture de base (Mobs Redo)
	on_grown = function(self)
		local pos = self.object:get_pos()
		if pos then
			self.object:set_pos(vector.offset(pos, 0, 0.1, 0))
		end
		self.germ_tex = nil
		look(self)
	end,
	-- avec on_die, Mobs Redo retirerait aussitôt le corps : on joue l'animation die
	on_die = function(self)
		if self.death_anim then              -- Mobs Redo 1.63 et plus
			return self:death_anim()
		end
	end,
})

mobs:register_egg(GERM, S("Germinator"), util.tex("germinator_item"), 0)

-- Apparition -----------------------------------------------------------------------------

local CELLS = { { 0, 0 }, { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 }, { 1, 1 }, { -1, -1 }, { 1, -1 }, { -1, 1 } }

local function free(p)
	local def = core.registered_nodes[core.get_node(p).name]
	return def and not def.walkable
end

--- Fait apparaître 1 Germinator (2 une fois sur trois) autour du marqueur d'un terrier,
--- s'il n'y en a aucun à HOME_RANGE nœuds.
function cavepatate.spawn_germinators(pos)
	if core.get_node(pos).name ~= SPAWN then
		return
	end
	for _, obj in ipairs(core.get_objects_inside_radius(pos, HOME_RANGE)) do
		local ent = obj:get_luaentity()
		if ent and ent.name == GERM then
			return
		end
	end
	local want, placed, start = math.random(3) == 1 and 2 or 1, 0, math.random(#CELLS)
	for k = 0, #CELLS - 1 do
		if placed >= want then
			break
		end
		local cell = CELLS[(start + k - 1) % #CELLS + 1]
		local p = { x = pos.x + cell[1], y = pos.y, z = pos.z + cell[2] }
		if free(p) and free(vector.offset(p, 0, 1, 0)) then
			core.add_entity(p, GERM)
			placed = placed + 1
		end
	end
end

-- Chaque fois que le bloc d'un terrier devient actif (comme les foyers des Fun frites ; le
-- générateur s'en charge pour les blocs déjà actifs, voir mapgen.lua).
core.register_lbm({
	label = "Cavepatate: Germinators of the dens",
	name = name("germinator_dens"),
	nodenames = { SPAWN },
	run_at_every_load = true,
	action = cavepatate.spawn_germinators,
})
