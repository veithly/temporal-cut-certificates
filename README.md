# Temporal Cut Certificates

Find the minimum number of directed events that must be deleted to separate
a starting vertex from a destination at a fixed deadline. Every event takes
one tick, and waiting is allowed. Simultaneous events cannot be chained;
duplicate events are separate capacity-one connections.

    >>> from temporal_cut_certificates import TemporalNetwork
    >>> g = TemporalNetwork(3, 2, [(0, 0, 1), (1, 1, 2), (1, 0, 2)])
    >>> cert = g.minimum_cut(0, 2)
    >>> cert.value, g.verify(0, 2, cert)
    (2, True)

Vertices are numbered from zero. Every event is a triple
`(departure_tick, tail, head)`; delivery occurs at `departure_tick+1`.
The compressed network retains only incident event times and endpoints.
Increasing times at the same vertex are linked by waiting arcs with more
capacity than deleting every event would cost. The implementation uses
Edmonds–Karp on this compressed graph. Cost is independent of the length of
idle spans; very large graphs can still be expensive.

A certificate contains an entry time for every vertex (the source enters at
zero and the sink never enters). Its crossed events give an upper bound.
A capacity-respecting flow of the same value gives a lower bound. Verification
does not run a flow search. Python 3.10+, standard library only, MIT license.

Run `python -B -m unittest` and `python -B -m doctest README.md`.
The differential tests enumerate every legal entry-time assignment for 650
independent small networks.
