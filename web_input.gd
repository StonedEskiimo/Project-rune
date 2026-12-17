extends RefCounted
## Typing on phones in the browser version.
##
## iPhone Safari won't show its keyboard for Godot's own text boxes, so on the
## web we ask with the browser's native input box instead (keyboard included).
## On a PC or the desktop game this does nothing and the normal text boxes work.

static func needed() -> bool:
	return OS.has_feature("web")


## Shows the phone's input box. Returns the typed text, or null if cancelled.
static func ask(title: String, current := ""):
	if not needed():
		return null
	var js := "(function(){var r = window.prompt(%s, %s); return r === null ? '__cancelled__' : r;})()" % [
		JSON.stringify(title), JSON.stringify(current)]
	var result = JavaScriptBridge.eval(js, true)
	if result == null or str(result) == "__cancelled__":
		return null
	return str(result)


## Make a LineEdit ask with the phone's input box when it's tapped.
static func hook(edit: LineEdit, title: String) -> void:
	if not needed():
		return
	edit.virtual_keyboard_enabled = false
	edit.focus_entered.connect(func(): _ask_into(edit, title))


static func _ask_into(edit: LineEdit, title: String) -> void:
	edit.release_focus()
	var typed = ask(title, "" if edit.secret else edit.text)
	if typed != null:
		edit.text = typed
