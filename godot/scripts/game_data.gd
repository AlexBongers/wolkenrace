extends RefCounted
class_name GameData

# Persistent save data, course definitions, difficulty tuning & mobile helpers for Wolkenrace.

const SAVE_PATH := "user://wolkenrace_save.json"

const FAIRY_STAR := "star"
const FAIRY_RAINBOW := "rainbow"

const COURSES := [
	{
		"id": 0,
		"name": "Zonne-Wolkenbaan",
		"trophy_name": "Gouden Zonnetrofee",
		"music": "race_sunny",
		"sky_top": Color(0.12, 0.50, 0.96),
		"sky_horizon": Color(0.56, 0.84, 1.0),
		"ground_bottom": Color(0.32, 0.66, 0.94),
		"sun_color": Color(1.0, 0.96, 0.84),
		"sun_energy": 1.05,
		"ambient_color": Color(0.68, 0.84, 1.0),
		"ambient_energy": 0.48,
		"sea_light": Color(0.95, 0.98, 1.0),
		"sea_shadow": Color(0.52, 0.78, 0.98),
		"sea_horizon": Color(0.48, 0.80, 1.0),
		"fog_color": Color(0.64, 0.86, 1.0),
		"gem_color": Color(1.0, 0.82, 0.22),
		"accent": Color(0.18, 0.68, 0.98),
		"starry": false,
	},
	{
		"id": 1,
		"name": "Regenboog-Avond",
		"trophy_name": "Regenboogbeker",
		"music": "race_sunny",
		"sky_top": Color(0.42, 0.30, 0.78),
		"sky_horizon": Color(1.0, 0.62, 0.56),
		"ground_bottom": Color(0.78, 0.44, 0.62),
		"sun_color": Color(1.0, 0.82, 0.62),
		"sun_energy": 1.45,
		"ambient_color": Color(1.0, 0.78, 0.86),
		"ambient_energy": 0.70,
		"sea_light": Color(1.0, 0.88, 0.84),
		"sea_shadow": Color(0.84, 0.56, 0.72),
		"sea_horizon": Color(1.0, 0.68, 0.62),
		"fog_color": Color(0.98, 0.72, 0.70),
		"gem_color": Color(1.0, 0.38, 0.72),
		"accent": Color(0.98, 0.44, 0.66),
		"starry": false,
	},
	{
		"id": 2,
		"name": "Sterrenhemel-Express",
		"trophy_name": "Sterrenkroon-trofee",
		"music": "race_starry",
		"sky_top": Color(0.06, 0.09, 0.28),
		"sky_horizon": Color(0.24, 0.30, 0.64),
		"ground_bottom": Color(0.10, 0.14, 0.36),
		"sun_color": Color(0.84, 0.90, 1.0),
		"sun_energy": 1.15,
		"ambient_color": Color(0.54, 0.66, 0.98),
		"ambient_energy": 0.72,
		"sea_light": Color(0.56, 0.68, 0.98),
		"sea_shadow": Color(0.18, 0.24, 0.52),
		"sea_horizon": Color(0.26, 0.32, 0.66),
		"fog_color": Color(0.20, 0.26, 0.56),
		"gem_color": Color(0.32, 0.88, 1.0),
		"accent": Color(0.46, 0.42, 1.0),
		"starry": true,
	},
]

# Difficulty levels: 0 = Rustig (1 star), 1 = Normaal (2 stars), 2 = Turbo (3 stars)
const DIFFICULTIES := [
	{
		"id": 0,
		"label": "Rustig",
		"stars": 1,
		"player_base_speed": 26.0,
		"player_max_speed": 46.0,
		"ai_base_speed": 24.5,
		"ai_ring_skill": 0.68,
		"rubber_behind_boost": 3.5,
		"rubber_ahead_ease": 4.8,
	},
	{
		"id": 1,
		"label": "Normaal",
		"stars": 2,
		"player_base_speed": 31.0,
		"player_max_speed": 55.0,
		"ai_base_speed": 30.2,
		"ai_ring_skill": 0.78,
		"rubber_behind_boost": 4.6,
		"rubber_ahead_ease": 4.2,
	},
	{
		"id": 2,
		"label": "Turbo",
		"stars": 3,
		"player_base_speed": 36.5,
		"player_max_speed": 64.0,
		"ai_base_speed": 36.2,
		"ai_ring_skill": 0.86,
		"rubber_behind_boost": 5.5,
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


static func is_mobile_device() -> bool:
	return OS.has_feature("android") or OS.has_feature("ios") or OS.has_feature("mobile")


static func fairy_display_name(fairy_id: String) -> String:
	return "Sterrenvleugels" if fairy_id == FAIRY_STAR else "Regenboogvleugels"


static func other_fairy(fairy_id: String) -> String:
	return FAIRY_RAINBOW if fairy_id == FAIRY_STAR else FAIRY_STAR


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


func record_finish(course_id: int, won: bool, finish_time: float) -> bool:
	var newly_earned := false
	if won:
		total_wins += 1
		if not bool(trophies[course_id]):
			trophies[course_id] = true
			newly_earned = true
	if finish_time > 1.0:
		var prev := float(best_times[course_id])
		if prev <= 0.0 or finish_time < prev:
			best_times[course_id] = finish_time
	save_progress()
	return newly_earned


func trophy_count() -> int:
	var c := 0
	for t in trophies:
		if bool(t):
			c += 1
	return c
