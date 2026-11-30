import re, sys
t = open(sys.argv[1]).read()
for cell, pin in [("ebufn_1","Z"),("ebufn_2","Z"),("einvn_0","Z"),("einvn_1","Z"),("mux2_1","A0"),
                  ("xor2_1","A"),("nand2_1","A"),("dfxtp_1","D"),("sdfxtp_1","D")]:
    i = t.find('cell ("sky130_fd_sc_hd__%s")' % cell); j = t.find('cell ("', i + 10); c = t[i:j]
    k = c.find('pin ("%s")' % pin); p = c[k:k + 6000]
    cap = re.search(r"\n\s*capacitance\s*:\s*([\d.]+)", p); area = re.search(r"area\s*:\s*([\d.]+)", c)
    print(cell, pin, "cap_pF", cap.group(1) if cap else None, "area_um2", area.group(1) if area else None)
