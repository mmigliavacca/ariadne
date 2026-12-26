// SPDX-License-Identifier: LGPL-3.0-or-later
//
// The scheduled relay chain as separate nodes in OMNeT++, with the LoRa radio of FLoRa.
// Each node knows the map, its own clock and the bytes it receives, nothing else.
// Rules: docs/plans/mesh-protocol.md. Use: docs/plans/omnetpp-check.md and simulation/check_network.py.

#include <array>
#include <cmath>
#include <cstring>
#include <fstream>
#include <functional>
#include <iomanip>
#include <memory>
#include <unordered_map>
#include <vector>

#include "LoRa/LoRaMacFrame_m.h"
#include "LoRa/LoRaRadio.h"
#include "LoRa/LoRaTagInfo_m.h"
#include "LoRaPhy/LoRaAnalogModel.h"
#include "LoRaPhy/LoRaPhyPreamble_m.h"
#include "LoRaPhy/LoRaReceiver.h"
#include "LoRaPhy/LoRaTransmission.h"
#include "LoRaPhy/LoRaTransmitter.h"
#include "inet/common/ModuleAccess.h"
#include "inet/common/ProtocolTag_m.h"
#include "inet/common/Simsignals.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"

namespace ariadne {

using namespace omnetpp;
using namespace inet;
using namespace inet::physicallayer;
using namespace flora;

constexpr int BASE = 0;
constexpr int NEWS_ROUNDS = 4;
constexpr int REPORT_ROUNDS = 3;
constexpr int PRESENCE_BYTES = 11;
constexpr int MAX_PEOPLE = 16;
constexpr int SPREADING_FACTOR = 7;
constexpr int CODING_RATE = 1; // 4/5
constexpr double PREAMBLE_SYMBOLS = 8 + 4.25;
constexpr double SENSITIVITY_DBM = -126.5; // of FLoRa for a bandwidth it doesn't know: margins are added to it
constexpr int FLORA_HEADER_BYTES = 1;      // required by FLoRa in front of our bytes, not counted in the airtime
constexpr int FLORA_PREAMBLE_BYTES = 2;    // the same, added by its radio
const Hz CARRIER = Hz(2.44e9);

double symbolTime(double bandwidthHz)
{
    return std::exp2(SPREADING_FACTOR) / bandwidthHz;
}

/** Symbols after the preamble, with explicit header and check code. */
double payloadSymbols(int bytes)
{
    const double blocks = std::ceil((8.0 * bytes - 4 * SPREADING_FACTOR + 28 + 16) / (4 * SPREADING_FACTOR));
    return 8 + std::max(blocks * (CODING_RATE + 4), 0.0);
}

double airtime(int bytes, double bandwidthHz)
{
    return (PREAMBLE_SYMBOLS + payloadSymbols(bytes)) * symbolTime(bandwidthHz);
}

/** One network, as written by check_network.py. */
struct Case
{
    int nodes, relays, roundsBefore, rounds;
    double wait;
    std::vector<int32_t> added;  // nodes in the order they joined the map, the base excluded
    std::vector<int32_t> parent; // of each node
    std::vector<int32_t> alarmNodes;
    std::vector<uint8_t> alive;
    std::vector<double> place;
    std::vector<float> marginDb;

    explicit Case(std::istream& in)
    {
        const auto head = read<int32_t>(in, 5);
        nodes = head[0], relays = head[1], roundsBefore = head[3], rounds = head[4];
        wait = read<double>(in, 1)[0];
        added = read<int32_t>(in, nodes - 1);
        parent = read<int32_t>(in, nodes);
        alarmNodes = read<int32_t>(in, head[2]);
        alive = read<uint8_t>(in, nodes);
        place = read<double>(in, nodes);
        marginDb = read<float>(in, size_t(nodes) * nodes);
        if (nodes > 8 * PRESENCE_BYTES || nodes - relays > MAX_PEOPLE)
            throw cRuntimeError("Too many nodes for the bits of a message");
    }

