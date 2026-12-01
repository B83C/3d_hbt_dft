def live_nets(outputs, gates):
    live, st = set(), list(outputs)
    while st:
        n = st.pop()
        if n not in live:
            live.add(n)
            if n in gates:
                st.extend(gates[n][1])
    return live
