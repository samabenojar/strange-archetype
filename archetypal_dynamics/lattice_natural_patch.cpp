#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
constexpr int side = 48, sites = side * side;
constexpr double drive = 0.02, coupling = 6.0, exit_rate = 1.0, recovery = 0.2;
enum State : std::uint8_t { Q, A, R };
using Field = std::array<std::uint8_t, sites>;
using Random = std::mt19937_64;

const auto neighbors = [] {
    std::array<std::array<int, 4>, sites> result{};
    for (int i = 0; i < sites; ++i) {
        const int x = i % side, y = i / side;
        result[i] = {y * side + (x + 1) % side, y * side + (x + side - 1) % side,
                     ((y + 1) % side) * side + x, ((y + side - 1) % side) * side + x};
    }
    return result;
}();

struct Proposals {
    Random rng;
    std::exponential_distribution<double> wait;
    std::uniform_real_distribution<double> threshold;
    std::uniform_int_distribution<int> choose{0, sites - 1};
    double time;

    Proposals(std::uint64_t seed, double cap)
        : rng(seed), wait(cap * sites), threshold(0, cap), time(wait(rng)) {}

    template <typename Rate, typename Record>
    void advance(Field& field, double end, double interaction, Rate spontaneous, Record record) {
        while (time < end) {
            const int id = choose(rng);
            const double draw = threshold(rng);
            const auto prior = field[id];
            const double rate = prior == A ? exit_rate : prior == R ? recovery
                : spontaneous(id, time) + interaction / 4 * std::count_if(
                    neighbors[id].begin(), neighbors[id].end(),
                    [&](int neighbor) { return field[neighbor] == A; });
            if (draw < rate) {
                field[id] = (prior + 1) % 3;
                record(time, id, field[id]);
            }
            time += wait(rng);
        }
    }
};

template <typename T>
void write(T value) {
    std::cout.write(reinterpret_cast<const char*>(&value), sizeof(value));
}

template <typename T>
T read() {
    T value{};
    if (!std::cin.read(reinterpret_cast<char*>(&value), sizeof(value))) {
        throw std::runtime_error("truncated probe input");
    }
    return value;
}

void trace(std::uint64_t seed, bool fixed, double burn, double horizon) {
    Random rng(4 * seed);
    Field field{};
    if (fixed) {
        std::array<int, sites> ids{};
        std::iota(ids.begin(), ids.end(), 0);
        std::shuffle(ids.begin(), ids.end(), rng);
        for (int j = 0; j < 461; ++j) field[ids[j]] = A;
    } else {
        std::bernoulli_distribution start(0.2);
        for (auto& state : field) state = start(rng) ? A : Q;
    }
    Proposals proposals(4 * seed + 1, drive + coupling);
    const auto spontaneous = [](int, double) { return drive; };
    proposals.advance(field, burn, coupling, spontaneous, [](double, int, std::uint8_t) {});
    std::cout.write(reinterpret_cast<const char*>(field.data()), sites);
    proposals.advance(field, burn + horizon, coupling, spontaneous,
                      [burn](double time, int site, std::uint8_t state) {
        write(time - burn);
        write(static_cast<std::uint16_t>(site));
        write(state);
    });
}

void probe(double pulse, double readout, double boost, double interaction) {
    Field field{};
    Field regions{};
    while (std::cin.peek() != std::char_traits<char>::eof()) {
        const auto seed = read<std::uint64_t>();
        const auto target = read<std::uint8_t>();
        if (!std::cin.read(reinterpret_cast<char*>(field.data()), sites)
            || !std::cin.read(reinterpret_cast<char*>(regions.data()), sites)) {
            throw std::runtime_error("truncated probe field");
        }
        std::array<std::int32_t, 6> counts{};
        Proposals proposals(seed, std::max(drive + boost + interaction, exit_rate));
        proposals.advance(field, readout, interaction,
                          [&](int i, double time) {
            return drive + (regions[i] == target && target && time < pulse ? boost : 0);
        }, [&](double, int i, std::uint8_t state) {
            if (state == A && regions[i]) ++counts[regions[i]];
        });
        std::array<std::int32_t, 6> active{};
        for (int i = 0; i < sites; ++i) {
            if (field[i] == A && regions[i]) ++active[regions[i]];
        }
        active[0] = std::count(field.begin(), field.end(), A);
        for (int region = 1; region <= 4; ++region) write(counts[region]);
        for (int region = 0; region <= 4; ++region) write(active[region]);
    }
}
}

int main(int argc, char** argv) {
    try {
        if (argc == 6 && std::string(argv[1]) == "trace") {
            trace(std::stoull(argv[2]), std::string(argv[3]) == "fixed_count",
                  std::stod(argv[4]), std::stod(argv[5]));
        } else if (argc == 6 && std::string(argv[1]) == "probe") {
            probe(std::stod(argv[2]), std::stod(argv[3]), std::stod(argv[4]), std::stod(argv[5]));
        } else {
            throw std::invalid_argument("expected trace or probe with four arguments");
        }
        return std::cout ? 0 : 1;
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
}
