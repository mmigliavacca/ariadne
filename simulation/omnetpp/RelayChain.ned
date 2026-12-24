// SPDX-License-Identifier: LGPL-3.0-or-later
//
// The scheduled relay chain in OMNeT++, with the LoRa radio of FLoRa.
// Use: docs/plans/omnetpp-check.md and simulation/check_network.py.
package ariadne;

import flora.LoRa.LoRaRadio;
import flora.LoRaPhy.LoRaAnalogModel;
import flora.LoRaPhy.LoRaMedium;
import flora.LoRaPhy.LoRaReceiver;
import flora.LoRaPhy.LoRaTransmitter;
import inet.mobility.static.StationaryMobility;

// Reads one network from the file of check_network.py, works out the turns, and writes the result.
simple Observer
{
    parameters:
        string caseFile;
        string resultFile;
        int case; // position in the file, from 0
        int outBytes;
        int backBytes;
        double bandwidth @unit(Hz);
        double pause @unit(s);
        @class(Observer);
}

// The rules of the protocol. It knows the map, its own clock and the bytes it receives.
simple ChainNode
{
    parameters:
        double errorPpm; // clock, fast or slow
        double timestampError @unit(s);
        double listenEarly @unit(s);
        @class(ChainNode);
    gates:
        input fromRadio;
        output toRadio;
}

// FLoRa takes every message as 20 bytes long: this one uses the real size.
module SizedTransmitter extends LoRaTransmitter
{
    parameters:
        @class(SizedTransmitter);
}

// FLoRa tries to receive messages under the sensitivity, and counts overlaps with the help of its MAC layer.
module ChainReceiver extends LoRaReceiver
{
    parameters:
        @class(ChainReceiver);
}

// Margins over the sensitivity from the case file, with fading, instead of a path loss formula.
module TunnelAnalogModel extends LoRaAnalogModel
{
    parameters:
        double fixedK @unit(dB);  // Rice factor between relays
        double movingK @unit(dB); // Rice factor of links with a person
        bool exact;               // no fading, and links that work or do not
        @class(TunnelAnalogModel);
}

// A place along the tunnel, set by the observer from the case file.
simple TunnelPlace extends StationaryMobility
{
    parameters:
        initFromDisplayString = false;
        updateFromDisplayString = false;
        initialX @mutable = 0m;
        initialY = 0m;
        initialZ = 0m;
}

module NodeRadio
{
    gates:
        input radioIn @directIn;
    submodules:
        chain: ChainNode;
        radio: LoRaRadio {
            antenna.mobilityModule = "^.^.^.mobility";
            transmitter.typename = "SizedTransmitter";
            transmitter.headerLength = 0B;
            receiver.typename = "ChainReceiver";
        }
    connections:
        chain.toRadio --> radio.upperLayerIn;
        radio.upperLayerOut --> chain.fromRadio;
        radioIn --> radio.radioIn;
}

module Node
{
    parameters:
        @networkNode;
    submodules:
        mobility: TunnelPlace;
        LoRaNic: NodeRadio; // the name that FLoRa looks for
}

network RelayChain
{
    parameters:
        int numNodes;
    submodules:
        observer: Observer;
        radioMedium: LoRaMedium {
            analogModel.typename = "TunnelAnalogModel";
            pathLoss.typename = "FreeSpacePathLoss"; // required, not used
            mediumLimitCache.maxTransmissionDuration = 100ms; // longer than any message
            radioModeFilter = true;
            sameTransmissionStartTimeCheck = "ignore";
        }
        node[numNodes]: Node;
}
