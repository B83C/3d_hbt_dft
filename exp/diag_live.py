from nltypes import Gates, Net


def live_nets(outputs: list[Net], gates: Gates) -> set[Net]:
    """Nets in the transitive fan-in of outputs: the logic that can reach an observation point."""
    live: set[Net] = set()
    st = list(outputs)
    while st:
        n = st.pop()
        if n not in live:
            live.add(n)
            if n in gates:
                st.extend(gates[n][1])
    return live