  private:
    template<typename T>
    static std::vector<T> read(std::istream& in, size_t count)
    {
        std::vector<T> values(count);
        if (!in.read(reinterpret_cast<char *>(values.data()), count * sizeof(T)))
            throw cRuntimeError("Incomplete case file");
        return values;
    }
};

/** Turns of a round, worked out from the map. */
struct Schedule
{
    struct Turn
    {
        int sender, bytes;
        double start, airtime;
    };
    std::vector<Turn> turns;
    double round = 0;

    Schedule(const Case& net, int outBytes, int backBytes, double bandwidthHz, double pause)
    {
        std::vector<std::vector<int>> branches(net.nodes);
        for (int node : net.added)
            branches[net.parent[node]].push_back(node);
        std::vector<bool> spoke(net.nodes, false);
        auto speak = [&](int node) {
            // Out: the first message of a node that somebody comes after. All the others come back.
            const int bytes = !branches[node].empty() && !spoke[node] ? outBytes : backBytes;
            spoke[node] = true;
            turns.push_back({node, bytes, round, airtime(bytes, bandwidthHz)});
            round += turns.back().airtime + pause;
        };
        std::function<void(int)> visit = [&](int node) {
            speak(node);
            for (int next : branches[node]) {
                visit(next);
                speak(node);
            }
        };
        visit(BASE);
        round += airtime(backBytes, bandwidthHz) + pause; // free turn
    }
};

class ChainNode;

class Observer : public cSimpleModule
{
  public:
    std::unique_ptr<Case> net;
    std::unique_ptr<Schedule> schedule;
    long sent = 0, missedTurns = 0, interfered = 0, resynchronised = 0;

    /** When the alarms are raised. */
    double alarmTime() const { return net->roundsBefore * schedule->round + net->wait; }

  protected:
    void initialize() override;
    void handleMessage(cMessage *message) override;
    void finish() override;

  private:
    ChainNode *nodeAt(int id);
};

Define_Module(Observer);

/** What a message carries, 16 B of header and check code included. The rest is left for data. */
struct Message
{
    uint32_t round;
    uint16_t turn;
    uint8_t sender;
    uint8_t newsAge; // rounds
    uint64_t checkCode;
    std::array<uint8_t, PRESENCE_BYTES> presence;
    uint16_t confirmed; // one bit for each person
    uint16_t alarms;
} __attribute__((packed));

/** The clock of a node: it runs fast or slow, and is set from the messages. */
class Clock
{
  public:
    double rate = 0;

    void set(double now, double nominal) { setAt = now, setTo = nominal; }
    double read(double now) const { return setTo + (now - setAt) / (1 + rate); }
    double whenItShows(double nominal) const { return setAt + (nominal - setTo) * (1 + rate); }

  private:
    double setAt = 0, setTo = 0;
};

class ChainNode : public cSimpleModule, public cListener
{
  public:
    std::array<double, MAX_PEOPLE> alarmLearnt, confirmationLearnt;
    std::vector<std::pair<int, int>> reports; // round, relay reported as silent

    ~ChainNode() override
    {
        for (auto timer : {&turnTimer, &windowTimer, &radioDone, &alarm})
            cancelEvent(timer);
    }

  protected:
    int numInitStages() const override { return NUM_INIT_STAGES; }
    void initialize(int stage) override;
    void handleMessage(cMessage *message) override;
    void receiveSignal(cComponent *source, simsignal_t signal, cObject *object, cObject *details) override;
    void receiveSignal(cComponent *source, simsignal_t signal, intval_t value, cObject *details) override;

  private:
    double now() const { return simTime().dbl(); }
    int64_t turnsPerRound() const { return schedule->turns.size(); }
    bool maySend(int inRound) const { return id == BASE || inRound - news < NEWS_ROUNDS; }
    bool online(int node) const { return presence[node / 8] >> node % 8 & 1; }
    double nominalStart(int64_t anyTurn) const;

