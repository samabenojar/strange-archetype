// Exact continuous-time Q/A/R trajectories, coupled at the level of site proposals.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <vector>

namespace {
constexpr int side = 48, sites = side * side, shells = side + 1, groups = shells + 3;
constexpr std::array<int, 3> offsets{1, 2, 4};
enum State : std::uint8_t { Q, A, R };
using Field = std::array<State, sites>;
using Random = std::mt19937_64;
using Neighbors = std::array<std::array<int, 4>, sites>;
using Counts = std::array<std::int32_t, groups>;

const Neighbors adjacent = [] {
    Neighbors n{};
    for (int i = 0; i < sites; ++i) {
        const int x = i % side, y = i / side;
        n[i] = {y*side + (x+1)%side, y*side + (x+side-1)%side,
                ((y+1)%side)*side+x, ((y+side-1)%side)*side+x};
    }
    return n;
}();

struct Geometry {
    std::array<int,sites> distance{}, axis_group{};
    Neighbors cut = adjacent;
    Geometry(int source, int radius) {
        axis_group.fill(-1);
        for (int i = 0; i < sites; ++i) {
            int dx = std::abs(i%side - source%side), dy = std::abs(i/side - source/side);
            dx = std::min(dx, side-dx);
            dy = std::min(dy, side-dy);
            distance[i] = dx + dy;
            if (dx == 0 || dy == 0) {
                auto it = std::find(offsets.begin(), offsets.end(), distance[i]);
                if (it != offsets.end()) axis_group[i] = shells + int(it - offsets.begin());
            }
        }
        for (int i = 0; i < sites; ++i)
            for (int& j : cut[i])
                if ((distance[i] <= radius) != (distance[j] <= radius)) j = -1;
    }
};

struct Rates { double drive, coupling, exit, recovery; };

bool apply(Field& field, int id, double threshold, const Rates& rate, const Neighbors& edges) {
    const State previous = field[id];
    double hazard;
    if (previous == Q) {
        int count = 0;
        if (rate.coupling > 0)
            for (int j : edges[id]) count += j >= 0 && field[j] == A;
        hazard = rate.drive + (rate.coupling / 4.0) * count;
    } else {
        hazard = previous == A ? rate.exit : rate.recovery;
    }
    if (threshold >= hazard) return false;
    field[id] = static_cast<State>((int(previous) + 1) % 3);
    return previous == Q;
}

template<class F>
void proposals(double duration, const Rates& rates, Random& rng, F consume) {
    const double cap = std::max({rates.drive + rates.coupling, rates.exit, rates.recovery});
    std::poisson_distribution<int> poisson(duration * cap * sites);
    std::uniform_real_distribution<double> threshold(0, cap);
    std::uniform_int_distribution<int> choose(0, sites - 1);
    const int n = poisson(rng);
    for (int i=0; i<n; ++i) {
        const int id = choose(rng);
        const double value = threshold(rng);
        consume(id, value);
    }
}

void increment(Counts& counts, const Geometry& g, int id) {
    ++counts[g.distance[id]];
    const int group = g.axis_group[id];
    if (group >= 0) ++counts[group];
}

int select_source(const Field& field, Random& rng) {
    std::vector<int> eligible;
    for (int i=0; i<sites; ++i) if (field[i] == Q) eligible.push_back(i);
    if (eligible.empty()) throw std::runtime_error("no quiescent site");
    return eligible[std::uniform_int_distribution<int>(0, int(eligible.size())-1)(rng)];
}

Field initial(bool fixed, Random& rng) {
    Field f{};
    if (fixed) {
        std::array<int,sites> ids{};
        std::iota(ids.begin(), ids.end(), 0);
        std::shuffle(ids.begin(), ids.end(), rng);
        for (int i=0; i<461; ++i) f[ids[i]] = A;
    } else {
        std::bernoulli_distribution bernoulli(.2);
        for (auto& s : f) if (bernoulli(rng)) s = A;
    }
    return f;
}

template<class T>
void emit(const T& record) {
    std::cout.write(reinterpret_cast<const char*>(record.data()), sizeof(record[0])*record.size());
}

void simulate(int block, std::uint64_t seed, const Rates& rate, bool uncoupled, double burn,
              int radius, const std::vector<double>& ends) {
    Random init_rng(seed), burn_rng(seed+1), source_rng(seed+2), read_rng(seed+3);
    Field checkpoint = initial(block%2, init_rng);
    proposals(burn, rate, burn_rng, [&](int id, double draw) {
        apply(checkpoint, id, draw, rate, adjacent);
    });
    const int source = select_source(checkpoint, source_rng);
    const Geometry g(source, radius);
    std::array<Field,4> paths{checkpoint, checkpoint, checkpoint, checkpoint};
    paths[1][source] = A; paths[3][source] = A;
    emit(std::array<std::int32_t,4>{block, source,
         int(std::count(checkpoint.begin(),checkpoint.end(),A)),
         int(std::count(checkpoint.begin(),checkpoint.end(),Q))});
    double start = 0;
    for (double end : ends) {
        std::array<Counts,4> counts{};
        proposals(end-start, rate, read_rng, [&](int id, double draw) {
            bool sham = apply(paths[0], id, draw, rate, adjacent);
            bool pulse = apply(paths[1], id, draw, rate, adjacent);
            if (sham) increment(counts[0], g, id);
            if (pulse) increment(counts[1], g, id);
            if (uncoupled) {
                if (id != source && paths[0][id] != paths[1][id])
                    throw std::runtime_error("uncoupled divergence away from source");
            } else {
                bool cut_sham = apply(paths[2], id, draw, rate, g.cut);
                bool cut_pulse = apply(paths[3], id, draw, rate, g.cut);
                if (cut_sham) increment(counts[2], g, id);
                if (cut_pulse) increment(counts[3], g, id);
                if (g.distance[id] > radius && paths[2][id] != paths[3][id])
                    throw std::runtime_error("divergence outside cut");
            }
        });
        const int n = uncoupled ? 2 : 4;
        for (int p=0; p<n; ++p) emit(counts[p]);
        start = end;
    }
}
}

int main(int argc, char** argv) {
    try {
        if (argc < 12) throw std::invalid_argument("missing required study options");
        const int begin = std::stoi(argv[1]), count = std::stoi(argv[2]);
        const auto base = std::stoull(argv[3]);
        Rates full{std::stod(argv[4]), std::stod(argv[5]), std::stod(argv[7]), std::stod(argv[8])};
        Rates isolated{std::stod(argv[6]), 0, full.exit, full.recovery};
        const int radius = std::stoi(argv[9]);
        const double burn = std::stod(argv[10]);
        std::vector<double> ends;
        for (int i=11; i<argc; ++i) ends.push_back(std::stod(argv[i]));
        if (ends[0]<=0 || !std::is_sorted(ends.begin(),ends.end()) || radius<1 || radius>=side/2)
            throw std::invalid_argument("invalid geometry or intervals");
        for (int i=begin; i<begin+count; ++i) {
            const auto seed = base + 10ULL*i;
            simulate(i, seed, full, false, burn, radius, ends);
            simulate(i, seed+5, isolated, true, burn, radius, ends);
        }
        return std::cout ? 0 : 1;
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
}
