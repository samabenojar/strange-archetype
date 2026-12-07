// Exact uniformization of the Q/A/R generator used by lattice_pilot.cpp.
// Only event order is needed within each interval of fixed rates.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
constexpr int side = 48;
constexpr int sites = side * side;
enum State : unsigned char { quiescent, active, refractory };
using Field = std::array<State, sites>;
using Random = std::mt19937_64;
using Neighbors = std::array<std::array<int, 4>, sites>;

Neighbors geometry() {
    Neighbors neighbors{};
    for (int id = 0; id < sites; ++id) {
        int x = id % side, y = id / side;
        neighbors[id] = {y * side + (x + 1) % side, y * side + (x + side - 1) % side,
                         ((y + 1) % side) * side + x, ((y + side - 1) % side) * side + x};
    }
    return neighbors;
}
const Neighbors neighbors = geometry();

struct Regions {
    // 0 = outside; 1,2 = written and unwritten disks; 3,4 = their rings.
    std::array<int, sites> label{};
    std::array<int, 5> counts{};
    int center, other;
    Regions(int first, int second, int radius, int ring): center(first), other(second) {
        if (radius < 1 || ring < 1 || 2 * (radius + ring) >= side / 2)
            throw std::runtime_error("regions must be distinct");
        for (int id = 0; id < sites; ++id) {
            int which = 0;
            for (int c : {first, second}) {
                ++which;
                int dx = std::abs(c % side - id % side), dy = std::abs(c / side - id / side);
                dx = std::min(dx, side - dx); dy = std::min(dy, side - dy);
                const int d2 = dx * dx + dy * dy;
                if (d2 <= radius * radius) label[id] = which;
                else if (d2 <= (radius + ring) * (radius + ring)) label[id] = 2 + which;
            }
            ++counts[label[id]];
        }
        if (counts[1] != counts[2] || counts[3] != counts[4]) throw std::runtime_error("geometry");
    }
};

struct Rates {
    double drive, coupling, exit, recovery;
};

bool update(Field& field, int id, double threshold, const Rates& rates, double extra) {
    switch (field[id]) {
        case quiescent: {
            int count = 0;
            if (rates.coupling)
                for (int j : neighbors[id]) count += field[j] == active;
            if (threshold < rates.drive + extra + rates.coupling * count / 4.0) {
                field[id] = active;
                return true;
            }
            break;
        }
        case active:
            if (threshold < rates.exit) field[id] = refractory;
            break;
        case refractory:
            if (threshold < rates.recovery) field[id] = quiescent;
            break;
    }
    return false;
}

template<class Apply>
void events(double duration, double cap, Random& rng, Apply apply) {
    std::poisson_distribution<int> proposals(duration * cap * sites);
    std::uniform_int_distribution<int> choose(0, sites - 1);
    std::uniform_real_distribution<double> threshold(0, cap);
    const int n = proposals(rng);
    for (int event = 0; event < n; ++event) {
        const int id = choose(rng);
        apply(id, threshold(rng));
    }
}

void erase(Field& field, Random& rng) {
    std::vector<int> ids;
    int count = 0;
    for (int i = 0; i < sites; ++i) {
        if (field[i] == active) continue;
        count += field[i] == refractory;
        ids.push_back(i);
        field[i] = quiescent;
    }
    std::shuffle(ids.begin(), ids.end(), rng);
    for (int i = 0; i < count; ++i) field[ids[i]] = refractory;
}

void read(const Field& checkpoint, const Regions& regions, const Rates& rates,
          double drive, double duration, unsigned long long seed, bool erased,
          std::array<int, 5>& differences) {
    Field pulse = checkpoint;
    if (erased) {
        Random erase_rng(seed + 1);
        erase(pulse, erase_rng);
    }
    Field sham = pulse;
    Random read_rng(seed);
    const double cap = std::max({rates.drive + rates.coupling + drive, rates.exit, rates.recovery});
    events(duration, cap, read_rng, [&](int id, double draw) {
        const int label = regions.label[id];
        const double extra = (label == 1 || label == 2) ? drive : 0;
        const bool on = update(pulse, id, draw, rates, extra);
        const bool off = update(sham, id, draw, rates, 0);
        differences[label] += int(on) - int(off);
    });
}

