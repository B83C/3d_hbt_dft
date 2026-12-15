# Two-die 3D view of a placement (KLayout 2.5D)

Placement only: the Open3DBench DEFs are placed, not routed, so cells show active, poly, contact and metal1 from the
NanGate45 cell layouts, plus the hybrid-bond pads and our DFT markers (tapped outbound nets, injector sites).

    python3 view3d/prep.py ibex 0.01 OUT                     # split DEF by die, HBT pads, DFT markers (from exp/)
    klayout -b -r view3d/build.py -rd plat=PLATFORM -rd work=OUT -rd name=ibex    # -> OUT/ibex_3d.gds
    klayout OUT/ibex_3d.gds                                   # then Tools > 2.5d View, load view3d/stack.lyd25

PLATFORM is Open3DBench's `flow/platforms/nangate45_3D` (lef/, gds/). Layers: die 0 on its own numbers (1 active,
9 poly, 10 contact, 11 metal1), die 1 on +100, hybrid-bond pads 200, tapped outbound nets 201 (die 0) / 211 (die 1),
injector sites 202 / 212. The GDS is about 60 MB for ibex (flattened), so it is not in git.
