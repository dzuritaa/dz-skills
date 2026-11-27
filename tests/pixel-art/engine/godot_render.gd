extends SceneTree
# Renders the generated resources with a real driver and compares screen pixels with the atlas.
# godot --path <project> --rendering-driver vulkan -s res://godot_render.gd -- <screenshot.png>
# At a 1280x720 window (identity canvas transform) every sprite, mirrored sprite, tile and icon
# must match its source frame exactly at integer scale, pivot on the node origin, with a clean
# 1px ring around it. At any window size every screen pixel must be the clear color or an exact
# palette color, i.e. nearest filtering, no blending or atlas bleed.

const CLEAR := Color8(255, 0, 255)
var checks := 0
var failures: Array[String] = []
var expectations: Array = []  # [label, source image, source rect, pivot, position, scale]


func check(condition: bool, message: String) -> void:
	checks += 1
	if not condition:
		failures.append(message)


func sheet_of(asset: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string("res://art/%s/sheet.json" % asset))


func raw_image(asset: String) -> Image:
	var image := Image.load_from_file(ProjectSettings.globalize_path("res://art/%s/sheet.png" % asset))
	image.convert(Image.FORMAT_RGBA8)
	return image


func expect(label: String, asset: String, frame: Dictionary, pivot: Vector2i, at: Vector2i, scale: Vector2i) -> void:
	var r: Dictionary = frame.frame
	expectations.append([label, raw_image(asset), Rect2i(r.x, r.y, r.w, r.h), pivot, at, scale])


func add_sprite(asset: String, at: Vector2i, scale: Vector2i) -> void:
	var node := (load("res://art/%s/%s.tscn" % [asset, asset]) as PackedScene).instantiate() as AnimatedSprite2D
	var sheet := sheet_of(asset)
	var index := 1 if node.sprite_frames.get_frame_count(node.animation) > 1 else 0
	node.frame = index  # a non-first frame proves the region, not just the first cell
	node.position = at
	node.scale = scale
	root.add_child(node)
	var source := index  # expected frame from the manifest, independent of the generated resource
	for tag in sheet.meta.frameTags:
		if tag.name == node.animation:
			source = int(tag.to) - index if tag.direction == "reverse" else int(tag.from) + index
	var frame: Dictionary = sheet.frames[source]
	expect("%s x%s" % [asset, scale], asset, frame, Vector2i(frame.pivot[0], frame.pivot[1]), at, scale)


func build() -> void:
	RenderingServer.set_default_clear_color(CLEAR)
	add_sprite("character", Vector2i(100, 200), Vector2i(4, 4))
	add_sprite("attack", Vector2i(330, 200), Vector2i(4, 4))
	add_sprite("attack", Vector2i(700, 200), Vector2i(-4, 4))  # mirror with scale.x, pivot stays
	add_sprite("slime", Vector2i(900, 200), Vector2i(4, 4))
	add_sprite("slimedirs", Vector2i(1100, 200), Vector2i(3, 3))
	var fractional := (load("res://art/slime/slime.tscn") as PackedScene).instantiate() as Node2D
	fractional.position = Vector2(1100, 650)
	fractional.scale = Vector2(1.5, 1.5)  # palette-only check: uneven pixels, but no blending
	root.add_child(fractional)
	var sheet := sheet_of("tiles")
	var layer := TileMapLayer.new()
	layer.tile_set = load("res://art/tiles/tiles.tileset.tres")
	layer.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	layer.position = Vector2(40, 300)
	layer.scale = Vector2(4, 4)
	root.add_child(layer)
	var source := layer.tile_set.get_source(layer.tile_set.get_source_id(0)) as TileSetAtlasSource
	for k in sheet.frames.size():
		var frame: Dictionary = sheet.frames[k]
		var coords := Vector2i(-1, -1)
		for i in source.get_tiles_count():
			var id := source.get_tile_id(i)
			if source.get_tile_data(id, 0).get_custom_data("name") == frame.filename:
				coords = id
		layer.set_cell(Vector2i(2 * k, 0), layer.tile_set.get_source_id(0), coords)
		expect("tile " + frame.filename, "tiles", frame, Vector2i.ZERO, Vector2i(40 + 128 * k, 300), Vector2i(4, 4))
	var icons := sheet_of("icons")
	for k in icons.frames.size():  # items/icons: one AtlasTexture resource per frame
		var frame: Dictionary = icons.frames[k]
		var sprite := Sprite2D.new()
		sprite.texture = load("res://art/icons/frames/%s.tres" % frame.filename)
		sprite.centered = false
		sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		sprite.position = Vector2(40 + 60 * k, 420)
		sprite.scale = Vector2(3, 3)
		root.add_child(sprite)
		expect("icon " + frame.filename, "icons", frame, Vector2i.ZERO, Vector2i(40 + 60 * k, 420), Vector2i(3, 3))


func compare(shot: Image) -> void:
	for item in expectations:
		var label: String = item[0]
		var image: Image = item[1]
		var rect: Rect2i = item[2]
		var pivot: Vector2i = item[3]
		var at: Vector2i = item[4]
		var scale: Vector2i = item[5]
		var sx := absi(scale.x)
		var left := at.x - pivot.x * scale.x if scale.x > 0 else at.x + (rect.size.x - pivot.x) * scale.x
		var top := at.y - pivot.y * scale.y
		var wrong := 0
		for py in range(top - 1, top + rect.size.y * scale.y + 1):
			for px in range(left - 1, left + rect.size.x * sx + 1):
				var u := floori(float(px - left) / sx)
				var v := floori(float(py - top) / scale.y)
				var want := CLEAR
				if u >= 0 and v >= 0 and u < rect.size.x and v < rect.size.y:
					var su := u if scale.x > 0 else rect.size.x - 1 - u
					var source := image.get_pixel(rect.position.x + su, rect.position.y + v)
					want = source if source.a8 == 255 else CLEAR
				if shot.get_pixel(px, py) != want:
					wrong += 1
		check(wrong == 0, "%s: %d screen pixels differ from the source frame" % [label, wrong])


func run() -> void:
	build()
	for i in 6:
		await process_frame
	await RenderingServer.frame_post_draw
	var shot := root.get_texture().get_image()
	shot.convert(Image.FORMAT_RGBA8)
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		shot.save_png(args[0])
	var palette := {CLEAR.to_html(false): true}
	for asset in DirAccess.get_directories_at("res://art"):
		for color in sheet_of(asset).meta.palette:
			palette[Color(color).to_html(false)] = true
	var off_palette := 0
	for y in shot.get_height():
		for x in shot.get_width():
			if not palette.has(shot.get_pixel(x, y).to_html(false)):
				off_palette += 1
	check(off_palette == 0, "%d screen pixels are not palette colors (filtering or blending)" % off_palette)
	var exact := shot.get_size() == Vector2i(1280, 720)
	if exact:
		compare(shot)
	print(JSON.stringify({"ok": failures.is_empty(), "checks": checks, "failures": failures,
		"screen": [shot.get_width(), shot.get_height()], "exact_compare": exact,
		"driver": RenderingServer.get_current_rendering_driver_name(),
		"adapter": RenderingServer.get_video_adapter_name()}))
	quit(0 if failures.is_empty() else 1)


func _initialize() -> void:
	run()
