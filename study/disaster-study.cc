// SPDX-License-Identifier: GPL-2.0-only
#include "ns3/constant-velocity-mobility-model.h"
#include "ns3/core-module.h"
#include "ns3/internet-module.h"
#include "ns3/network-module.h"
#include "ns3/nr-module.h"
#include "ns3/point-to-point-net-device.h"
#include "ns3/seq-ts-header.h"

#include <algorithm>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string_view>
#include <vector>
#include <cerrno>
#include <cstring>
#include <fcntl.h>
#include <sys/resource.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>

using namespace ns3;

namespace
{

constexpr double Missing = std::numeric_limits<double>::quiet_NaN();

struct Cell
{
    Vector position;
    bool online = true;
    uint32_t priority = 0;
    double backhaul = 1;
    double battery = -1; // Mains-powered until the backup event.
    double totalEnergy = 0;
    uint32_t offered = 0;
    uint32_t admitted = 0;
    uint32_t cursor = 0;
    Ptr<NrGnbPhy> phy;
};

struct User
{
    int home;
    int critical;
    Vector position;
    Vector velocity;
    double kbps;
    double credit;
    uint32_t offered = 0;
    uint32_t admitted = 0;
    uint32_t received = 0;
    uint32_t sequence = 0;
    uint32_t receivedBeforeDeadline = 0;
    double delaySumMs = 0;
    uint32_t sinrCount = 0;
    double sinrSum = 0;
    double rsrp = Missing;
    int rsrpCell = -1;
    Time rsrpTime;
    Ptr<NrUeRrc> rrc;
    Ptr<Socket> sink;
};

struct Event
{
    uint32_t epoch;
    std::string kind;
    int cell;
    double value;
};

class Study
{
  public:
    explicit Study(std::istream& input);
    void Run(bool checkpoint);

  private:
    void Install();
    void CheckTransport(Ptr<const Packet> packet);
    void UpdateEvent(const Event& event);
    void DisableCell(int cell);
    void Tick();
    void Receive(uint32_t index, Ptr<Socket> socket);
    void Sinr(uint32_t index, uint16_t cell, uint16_t rnti, double value, uint16_t bwp);
    void Rsrp(uint32_t index, uint16_t rnti, uint16_t cell, double value, double rsrq,
              bool serving, uint8_t carrier);
    void Observe(uint32_t epoch);
    void Act(uint32_t epoch, const std::string& verb, const std::string& kind, int target,
             int subject, double value);
    int Serving(const User& user) const;
    double Watts(double dbm) const;
    void Execute();
    void CheckpointServer();
    bool ForkBranch(const std::string& line);

