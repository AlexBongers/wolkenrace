extends RefCounted
class_name GameData

# Persistent save data, rich storybook course lighting palettes, difficulty tuning & mobile helpers.

const SAVE_PATH := "user://wolkenrace_save.json"

const FAIRY_STAR := "star"
const FAIRY_RAINBOW := "rainbow"

const COURSES := [
	{
		"id": 0,
		"name": "Zonne-Wolkenbaan",
		"subtitle": "Heldere daglucht & luchtballonnen",
		"trophy_name": "Gouden Zonnetrofee",
		"music": "race_sunny",
		# Balanced storybook daytime sky & lighting (warm key, cool fill, zero whiteout!)
		"sky_top": Color(0.09, 0.42, 0.90),
		"sky_mid": Color(0.28, 0.68, 0.98),
		"sky_horizon": Color(0.72, 0.90, 1.00),
		"ground_bottom": Color(0.32, 0.64, 0.94),
		"sun_color": Color(1.00, 0.94, 0.80),
		"sun_energy": 0.95,
		"sun_glow": 0.62,
		"fill_color": Color(0.84, 0.90, 1.00),
		"fill_energy": 0.34,
		"ambient_color": Color(0.74, 0.84, 0.98),
		"ambient_energy": 0.42,
		"cirrus_strength": 0.42,
		"cirrus_color": Color(1.00, 0.99, 0.95),
		"aurora_strength": 0.0,
		# Stylized cloud palette (creamy sunlit crown + soft sky-periwinkle belly)
		"cloud_top": Color(0.98, 0.98, 0.96),
		"cloud_mid": Color(0.88, 0.93, 0.99),
		"cloud_shadow": Color(0.56, 0.74, 0.95),
		"cloud_rim": Color(1.00, 0.96, 0.84),
		"sea_light": Color(0.94, 0.97, 1.00),
		"sea_shadow": Color(0.52, 0.76, 0.96),
		"sea_horizon": Color(0.68, 0.88, 1.00),
		"sea_highlight": Color(1.00, 0.98, 0.90),
		"fog_color": Color(0.70, 0.89, 1.00),
		"gem_color": Color(1.00, 0.82, 0.22),
		"accent": Color(0.16, 0.64, 0.98),
		"starry": false,
	},
	{
		"id": 1,
		"name": "Regenboog-Avond",
		"subtitle": "Gouden zonsondergang & dubbele regenboog",
		"trophy_name": "Regenboogbeker",
		"music": "race_sunset",
		# Dreamy cotton-candy golden hour (amethyst zenith -> coral-rose -> apricot gold)
		"sky_top": Color(0.28, 0.20, 0.62),
		"sky_mid": Color(0.78, 0.38, 0.62),
		"sky_horizon": Color(1.00, 0.68, 0.48),
		"ground_bottom": Color(0.58, 0.30, 0.54),
		"sun_color": Color(1.00, 0.80, 0.54),
		"sun_energy": 1.08,
		"sun_glow": 0.92,
		"fill_color": Color(0.92, 0.70, 0.92),
		"fill_energy": 0.36,
		"ambient_color": Color(0.96, 0.74, 0.82),
		"ambient_energy": 0.44,
		"cirrus_strength": 0.54,
		"cirrus_color": Color(1.00, 0.84, 0.68),
		"aurora_strength": 0.0,
		# Stylized golden-hour clouds (warm apricot crown + rosy lavender shadow!)
		"cloud_top": Color(1.00, 0.91, 0.80),
		"cloud_mid": Color(0.98, 0.74, 0.76),
		"cloud_shadow": Color(0.60, 0.40, 0.68),
		"cloud_rim": Color(1.00, 0.82, 0.52),
		"sea_light": Color(1.00, 0.84, 0.76),
		"sea_shadow": Color(0.66, 0.42, 0.66),
		"sea_horizon": Color(1.00, 0.66, 0.54),
		"sea_highlight": Color(1.00, 0.92, 0.70),
		"fog_color": Color(0.96, 0.66, 0.60),
		"gem_color": Color(1.00, 0.38, 0.72),
		"accent": Color(0.96, 0.40, 0.62),
		"starry": false,
	},
	{
		"id": 2,
		"name": "Sterrenhemel-Express",
		"subtitle": "Noorderlicht, maansikkel & Wolkenkasteel",
		"trophy_name": "Sterrenkroon-trofee",
		"music": "race_starry",
		# Velvety midnight-indigo night sky with glowing Aurora Borealis!
		"sky_top": Color(0.04, 0.06, 0.22),
		"sky_mid": Color(0.11, 0.16, 0.44),
		"sky_horizon": Color(0.24, 0.28, 0.62),
		"ground_bottom": Color(0.07, 0.10, 0.30),
		"sun_color": Color(0.84, 0.90, 1.00),
		"sun_energy": 0.86,
		"sun_glow": 0.38,
		"fill_color": Color(0.64, 0.72, 1.00),
		"fill_energy": 0.38,
		"ambient_color": Color(0.54, 0.64, 0.96),
		"ambient_energy": 0.48,
		"cirrus_strength": 0.0,
		"cirrus_color": Color(0.70, 0.82, 1.00),
		"aurora_strength": 0.92,
		# Moonlit clouds (silvery-periwinkle top + cozy royal-indigo belly — NEVER blinding white!)
		"cloud_top": Color(0.76, 0.84, 0.98),
		"cloud_mid": Color(0.48, 0.56, 0.84),
		"cloud_shadow": Color(0.20, 0.24, 0.50),
		"cloud_rim": Color(0.70, 0.96, 1.00),
		"sea_light": Color(0.46, 0.56, 0.86),
		"sea_shadow": Color(0.14, 0.18, 0.44),
		"sea_horizon": Color(0.22, 0.26, 0.58),
		"sea_highlight": Color(0.74, 0.88, 1.00),
		"fog_color": Color(0.18, 0.23, 0.52),
		"gem_color": Color(0.32, 0.88, 1.00),
		"accent": Color(0.44, 0.40, 0.98),
		"starry": true,
	},
]

