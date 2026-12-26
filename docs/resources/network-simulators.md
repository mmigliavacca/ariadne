# Network simulators

Acquired on 2026-12-24 for the [ns-3 check](../plans/ns3-check.md) and the [OMNeT++ check](../plans/omnetpp-check.md). Nothing of them is copied in this repository.

| Tool | Version | Source | License | Used for |
|---|---|---|---|---|
| ns-3 | 3.49, commit `418210e` | [gitlab.com/nsnam/ns-3-dev](https://gitlab.com/nsnam/ns-3-dev) | GPL-2.0-only, some files under compatible licenses | Event-driven network simulation |
| lorawan module | commit `723a88a` | [signetlabdei/lorawan](https://github.com/signetlabdei/lorawan) | GPL-2.0-only | LoRa radio: airtime, half-duplex receiver, interference |
| OMNeT++ | 6.3.0 (core package) | [github.com/omnetpp/omnetpp](https://github.com/omnetpp/omnetpp/releases/tag/omnetpp-6.3.0) | Academic Public License: free only for noncommercial use | Event-driven network simulation |
| INET | 4.6.0 | [github.com/inet-framework/inet](https://github.com/inet-framework/inet/releases/tag/v4.6.0) | LGPL-3.0-or-later, some files under compatible licenses | Radio medium and packets for OMNeT++ |
| FLoRa | 1.3.2 | [github.com/mariuszslabicki/flora](https://github.com/mariuszslabicki/flora/releases/tag/v1.3.2) | LGPL-3.0 | LoRa radio: half-duplex receiver, interference |

## License

* `simulation/ns3/relay-chain.cc` uses the code of ns-3, so it is marked GPL-2.0-only. The rest of the repository doesn't link to ns-3: `check_network.py` only starts the program and reads its output.
* **OMNeT++ only while Ariadne is noncommercial.** Its [Academic Public License](https://github.com/omnetpp/omnetpp/blob/omnetpp-6.3.0/doc/License) counts the design of commercial networking products as commercial use. Martino stated on 2026-12-24 that the project is not commercial today. If that changes, stop using it or buy a license (OMNEST). ns-3 has no such limit.
* `simulation/omnetpp/` uses the code of INET and FLoRa, so it is marked LGPL-3.0-or-later.

## Installing ns-3

Ubuntu 24.04, with `g++`, `cmake`, `ninja-build` and `git`. The build takes about 3 minutes on 4 cores.

```
git clone --depth 1 -b ns-3.49 https://gitlab.com/nsnam/ns-3-dev.git ns3
git clone https://github.com/signetlabdei/lorawan.git ns3/contrib/lorawan
git -C ns3/contrib/lorawan checkout 723a88a694610c8d3ddc923383cd645a798814f1
ln -s REPOSITORY/simulation/ns3/relay-chain.cc ns3/scratch/
cd ns3 && ./ns3 configure -d optimized --enable-modules=lorawan --disable-examples --disable-tests && ./ns3 build
```

## Installing OMNeT++

Ubuntu 24.04, with `clang`, `lld`, `bison`, `flex`, `libxml2-dev`, `python3` with `numpy`, `scipy` and `pandas`. The builds take about 12 minutes on 4 cores. The graphical interface is not needed.

```
curl -LO https://github.com/omnetpp/omnetpp/releases/download/omnetpp-6.3.0/omnetpp-6.3.0-core.tgz && tar xf omnetpp-6.3.0-core.tgz
git clone --depth 1 -b v4.6.0 https://github.com/inet-framework/inet.git
git clone --depth 1 -b v1.3.2 https://github.com/mariuszslabicki/flora.git
cd omnetpp-6.3.0 && cp configure.user.dist configure.user   # set WITH_QTENV, WITH_OSG, WITH_OSGEARTH and WITH_PARSIM to no
source setenv && ./configure && make -j4 MODE=release base
cd ../inet && source setenv && opp_featuretool disable -f all
opp_featuretool enable -f PhysicalLayerCommon PhysicalLayerWirelessCommon Mobility Power Ipv4 Udp Queueing CsmaCaMac PhysicalEnvironment Loopback ApskRadio AckingMac OtherApplications Ieee802 Ieee8022 Ppp Ethernet ProtocolElement
make makefiles && make -j4 MODE=release
cd ../flora && INET_ROOT=../inet make makefiles && make -C src -j4 MODE=release
cd .. && OMNETPP=$PWD/omnetpp-6.3.0 INET=$PWD/inet FLORA=$PWD/flora REPOSITORY/simulation/omnetpp/build.sh BUILD_DIR
```

## Lessons

* The LoRa module has the sensitivity of a 125 kHz channel written in the code (-124 dBm at SF7). We pass margins over the sensitivity, added to that value.
* A receiver of the module hears a message only if it is already listening when the message starts.
* FLoRa computes the airtime of every message as if it carried 20 bytes (15 from a gateway), whatever its size. `SizedTransmitter` in `simulation/omnetpp/` replaces that.
* FLoRa knows only bandwidths of 125, 250 and 500 kHz. For any other it takes a sensitivity of -126.5 dBm, to which we add our margins.
* The receiver of FLoRa starts receiving a message even if it is under the sensitivity, and drops it at the end. `ChainReceiver` refuses it at once.
* Lists of values such as `${case=0..19}` work only in a file of OMNeT++, not on its command line.
