extends SceneTree
func _init():
	var fouten := 0
	for pad in ["res://speler.glb", "res://jeep.glb"]:
		var ps: PackedScene = load(pad)
		var root = ps.instantiate()
		get_root().add_child(root)
		var ap: AnimationPlayer = root.find_children("*", "AnimationPlayer", true, false)[0]
		var lijst := ap.get_animation_list()
		print(pad, " animaties: ", lijst.size())
		var sk := root.find_children("*", "Skeleton3D", true, false)
		if pad.ends_with("speler.glb"):
			for c in ["stil","lopen","rennen","dood1","rollen","klimmen","zij_links","stoppen"]:
				if not ap.has_animation(c): print("FAIL ontbreekt ", c); fouten += 1
			var skel: Skeleton3D = sk[0]
			var bot := -1
			for i in skel.get_bone_count():
				if skel.get_bone_name(i).ends_with("LeftUpLeg"): bot = i
			ap.play("lopen"); ap.seek(0.0, true)
			var a := skel.get_bone_pose_rotation(bot)
			ap.seek(0.3, true)
			var b := skel.get_bone_pose_rotation(bot)
			print("dij draait mee: ", a.angle_to(b))
			if a.angle_to(b) < 0.05: print("FAIL beweegt niet"); fouten += 1
		else:
			var an = ap.get_animation("wielen_draaien")
			print("loop-modus wielen: ", an.loop_mode, " lengte ", an.length)
			if an.loop_mode == Animation.LOOP_NONE: print("FAIL geen lus"); fouten += 1
			var wiel: Node3D = root.find_child("WielLV", true, false)
			ap.play("wielen_draaien"); ap.seek(0.0, true)
			var q0 = wiel.quaternion
			ap.seek(0.25, true)
			print("wiel draait: ", q0.angle_to(wiel.quaternion))
			if q0.angle_to(wiel.quaternion) < 0.5: print("FAIL wiel draait niet"); fouten += 1
		root.queue_free()
	print("GODOT-TEST ", "PASS" if fouten == 0 else "FAIL")
	quit(1 if fouten else 0)