# Difficulty levels: 0 = Rustig (1 star), 1 = Normaal (2 stars), 2 = Turbo (3 stars)
const DIFFICULTIES := [
	{
		"id": 0,
		"label": "Rustig",
		"stars": 1,
		"player_base_speed": 26.5,
		"player_max_speed": 47.0,
		"ai_base_speed": 24.8,
		"ai_ring_skill": 0.66,
		"rubber_behind_boost": 3.5,
		"rubber_ahead_ease": 5.0,
	},
	{
		"id": 1,
		"label": "Normaal",
		"stars": 2,
		"player_base_speed": 31.5,
		"player_max_speed": 56.0,
		"ai_base_speed": 30.6,
		"ai_ring_skill": 0.78,
		"rubber_behind_boost": 4.6,
		"rubber_ahead_ease": 4.3,
	},
	{
		"id": 2,
		"label": "Turbo",
		"stars": 3,
		"player_base_speed": 37.0,
		"player_max_speed": 65.0,
		"ai_base_speed": 36.5,
		"ai_ring_skill": 0.86,
		"rubber_behind_boost": 5.6,
		"rubber_ahead_ease": 3.4,
	},
]

var selected_fairy: String = FAIRY_STAR
var selected_course: int = 0
var selected_difficulty: int = 1
var simple_steering: bool = false
var music_muted: bool = false

# Saved progress
var trophies: Array = [false, false, false]
var best_times: Array = [0.0, 0.0, 0.0]
var total_wins: int = 0

static var force_mobile_profile: bool = false


static func is_mobile_device() -> bool:
	return force_mobile_profile or OS.has_feature("android") or OS.has_feature("ios") or OS.has_feature("mobile")


static func fairy_display_name(fairy_id: String) -> String:
	return "Sterrenvleugels" if fairy_id == FAIRY_STAR else "Regenboogvleugels"


static func other_fairy(fairy_id: String) -> String:
	return FAIRY_RAINBOW if fairy_id == FAIRY_STAR else FAIRY_STAR


static func format_time(sec: float) -> String:
	if sec <= 0.1:
		return "--"
	return "%.1fs" % sec


func load_save() -> void:
	if not FileAccess.file_exists(SAVE_PATH):
		return
	var f := FileAccess.open(SAVE_PATH, FileAccess.READ)
	if not f:
		return
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if not (parsed is Dictionary):
		return
	var d: Dictionary = parsed
	selected_fairy = str(d.get("selected_fairy", FAIRY_STAR))
	if selected_fairy != FAIRY_STAR and selected_fairy != FAIRY_RAINBOW:
		selected_fairy = FAIRY_STAR
	selected_course = clampi(int(d.get("selected_course", 0)), 0, COURSES.size() - 1)
	selected_difficulty = clampi(int(d.get("selected_difficulty", 1)), 0, DIFFICULTIES.size() - 1)
	simple_steering = bool(d.get("simple_steering", false))
	music_muted = bool(d.get("music_muted", false))
	total_wins = int(d.get("total_wins", 0))
	var tr = d.get("trophies", [false, false, false])
	if tr is Array:
		for i in range(mini(tr.size(), 3)):
			trophies[i] = bool(tr[i])
	var bt = d.get("best_times", [0.0, 0.0, 0.0])
	if bt is Array:
		for i in range(mini(bt.size(), 3)):
			best_times[i] = float(bt[i])


func save_progress() -> void:
	var d := {
		"selected_fairy": selected_fairy,
		"selected_course": selected_course,
		"selected_difficulty": selected_difficulty,
		"simple_steering": simple_steering,
		"music_muted": music_muted,
		"trophies": trophies,
		"best_times": best_times,
		"total_wins": total_wins,
	}
	var f := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	if f:
		f.store_string(JSON.stringify(d, "\t"))
		f.close()


func record_finish(course_id: int, won: bool, finish_time: float) -> Dictionary:
	var newly_earned := false
	var new_record := false
	var prev_best := float(best_times[course_id])
	if won:
		total_wins += 1
		if not bool(trophies[course_id]):
			trophies[course_id] = true
			newly_earned = true
	if finish_time > 1.0:
		if prev_best <= 0.0 or finish_time < prev_best:
			best_times[course_id] = finish_time
			new_record = (prev_best > 0.0)
	save_progress()
	return {
		"newly_earned_trophy": newly_earned,
		"new_record": new_record,
		"best_time": float(best_times[course_id]),
	}


func trophy_count() -> int:
	var c := 0
	for t in trophies:
		if bool(t):
			c += 1
	return c
