extends SceneTree
# Checks resources from engine_export.py against each res://art/<asset>/sheet.json.
# Run after importing: godot --headless --path <project> --fixed-fps 1000 -s res://godot_check.gd
# With --fixed-fps 1000 every process tick is exactly 1 ms, so playback timing is measured.
# Prints one JSON line {"ok", "checks", "failures"}; exit code 0 only when ok.

var checks := 0
var failures: Array[String] = []


func check(condition: bool, message: String) -> void:
	checks += 1
	if not condition:
		failures.append(message)


func playback(tag: Dictionary) -> Array:
	var order: Array = []
	for i in range(int(tag.from), int(tag.to) + 1):
		order.append(i)
	if tag.direction == "reverse":
		order.reverse()
	elif tag.direction == "pingpong":
		for i in range(int(tag.to) - 1, int(tag.from), -1):
			order.append(i)
	return order


func expected_animations(sheet: Dictionary) -> Dictionary:
	var result := {}
	if sheet.meta.frameTags.is_empty():
		result["default"] = {"order": range(sheet.frames.size()), "loop": false}
	for tag in sheet.meta.frameTags:
		result[tag.name] = {"order": playback(tag), "loop": tag.loop}
	return result


func rect_of(frame: Dictionary) -> Rect2:
	return Rect2(frame.frame.x, frame.frame.y, frame.frame.w, frame.frame.h)


func check_texture(dir: String, sheet: Dictionary) -> Texture2D:
	var texture: Texture2D = load(dir + "/sheet.png")
	check(texture != null, dir + ": sheet.png did not load")
	if texture == null:
		return null
	check(texture.get_size() == Vector2(sheet.meta.size.w, sheet.meta.size.h), dir + ": texture size")
	var imported := texture.get_image()
	check(not imported.has_mipmaps(), dir + ": imported texture has mipmaps")
	var raw := Image.load_from_file(ProjectSettings.globalize_path(dir + "/sheet.png"))
	imported.convert(Image.FORMAT_RGBA8)
	raw.convert(Image.FORMAT_RGBA8)
	var different := 0
	for y in raw.get_height():
		for x in raw.get_width():
			var a := raw.get_pixel(x, y)
			var b := imported.get_pixel(x, y)
			if a != b and not (a.a8 == 0 and b.a8 == 0):  # fix_alpha_border may recolor alpha-0 texels
				different += 1
	check(different == 0, "%s: import changed %d pixels (not lossless)" % [dir, different])
	var config := ConfigFile.new()
	check(config.load(dir + "/sheet.png.import") == OK, dir + ": no .import file")
	check(config.get_value("params", "compress/mode", -1) == 0, dir + ": import compress/mode is not Lossless")
	check(config.get_value("params", "mipmaps/generate", true) == false, dir + ": import generates mipmaps")
	return texture


func check_sprite(dir: String, name: String, sheet: Dictionary, texture: Texture2D) -> Dictionary:
	var frames: SpriteFrames = load("%s/%s.sprite_frames.tres" % [dir, name])
	check(frames != null, dir + ": SpriteFrames did not load")
	if frames == null:
		return {}
	var expected := expected_animations(sheet)
	var names := Array(frames.get_animation_names())
	names.sort()
	var wanted := expected.keys()
	wanted.sort()
	check(names == wanted, "%s: animations %s != %s" % [dir, names, wanted])
	for anim in expected:
		if not frames.has_animation(anim):
			continue
		var order: Array = expected[anim].order
		check(frames.get_frame_count(anim) == order.size(), "%s/%s: frame count" % [dir, anim])
		check(frames.get_animation_loop(anim) == expected[anim].loop, "%s/%s: loop flag" % [dir, anim])
		for i in min(order.size(), frames.get_frame_count(anim)):
			var source: Dictionary = sheet.frames[order[i]]
			var seconds := frames.get_frame_duration(anim, i) / frames.get_animation_speed(anim)
			check(roundi(seconds * 1000.0) == int(source.duration), "%s/%s[%d]: duration" % [dir, anim, i])
			var atlas := frames.get_frame_texture(anim, i) as AtlasTexture
			check(atlas != null and atlas.atlas == texture, "%s/%s[%d]: atlas texture" % [dir, anim, i])
			if atlas:
				check(atlas.region == rect_of(source), "%s/%s[%d]: region %s" % [dir, anim, i, atlas.region])
	var node := (load("%s/%s.tscn" % [dir, name]) as PackedScene).instantiate() as AnimatedSprite2D
	var pivot: Array = sheet.frames[0].pivot
	check(node.sprite_frames == frames, dir + ": scene uses another SpriteFrames")
	check(not node.centered and node.offset == Vector2(-pivot[0], -pivot[1]), dir + ": pivot offset")
	check(node.texture_filter == CanvasItem.TEXTURE_FILTER_NEAREST, dir + ": node filter is not nearest")
	node.free()
	return expected


