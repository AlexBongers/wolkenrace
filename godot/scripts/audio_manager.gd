extends Node
class_name AudioManager

# Handles crossfading fairy race music (all 4 tracks!), frame-rate-independent rushing wind loop,
# true global mute (silences music, SFX & wind cleanly), and musical combo-pitched fairy SFX!

var _sfx_streams: Dictionary = {}
var _sfx_pool: Array[AudioStreamPlayer] = []
var _pool_idx: int = 0
var _music_players: Dictionary = {}
var _wind_player: AudioStreamPlayer

var audio_muted: bool = false
var music_volume: float = 0.76
var sfx_volume: float = 0.92
var _active_track: String = ""
var _music_tween: Tween


static func _exp_alpha(rate: float, dt: float) -> float:
	return 1.0 - exp(-rate * dt)


func _load_audio(base_name: String, loop_stream: bool = false) -> AudioStream:
	var mp3_path := "res://assets/audio/%s.mp3" % base_name
	var wav_path := "res://assets/audio/%s.wav" % base_name
	var stream: AudioStream = null
	if ResourceLoader.exists(mp3_path):
		stream = load(mp3_path)
	elif ResourceLoader.exists(wav_path):
		stream = load(wav_path)
	if stream and loop_stream:
		if stream is AudioStreamMP3:
			(stream as AudioStreamMP3).loop = true
		elif stream is AudioStreamWAV:
			var ws := stream as AudioStreamWAV
			ws.loop_mode = AudioStreamWAV.LOOP_FORWARD
			ws.loop_begin = 0
			ws.loop_end = int(ws.get_length() * ws.mix_rate)
	return stream


func _ready() -> void:
	var sfx_names := [
		"countdown_tick", "countdown_go",
		"ring_gold", "ring_rainbow",
		"cloud_bounce", "cloud_boost",
		"wing_flap", "updraft",
		"victory_fanfare", "second_place",
		"ui_click", "fairy_select",
		"star_pickup", "slipstream",
		"overtake", "boost_start",
	]
	for n in sfx_names:
		var st := _load_audio(n, false)
		if st:
			_sfx_streams[n] = st

	for i in range(16):
		var p := AudioStreamPlayer.new()
		add_child(p)
		_sfx_pool.append(p)

	for mkey in [
		["menu", "menu_music"],
		["race_sunny", "race_sunny"],
		["race_sunset", "race_sunset"],
		["race_starry", "race_starry"],
	]:
		var mp := AudioStreamPlayer.new()
		mp.stream = _load_audio(mkey[1], true)
		mp.volume_db = -80.0
		add_child(mp)
		_music_players[mkey[0]] = mp

	_wind_player = AudioStreamPlayer.new()
	_wind_player.stream = _load_audio("wind_loop", true)
	_wind_player.volume_db = -80.0
	add_child(_wind_player)


func _exit_tree() -> void:
	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()
	for p in _sfx_pool:
		if is_instance_valid(p):
			p.stop()
			p.stream = null
	for mp in _music_players.values():
		if is_instance_valid(mp):
			(mp as AudioStreamPlayer).stop()
			(mp as AudioStreamPlayer).stream = null
	if _wind_player and is_instance_valid(_wind_player):
		_wind_player.stop()
		_wind_player.stream = null
	_sfx_streams.clear()


func _lin_to_db(v: float, base_db: float) -> float:
	if v <= 0.004:
		return -80.0
	return base_db + linear_to_db(v)


func set_muted(muted: bool) -> void:
	audio_muted = muted
	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()
	var eff := 0.0 if audio_muted else music_volume
	for k in _music_players.keys():
		var mp: AudioStreamPlayer = _music_players[k]
		mp.volume_db = _lin_to_db(eff, -10.0) if k == _active_track else -80.0
	if audio_muted:
		if _wind_player and _wind_player.playing:
			_wind_player.stop()
		for p in _sfx_pool:
			if p.playing:
				p.stop()


