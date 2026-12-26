/*
 * SPDX-License-Identifier: GPL-2.0-only
 *
 * The scheduled relay chain as separate nodes in ns-3, with the LoRa radio of the lorawan module.
 * Each node knows the map, its own clock and the bytes it receives, nothing else.
 * Rules: docs/plans/mesh-protocol.md. Use: docs/plans/ns3-check.md and simulation/check_network.py.
 */
#include "ns3/constant-position-mobility-model.h"
#include "ns3/core-module.h"
#include "ns3/lora-channel.h"
#include "ns3/propagation-delay-model.h"
#include "ns3/propagation-loss-model.h"
#include "ns3/simple-end-device-lora-phy.h"

#include <cstdio>
#include <cstring>
#include <fstream>
#include <unordered_map>

using namespace ns3;
using namespace ns3::lorawan;

constexpr int BASE = 0;
constexpr int NEWS_ROUNDS = 4;
constexpr int REPORT_ROUNDS = 3;
constexpr int PRESENCE_BYTES = 15;
constexpr double SENSITIVITY_DBM = -124; // of the lorawan module at SF7: margins are added to it
constexpr uint32_t FREQUENCY_HZ = 2'440'000'000;

struct Settings
{
    uint32_t outBytes = 48;
    uint32_t backBytes = 93;
    double bandwidthHz = 812'000;
    double pauseS = 0.002;
    double errorPpm = 40;
    double timestampErrorS = 15e-6;
    double listenEarlyS = 0.0015;
    double fixedKDb = 10;
    double movingKDb = 0;
    bool exact = false; // no fading, and links that work or do not
};

/** One network, as written by check_network.py. */
struct Case
{
    int32_t nodes, relays, alarms, roundsBefore, rounds;
    double waitS;
    std::vector<int32_t> added;  // nodes in the order they joined the map, the base excluded
    std::vector<int32_t> parent; // of each node
    std::vector<int32_t> alarmNodes;
    std::vector<uint8_t> alive;
    std::vector<double> placeM;
    std::vector<float> marginDb;

    template <typename T>
    static void Fill(std::istream& in, std::vector<T>& values, size_t count)
    {
        values.resize(count);
        in.read(reinterpret_cast<char*>(values.data()), count * sizeof(T));
    }

    bool Read(std::istream& in)
    {
        int32_t head[5];
        if (!in.read(reinterpret_cast<char*>(head), sizeof head))
        {
            return false;
        }
        nodes = head[0], relays = head[1], alarms = head[2], roundsBefore = head[3], rounds = head[4];
        in.read(reinterpret_cast<char*>(&waitS), sizeof waitS);
        Fill(in, added, nodes - 1);
        Fill(in, parent, nodes);
        Fill(in, alarmNodes, alarms);
        Fill(in, alive, nodes);
        Fill(in, placeM, nodes);
        Fill(in, marginDb, size_t(nodes) * nodes);
        NS_ABORT_MSG_IF(!in, "incomplete case");
        NS_ABORT_MSG_IF(nodes > 8 * PRESENCE_BYTES, "too many nodes for the presence bits");
        return true;
    }
};

/** Turns of a round, worked out from the map. */
struct Schedule
{
    std::vector<int> sender;
    std::vector<uint32_t> bytes;
    std::vector<double> startS, airS;
    double roundS = 0;

    Schedule(const Case& net, const Settings& set, const LoraTxParameters& tx)
    {
        std::vector<std::vector<int>> branches(net.nodes);
        for (int node : net.added)
        {
            branches[net.parent[node]].push_back(node);
        }
        std::vector<bool> spoke(net.nodes, false);
        auto add = [&](int node) {
            // Out: the first message of a node that somebody comes after. All the others come back.
            const uint32_t size = !branches[node].empty() && !spoke[node] ? set.outBytes : set.backBytes;
            spoke[node] = true;
            sender.push_back(node);
            bytes.push_back(size);
            startS.push_back(roundS);
            airS.push_back(LoraPhy::GetTimeOnAir(size, tx).GetSeconds());
            roundS += airS.back() + set.pauseS;
        };
        std::function<void(int)> visit = [&](int node) {
            add(node);
            for (int next : branches[node])
            {
                visit(next);
                add(node);
            }
        };
        visit(BASE);
        roundS += LoraPhy::GetTimeOnAir(set.backBytes, tx).GetSeconds() + set.pauseS; // free turn
    }
};

