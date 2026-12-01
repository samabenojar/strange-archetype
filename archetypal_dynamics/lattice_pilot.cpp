#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <iostream>
#include <numbers>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
constexpr int side = 48;
constexpr int sites = side * side;
constexpr int population = 461;
constexpr int default_frames = 640;
constexpr double pi = std::numbers::pi;
using Random = std::mt19937_64;

struct Point {
    double x;
    double y;
};

double wrap(double value) {
    return value - side * std::floor(value / side);
}

double squared_distance(Point left, Point right) {
    const double dx = std::remainder(left.x - right.x, side);
    const double dy = std::remainder(left.y - right.y, side);
    return dx * dx + dy * dy;
}

Point site_point(int id) {
    return {double(id % side), double(id / side)};
}

std::vector<Point> initialize(bool lattice, const std::string& family, Random& rng) {
    if (family != "uniform" && family != "compact" && family != "dispersed") {
        throw std::invalid_argument("unknown start family");
    }
    std::uniform_real_distribution<double> uniform(0, side);
    std::uniform_int_distribution<int> site(0, sites - 1);
    const Point center{uniform(rng), uniform(rng)};
    const double compact_radius_squared = 0.30 * sites / pi;
    std::array<bool, sites> occupied{};
    std::vector<Point> points;
    for (int attempt = 0; attempt < 1000000 && points.size() < population; ++attempt) {
        const int id = lattice ? site(rng) : 0;
        const Point point = lattice ? site_point(id) : Point{uniform(rng), uniform(rng)};
        if (lattice && occupied[id]) continue;
        if (family == "compact" && squared_distance(point, center) > compact_radius_squared) {
            continue;
        }
        if (family == "dispersed" && std::any_of(points.begin(), points.end(), [&](Point prior) {
            return squared_distance(point, prior) < 1.25 * 1.25;
        })) {
            continue;
        }
        points.push_back(point);
        occupied[id] = true;
    }
    if (points.size() != population) throw std::runtime_error("initializer exhausted its proposals");
    return points;
}

void write_frame(const std::vector<double>& records) {
    const auto size = static_cast<std::uint32_t>(records.size() / 3);
    std::cout.write(reinterpret_cast<const char*>(&size), sizeof(size));
    std::cout.write(reinterpret_cast<const char*>(records.data()), records.size() * sizeof(double));
}

void run_lattice(const std::vector<Point>& initial, int frames, int stride, Random& rng) {
    enum State { quiescent, active, refractory };
    std::array<State, sites> states{};
    std::array<std::array<int, 4>, sites> neighbors{};
    for (int id = 0; id < sites; ++id) {
        const int x = id % side;
        const int y = id / side;
        neighbors[id] = {
            y * side + (x + 1) % side, y * side + (x + side - 1) % side,
            ((y + 1) % side) * side + x, ((y + side - 1) % side) * side + x,
        };
    }
    for (const auto& point : initial) states[int(point.y) * side + int(point.x)] = active;
    constexpr double drive = 0.02;
    constexpr double coupling = 6.0;
    constexpr double max_rate = drive + coupling;
    std::exponential_distribution<double> wait(max_rate * sites);
    std::uniform_real_distribution<double> accept(0.0, max_rate);
    std::uniform_int_distribution<int> choose(0, sites - 1);
    double event = wait(rng);

    for (int frame = 0; frame < frames; ++frame) {
        while (event < double(frame) * stride) {
            const int id = choose(rng);
            const double draw = accept(rng);
            switch (states[id]) {
                case quiescent: {
                    const int count = std::count_if(
                        neighbors[id].begin(), neighbors[id].end(),
                        [&](int neighbor) { return states[neighbor] == active; }
                    );
                    if (draw < drive + coupling * count / 4) states[id] = active;
                    break;
                }
                case active:
                    if (draw < 1.0) states[id] = refractory;
                    break;
                case refractory:
                    if (draw < 0.2) states[id] = quiescent;
                    break;
            }
            event += wait(rng);
        }
        std::vector<double> records;
        for (int id = 0; id < sites; ++id) {
            if (states[id] == active) {
                const auto point = site_point(id);
                records.insert(records.end(), {double(id), point.x, point.y});
            }
        }
        write_frame(records);
    }
}

