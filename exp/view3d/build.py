# klayout -b -r build.py -rd plat=PLATFORM_DIR -rd work=OUTDIR -rd name=DESIGN
# Two-die stack in one GDS for KLayout's 2.5D view (and gds2gltf): die 0 on its own layers (active..metal1), die 1
# on layer + 100, hybrid-bond terminals on 200/0, DFT markers: tapped outbound nets 201/0 (die 0) and 211/0 (die 1),
# injector sites 202/0 and 212/0. Cells come from the NanGate45 GDS via the LEF/DEF reader.
import klayout.db as db

dbu_um = 1000.0  # GDS units per um in the output (DEF is 2000 per um)
lef = [f"{plat}/lef/NangateOpenCellLibrary.tech.lef", f"{plat}/lef/NangateOpenCellLibrary.macro.lef"]
out = db.Layout(); out.dbu = 1.0 / dbu_um
top = out.create_cell(f"{name}_3d")


def read_die(d):
    ly = db.Layout()
    opt = db.LoadLayoutOptions()
    cfg = opt.lefdef_config
    cfg.lef_files = lef
    cfg.macro_layout_files = [f"{plat}/gds/NangateOpenCellLibrary.gds"]
    cfg.read_lef_with_def = False
    cfg.produce_cell_outlines = False
    ly.read(f"{work}/die{d}.def", opt)
    t = ly.top_cell(); t.flatten(True)
    for li in ly.layer_indexes():
        info = ly.get_info(li)
        if info.layer > 60 or info.layer in (0,):
            continue
        tl = out.layer(info.layer + 100 * d, 0)
        assert abs(ly.dbu - out.dbu) < 1e-12
        for sh in t.shapes(li).each():
            top.shapes(tl).insert(sh)
    return ly


for d in (0, 1):
    read_die(d)


def boxes(layer, pts, half_um):
    li = out.layer(layer, 0); h = int(half_um * dbu_um)
    for x, y in pts:
        X, Y = int(x / 2000.0 * dbu_um), int(y / 2000.0 * dbu_um)
        top.shapes(li).insert(db.Box(X - h, Y - h, X + h, Y + h))


boxes(200, [tuple(map(int, l.split())) for l in open(f"{work}/hbt.txt")], 0.25)
mk = {(k, int(d)): [] for k in ("tap", "inj") for d in (0, 1)}
for l in open(f"{work}/markers.txt"):
    k, d, x, y = l.split(); mk[(k, int(d))].append((int(x), int(y)))
boxes(201, mk[("tap", 0)], 0.6); boxes(211, mk[("tap", 1)], 0.6)
boxes(202, mk[("inj", 0)], 0.35); boxes(212, mk[("inj", 1)], 0.35)
out.write(f"{work}/{name}_3d.gds")
print("layers:", sorted((out.get_info(i).layer, out.get_info(i).datatype) for i in out.layer_indexes()))