/** Margin over the sensitivity of each link, with fading. */
class TunnelLoss : public PropagationLossModel
{
  public:
    TunnelLoss(const Case& net, const Settings& set, double roundS)
        : m_net(net),
          m_set(set),
          m_roundS(roundS),
          m_fixed(net.marginDb.size())
    {
        m_normal = CreateObject<NormalRandomVariable>();
        m_uniform = CreateObject<UniformRandomVariable>();
    }

    std::unordered_map<const MobilityModel*, int> index;

  private:
    double Rice(double kDb) const
    {
        const double k = std::pow(10, kDb / 10);
        const double a = std::sqrt(k) + m_normal->GetValue() / M_SQRT2;
        const double b = m_normal->GetValue() / M_SQRT2;
        return 10 * std::log10((a * a + b * b) / (k + 1) + 1e-12);
    }

    double DoCalcRxPower(double, Ptr<MobilityModel> a, Ptr<MobilityModel> b) const override
    {
        const int from = index.at(PeekPointer(a));
        const int to = index.at(PeekPointer(b));
        const double margin = m_net.marginDb[from * m_net.nodes + to];
        if (m_set.exact || margin < -60)
        {
            return SENSITIVITY_DBM + margin;
        }
        double fade;
        if (from >= m_net.relays || to >= m_net.relays)
        {
            fade = Rice(m_set.movingKDb);
        }
        else // drawn once per round, the same in both directions
        {
            const int round = int(Simulator::Now().GetSeconds() / m_roundS);
            auto& [drawnIn, value] = m_fixed[std::min(from, to) * m_net.nodes + std::max(from, to)];
            if (drawnIn != round + 1)
            {
                drawnIn = round + 1, value = Rice(m_set.fixedKDb);
            }
            fade = value;
        }
        // Received with probability 1 / (1 + exp(-1.5 margin) / 99), as a random threshold
        const double u = std::clamp(m_uniform->GetValue(), 1e-12, 1 - 1e-12);
        const double threshold = (std::log(u / (1 - u)) - std::log(99)) / 1.5;
        return SENSITIVITY_DBM + margin + fade - threshold;
    }

    int64_t DoAssignStreams(int64_t stream) override
    {
        m_normal->SetStream(stream);
        m_uniform->SetStream(stream + 1);
        return 2;
    }

    const Case& m_net;
    const Settings& m_set;
    double m_roundS;
    mutable std::vector<std::pair<int, double>> m_fixed;
    Ptr<NormalRandomVariable> m_normal;
    Ptr<UniformRandomVariable> m_uniform;
};

/** What a message carries, 16 B of header and check code included. The rest is left for data. */
struct Message
{
    uint32_t round;
    uint16_t turn;
    uint8_t sender;
    uint8_t newsAge; // rounds
    uint64_t checkCode = 0;
    uint8_t presence[PRESENCE_BYTES];
    uint16_t confirmed; // one bit for each person
    uint16_t alarms;
} __attribute__((packed));

struct Counts
{
    uint64_t sent = 0, missedTurns = 0, interfered = 0, resynchronised = 0;
};

class RelayNode : public SimpleRefCount<RelayNode>
{
  public:
    RelayNode(int id, const Case& net, const Settings& set, const Schedule& plan, const LoraTxParameters& tx,
              Ptr<LoraChannel> channel, Ptr<MobilityModel> place, Counts& counts, Ptr<RandomVariableStream> normal,
              double rate)
        : m_id(id),
          m_net(net),
          m_set(set),
          m_plan(plan),
          m_tx(tx),
          m_counts(counts),
          m_normal(normal),
          m_rate(rate)
    {
        m_phy = CreateObject<SimpleEndDeviceLoraPhy>();
        m_phy->SetChannel(channel);
        m_phy->SetMobility(place);
        channel->Add(m_phy);
        m_phy->SetReceiveOkCallback(MakeCallback(&RelayNode::Received, this));
        m_phy->SetReceiveFailedCallback(MakeCallback(&RelayNode::Failed, this));
        m_phy->SetTxFinishedCallback(MakeCallback(&RelayNode::Sent, this));
        NewRound(1);
        Next();
    }