    void waitForNextTurn();
    void takeTurn();
    void transmit(int turn);
    void openRound(int newRound);
    void receive(const Message& message);
    void learn(uint16_t received, uint16_t& known, std::array<double, MAX_PEOPLE>& times);
    void reportSilentRelays();

    int id = -1;
    Observer *observer = nullptr;
    const Case *net = nullptr;
    const Schedule *schedule = nullptr;
    LoRaRadio *radio = nullptr;
    cMessage turnTimer{"turn"}, windowTimer{"window"}, radioDone{"radioDone"}, alarm{"alarm"};

    Clock clock;
    int64_t nextTurn = 0; // counted from the first one of round 1
    int round = 0, news = 0;
    bool lost = false;
    std::array<uint8_t, PRESENCE_BYTES> presence{};
    uint16_t alarms = 0, confirmed = 0;
    std::vector<int> silentRounds;
};

Define_Module(ChainNode);

// --- Observer

void Observer::initialize()
{
    std::ifstream file(par("caseFile").stdstringValue(), std::ios::binary);
    for (int k = par("case"); k >= 0; --k)
        net = std::make_unique<Case>(file);
    if (net->nodes != getParentModule()->par("numNodes").intValue())
        throw cRuntimeError("The case has %d nodes", net->nodes);
    schedule = std::make_unique<Schedule>(*net, par("outBytes"), par("backBytes"), par("bandwidth").doubleValue(),
            par("pause").doubleValue());
    for (int id = 0; id < net->nodes; ++id)
        getParentModule()->getSubmodule("node", id)->getSubmodule("mobility")->par("initialX")
                .setDoubleValue(net->place[id]);
    // A little more than the last round, so that the base can close it with a slow clock
    scheduleAt((net->roundsBefore + net->rounds) * schedule->round + 0.02, new cMessage("end"));
}

void Observer::handleMessage(cMessage *message)
{
    delete message;
    endSimulation();
}

ChainNode *Observer::nodeAt(int id)
{
    return check_and_cast<ChainNode *>(
            getParentModule()->getSubmodule("node", id)->getSubmodule("LoRaNic")->getSubmodule("chain"));
}

void Observer::finish()
{
    std::ofstream out(par("resultFile").stdstringValue(), std::ios::app);
    out << std::fixed << std::setprecision(6);
    auto times = [&](const char *name, auto learnt) {
        out << "\"" << name << "\": [";
        const char *separator = "";
        for (int node : net->alarmNodes) {
            out << separator;
            const double time = learnt(node);
            if (time < 0)
                out << "null";
            else
                out << time - alarmTime();
            separator = ", ";
        }
        out << "], ";
    };
    out << "{";
    times("latency_s", [&](int node) { return nodeAt(BASE)->alarmLearnt[node - net->relays]; });
    times("receipt_s", [&](int node) { return nodeAt(node)->confirmationLearnt[node - net->relays]; });
    out << "\"reports\": [";
    const char *separator = "";
    for (auto [round, relay] : nodeAt(BASE)->reports) {
        out << separator << "[" << round << ", " << relay << "]";
        separator = ", ";
    }
    out << "], \"round_s\": " << schedule->round << ", \"turns\": " << schedule->turns.size() << ", \"sent\": " << sent
        << ", \"missed_turns\": " << missedTurns << ", \"interfered\": " << interfered
        << ", \"resynchronised\": " << resynchronised << "}\n";
}

// --- Node

void ChainNode::initialize(int stage)
{
    if (stage != INITSTAGE_LAST)
        return;
    cModule *host = getContainingNode(this);
    id = host->getIndex();
    observer = check_and_cast<Observer *>(host->getParentModule()->getSubmodule("observer"));
    net = observer->net.get();
    schedule = observer->schedule.get();
    alarmLearnt.fill(-1);
    confirmationLearnt.fill(-1);
    if (!net->alive[id])
        return; // its radio stays off
    radio = check_and_cast<LoRaRadio *>(getParentModule()->getSubmodule("radio"));
    radio->loRaTP = 10;
    radio->loRaCF = CARRIER;
    radio->loRaSF = SPREADING_FACTOR;
    radio->loRaBW = Hz(observer->par("bandwidth").doubleValue());
    radio->loRaCR = CODING_RATE;
    radio->subscribe(transmissionEndedSignal, this);
    radio->subscribe(LoRaRadio::droppedPacket, this);
    clock.rate = (uniform(0, 1) < 0.5 ? -1 : 1) * par("errorPpm").doubleValue() * 1e-6;
    silentRounds.resize(net->relays, 0);
    if (std::find(net->alarmNodes.begin(), net->alarmNodes.end(), id) != net->alarmNodes.end())
        scheduleAt(observer->alarmTime(), &alarm);
    openRound(1);
    waitForNextTurn();
}

void ChainNode::handleMessage(cMessage *message)
{
    if (message == &turnTimer)
        takeTurn();
    else if (message == &windowTimer) {
        if (radio->getReceptionState() != IRadio::RECEPTION_STATE_RECEIVING)
            waitForNextTurn(); // nobody spoke
    }
    else if (message == &radioDone)
        waitForNextTurn();
    else if (message == &alarm) {
        alarms |= 1 << (id - net->relays);
        alarmLearnt[id - net->relays] = now();
    }
    else {
        auto packet = check_and_cast<Packet *>(message);
        packet->popAtFront<LoRaMacFrame>();
        const auto& bytes = packet->peekDataAsBytes()->getBytes();
        Message content;
        std::memcpy(&content, bytes.data(), sizeof content);
        delete packet;
        receive(content);
        waitForNextTurn();
    }
}

/** The radio calls these in the middle of its own work: go on in an event of ours. */
void ChainNode::receiveSignal(cComponent *, simsignal_t, cObject *, cObject *)
{
    Enter_Method("transmissionEnded");
    rescheduleAt(simTime(), &radioDone);
}

void ChainNode::receiveSignal(cComponent *, simsignal_t, intval_t, cObject *)
{
    Enter_Method("messageDropped");
    rescheduleAt(simTime(), &radioDone);
}

double ChainNode::nominalStart(int64_t anyTurn) const
{
    return (anyTurn / turnsPerRound()) * schedule->round + schedule->turns[anyTurn % turnsPerRound()].start;
}

void ChainNode::waitForNextTurn()
{
    cancelEvent(&windowTimer);
    cancelEvent(&turnTimer);
    if (id != BASE && clock.read(now()) / schedule->round + 1 - news >= NEWS_ROUNDS + 1) {
        lost = true; // the clock can no longer be trusted: listen all the time
        radio->setRadioMode(IRadio::RADIO_MODE_RECEIVER);
        return;
    }
    radio->setRadioMode(IRadio::RADIO_MODE_SLEEP);
    for (;; ++nextTurn) {
        const bool mine = schedule->turns[nextTurn % turnsPerRound()].sender == id;
        const double at = clock.whenItShows(nominalStart(nextTurn)) - (mine ? 0 : par("listenEarly").doubleValue());
        if (at >= now()) {
            scheduleAt(at, &turnTimer);
            return;
        }
        if (mine && maySend(nextTurn / turnsPerRound() + 1))
            ++observer->missedTurns;
    }
}

void ChainNode::takeTurn()
{
    const int turn = nextTurn % turnsPerRound();
    openRound(nextTurn / turnsPerRound() + 1);
    ++nextTurn;
    if (schedule->turns[turn].sender != id) {
        radio->setRadioMode(IRadio::RADIO_MODE_RECEIVER);
        // A radio counts its listening time in symbols
        const double symbol = symbolTime(observer->par("bandwidth").doubleValue());
        scheduleAfter(std::ceil(2 * par("listenEarly").doubleValue() / symbol) * symbol, &windowTimer);
    }
    else if (maySend(round))
        transmit(turn);
    else
        waitForNextTurn();
}

void ChainNode::transmit(int turn)
{
    const Message content{uint32_t(round), uint16_t(turn), uint8_t(id), uint8_t(round - news), 0, presence, confirmed,
            alarms};
    std::vector<uint8_t> bytes(schedule->turns[turn].bytes);
    if (sizeof content > bytes.size())
        throw cRuntimeError("The message does not fit");
    std::memcpy(bytes.data(), &content, sizeof content);

    auto packet = new Packet("turn");
    packet->insertAtBack(makeShared<BytesChunk>(bytes));
    auto header = makeShared<LoRaMacFrame>();
    header->setChunkLength(B(FLORA_HEADER_BYTES));
    header->setReceiverAddress(MacAddress::BROADCAST_ADDRESS);
    packet->insertAtFront(header);
    packet->addTag<PacketProtocolTag>()->setProtocol(&Protocol::apskPhy); // required by INET, as FLoRa does
    auto tag = packet->addTag<LoRaTag>();
    tag->setCenterFrequency(radio->loRaCF);
    tag->setBandwidth(radio->loRaBW);
    tag->setSpreadFactor(radio->loRaSF);
    tag->setCodeRendundance(radio->loRaCR);
    ++observer->sent;
    radio->setRadioMode(IRadio::RADIO_MODE_TRANSMITTER);
    send(packet, "toRadio");
}

void ChainNode::openRound(int newRound)
{
    if (newRound <= round)
        return;
    if (id == BASE) {
        if (round > 0)
            reportSilentRelays();
        news = newRound;
        confirmed = alarms;
    }
    round = newRound;
    presence.fill(0);
    presence[id / 8] |= 1 << id % 8;
}

void ChainNode::receive(const Message& message)
{
    const int itsRound = message.round, itsNews = itsRound - message.newsAge;
    if (id != BASE && (itsNews >= news || lost)) {
        const auto& turn = schedule->turns[message.turn];
        clock.set(now() + normal(0, par("timestampError").doubleValue()),
                (itsRound - 1) * schedule->round + turn.start + turn.airtime);
        nextTurn = (itsRound - 1) * turnsPerRound() + message.turn + 1;
        observer->resynchronised += lost;
        lost = false;
    }
    news = std::max(news, itsNews);
    openRound(itsRound);
    if (itsRound == round)
        for (int k = 0; k < PRESENCE_BYTES; ++k)
            presence[k] |= message.presence[k];
    learn(message.alarms, alarms, alarmLearnt);
    learn(message.confirmed, confirmed, confirmationLearnt);
}

void ChainNode::learn(uint16_t received, uint16_t& known, std::array<double, MAX_PEOPLE>& times)
{
    for (int person = 0; person < MAX_PEOPLE; ++person)
        if ((received & ~known) >> person & 1)
            times[person] = now();
    known |= received;
}

/** At the base, at the end of a round. */
void ChainNode::reportSilentRelays()
{
    for (int relay = 1; relay < net->relays; ++relay) {
        if (online(relay)) {
            silentRounds[relay] = 0;
            continue;
        }
        // Silent alone, or because nothing comes from that part of the tunnel?
        bool neighbourOnline = false;
        for (int other = std::max(0, relay - 2); other <= std::min(net->relays - 1, relay + 2); ++other)
            neighbourOnline |= online(other);
        if (neighbourOnline && ++silentRounds[relay] == REPORT_ROUNDS)
            reports.emplace_back(round, relay);
    }
}

// --- Radio

class SizedTransmitter : public LoRaTransmitter
{
  public:
    const ITransmission *createTransmission(const IRadio *sender, const Packet *packet, simtime_t start) const override
    {
        const auto& settings = packet->peekAtFront<LoRaPhyPreamble>();
        const int bytes = B(packet->getDataLength()).get<B>() - FLORA_PREAMBLE_BYTES - FLORA_HEADER_BYTES;
        const double bandwidthHz = settings->getBandwidth().get<Hz>();
        const simtime_t preamble = PREAMBLE_SYMBOLS * symbolTime(bandwidthHz);
        const simtime_t whole = airtime(bytes, bandwidthHz);
        auto mobility = sender->getAntenna()->getMobility();
        const Coord& place = mobility->getCurrentPosition();
        const Quaternion& orientation = mobility->getCurrentAngularPosition();
        return new LoRaTransmission(sender, packet, start, start + whole, preamble, 0, whole - preamble, place, place,
                orientation, orientation, mW(10), settings->getCenterFrequency(), settings->getSpreadFactor(),
                settings->getBandwidth(), settings->getCodeRendundance());
    }
};

Define_Module(SizedTransmitter);

class ChainReceiver : public LoRaReceiver
{
  public:
    /** The rules of FLoRa on overlaps, without the statistics that need its MAC layer. */
    bool computeIsReceptionAttempted(const IListening *listening, const IReception *reception,
            IRadioSignal::SignalPart part, const IInterference *interference) const override
    {
        if (!computeIsReceptionPossible(listening, reception, part))
            return false; // a radio doesn't notice a message that is too weak
        const bool collided = isPacketCollided(reception, part, interference);
        observer->interfered += collided;
        return !collided;
    }

