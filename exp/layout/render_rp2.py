# klayout -b -r render.py : rp2.gds -> rp2.png (sky130 drawing layers, no tech file needed)
import klayout.lay as lay, klayout.db as db
v = lay.LayoutView()
v.load_layout("rp2.gds", True)
cols = {(64,20):0x9fc5e8,(65,20):0x6aa84f,(66,20):0xcc0000,(66,44):0x222222,(67,20):0x8e7cc3,(67,44):0x444444,(68,20):0x3d85c6,(93,44):0xf1c232,(94,20):0xe69138}
it = v.begin_layers()
while not it.at_end():
    lp = it.current().dup()
    key = (lp.source_layer, lp.source_datatype)
    if key in cols:
        lp.fill_color = lp.frame_color = cols[key]; lp.visible = True; lp.dither_pattern = 1 if key[0] in (64,93,94) else 0
        lp.transparent = key[0] in (64,93,94)
    else:
        lp.visible = False
    v.set_layer_properties(it, lp); it.next()
v.set_config("background-color", "#ffffff")
v.max_hier(); v.zoom_fit()
v.save_image("rp2.png", 1400, 520)