    void Raise()
    {
        m_alarms |= Bit(m_id);
        learntAlarmS.at(m_id - m_net.relays) = Simulator::Now().GetSeconds();
    }

    std::vector<double> learntAlarmS = std::vector<double>(16, -1), confirmedS = std::vector<double>(16, -1);
    std::vector<std::pair<int, int>> reports; // round, relay reported as silent

  private:
    uint16_t Bit(int person) const
    {
        return uint16_t(1) << (person - m_net.relays);
    }

    // --- Clock

    /** Nominal time of the network, counted from the start of round 1. */
    double Nominal(int64_t turn, double offsetS = 0) const
    {
        const int64_t turns = m_plan.sender.size();
        return (turn / turns) * m_plan.roundS + m_plan.startS[turn % turns] + offsetS;
    }

    /** When this node's clock shows a nominal time. */
    double TrueTime(double nominalS) const
    {
        return m_setAtS + (nominalS - m_setToS) * (1 + m_rate);
    }

    double Believed() const
    {
        return m_setToS + (Simulator::Now().GetSeconds() - m_setAtS) / (1 + m_rate);
    }

    // --- Turns

    /** Wait for the next turn. Turns are counted from the first one of round 1. */
    void Next()
    {
        const double nowS = Simulator::Now().GetSeconds();
        const int64_t turns = m_plan.sender.size();
        if (m_id != BASE && Believed() / m_plan.roundS + 1 - m_news >= NEWS_ROUNDS + 1)
        {
            m_lost = true; // the clock can no longer be trusted: listen all the time
            Listen(255);
            return;
        }
        for (;; ++m_turn)
        {
            const bool mine = m_plan.sender[m_turn % turns] == m_id;
            const double atS = TrueTime(Nominal(m_turn)) - (mine ? 0 : m_set.listenEarlyS);
            if (atS >= nowS)
            {
                Simulator::Schedule(Seconds(atS - nowS), &RelayNode::Turn, this);
                return;
            }
            m_counts.missedTurns += mine && MaySend(m_turn / turns + 1);
        }
    }

    bool MaySend(int round) const
    {
        return m_id == BASE || round - m_news < NEWS_ROUNDS;
    }

    void NewRound(int round)
    {
        if (round <= m_round)
        {
            return;
        }
        if (m_id == BASE)
        {
            Report();
            m_news = round;
            m_confirmed = m_alarms;
        }
        m_round = round;
        std::memset(m_presence, 0, sizeof m_presence);
        m_presence[m_id / 8] |= 1 << m_id % 8;
    }

    void Turn()
    {
        const int64_t turns = m_plan.sender.size();
        const int turn = m_turn % turns;
        const int round = m_turn / turns + 1;
        ++m_turn;
        NewRound(round);
        if (m_plan.sender[turn] != m_id)
        {
            const double symbolS = LoraPhy::GetTSym(m_tx.spreadingFactor, m_tx.bandwidthHz).GetSeconds();
            Listen(std::ceil(2 * m_set.listenEarlyS / symbolS));
        }
        else if (MaySend(round))
        {
            Message message{uint32_t(round), uint16_t(turn), uint8_t(m_id), uint8_t(round - m_news)};
            std::memcpy(message.presence, m_presence, sizeof m_presence);
            message.confirmed = m_confirmed;
            message.alarms = m_alarms;
            std::vector<uint8_t> bytes(m_plan.bytes[turn]);
            NS_ABORT_MSG_IF(sizeof message > bytes.size(), "the message does not fit");
            std::memcpy(bytes.data(), &message, sizeof message);
            ++m_counts.sent;
            m_phy->Send(Create<Packet>(bytes.data(), bytes.size()), FREQUENCY_HZ, IQPolarity::UP, m_tx, 0);
        }
        else
        {
            Next();
        }
    }