func check_tiles(dir: String, name: String, sheet: Dictionary, texture: Texture2D) -> void:
	var tileset: TileSet = load("%s/%s.tileset.tres" % [dir, name])
	check(tileset != null and tileset.get_source_count() == 1, dir + ": TileSet with one source")
	if tileset == null:
		return
	var source := tileset.get_source(tileset.get_source_id(0)) as TileSetAtlasSource
	var first: Dictionary = sheet.frames[0].frame
	check(source.texture == texture, dir + ": tile texture")
	check(tileset.tile_size == Vector2i(first.w, first.h), dir + ": tile size")
	check(source.texture_region_size == Vector2i(first.w, first.h), dir + ": region size")
	check(source.get_tiles_count() == sheet.frames.size(), dir + ": tile count")
	var xs := {}
	var ys := {}
	for frame in sheet.frames:
		xs[int(frame.frame.x)] = true
		ys[int(frame.frame.y)] = true
	var columns := xs.keys()
	var rows := ys.keys()
	columns.sort()
	rows.sort()
	for frame in sheet.frames:
		var coords := Vector2i(columns.find(int(frame.frame.x)), rows.find(int(frame.frame.y)))
		check(source.has_tile(coords), "%s: no tile at %s" % [dir, coords])
		if source.has_tile(coords):
			check(Rect2(source.get_tile_texture_region(coords)) == rect_of(frame), "%s %s: region" % [dir, frame.filename])
			check(source.get_tile_data(coords, 0).get_custom_data("name") == frame.filename, "%s %s: name" % [dir, coords])


func check_atlas_textures(dir: String, sheet: Dictionary, texture: Texture2D) -> void:
	for frame in sheet.frames:
		var path := "%s/frames/%s.tres" % [dir, frame.filename]
		if not ResourceLoader.exists(path):
			continue
		var atlas: AtlasTexture = load(path)
		check(atlas.atlas == texture and atlas.region == rect_of(frame), path + ": atlas/region")


func measure(node: AnimatedSprite2D, anim: String, order: Array, sheet: Dictionary, loop: bool, dir: String) -> void:
	# Ticks are 1 ms. Record the tick of every frame change and of animation_finished.
	var changes: Array = []
	var finished: Array = []
	var record := func(): changes.append([node.frame, Engine.get_process_frames()])
	var done := func(): finished.append(Engine.get_process_frames())
	var total := 0
	for i in order:
		total += int(sheet.frames[i].duration)
	node.play(anim)
	var start := Engine.get_process_frames()
	node.frame_changed.connect(record)
	node.animation_finished.connect(done)
	while Engine.get_process_frames() < start + total + 40:
		await process_frame
	node.frame_changed.disconnect(record)
	node.animation_finished.disconnect(done)
	var expected: Array = []  # [frame index within the animation, ms since start]
	var at := 0
	for k in range(1, order.size() + (1 if loop else 0)):
		at += int(sheet.frames[order[k - 1]].duration)
		expected.append([k % order.size(), at])
	var observed := changes.slice(0, expected.size())
	check(observed.size() == expected.size(), "%s/%s: %d frame changes, expected %d" % [dir, anim, changes.size(), expected.size()])
	for k in observed.size():
		var drift: int = observed[k][1] - start - expected[k][1]
		check(observed[k][0] == expected[k][0] and abs(drift) <= 1,
			"%s/%s: change %d = %s at %d ms, expected %s" % [dir, anim, k, observed[k][0], observed[k][1] - start, expected[k]])
	if not loop:
		check(finished.size() == 1 and abs(finished[0] - start - total) <= 1, "%s/%s: finished at %s, expected %d" % [dir, anim, finished, total])
		check(node.frame == order.size() - 1, "%s/%s: one-shot does not hold its last frame" % [dir, anim])


func run() -> void:
	var timed: Array = []
	for asset in DirAccess.get_directories_at("res://art"):
		var dir := "res://art/" + asset
		var sheet: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(dir + "/sheet.json"))
		var texture := check_texture(dir, sheet)
		if texture == null:
			continue
		check_atlas_textures(dir, sheet, texture)
		if sheet.meta.usage == "tile":
			check_tiles(dir, asset, sheet, texture)
		else:
			timed.append([dir, asset, sheet, check_sprite(dir, asset, sheet, texture)])
	for item in timed:
		var node := (load("%s/%s.tscn" % [item[0], item[1]]) as PackedScene).instantiate() as AnimatedSprite2D
		root.add_child(node)
		for anim in item[3]:
			await measure(node, anim, item[3][anim].order, item[2], item[3][anim].loop, item[0])
		node.queue_free()
	print(JSON.stringify({"ok": failures.is_empty(), "checks": checks, "failures": failures}))
	quit(0 if failures.is_empty() else 1)


func _initialize() -> void:
	run()
