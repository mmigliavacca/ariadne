# Network simulators

Acquired on 2026-12-24 for the [ns-3 check](../plans/ns3-check.md). Nothing of them is copied in this repository.

| Tool | Version | Source | License | Used for |
|---|---|---|---|---|
| ns-3 | 3.49, commit `418210e` | [gitlab.com/nsnam/ns-3-dev](https://gitlab.com/nsnam/ns-3-dev) | GPL-2.0-only, some files under compatible licenses | Event-driven network simulation |
| lorawan module | commit `723a88a` | [signetlabdei/lorawan](https://github.com/signetlabdei/lorawan) | GPL-2.0-only | LoRa radio: airtime, half-duplex receiver, interference |

## License

* `simulation/ns3/relay-chain.cc` uses the code of ns-3, so it is marked GPL-2.0-only. The rest of the repository doesn't link to ns-3: `check.py` only starts the program and reads its output.
* **OMNeT++ was rejected.** Its [Academic Public License](https://github.com/omnetpp/omnetpp/blob/omnetpp-6.1.0/doc/License) is free only for noncommercial use, and counts the design of commercial networking products as commercial. FLoRa is LGPL-3.0, but needs OMNeT++.

## Installing

Ubuntu 24.04, with `g++`, `cmake`, `ninja-build` and `git`. The build takes about 3 minutes on 4 cores.

```
git clone --depth 1 -b ns-3.49 https://gitlab.com/nsnam/ns-3-dev.git ns3
git clone https://github.com/signetlabdei/lorawan.git ns3/contrib/lorawan
git -C ns3/contrib/lorawan checkout 723a88a694610c8d3ddc923383cd645a798814f1
ln -s REPOSITORY/simulation/ns3/relay-chain.cc ns3/scratch/
cd ns3 && ./ns3 configure -d optimized --enable-modules=lorawan --disable-examples --disable-tests && ./ns3 build
```

## Lessons

* The LoRa module has the sensitivity of a 125 kHz channel written in the code (-124 dBm at SF7). We pass margins over the sensitivity, added to that value.
* A receiver of the module hears a message only if it is already listening when the message starts.