    // --- Radio

    void Listen(uint8_t symbols)
    {
        m_phy->ReceiveSingle(FREQUENCY_HZ, IQPolarity::UP, m_tx.spreadingFactor, m_tx.bandwidthHz, symbols,
                             MakeCallback(&RelayNode::Next, this));
    }

    void Sent(Ptr<const Packet>)
    {
        Next();
    }

    void Failed(Ptr<const Packet>)
    {
        ++m_counts.interfered;
        Next();
    }

    void Received(Ptr<const Packet> packet)
    {
        Message message;
        packet->CopyData(reinterpret_cast<uint8_t*>(&message), sizeof message);
        const int news = int(message.round) - message.newsAge;
        const double nowS = Simulator::Now().GetSeconds();
        if (m_id != BASE && (news >= m_news || m_lost))
        {
            m_setToS = (message.round - 1) * m_plan.roundS + m_plan.startS[message.turn] + m_plan.airS[message.turn];
            m_setAtS = nowS + m_set.timestampErrorS * m_normal->GetValue();
            m_counts.resynchronised += m_lost;
            m_lost = false;
            m_turn = (message.round - 1) * int64_t(m_plan.sender.size()) + message.turn + 1;
        }
        m_news = std::max(m_news, news);
        NewRound(message.round);
        for (int k = 0; k < PRESENCE_BYTES && int(message.round) == m_round; ++k)
        {
            m_presence[k] |= message.presence[k];
        }
        Learn(message.alarms, m_alarms, learntAlarmS);
        Learn(message.confirmed, m_confirmed, confirmedS);
        Next();
    }

    void Learn(uint16_t received, uint16_t& known, std::vector<double>& atS)
    {
        for (int k = 0; k < 16; ++k)
        {
            if (received & ~known & 1 << k)
            {
                atS[k] = Simulator::Now().GetSeconds();
            }
        }
        known |= received;
    }

    // --- Relays not online

    bool Online(int node) const
    {
        return m_presence[node / 8] >> node % 8 & 1;
    }

    /** At the base, at the end of a round. */
    void Report()
    {
        if (!m_round)
        {
            return;
        }
        m_silentRounds.resize(m_net.relays, 0);
        for (int relay = 1; relay < m_net.relays; ++relay)
        {
            bool near = false;
            for (int other = std::max(0, relay - 2); other <= std::min(m_net.relays - 1, relay + 2); ++other)
            {
                near |= other != relay && Online(other);
            }
            m_silentRounds[relay] = Online(relay) ? 0 : m_silentRounds[relay] + near;
            if (!Online(relay) && near && m_silentRounds[relay] == REPORT_ROUNDS)
            {
                reports.emplace_back(m_round, relay);
            }
        }
    }

    int m_id;
    const Case& m_net;
    const Settings& m_set;
    const Schedule& m_plan;
    const LoraTxParameters& m_tx;
    Counts& m_counts;
    Ptr<RandomVariableStream> m_normal;
    Ptr<SimpleEndDeviceLoraPhy> m_phy;

    double m_rate, m_setAtS = 0, m_setToS = 0; // clock: error, and when it was set to which nominal time
    int64_t m_turn = 0;
    int m_round = 0, m_news = 0;
    bool m_lost = false;
    uint8_t m_presence[PRESENCE_BYTES];
    uint16_t m_alarms = 0, m_confirmed = 0;
    std::vector<int> m_silentRounds;
};

