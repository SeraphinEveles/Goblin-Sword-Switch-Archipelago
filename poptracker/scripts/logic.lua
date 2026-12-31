local STRONG = {
  [2] = { "fire_sword", "rune_blade", "wave_sword", "cutlass", "soul_eater", "flamberge", "flame_wand", "excalibur", "dragonslayer", "midas_sword", "thunder_spear", "morning_star", "demon_blade", "chain_whip", "great_axe", "stardust_blade", "trident", "venom_blade", "katar" },
  [3] = { "excalibur", "dragonslayer", "midas_sword", "thunder_spear", "morning_star", "demon_blade", "chain_whip", "great_axe", "stardust_blade", "trident", "venom_blade", "katar" },
}
local POTIONS = { [4] = 2, [5] = 4, [6] = 6 }

local function has(code) return Tracker:ProviderCountForCode(code) > 0 end

function per_stage() return not has("opt_each") end

-- The worlds after the goal's world are not in the seed.
function in_seed(world)
  return tonumber(world) <= math.min(Tracker:FindObjectForCode("goal").CurrentStage + 3, 6)
end

local function strong_weapon(attack)
  if not has("opt_shop") then return true end -- the shop always sells one then
  for _, code in ipairs(STRONG[attack]) do
    if has(code) then return true end
  end
  return false
end

-- The same rules as the apworld's. A world that is open but tougher than you are ready for shows as out of logic.
function can_enter(world)
  world = tonumber(world)
  if Tracker:FindObjectForCode("worlds").CurrentStage < world - 1 then return AccessibilityLevel.None end
  local ready = Tracker:ProviderCountForCode("potion") >= (POTIONS[world] or 0)
  if world >= 3 then ready = ready and strong_weapon(world >= 5 and 3 or 2) end
  if world == 6 then ready = ready and has("morph_talisman") and has("power_bracer") end
  return ready and AccessibilityLevel.Normal or AccessibilityLevel.SequenceBreak
end