    uint32_t m_seed, m_epochs, m_epochMs, m_tickMs, m_packetBytes, m_capacity, m_maxUsers;
    uint64_t m_run;
    double m_bandwidth, m_frequency, m_power, m_outagePower, m_baseW, m_efficiency;
    double m_maxPower, m_maxDistance, m_reserve, m_delayCeiling;
    std::string m_channelCondition;
    bool m_checkpointChild = false;
    double m_surge = 1;
    std::vector<Cell> m_cells;
    std::vector<User> m_users;
    std::vector<Event> m_events;
    std::map<uint16_t, int> m_cellIndex;
    NodeContainer m_gnbNodes, m_ueNodes;
    NetDeviceContainer m_gnbs, m_ues;
    Ptr<NrHelper> m_nr;
    Ptr<Socket> m_sender;
    Ipv4InterfaceContainer m_addresses;
    std::set<uint32_t> m_networkAddresses;
    uint64_t m_checkedFrames = 0;
};

Study::Study(std::istream& in)
{
    uint32_t cells, users, events;
    if (!(in >> m_seed >> m_run >> m_epochs >> m_epochMs >> m_tickMs >> m_packetBytes >>
          m_bandwidth >> m_frequency >> m_power >> m_outagePower >> m_capacity >> m_baseW >>
          m_efficiency >> m_maxPower >> m_maxUsers >> m_maxDistance >> m_reserve >>
          m_delayCeiling >> cells >> users >> events >> m_channelCondition) ||
        cells < 3 || cells > 12 || users == 0 || users > 256 || events > 20 ||
        !m_tickMs || !m_epochMs || !m_epochs || m_packetBytes < SeqTsHeader().GetSerializedSize() ||
        (m_channelCondition != "LOS" && m_channelCondition != "NLOS" && m_channelCondition != "Default"))
    {
        throw std::runtime_error("Invalid generated scenario header");
    }
    m_cells.resize(cells);
    m_users.resize(users);
    m_events.resize(events);
    for (auto& cell : m_cells)
    {
        in >> cell.position.x >> cell.position.y >> cell.position.z;
    }
    for (auto& user : m_users)
    {
        in >> user.home >> user.critical >> user.position.x >> user.position.y >>
            user.velocity.x >> user.velocity.y >> user.kbps >> user.credit;
        user.position.z = 1.5;
        user.velocity.z = 0;
        if (!in || user.home < 0 || static_cast<uint32_t>(user.home) >= cells)
        {
            throw std::runtime_error("Invalid UE scenario row");
        }
    }
    for (auto& event : m_events)
    {
        in >> event.epoch >> event.kind >> event.cell >> event.value;
        if (!in || (event.kind != "surge" &&
                    (event.cell < 0 || static_cast<uint32_t>(event.cell) >= cells)))
        {
            throw std::runtime_error("Invalid event scenario row");
        }
    }
}

void
Study::Install()
{
    RngSeedManager::SetSeed(m_seed);
    RngSeedManager::SetRun(m_run);
    m_gnbNodes.Create(m_cells.size());
    m_ueNodes.Create(m_users.size());
    MobilityHelper mobility;
    mobility.SetMobilityModel("ns3::ConstantVelocityMobilityModel");
    mobility.Install(m_gnbNodes);
    mobility.Install(m_ueNodes);
    for (uint32_t i = 0; i < m_cells.size(); ++i)
    {
        m_gnbNodes.Get(i)->GetObject<ConstantVelocityMobilityModel>()->SetPosition(m_cells[i].position);
    }
    for (uint32_t i = 0; i < m_users.size(); ++i)
    {
        auto model = m_ueNodes.Get(i)->GetObject<ConstantVelocityMobilityModel>();
        model->SetPosition(m_users[i].position);
        model->SetVelocity(m_users[i].velocity);
    }

    auto epc = CreateObject<NrPointToPointEpcHelper>();
    epc->SetAttribute("S1uLinkDelay", TimeValue(MilliSeconds(1)));
    auto beam = CreateObject<IdealBeamformingHelper>();
    beam->SetAttribute("BeamformingMethod", TypeIdValue(DirectPathBeamforming::GetTypeId()));
    m_nr = CreateObject<NrHelper>();
    m_nr->SetBeamformingHelper(beam);
    m_nr->SetEpcHelper(epc);
    m_nr->SetHandoverAlgorithmType("ns3::NrNoOpHandoverAlgorithm");
    m_nr->SetSchedulerTypeId(NrMacSchedulerOfdmaRR::GetTypeId());
    m_nr->SetUeAntennaAttribute("NumRows", UintegerValue(2));
    m_nr->SetUeAntennaAttribute("NumColumns", UintegerValue(2));
    m_nr->SetGnbAntennaAttribute("NumRows", UintegerValue(2));
    m_nr->SetGnbAntennaAttribute("NumColumns", UintegerValue(2));

    auto [bandwidth, bwps] =
        m_nr->CreateBandwidthParts({{m_frequency, m_bandwidth, 1}}, "UMi", m_channelCondition);
    m_gnbs = m_nr->InstallGnbDevice(m_gnbNodes, bwps);
    m_ues = m_nr->InstallUeDevice(m_ueNodes, bwps);
    for (uint32_t i = 0; i < m_cells.size(); ++i)
    {
        auto gnb = DynamicCast<NrGnbNetDevice>(m_gnbs.Get(i));
        auto phy = NrHelper::GetGnbPhy(gnb, 0);
        phy->SetAttribute("Numerology", UintegerValue(1));
        phy->SetTxPower(m_power);
        m_cells[i].phy = phy;
        m_cellIndex.emplace(gnb->GetCellId(), i);
    }
    m_nr->AddX2Interface(m_gnbNodes);
    auto [remote, address] = epc->SetupRemoteHost("10Gb/s", 2500, MilliSeconds(1));
    InternetStackHelper internet;
    internet.Install(m_ueNodes);
    m_addresses = epc->AssignUeIpv4Address(m_ues);
    auto udp = UdpSocketFactory::GetTypeId();
    m_sender = Socket::CreateSocket(remote, udp);
    const uint16_t port = 9000;
    for (uint32_t i = 0; i < m_users.size(); ++i)
    {
        auto& user = m_users[i];
        auto dev = DynamicCast<NrUeNetDevice>(m_ues.Get(i));
        user.rrc = dev->GetRrc();
        auto phy = NrHelper::GetUePhy(dev, 0);
        if (!phy->TraceConnectWithoutContext("DlDataSinr", MakeCallback(&Study::Sinr, this, i)) ||
            !phy->TraceConnectWithoutContext("ReportUeMeasurements", MakeCallback(&Study::Rsrp, this, i)))
        {
            throw std::runtime_error("Unable to connect required NR PHY traces");
        }
        user.sink = Socket::CreateSocket(m_ueNodes.Get(i), udp);
        if (user.sink->Bind(InetSocketAddress(Ipv4Address::GetAny(), port)) != 0)
        {
            throw std::runtime_error("Unable to bind the UE UDP receiver");
        }
        user.sink->SetRecvCallback(MakeCallback(&Study::Receive, this, i));
        m_nr->AttachToGnb(dev, m_gnbs.Get(user.home));
    }
    // Initial association creates UE-side precoding searches. Assign after all
    // application, EPC and radio objects have been installed, before events run.
    m_nr->AssignStreams({.assignEpc = true,
                         .remoteHostNodes = NodeContainer(remote),
                         .ueNodes = m_ueNodes,
                         .gnbNodes = m_gnbNodes,
                         .gnbDevs = m_gnbs,
                         .ueDevs = m_ues});
    // All modeled transport endpoints have fixed addresses. Catch damaged
    // destination bytes before routing can turn them into apparent radio loss.
    for (auto it = NodeList::Begin(); it != NodeList::End(); ++it)
    {
        auto node = *it;
        auto ipv4 = node->GetObject<Ipv4>();
        if (!ipv4)
        {
            continue;
        }
        for (uint32_t i = 0; i < ipv4->GetNInterfaces(); ++i)
        {
            for (uint32_t j = 0; j < ipv4->GetNAddresses(i); ++j)
            {
                m_networkAddresses.insert(ipv4->GetAddress(i, j).GetLocal().Get());
            }
        }
        for (uint32_t i = 0; i < node->GetNDevices(); ++i)
        {
            auto link = DynamicCast<PointToPointNetDevice>(node->GetDevice(i));
            if (link && !link->TraceConnectWithoutContext("PhyRxEnd", MakeCallback(&Study::CheckTransport, this)))
            {
                throw std::runtime_error("Missing transport receive trace");
            }
        }
    }
}

void
Study::CheckTransport(Ptr<const Packet> packet)
{
    uint8_t bytes[22]{};
    const auto copied = packet->CopyData(bytes, sizeof(bytes));
    if (copied >= 2 && bytes[0] == 0 && bytes[1] == 0x57)
    {
        return; // IPv6 control traffic.
    }
    const auto destination = Ipv4Address::Deserialize(bytes + 18);
    if (copied != sizeof(bytes) || bytes[0] != 0 || bytes[1] != 0x21 ||
        (bytes[2] >> 4) != 4 || (!m_networkAddresses.contains(destination.Get()) &&
        !destination.IsMulticast() && !destination.IsBroadcast()))
    {
        std::cerr << "Invalid transport frame at " << Simulator::Now().GetNanoSeconds()
                  << " ns, uid " << packet->GetUid() << ", destination " << destination << std::endl;
        throw std::runtime_error("Transport integrity check failed");
    }
    ++m_checkedFrames;
}

int
Study::Serving(const User& user) const
{
    auto position = m_cellIndex.find(user.rrc->GetCellId());
    return position == m_cellIndex.end() ? -1 : position->second;
}

double
Study::Watts(double dbm) const
{
    return m_baseW + std::pow(10.0, dbm / 10.0) / (1000.0 * m_efficiency);
}

void
Study::DisableCell(int cell)
{
    m_cells.at(cell).online = false;
    m_cells.at(cell).phy->SetTxPower(m_outagePower);
}

void
Study::UpdateEvent(const Event& event)
{
    if (event.kind == "cell_off")
    {
        DisableCell(event.cell);
    }
    else if (event.kind == "backhaul")
    {
        m_cells.at(event.cell).backhaul = event.value;
    }
    else if (event.kind == "backup")
    {
        m_cells.at(event.cell).battery = event.value;
    }
    else if (event.kind == "surge")
    {
        m_surge = event.value;
    }
    else
    {
        throw std::runtime_error("Unknown scenario event");
    }
    std::cout << "EVENT," << Simulator::Now().GetMilliSeconds() << ',' << event.kind << ','
              << event.cell << ',' << event.value << '\n';
}

void
Study::Tick()
{
    for (uint32_t i = 0; i < m_cells.size(); ++i)
    {
        auto& cell = m_cells[i];
        if (!cell.online)
        {
            continue;
        }
        const double joules = Watts(cell.phy->GetTxPower()) * m_tickMs / 1000.0;
        if (cell.battery >= 0 && cell.battery < joules)
        {
            DisableCell(i);
            std::cout << "EVENT," << Simulator::Now().GetMilliSeconds() << ",battery_empty,"
                      << i << ',' << cell.battery << '\n';
            continue;
        }
        cell.totalEnergy += joules;
        if (cell.battery >= 0)
        {
            cell.battery -= joules;
        }
    }

    using Offer = std::pair<uint32_t, uint32_t>;
    std::vector<std::vector<Offer>> offers(m_cells.size());
    for (uint32_t i = 0; i < m_users.size(); ++i)
    {
        auto& user = m_users[i];
        // Offered demand is independent of association, delivery and controller choices.
        const double multiplier = user.critical ? m_surge : 1.0;
        user.credit += user.kbps * multiplier * m_tickMs / (8.0 * m_packetBytes);
        const auto count = static_cast<uint32_t>(user.credit);
        user.credit -= count;
        user.offered += count;
        const int cellId = Serving(user);
        if (cellId >= 0)
        {
            m_cells[cellId].offered += count;
            if (count && user.rrc->GetState() == NrUeRrc::CONNECTED_NORMALLY)
            {
                offers[cellId].emplace_back(i, count);
            }
        }
    }
    for (uint32_t i = 0; i < m_cells.size(); ++i)
    {
        auto& cell = m_cells[i];
        auto& candidates = offers[i];
        if (!cell.online || candidates.empty())
        {
            continue;
        }
        std::rotate(candidates.begin(), candidates.begin() + cell.cursor % candidates.size(), candidates.end());
        ++cell.cursor;
        if (cell.priority == 2)
        {
            // Give a rotating third of ordinary flows first access up to 15
            // packets per 500 ms. Critical flows then receive up to 22 each
            // before work-conserving round robin. Admission is not delivery.
            std::vector<uint32_t> ordinary(m_users.size());
            uint32_t count = 0;
            for (uint32_t j = 0; j < m_users.size(); ++j)
            {
                if (!m_users[j].critical)
                {
                    ordinary[j] = count++;
                }
            }
            const auto epoch = Simulator::Now().GetMilliSeconds() / m_epochMs;
            auto tier = [&](const Offer& offer) {
                const auto& u = m_users[offer.first];
                if (u.critical)
                {
                    return u.admitted < 22 ? 1 : 3;
                }
                if (ordinary[offer.first] % 3 == epoch % 3 && u.admitted < 15)
                {
                    return 0;
                }
                return 2;
            };
            std::stable_sort(candidates.begin(), candidates.end(),
                             [&](const Offer& a, const Offer& b) { return tier(a) < tier(b); });
        }
        else if (cell.priority == 1)
        {
            std::stable_partition(candidates.begin(), candidates.end(), [&](const Offer& offer) {
                return m_users[offer.first].critical;
            });
        }
        auto budget = static_cast<uint32_t>(std::floor(cell.backhaul * m_capacity));
        for (const auto& [userIndex, count] : candidates)
        {
            auto& user = m_users[userIndex];
            const auto admitted = std::min(count, budget);
            for (uint32_t j = 0; j < admitted; ++j)
            {
                SeqTsHeader timestamp;
                timestamp.SetSeq(user.sequence++);
                auto packet = Create<Packet>(m_packetBytes - timestamp.GetSerializedSize());
                packet->AddHeader(timestamp);
                if (m_sender->SendTo(packet, 0, InetSocketAddress(m_addresses.GetAddress(userIndex), 9000)) > 0)
                {
                    ++user.admitted;
                    ++cell.admitted;
                }
            }
            budget -= admitted;
            if (!budget)
            {
                break;
            }
        }
    }
    if (Simulator::Now() + MilliSeconds(m_tickMs) < MilliSeconds(uint64_t{m_epochs} * m_epochMs))
    {
        Simulator::Schedule(MilliSeconds(m_tickMs), &Study::Tick, this);
    }
}

void
Study::Receive(uint32_t index, Ptr<Socket> socket)
{
    auto& user = m_users.at(index);
    while (auto packet = socket->Recv())
    {
        SeqTsHeader timestamp;
        packet->RemoveHeader(timestamp);
        const double delay = (Simulator::Now() - timestamp.GetTs()).GetSeconds() * 1000.0;
        ++user.received;
        user.delaySumMs += delay;
        user.receivedBeforeDeadline += delay <= m_delayCeiling;
    }
}

void
Study::Sinr(uint32_t index, uint16_t cell, uint16_t, double value, uint16_t)
{
    auto& user = m_users.at(index);
    if (user.rrc->GetCellId() == cell && value > 0 && std::isfinite(value))
    {
        user.sinrSum += value;
        ++user.sinrCount;
    }
}

void
Study::Rsrp(uint32_t index, uint16_t, uint16_t cell, double value, double, bool serving, uint8_t)
{
    if (serving && std::isfinite(value))
    {
        auto& user = m_users.at(index);
        user.rsrp = value;
        const auto known = m_cellIndex.find(cell);
        user.rsrpCell = known == m_cellIndex.end() ? -1 : known->second;
        user.rsrpTime = Simulator::Now();
    }
}

void
Study::Observe(uint32_t epoch)
{
    std::vector<uint32_t> users(m_cells.size());
    for (uint32_t i = 0; i < m_users.size(); ++i)
    {
        auto& user = m_users[i];
        const int serving = Serving(user);
        const bool connected = user.rrc->GetState() == NrUeRrc::CONNECTED_NORMALLY;
        if (serving >= 0 && connected)
        {
            ++users[serving];
        }
        const auto position = m_ueNodes.Get(i)->GetObject<MobilityModel>()->GetPosition();
        const double rsrp = user.rsrpCell == serving &&
                            Simulator::Now() - user.rsrpTime <= MilliSeconds(m_epochMs)
                                ? user.rsrp : Missing;
        const double sinr = user.sinrCount ? 10 * std::log10(user.sinrSum / user.sinrCount) : Missing;
        std::cout << "UE," << epoch << ',' << i << ',' << serving << ',' << connected << ','
                  << position.x << ',' << position.y << ',' << user.offered << ',' << user.admitted
                  << ',' << user.received << ','
                  << (user.received ? user.delaySumMs / user.received : Missing) << ','
                  << rsrp << ',' << sinr << ',' << user.receivedBeforeDeadline << '\n';
        user.offered = user.admitted = user.received = user.receivedBeforeDeadline = user.sinrCount = 0;
        user.delaySumMs = user.sinrSum = 0;
    }
    for (uint32_t i = 0; i < m_cells.size(); ++i)
    {
        auto& cell = m_cells[i];
        std::cout << "CELL," << epoch << ',' << i << ',' << cell.online << ',' << cell.backhaul
                  << ',' << cell.phy->GetTxPower() << ',' << cell.priority << ',' << cell.battery
                  << ',' << cell.totalEnergy << ',' << cell.offered << ',' << cell.admitted << ','
                  << users[i] << '\n';
        cell.offered = cell.admitted = 0;
    }
    std::cout << "READY," << epoch << std::endl;
    std::string line, verb, kind;
    // Allocate the branch-command buffer once before taking any sibling snapshots.
    line.reserve(4096);
    int target, subject;
    double value;
    do
    {
        if (!std::getline(std::cin, line))
        {
            throw std::runtime_error("Controller ended before final epoch");
        }
        if (line.rfind("branch ", 0) == 0)
        {
            // At a measurement barrier the live state already includes all
            // preceding packet events. A child resumes at this same decision.
            ForkBranch(line);
        }
        else
        {
            break;
        }
    } while (true);
    std::istringstream command(line);
    if (!(command >> verb >> kind >> target >> subject >> value))
    {
        throw std::runtime_error("Invalid controller message");
    }
    if (verb == "finish" && kind == "noop")
    {
        // A single-action counterfactual needs only its complete outcome window.
        Act(epoch, "none", kind, target, subject, value);
        Simulator::Stop(NanoSeconds(1));
        return;
    }
    Act(epoch, verb, kind, target, subject, value);
    if (epoch < m_epochs)
    {
        Simulator::Schedule(MilliSeconds(m_epochMs), &Study::Observe, this, epoch + 1);
    }
}

void
Study::Act(uint32_t epoch, const std::string& verb, const std::string& kind, int target,
           int subject, double value)
{
    std::string status = "rejected";
    double before = Missing;
    double after = Missing;
    if (verb == "none" && kind == "noop")
    {
        status = "noop";
    }
    else if ((verb == "apply" || verb == "restore") && target >= 0 &&
             static_cast<size_t>(target) < m_cells.size() && m_cells[target].online)
    {
        auto& cell = m_cells[target];
        if (kind == "power")
        {
            before = cell.phy->GetTxPower();
            const auto proposed = verb == "apply" ? before + value : value;
            const auto required = m_reserve + Watts(proposed) * m_epochMs / 1000.0;
            if (proposed >= m_power && proposed <= m_maxPower &&
                (cell.battery < 0 || cell.battery >= required))
            {
                cell.phy->SetTxPower(proposed);
                after = cell.phy->GetTxPower();
                status = after == proposed ? "confirmed" : "rejected";
            }
        }
        else if (kind == "priority" && (value == 0 || value == 1 || value == 2))
        {
            before = cell.priority;
            cell.priority = static_cast<uint32_t>(value);
            after = cell.priority;
            status = "confirmed";
        }
        else if (kind == "handover" && subject >= 0 &&
                 static_cast<size_t>(subject) < m_users.size())
        {
            auto& user = m_users[subject];
            const int source = Serving(user);
            before = source;
            const auto position = m_ueNodes.Get(subject)->GetObject<MobilityModel>()->GetPosition();
            const auto count = std::count_if(m_users.begin(), m_users.end(), [&](const User& other) {
                return Serving(other) == target;
            });
            if (source >= 0 && source != target && m_cells[source].online && cell.backhaul > 0 &&
                user.rrc->GetState() == NrUeRrc::CONNECTED_NORMALLY &&
                count < m_maxUsers && CalculateDistance(position, cell.position) <= m_maxDistance)
            {
                m_nr->HandoverRequest(Time(0), m_ues.Get(subject), m_gnbs.Get(source),
                                      m_gnbs.Get(target));
                status = "scheduled";
            }
        }
    }
    std::cout << "ACK," << epoch << ',' << status << ',' << before << ',' << after << std::endl;
}

void
Study::Execute()
{
    Simulator::Run();
    std::cout << "TRANSPORT_CHECKED," << m_checkedFrames << std::endl;
    Simulator::Destroy();
    struct rusage usage{};
    getrusage(RUSAGE_SELF, &usage);
    std::cout << "RESOURCE," << usage.ru_maxrss << std::endl;
    std::cout << "DONE" << std::endl;
    if (m_checkpointChild)
    {
        _exit(0);
    }
}

// Every branch starts in the exact same initialized simulation state, including
// registered objects, scheduled events, channel RNG streams, and allocator state.
// The parent remains paused and is never advanced by an experimental branch.
bool
Study::ForkBranch(const std::string& line)
{
        // Keep all protocol parsing off the simulator heap. Siblings and the
        // continuing parent must enter the decision with the same allocator state.
        constexpr std::string_view prefix = "branch \"";
        const std::string_view request(line);
        const auto separator = request.find("\" \"", prefix.size());
        struct sockaddr_un addr{};
        char stderrPath[4096]{};
        if (!request.starts_with(prefix) || separator == std::string_view::npos ||
            request.back() != '"' || separator == prefix.size() || separator + 4 >= request.size())
        {
            throw std::runtime_error("Invalid branch request");
        }
        const auto socketPath = request.substr(prefix.size(), separator - prefix.size());
        const auto errorPath = request.substr(separator + 3, request.size() - separator - 4);
        if (socketPath.size() >= sizeof(addr.sun_path) || errorPath.size() >= sizeof(stderrPath) ||
            socketPath.find_first_of("\\\"") != std::string_view::npos ||
            errorPath.find_first_of("\\\"") != std::string_view::npos)
        {
            throw std::runtime_error("Invalid branch path");
        }
        addr.sun_family = AF_UNIX;
        socketPath.copy(addr.sun_path, socketPath.size());
        errorPath.copy(stderrPath, errorPath.size());
        std::cout.flush();
        std::cerr.flush();
        const pid_t pid = fork();
        if (pid < 0)
        {
            throw std::runtime_error("Cannot fork initialized simulation state");
        }
        if (pid == 0)
        {
            const int conn = socket(AF_UNIX, SOCK_STREAM, 0);
            const int err = open(stderrPath, O_WRONLY | O_CREAT | O_TRUNC, 0600);
            if (conn < 0 || err < 0 || connect(conn, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0)
            {
                _exit(125);
            }
            if (dup2(conn, STDIN_FILENO) < 0 || dup2(conn, STDOUT_FILENO) < 0 || dup2(err, STDERR_FILENO) < 0)
            {
                _exit(125);
            }
            close(conn);
            close(err);
            std::cin.clear();
            m_checkpointChild = true;
            return true;
        }
        std::cout << "CHECKPOINT_BRANCH," << pid << std::endl;
        int status = 0;
        while (waitpid(pid, &status, 0) < 0)
        {
            if (errno != EINTR)
            {
                throw std::runtime_error("Unable to wait for checkpoint branch");
            }
        }
        const int code = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
        std::cout << "CHECKPOINT_EXIT," << code << std::endl;
        return false;
}

void
Study::CheckpointServer()
{
    std::cout << "CHECKPOINT_READY" << std::endl;
    std::string line;
    line.reserve(4096);
    while (std::getline(std::cin, line))
    {
        if (line == "stop")
        {
            Simulator::Destroy();
            return;
        }
        if (ForkBranch(line))
        {
            try
            {
                Execute();
                _exit(0);
            }
            catch (const std::exception& error)
            {
                std::cerr << error.what() << std::endl;
                _exit(1);
            }
        }
    }
    Simulator::Destroy();
}

void
Study::Run(bool checkpoint)
{
    Install();
    std::cout << std::setprecision(12);
    for (const auto& event : m_events)
    {
        Simulator::Schedule(MilliSeconds(uint64_t{event.epoch} * m_epochMs), &Study::UpdateEvent,
                            this, event);
    }
    Simulator::Schedule(MilliSeconds(m_epochMs), &Study::Observe, this, 1);
    Simulator::Schedule(NanoSeconds(1), &Study::Tick, this);
    Simulator::Stop(MilliSeconds(uint64_t{m_epochs} * m_epochMs) + NanoSeconds(2));
    if (checkpoint)
    {
        CheckpointServer();
    }
    else
    {
        Execute();
    }
}

} // namespace

int
main(int argc, char** argv)
{
    try
    {
        if (argc != 2 && (argc != 3 || std::string(argv[2]) != "--checkpoint"))
        {
            throw std::runtime_error("Expected one generated scenario file");
        }
        std::ifstream input(argv[1]);
        Study study(input);
        study.Run(argc == 3);
    }
    catch (const std::exception& error)
    {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