std::array<int, population> crowding(const std::vector<Point>& points) {
    constexpr int bins = side / 2;
    std::array<int, bins * bins> cells;
    cells.fill(-1);
    std::array<int, population> next;
    for (int id = 0; id < population; ++id) {
        const int cell = int(points[id].y / 2) * bins + int(points[id].x / 2);
        next[id] = cells[cell];
        cells[cell] = id;
    }
    std::array<int, population> counts{};
    for (int id = 0; id < population; ++id) {
        const int x = int(points[id].x / 2);
        const int y = int(points[id].y / 2);
        for (int dy = -1; dy <= 1; ++dy) {
            for (int dx = -1; dx <= 1; ++dx) {
                const int cell = ((y + dy + bins) % bins) * bins + (x + dx + bins) % bins;
                for (int other = cells[cell]; other != -1; other = next[other]) {
                    if (other > id && squared_distance(points[id], points[other]) <= 4) {
                        ++counts[id];
                        ++counts[other];
                    }
                }
            }
        }
    }
    return counts;
}

void run_movers(std::vector<Point> points, int steps_per_frame, int frames, int stride, Random& rng) {
    const double dt = 1.0 / steps_per_frame;
    const double decay = std::expm1(-dt / 2);
    std::uniform_real_distribution<double> heading(0, 2 * pi);
    std::normal_distribution<double> turn(0, std::sqrt(0.4 * dt));
    std::array<double, population> angles;
    for (auto& angle : angles) angle = heading(rng);
    const auto initial_counts = crowding(points);
    std::array<double, population> memory;
    std::copy(initial_counts.begin(), initial_counts.end(), memory.begin());

    for (int frame = 0; frame < frames; ++frame) {
        std::vector<double> records;
        records.reserve(3 * population);
        for (int id = 0; id < population; ++id) {
            records.insert(records.end(), {double(id), points[id].x, points[id].y});
        }
        write_frame(records);
        if (frame == frames - 1) break;

        for (std::int64_t step = 0; step < static_cast<std::int64_t>(steps_per_frame) * stride; ++step) {
            const auto counts = crowding(points);
            for (int id = 0; id < population; ++id) {
                const double m = memory[id] / 2;
                const double distance = dt * (0.1 + 1.9 / (1 + m * m * m));
                points[id].x = wrap(points[id].x + distance * std::cos(angles[id]));
                points[id].y = wrap(points[id].y + distance * std::sin(angles[id]));
                angles[id] = std::remainder(angles[id] + turn(rng), 2 * pi);
                memory[id] += decay * (memory[id] - counts[id]);
            }
        }
    }
}
}

int main(int argc, char* argv[]) {
    if (argc < 5 || argc > 7) {
        std::cerr << "Usage: lattice_pilot lattice|movers family seed steps_per_frame [frames [stride]]\n";
        return 1;
    }
    try {
        const std::string mechanism = argv[1];
        if (mechanism != "lattice" && mechanism != "movers") {
            throw std::invalid_argument("unknown mechanism");
        }
        const int steps_per_frame = std::stoi(argv[4]);
        if (steps_per_frame <= 0) throw std::invalid_argument("steps must be positive");
        const int frames = argc >= 6 ? std::stoi(argv[5]) : default_frames;
        if (frames <= 0) throw std::invalid_argument("frames must be positive");
        const int stride = argc == 7 ? std::stoi(argv[6]) : 1;
        if (stride <= 0) throw std::invalid_argument("stride must be positive");
        Random rng(std::stoull(argv[3]));
        const bool lattice = mechanism == "lattice";
        const auto initial = initialize(lattice, argv[2], rng);
        if (lattice) run_lattice(initial, frames, stride, rng);
        else run_movers(initial, steps_per_frame, frames, stride, rng);
    } catch (const std::exception& error) {
        std::cerr << error.what() << '\n';
        return 1;
    }
    return std::cout ? 0 : 1;
}
