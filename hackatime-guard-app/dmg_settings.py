# dmgbuild settings: the drag-and-drop installer window (app on the left, Applications on the right)
import os
app = defines.get("app", "dist/Hackatime Guard.app")          # noqa: F821  (dmgbuild injects `defines`)
appname = os.path.basename(app)

format = "UDZO"
files = [app]
symlinks = {"Applications": "/Applications"}
icon = "build/icon.icns"                                        # the mounted disk's icon
background = "assets/dmg-background.png"                        # 1320x800 @144dpi = 660x400 pt
window_rect = ((200, 140), (660, 400))
default_view = "icon-view"
show_status_bar = False
show_tab_view = False
show_toolbar = False
show_pathbar = False
show_sidebar = False
icon_size = 128
text_size = 13
label_pos = "bottom"
arrange_by = None
icon_locations = {appname: (170, 200), "Applications": (490, 200)}