  protected:
    void initialize(int stage) override
    {
        LoRaReceiver::initialize(stage);
        observer = check_and_cast<Observer *>(getSimulation()->getSystemModule()->getSubmodule("observer"));
    }

  private:
    Observer *observer = nullptr;
};

Define_Module(ChainReceiver);

class TunnelAnalogModel : public LoRaAnalogModel
{
  public:
    W computeReceptionPower(const IRadio *receiver, const ITransmission *transmission, const IArrival *) const override
    {
        const int from = indexOf(transmission->getTransmitterRadio()), to = indexOf(receiver);
        const double margin = net->marginDb[from * net->nodes + to];
        return mW(std::pow(10, (SENSITIVITY_DBM + (exact || margin < -60 ? margin : withFading(margin, from, to))) / 10));
    }

  protected:
    int numInitStages() const override { return NUM_INIT_STAGES; }
    void initialize(int stage) override
    {
        LoRaAnalogModel::initialize(stage);
        if (stage != INITSTAGE_LAST)
            return;
        auto observer = check_and_cast<Observer *>(getSimulation()->getSystemModule()->getSubmodule("observer"));
        net = observer->net.get();
        round = observer->schedule->round;
        fixedKDb = par("fixedK"), movingKDb = par("movingK"), exact = par("exact");
        drawn.assign(net->marginDb.size(), {0, 0});
    }