void run_block(int block, unsigned long long seed, const Rates& full, double matched,
               int burn, int radius, int ring, double read_drive, double duration,
               const std::vector<int>& delays) {
    Random layout(seed);
    std::uniform_int_distribution<int> site(0, sites - 1);
    std::bernoulli_distribution coin(0.5);
    int first = site(layout);
    const int second = coin(layout) ? (first + sites / 2) % sites
        : (first / side) * side + (first % side + side / 2) % side;
    const bool swap = coin(layout);
    const Regions regions(swap ? second : first, swap ? first : second, radius, ring);
    const int permutation = coin(layout) ? 1 : -1;
    for (int arm = 0; arm < 2; ++arm) {
        const Rates rates = arm ? Rates{matched, 0, full.exit, full.recovery} : full;
        Field sham{};
        Random init(seed + 2), dynamics(seed + 10 + arm);
        if (block % 2) {
            std::array<int, sites> ids;
            std::iota(ids.begin(), ids.end(), 0);
            std::shuffle(ids.begin(), ids.end(), init);
            for (int i = 0; i < 461; ++i) sham[ids[i]] = active;
        } else {
            std::bernoulli_distribution initial(0.2);
            for (State& s : sham) if (initial(init)) s = active;
        }
        const double cap = std::max({rates.drive + rates.coupling, rates.exit, rates.recovery});
        events(burn, cap, dynamics, [&](int id, double draw){ update(sham, id, draw, rates, 0); });
        Field written = sham;
        int recruited = 0;
        for (int id = 0; id < sites; ++id) {
            if (regions.label[id] == 1) {
                recruited += written[id] != active;
                written[id] = active;
            }
        }
        const int baseline = std::count(sham.begin(), sham.end(), active);
        int last = 0;
        for (int delay : delays) {
            events(delay - last, cap, dynamics, [&](int id, double draw) {
                update(written, id, draw, rates, 0);
                update(sham, id, draw, rates, 0);
            });
            last = delay;
            for (int w = 0; w <= 1; ++w) {
                const Field& field = w ? written : sham;
                for (int e = 0; e <= 1; ++e) {
                    std::array<int, 5> delta{};
                    read(field, regions, rates, read_drive, duration,
                         seed + 100 + 200 * arm + 2 * delay, e, delta);
                    std::cout << block << ',' << arm << ',' << delay << ',' << w << ',' << e
                              << ',' << permutation << ',' << baseline << ',' << recruited
                              << ',' << regions.counts[1] << ',' << regions.counts[3]
                              << ',' << regions.center << ',' << regions.other;
                    for (int g = 1; g <= 4; ++g) std::cout << ',' << delta[g];
                    std::cout << '\n';
                }
            }
        }
    }
}
}

int main(int argc, char** argv) {
    try {
        if (argc < 15) throw std::invalid_argument("expected block range, seed, rates, geometry and delays");
        int first = std::stoi(argv[1]), count = std::stoi(argv[2]);
        auto base = std::stoull(argv[3]);
        Rates rates{std::stod(argv[4]), std::stod(argv[5]), std::stod(argv[7]), std::stod(argv[8])};
        const double matched = std::stod(argv[6]);
        std::vector<int> delays;
        for (int i = 14; i < argc; ++i) delays.push_back(std::stoi(argv[i]));
        if (first < 0 || count < 1 || !std::is_sorted(delays.begin(), delays.end())
            || delays.front() < 1 || delays.back() >= 100) throw std::invalid_argument("invalid schedule");
        for (int i = first; i < first + count; ++i)
            run_block(i, base + 1000ULL * i, rates, matched, std::stoi(argv[9]), std::stoi(argv[10]),
                      std::stoi(argv[11]), std::stod(argv[12]), std::stod(argv[13]), delays);
    } catch (const std::exception& e) {
        std::cerr << e.what() << '\n';
        return 1;
    }
    return 0;
}