func play_music(mode: String) -> void:
	if not _music_players.has(mode):
		mode = "menu"
	if _active_track == mode and (_music_players[mode] as AudioStreamPlayer).playing:
		return
	_active_track = mode
	var eff := 0.0 if audio_muted else music_volume
	if _music_tween and _music_tween.is_valid():
		_music_tween.kill()
	_music_tween = create_tween().set_parallel(true)
	for k in _music_players.keys():
		var mp: AudioStreamPlayer = _music_players[k]
		if k == mode:
			if mp.stream and not mp.playing:
				mp.volume_db = -42.0 if not audio_muted else -80.0
				mp.play()
			_music_tween.tween_property(mp, "volume_db", _lin_to_db(eff, -10.0), 0.70)
		elif mp.playing:
			_music_tween.tween_property(mp, "volume_db", -80.0, 0.70)
	_music_tween.chain().tween_callback(func():
		for k2 in _music_players.keys():
			if k2 != _active_track:
				var mp2: AudioStreamPlayer = _music_players[k2]
				if mp2.playing:
					mp2.stop()
	)


func duck_music_for_fanfare(seconds: float = 2.8) -> void:
	if audio_muted or not _music_players.has(_active_track):
		return
	var mp: AudioStreamPlayer = _music_players[_active_track]
	var tw := create_tween()
	tw.tween_property(mp, "volume_db", -24.0, 0.18)
	tw.tween_interval(seconds)
	tw.tween_property(mp, "volume_db", _lin_to_db(music_volume, -10.0), 0.85)


func update_wind_speed(speed_norm: float, active: bool, delta: float = 0.016) -> void:
	if not _wind_player or not _wind_player.stream:
		return
	if audio_muted or not active or sfx_volume <= 0.005 or speed_norm < 0.08:
		if _wind_player.playing:
			_wind_player.volume_db = lerpf(_wind_player.volume_db, -80.0, _exp_alpha(10.0, delta))
			if _wind_player.volume_db < -62.0 or audio_muted:
				_wind_player.stop()
		return
	if not _wind_player.playing:
		_wind_player.volume_db = -48.0
		_wind_player.play()
	var target_db := _lin_to_db(sfx_volume * clampf(speed_norm, 0.0, 1.0), -14.0)
	_wind_player.volume_db = lerpf(_wind_player.volume_db, target_db, _exp_alpha(7.5, delta))
	_wind_player.pitch_scale = lerpf(_wind_player.pitch_scale, lerpf(0.76, 1.52, clampf(speed_norm, 0.0, 1.15)), _exp_alpha(8.0, delta))


func play_sfx(sfx_name: String, pitch: float = 1.0, vol_db: float = -3.0) -> void:
	if audio_muted or sfx_volume <= 0.005 or not _sfx_streams.has(sfx_name):
		return
	var p := _sfx_pool[_pool_idx]
	_pool_idx = (_pool_idx + 1) % _sfx_pool.size()
	p.stream = _sfx_streams[sfx_name]
	p.pitch_scale = clampf(pitch, 0.55, 1.95)
	p.volume_db = _lin_to_db(sfx_volume, vol_db)
	p.play()


func play_ring_pass(is_rainbow: bool, combo: int) -> void:
	var step := mini(maxi(combo - 1, 0), 8)
	var pitch := pow(2.0, float(step) * 1.15 / 12.0)
	if is_rainbow:
		play_sfx("ring_rainbow", clampf(pitch, 0.96, 1.38), -1.0)
	else:
		play_sfx("ring_gold", clampf(pitch, 0.95, 1.58), -2.0)


func play_star_pickup(total_stars: int) -> void:
	var step := mini(maxi(total_stars - 1, 0), 10)
	var pitch := pow(2.0, float(step) * 0.75 / 12.0)
	if _sfx_streams.has("star_pickup"):
		play_sfx("star_pickup", clampf(pitch, 0.96, 1.55), -2.5)
	else:
		play_sfx("ui_click", clampf(pitch, 1.0, 1.55), -2.5)


func play_slipstream() -> void:
	play_sfx("slipstream" if _sfx_streams.has("slipstream") else "wing_flap", 1.15, -2.0)


func play_overtake() -> void:
	play_sfx("overtake" if _sfx_streams.has("overtake") else "fairy_select", 1.05, -2.0)


func play_boost_start() -> void:
	play_sfx("boost_start" if _sfx_streams.has("boost_start") else "ring_rainbow", 1.0, -1.0)