  private:
    int indexOf(const IRadio *radio) const
    {
        auto [entry, isNew] = index.try_emplace(radio, 0);
        if (isNew)
            entry->second = getContainingNode(check_and_cast<const cModule *>(radio))->getIndex();
        return entry->second;
    }

    double rice(double kDb) const
    {
        const double k = std::pow(10, kDb / 10);
        const double a = std::sqrt(k) + normal(0, M_SQRT1_2), b = normal(0, M_SQRT1_2);
        return 10 * std::log10((a * a + b * b) / (k + 1) + 1e-12);
    }

    double withFading(double margin, int from, int to) const
    {
        double fade;
        if (std::max(from, to) >= net->relays)
            fade = rice(movingKDb);
        else { // between relays: drawn once per round, the same in both directions
            const int now = 1 + int(simTime().dbl() / round);
            auto& [drawnIn, value] = drawn[std::min(from, to) * net->nodes + std::max(from, to)];
            if (drawnIn != now)
                drawnIn = now, value = rice(fixedKDb);
            fade = value;
        }
        // Received with probability 1 / (1 + exp(-1.5 margin) / 99), as a random threshold
        const double u = std::min(std::max(uniform(0, 1), 1e-12), 1 - 1e-12);
        return margin + fade - (std::log(u / (1 - u)) - std::log(99)) / 1.5;
    }

    const Case *net = nullptr;
    double round = 0, fixedKDb = 0, movingKDb = 0;
    bool exact = false;
    mutable std::unordered_map<const IRadio *, int> index;
    mutable std::vector<std::pair<int, double>> drawn;
};

Define_Module(TunnelAnalogModel);

} // namespace ariadne
