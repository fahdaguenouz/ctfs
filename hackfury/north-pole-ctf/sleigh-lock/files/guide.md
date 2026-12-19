# Sleigh Lock field guide

The workshop lock encodes a short code one bit at a time. Each bit is loaded as a single qubit and run through the lock's gate circuit, and the resulting state vector is written to the dump. The lock pushes each finished qubit onto a stack before saving, so the dump holds the states most recent first.

The lock uses two standard single-qubit gates.

Pauli-X (bit flip):

```
X = [ 0  1 ]
    [ 1  0 ]
```

Hadamard (superposition):

```
H = (1/sqrt(2)) [ 1  1 ]
                [ 1 -1 ]
```

A qubit state is a length-two vector. `sleigh_lock.npy` is a plain NumPy float array of shape `(N, 2)`: one row per stored qubit, in the lock's save order. Load it with `numpy.load`.