void
Run(const Case& net, const Settings& set, int64_t stream)
{
    LoraTxParameters tx;
    tx.bandwidthHz = set.bandwidthHz;
    const Schedule plan(net, set, tx);
    auto loss = CreateObject<TunnelLoss>(net, set, plan.roundS);
    loss->AssignStreams(stream);
    auto channel = CreateObject<LoraChannel>(loss, CreateObject<ConstantSpeedPropagationDelayModel>());
    auto normal = CreateObject<NormalRandomVariable>();
    normal->SetStream(stream + 2);
    auto sign = CreateObject<UniformRandomVariable>();
    sign->SetStream(stream + 3);
    Counts counts;
    std::vector<Ptr<RelayNode>> nodes(net.nodes);
    for (int id = 0; id < net.nodes; ++id)
    {
        const double rate = (sign->GetValue() < 0.5 ? -1 : 1) * set.errorPpm * 1e-6;
        if (net.alive[id])
        {
            auto place = CreateObject<ConstantPositionMobilityModel>();
            place->SetPosition(Vector(net.placeM[id], 0, 0));
            loss->index[PeekPointer(place)] = id;
            nodes[id] = Create<RelayNode>(id, net, set, plan, tx, channel, place, counts, normal, rate);
        }
    }
    const double raisedS = net.roundsBefore * plan.roundS + net.waitS;
    for (int node : net.alarmNodes)
    {
        Simulator::Schedule(Seconds(raisedS), &RelayNode::Raise, PeekPointer(nodes[node]));
    }
    // A little more than the last round, so that the base can close it with a slow clock
    Simulator::Stop(Seconds((net.roundsBefore + net.rounds) * plan.roundS + 0.02));
    Simulator::Run();

    auto times = [&](auto atS) {
        std::string text;
        for (int node : net.alarmNodes)
        {
            const double t = atS(node);
            text += (text.empty() ? "" : ", ") + (t < 0 ? std::string("null") : std::to_string(t - raisedS));
        }
        return text;
    };
    std::string reports;
    for (auto [round, relay] : nodes[BASE]->reports)
    {
        reports += (reports.empty() ? "[" : ", [") + std::to_string(round) + ", " + std::to_string(relay) + "]";
    }
    printf("{\"latency_s\": [%s], \"receipt_s\": [%s], \"reports\": [%s], \"round_s\": %.6f, \"turns\": %zu, "
           "\"sent\": %lu, \"missed_turns\": %lu, \"interfered\": %lu, \"resynchronised\": %lu}\n",
           times([&](int node) { return nodes[BASE]->learntAlarmS[node - net.relays]; }).c_str(),
           times([&](int node) { return nodes[node]->confirmedS[node - net.relays]; }).c_str(),
           reports.c_str(), plan.roundS, plan.sender.size(), counts.sent, counts.missedTurns, counts.interfered,
           counts.resynchronised);
    Simulator::Destroy();
}

int
main(int argc, char* argv[])
{
    Settings set;
    std::string input;
    int run = 1;
    CommandLine cmd(__FILE__);
    cmd.AddValue("input", "File with the networks, written by check_network.py", input);
    cmd.AddValue("run", "Number of the random draws", run);
    cmd.AddValue("outBytes", "Size of a message going out", set.outBytes);
    cmd.AddValue("backBytes", "Size of a message coming back", set.backBytes);
    cmd.AddValue("bandwidthHz", "LoRa bandwidth", set.bandwidthHz);
    cmd.AddValue("pauseS", "Pause between two turns", set.pauseS);
    cmd.AddValue("errorPpm", "Error of every clock, fast or slow", set.errorPpm);
    cmd.AddValue("timestampErrorS", "Error on the arrival time of a message", set.timestampErrorS);
    cmd.AddValue("listenEarlyS", "Time listened before and after the expected start", set.listenEarlyS);
    cmd.AddValue("fixedKDb", "Rice factor between relays", set.fixedKDb);
    cmd.AddValue("movingKDb", "Rice factor of links with a person", set.movingKDb);
    cmd.AddValue("exact", "No fading, links that work or do not", set.exact);
    cmd.Parse(argc, argv);
    RngSeedManager::SetRun(run);

    std::ifstream file(input, std::ios::binary);
    NS_ABORT_MSG_IF(!file, "cannot read " << input);
    Case net;
    for (int64_t k = 0; net.Read(file); ++k)
    {
        Run(net, set, 4 * k);
    }
}
