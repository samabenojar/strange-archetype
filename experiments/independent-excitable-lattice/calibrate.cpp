#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <numbers>
#include <numeric>
#include <random>
#include <stdexcept>
#include <string_view>
#include <vector>

namespace {
constexpr int L = 48, cells = 16, area = L * L, frames = 128, probes = 128, seeds = 32;
constexpr double pi = std::numbers::pi;
constexpr std::array lags{1, 2, 4, 8};
constexpr std::array ceilings{0.02, 0.01, 0.02};
using Rng = std::mt19937_64;
using Distances = std::array<double, 3>;
struct Point { double x, y; };
using Layout = std::array<Point, 5>;
using Geometries = std::array<std::array<Layout, probes>, 3>;
using Counts = std::array<double, 5>;
using ProbeFrame = std::array<Counts, probes>;
using Trace = std::vector<ProbeFrame>;
struct Profile {
    std::array<double, 6> pair{};
    std::array<double, 18> triple{};
    std::array<double, 24> change{};
};

double unit(Rng& rng) { return std::generate_canonical<double, 53>(rng); }
int wrap(int x, int period) { return (x % period + period) % period; }
double wrap(double x) { return x - L * std::floor(x / L); }
Point offset(Point p, double r, double angle) {
    return {wrap(p.x + r * std::cos(angle)), wrap(p.y + r * std::sin(angle))};
}
Geometries make_probes(unsigned long long seed = 91771) {
    Rng rng(seed);
    Geometries result;
    for (int j = 0; j < 3; ++j) {
        const double r = std::array{5., 8., 12.}[j];
        for (auto& p : result[j]) {
            const Point origin{L * unit(rng), L * unit(rng)};
            const double direction = 2 * pi * unit(rng);
            p = {origin, offset(origin, r, direction), offset(origin, r, direction + pi / 3),
                 offset(origin, r, direction + pi / 2), offset(origin, r, direction + 2 * pi / 3)};
        }
    }
    return result;
}

class Index {
    std::array<std::vector<Point>, cells * cells> bins;
public:
    void clear() { for (auto& bin : bins) bin.clear(); }
    void add(Point p) { bins[int(p.y / 3) * cells + int(p.x / 3)].push_back(p); }
    std::array<int, 2> count(Point origin) const {
        std::array<int, 2> counts{};
        for (int cy = int(std::floor((origin.y - 2) / 3)); cy <= int((origin.y + 2) / 3); ++cy) {
            for (int cx = int(std::floor((origin.x - 2) / 3)); cx <= int((origin.x + 2) / 3); ++cx) {
                for (const auto p : bins[wrap(cy, cells) * cells + wrap(cx, cells)]) {
                    const double dx = std::min(std::abs(p.x - origin.x), L - std::abs(p.x - origin.x));
                    const double dy = std::min(std::abs(p.y - origin.y), L - std::abs(p.y - origin.y));
                    const double squared = dx * dx + dy * dy;
                    counts[0] += squared <= 1.;
                    counts[1] += squared <= 4.;
                }
            }
        }
        return counts;
    }
};

struct Moments {
    double x{}, y{}, z{}, xy{}, xz{}, yz{}, xyz{};
    void add(double a, double b, double c) {
        x += a; y += b; z += c;
        xy += a*b; xz += a*c; yz += b*c; xyz += a*b*c;
    }
    void null_add(double a, double b, double c, double f2, double f3) {
        x += a; y += b; z += c;
        xy += f2*a*b; xz += f2*a*c; yz += f2*b*c; xyz += f3*a*b*c;
    }
    double third(double n) const { return (xyz - (xy*z + xz*y + yz*x)/n + 2*x*y*z/(n*n))/n; }
    double centered_pair(double n) const { return (xy - x - y)/n + 1; }
};

struct Law {
    int wave = 2;
    double harmonic = 0.20, rate = 0.22, amplitude = 0.55, relative_phase = 0.0;
    bool diagonal = false;
};
Profile sample(const Geometries& geometry, bool lattice, int n, Law law, unsigned long long seed,
               int declared_clock = 1, int sampling_clock = 1, bool fixed = false, bool shape = false) {
    Rng rng(seed);
    const bool axis = unit(rng) < 0.5;
    const double phase = 2 * pi * unit(rng);
    const double rejection_bound = 1 + law.amplitude + std::abs(law.harmonic);
    std::array<int, area> sites;
    std::iota(sites.begin(), sites.end(), 0);
    Index index, support;
    if (lattice) for (const int i : sites) support.add({double(i % L), double(i / L)});
    std::array<Trace, 6> trace;
    for (int i = shape ? 1 : 0; i < 6; i += shape ? 2 : 1) trace[i].resize(frames);
    for (int t = 0; t < frames; ++t) {
        if (fixed && t > 0) {
            for (auto& sequence : trace) if (!sequence.empty()) sequence[t] = sequence[0];
            continue;
        }
        index.clear();
        const double time = double(t * sampling_clock) / declared_clock;
        const auto weight = [&](double x) {
            const double p = 2*pi*law.wave*x/L + phase + law.rate*time;
            return 1 + law.amplitude*std::cos(p) + law.harmonic*std::cos(2*p + law.relative_phase);
        };
        if (lattice) {
            // Random-order systematic PPS gives exactly n points and the specified site marginals.
            std::shuffle(sites.begin(), sites.end(), rng);
            std::array<double, L> probability;
            for (int i = 0; i < L; ++i) probability[i] = n * weight(i) / area;
            const double shift = unit(rng);
            double cdf = 0;
            int placed = 0;
            for (const int i : sites) {
                const int x = i % L, y = i / L;
                const int coordinate = law.diagonal ? wrap(x + (axis ? y : -y), L) : (axis ? y : x);
                cdf += probability[coordinate];
                if (placed + shift < cdf) {
                    index.add({double(i % L), double(i / L)});
                    ++placed;
                }
            }
            if (placed != n) throw std::runtime_error("wrong lattice count");
        } else {
            for (int i = 0; i < n;) {
                Point p{L * unit(rng), L * unit(rng)};
                const double coordinate = law.diagonal ? p.x + (axis ? p.y : -p.y) : (axis ? p.y : p.x);
                if (rejection_bound * unit(rng) < weight(coordinate)) { index.add(p); ++i; }
            }
        }
        for (int r = 0; r < 3; ++r) for (int p = 0; p < probes; ++p) for (int j = 0; j < 5; ++j) {
            const auto count = index.count(geometry[r][p][j]);
            if (!shape) trace[2*r][t][p][j] = count[0] * area / (n*pi);
            trace[2*r+1][t][p][j] = count[1] * area / (4*n*pi);
        }
    }
    const double f2 = double(n-1)/n * (lattice ? double(area)/(area-1) : 1.0);
    const double f3 = f2 * double(n-2)/n * (lattice ? double(area)/(area-2) : 1.0);
    Profile result;
    for (int i = shape ? 1 : 0; i < 6; i += shape ? 2 : 1) {
        std::array<Moments, 3> observed{}, reference{};
        for (int p = 0; p < probes; ++p) {
            Counts expected{1, 1, 1, 1, 1};
            if (lattice) for (int j = 0; j < 5; ++j) {
                expected[j] = support.count(geometry[i/2][p][j])[i%2] / ((i%2 ? 4 : 1)*pi);
            }
            for (int j = 0; j < 3; ++j) {
                for (const auto& frame : trace[i]) observed[j].add(frame[p][0], frame[p][1], frame[p][j+2]);
                reference[j].null_add(expected[0], expected[1], expected[j+2], f2, f3);
            }
        }
        result.pair[i] = observed[0].centered_pair(probes*frames) - reference[0].centered_pair(probes);
        for (int j = 0; j < 3; ++j) {
            result.triple[3*i+j] = observed[j].third(probes*frames) - reference[j].third(probes);
        }
        if (shape) continue;
        for (int j = 0; j < 4; ++j) {
            const int lag = lags[j];
            double change = 0;
            for (int t = 0; t < frames - lag; ++t) for (int p = 0; p < probes; ++p) {
                const auto& a = trace[i][t][p];
                const auto& b = trace[i][t+lag][p];
                change += ((a[0]-1)*(a[1]-b[1]) + (a[1]-1)*(a[0]-b[0]))/2;
            }
            result.change[4*i+j] = change / ((frames-lag)*probes);
        }
    }
    return result;
}

template<std::size_t N>
double rms(const std::array<double, N>& a, const std::array<double, N>& b) {
    double sum = 0;
    for (std::size_t i = 0; i < N; ++i) { const double d = a[i] - b[i]; sum += d*d; }
    return std::sqrt(sum/N);
}
Distances distance(const Profile& a, const Profile& b) {
    return {rms(a.pair, b.pair), rms(a.triple, b.triple), rms(a.change, b.change)};
}

template<std::size_t N>
double wide_rms(const std::array<double, N>& a, const std::array<double, N>& b) {
    // Each separation stores the radius-one coordinates followed by radius-two coordinates.
    constexpr int width = N / 6;
    double sum = 0;
    for (int r = 0; r < 3; ++r) for (int j = 0; j < width; ++j) {
        const int k = (2*r+1)*width+j;
        const double d = a[k]-b[k];
        sum += d*d;
    }
    return std::sqrt(sum/(3*width));
}

Distances wide_distance(const Profile& a, const Profile& b) {
    return {wide_rms(a.pair, b.pair), wide_rms(a.triple, b.triple), wide_rms(a.change, b.change)};
}

constexpr int pooled_records = 6, development_blocks = 16;
constexpr std::array<std::string_view, 4> patterns{"reference", "wavelength", "shape", "dynamics"};
constexpr std::array<std::string_view, 3> profiles{"pair", "triple", "change"};

struct Observation { Profile single, pooled; };
Observation render(const Geometries& geometry, bool lattice, Law law, unsigned long long seed) {
    const int count = std::lround(0.08*area);
    const auto add = [](auto& sum, const auto& term) {
        for (std::size_t i = 0; i < sum.size(); ++i) sum[i] += term[i] / pooled_records;
    };
    Observation record{};
    for (int k = 0; k < pooled_records; ++k) {
        const auto p = sample(geometry, lattice, count, law, seed+k);
        if (k == 0) record.single = p;
        add(record.pooled.pair, p.pair);
        add(record.pooled.triple, p.triple);
        add(record.pooled.change, p.change);
    }
    return record;
}

std::array<Law, 4> laws(Law reference) {
    auto result = std::array{reference, reference, reference, reference};
    result[1].wave *= 2;
    result[2].harmonic *= -1;
    result[3].rate *= 2;
    return result;
}

struct Noise {
    double aa{}, bb{}, ab{};
    std::array<double, development_blocks> excess{};
    void add(int block, double a, double b, double c, double d) {
        aa += a*a; bb += b*b;
        const double cross = (c*c+d*d)/2;
        ab += cross;
        excess[block] = cross-(a*a+b*b)/2;
    }
    void print() const {
        std::array<double, 2000> bootstrap{};
        Rng rng(332501);
        std::uniform_int_distribution<int> draw(0, development_blocks-1);
        for (auto& mean : bootstrap) {
            for (int k = 0; k < development_blocks; ++k) mean += excess[draw(rng)];
            mean /= development_blocks;
        }
        std::sort(bootstrap.begin(), bootstrap.end());
        std::cout << ' ' << std::sqrt(aa/development_blocks)
                  << ' ' << std::sqrt(bb/development_blocks)
                  << ' ' << std::sqrt(ab/development_blocks)
                  << ' ' << 1e4*(ab-(aa+bb)/2)/development_blocks
                  << ' ' << 1e4*bootstrap[49] << ' ' << 1e4*bootstrap[1949];
    }
};

template<class Metric>
std::array<Distances, 4> replicate_distances(const std::array<Observation, 4>& records,
                                             Profile Observation::*view, Metric metric) {
    const auto& a = records[0].*view;
    const auto& a2 = records[1].*view;
    const auto& b = records[2].*view;
    const auto& b2 = records[3].*view;
    return {metric(a, a2), metric(b, b2), metric(a, b), metric(a2, b2)};
}

double quantile(std::vector<double>& data, double q) {
    const auto i = static_cast<std::size_t>(std::ceil(q*data.size()))-1;
    std::nth_element(data.begin(), data.begin()+i, data.end());
    return data[i];
}

int precision_calibration() {
    using Views = std::array<std::array<Noise, 3>, 3>;
    constexpr std::array<std::string_view, 3> budgets{"both-single", "wide-single", "wide-pooled"};
    std::array<Views, patterns.size()> noise;
    std::array<std::vector<double>, 3> match, nonmatch;
    const auto development = make_probes(672811);
    const auto development_laws = laws({});
    for (int block = 0; block < development_blocks; ++block) {
        std::array<std::array<Observation, 4>, patterns.size()> records;
        for (std::size_t p = 0; p < patterns.size(); ++p) {
            for (int i = 0; i < 4; ++i) {
                records[p][i] = render(development, i < 2, development_laws[p],
                    3200000ULL + 1000*block + 100*p + 10*i);
            }
            const std::array views{
                replicate_distances(records[p], &Observation::single, distance),
                replicate_distances(records[p], &Observation::single, wide_distance),
                replicate_distances(records[p], &Observation::pooled, wide_distance)};
            for (int budget = 0; budget < 3; ++budget) for (int j = 0; j < 3; ++j) {
                const auto& d = views[budget];
                noise[p][budget][j].add(block, d[0][j], d[1][j], d[2][j], d[3][j]);
            }
        }
        const auto& ref = records[0];
        for (auto d : replicate_distances(ref, &Observation::pooled, wide_distance))
            for (int j = 0; j < 3; ++j) match[j].push_back(d[j]);
        for (int i = 0; i < 2; ++i) for (int b = 2; b < 4; ++b) {
            if (i+b == 3) {
                const auto d = wide_distance(ref[i].pooled, ref[b].pooled);
                for (int j = 0; j < 3; ++j) match[j].push_back(d[j]);
            }
            for (int j = 0; j < 3; ++j)
                nonmatch[j].push_back(wide_distance(ref[i].pooled, records[j+1][b].pooled)[j]);
        }
    }
    std::cout << std::fixed << std::setprecision(5);
    std::cout << "pattern budget profile rms_AA rms_BB rms_AB excess_x1e4 low high\n";
    for (std::size_t p = 0; p < patterns.size(); ++p) for (int b = 0; b < 3; ++b) for (int j = 0; j < 3; ++j) {
        std::cout << patterns[p] << ' ' << budgets[b] << ' ' << profiles[j];
        noise[p][b][j].print();
        std::cout << '\n';
    }
    Distances revised{};
    for (int j = 0; j < 3; ++j) {
        const double lo = quantile(match[j], 0.95), hi = quantile(nonmatch[j], 0.10);
        revised[j] = hi > lo ? (hi+lo)/2 : lo;
        std::cout << "threshold " << profiles[j] << ' ' << revised[j] << " match95 " << lo
                  << " nonmatch10 " << hi << (hi > lo ? " separated\n" : " overlap\n");
    }
    std::cout.flush();
    constexpr std::array<std::string_view, 6> labels{"lattice-match", "continuous-match", "cross-match",
                                                     "wavelength", "shape", "dynamics"};
    std::array<int, labels.size()> original_accept{}, revised_accept{}, feature_reject{};
    const auto held_out = make_probes(810629);
    const auto test_laws = laws({2, 0.17, 0.19, 0.49});
    for (int block = 0; block < seeds; ++block) {
        const auto base = 4600000ULL + 1000*block;
        const auto a = render(held_out, true, test_laws[0], base).pooled;
        const auto a2 = render(held_out, true, test_laws[0], base+10).pooled;
        const auto b = render(held_out, false, test_laws[0], base+20).pooled;
        const auto b2 = render(held_out, false, test_laws[0], base+30).pooled;
        std::array<Distances, labels.size()> distances{wide_distance(a,a2), wide_distance(b,b2), wide_distance(a,b)};
        for (int j = 0; j < 3; ++j) {
            const auto k = j+3;
            const auto comparison = render(held_out, false, test_laws[j+1], base+40+10*j).pooled;
            distances[k] = wide_distance(a, comparison);
            feature_reject[k] += distances[k][j] > revised[j];
        }
        for (std::size_t i = 0; i < labels.size(); ++i) {
            const auto within = [&](const Distances& limits) {
                return std::equal(distances[i].begin(), distances[i].end(), limits.begin(),
                                  [](double d, double limit) { return d <= limit; });
            };
            original_accept[i] += within(ceilings);
            revised_accept[i] += within(revised);
        }
    }
    bool pass = true;
    for (std::size_t i = 0; i < labels.size(); ++i) {
        const bool ok = i < 3 ? revised_accept[i] >= 29 : revised_accept[i] <= 3 && feature_reject[i] >= 29;
        pass &= ok;
        std::cout << "holdout " << labels[i] << " original " << original_accept[i]
                  << '/' << seeds << " revised " << revised_accept[i] << '/' << seeds
                  << " feature_reject " << feature_reject[i] << '/' << seeds << (ok ? " PASS\n" : " FAIL\n");
    }
    std::cout << (pass ? "Precision calibration: PASS (synthetic only)\n" : "Precision calibration: FAIL\n");
    return pass ? 0 : 2;
}

bool accepted(const Distances& d) {
    for (int i = 0; i < 3; ++i) if (d[i] > ceilings[i]) return false;
    return true;
}
using Shape = std::array<double, 9>;
constexpr int shape_records = 12;
constexpr std::array<double, 3> separations{5, 8, 12}, angles{pi/3, pi/2, 2*pi/3};
constexpr double old_shape_limit = 0.00933;

double shape_peak(const Shape& a, const Shape& b) {
    double peak = 0;
    for (int r = 0; r < 3; ++r) {
        double square = 0;
        for (int j = 0; j < 3; ++j) {
            const double d = a[3*r+j]-b[3*r+j];
            square += d*d;
        }
        peak = std::max(peak, square);
    }
    return std::sqrt(peak/3);
}

Shape oracle_shape(Law law, bool quadrature, double offset_phase = 0) {
    const double q = 2*pi*law.wave/L * (law.diagonal ? std::sqrt(2.) : 1.);
    const auto disk = [](double z) { return 2*std::cyl_bessel_j(1., z)/z; };
    const double a = law.amplitude*disk(2*q), h = law.harmonic*disk(4*q);
    Shape result{};
    for (int r = 0; r < 3; ++r) for (int j = 0; j < 3; ++j) {
        const double qr = q*separations[r], angle = angles[j], c = std::cos(angle);
        double& moment = result[3*r+j];
        if (!quadrature) {
            moment = a*a*h*std::cos(law.relative_phase)/4 *
                (2*std::cyl_bessel_j(0., qr*std::sqrt(5-4*c)) +
                   std::cyl_bessel_j(0., qr*std::sqrt(2+2*c)));
            continue;
        }
        constexpr int directions = 96, phases = 24;
        const auto centered = [&](double p) { return a*std::cos(p)+h*std::cos(2*p+law.relative_phase); };
        for (int i = 0; i < directions; ++i) {
            const double heading = 2*pi*i/directions;
            const double u = qr*std::cos(heading), v = qr*std::cos(heading+angle);
            for (int k = 0; k < phases; ++k) {
                const double p = 2*pi*k/phases + offset_phase;
                moment += centered(p)*centered(p+u)*centered(p+v);
            }
        }
        moment /= directions*phases;
    }
    return result;
}

Law changed_shape(Law law, int kind) {
    law.relative_phase = kind == 0 ? pi : pi/2;
    return law;
}

bool shape_oracle() {
    constexpr std::array names{"prior-development", "prior-holdout", "fresh-axial", "fresh-diagonal"};
    constexpr std::array<Law, 4> cases{{{}, {2, .17, .19, .49}, {2, .18, .23, .51},
                                      {2, .18, .23, .51, 0, true}}};
    double error = 0;
    for (std::size_t i = 0; i < cases.size(); ++i) {
        const auto base = oracle_shape(cases[i], false);
        error = std::max(error, shape_peak(base, oracle_shape(cases[i], true, 0.37)));
        for (int k = 0; k < 2; ++k) {
            const auto law = changed_shape(cases[i], k);
            const auto changed = oracle_shape(law, false);
            error = std::max(error, shape_peak(changed, oracle_shape(law, true, 0.11)));
            const auto old = rms(base, changed);
            std::cout << "oracle " << names[i] << (k == 0 ? " sign " : " quadrature ")
                      << old << ' ' << shape_peak(base, changed)
                      << " old_accept " << (old <= old_shape_limit) << '\n';
        }
    }
    std::cout << "oracle maximum formula/quadrature RMS disagreement " << std::scientific << error
              << std::fixed << '\n';
    return error < 1e-12;
}

// One score per equal-weight average of complete records. No lags bridge records.
std::array<Shape, 2> shape_records_at(const Geometries& geometry, int n, bool lattice, Law law,
                                     unsigned long long seed) {
    std::array<Shape, 2> out{};
    for (int i = 0; i < shape_records; ++i) {
        const auto p = sample(geometry, lattice, n, law, seed+i, 1, 1, false, true);
        for (int r = 0; r < 3; ++r) for (int j = 0; j < 3; ++j) {
            const double v = p.triple[(2*r+1)*3+j]/shape_records;
            out[1][3*r+j] += v;
            if (i < shape_records/2) out[0][3*r+j] += 2*v;
        }
    }
    return out;
}

using ShapeBlock = std::array<std::array<Shape, 2>, 6>;
ShapeBlock shape_block(const Geometries& probes, int n, Law law, unsigned long long seed) {
    ShapeBlock records;
    for (int i = 0; i < 6; ++i) {
        records[i] = shape_records_at(probes, n, i < 2, i < 4 ? law : changed_shape(law, i-4), seed+20*i);
    }
    return records;
}

bool shape_gate(int count) {
    const auto development = make_probes(715021);
    const auto holdout = make_probes(821813);
    std::array<Noise, 2> replicate_noise{};
    std::vector<double> match, sign, quadrature;
    for (int block = 0; block < development_blocks; ++block) {
        const auto records = shape_block(development, count, {2, .155, .20, .55, 0, block%2 != 0},
                                         6100000ULL+100000*count+1000*block);
        for (int budget = 0; budget < 2; ++budget) {
            const auto d = [&](int x, int y) { return rms(records[x][budget], records[y][budget]); };
            replicate_noise[budget].add(block, d(0,1), d(2,3), d(0,2), d(1,3));
        }
        const auto d = [&](int x, int y) { return shape_peak(records[x][1], records[y][1]); };
        match.push_back(d(0,1));
        match.push_back(d(2,3));
        for (int a = 0; a < 2; ++a) {
            for (int b = 2; b < 4; ++b) match.push_back(d(a,b));
            sign.push_back(d(a,4)); quadrature.push_back(d(a,5));
        }
    }
    for (int i = 0; i < 2; ++i) {
        std::cout << "noise " << count << ' ' << (i+1)*shape_records/2;
        replicate_noise[i].print();
        std::cout << '\n';
    }
    const double lo = quantile(match, .95), hi = std::min(quantile(sign, .10), quantile(quadrature, .10));
    const double limit = hi > lo ? (lo+hi)/2 : lo;
    std::cout << "locked threshold " << count << ' ' << limit << " match95 " << lo << " nonmatch10 " << hi
              << (hi > lo ? " separated\n" : " overlap\n") << std::flush;
    constexpr std::array labels{"lattice-match", "continuous-match", "cross-match", "sign", "quadrature"};
    constexpr std::array<std::array<int, 2>, 5> comparisons{{{0,1},{2,3},{0,2},{0,4},{0,5}}};
    std::array<std::array<int, labels.size()>, 2> old{}, revised{};
    for (int block = 0; block < seeds; ++block) {
        const auto records = shape_block(holdout, count, {2, .18, .23, .51, 0, block%2 != 0},
                                         7100000ULL+100000*count+1000*block);
        for (std::size_t j = 0; j < comparisons.size(); ++j) {
            const auto [a,b] = comparisons[j];
            old[block%2][j] += rms(records[a][0], records[b][0]) <= old_shape_limit;
            revised[block%2][j] += shape_peak(records[a][1], records[b][1]) <= limit;
        }
    }
    bool pass = true;
    for (int i = 0; i < 2; ++i) for (std::size_t j = 0; j < labels.size(); ++j) {
        const bool ok = j < 3 ? revised[i][j] >= 15 : revised[i][j] <= 1;
        pass &= ok;
        std::cout << "holdout " << count << (i == 0 ? " axial " : " diagonal ") << labels[j]
                  << " old " << old[i][j] << "/16 revised " << revised[i][j] << "/16"
                  << (ok ? " PASS\n" : " FAIL\n");
    }
    return pass;
}

int shape_calibration() {
    std::cout << std::fixed << std::setprecision(7);
    std::cout << "oracle case contrast global_rms separation_max old_accept\n";
    if (!shape_oracle()) throw std::runtime_error("shape formula and direct quadrature disagree");
    std::cout << "noise count records rms_AA rms_BB rms_AB excess_x1e4 low high\n";
    const bool nominal = shape_gate(184);
    const bool sparse = shape_gate(92);
    std::cout << (nominal && sparse ? "Shape: PASS (synthetic panel only)\n" : "Shape: FAIL\n");
    return nominal && sparse ? 0 : 2;
}

} // namespace

int main(int argc, char** argv) {
    if (argc == 2 && std::string_view(argv[1]) == "--precision") return precision_calibration();
    if (argc == 2 && std::string_view(argv[1]) == "--shape") return shape_calibration();
    if (argc != 1) {
        std::cerr << "usage: calibrate [--precision|--shape]\n";
        return 1;
    }
    const auto geometry = make_probes();
    const int low = std::lround(0.08*area), high = std::lround(0.20*area);
    constexpr std::array labels{"equal-count match", "unequal-count match", "different wavelength",
                                "different third-order shape", "different dynamics"};
    std::array<int, labels.size()> accepted_count{};
    std::array<std::array<std::vector<double>, 3>, labels.size()> distances;
    std::array<int, 2> clock_lookalikes{};
    bool clock_sentinel = true;
    for (int i = 0; i < seeds; ++i) {
        const auto base = 100000ULL + i*100ULL;
        const auto a = sample(geometry, true, low, {}, base);
        const auto b = sample(geometry, false, low, {}, base+1);
        const std::array cases{b, sample(geometry, false, high, {}, base+2),
            sample(geometry, false, low, {4, 0.20, 0.22}, base+3),
            sample(geometry, false, low, {2, -0.20, 0.22}, base+4),
            sample(geometry, false, low, {2, 0.20, 0.44}, base+5)};
        for (std::size_t j = 0; j < labels.size(); ++j) {
            const auto d = distance(a, cases[j]);
            accepted_count[j] += accepted(d);
            for (int k = 0; k < 3; ++k) distances[j][k].push_back(d[k]);
        }
        for (int j = 0; j < 2; ++j) {
            const int factor = j ? 5 : 2;
            const auto stretched = sample(geometry, false, low, {}, base+1, factor, factor);
            const auto physical = sample(geometry, false, low, {}, base+1, factor, 1);
            clock_sentinel &= distance(b, stretched) == Distances{};
            clock_lookalikes[j] += accepted(distance(a, physical));
        }
    }
    std::cout << std::fixed << std::setprecision(5);
    const auto static_profile = sample(geometry, false, low, {}, 71297, 1, 1, true);
    const bool static_sentinel = static_profile.change == decltype(static_profile.change){};
    bool pass = clock_sentinel && static_sentinel;
    for (std::size_t i = 0; i < labels.size(); ++i) {
        const bool valid = i < 2 ? accepted_count[i] >= 29 : accepted_count[i] <= 3;
        pass &= valid;
        std::cout << labels[i] << ": " << accepted_count[i] << '/' << seeds << (valid ? " PASS" : " FAIL");
        for (auto& d : distances[i]) {
            std::sort(d.begin(), d.end());
            std::cout << "  [" << d.front() << ", " << (d[15]+d[16])/2 << ", " << d.back() << ']';
        }
        std::cout << '\n';
    }
    std::cout << "Exact stretched-clock invariance: " << (clock_sentinel ? "PASS" : "FAIL") << '\n';
    std::cout << "Fixed-pattern change profile zero: " << (static_sentinel ? "PASS" : "FAIL") << '\n';
    for (int j = 0; j < 2; ++j) {
        const bool valid = clock_lookalikes[j] <= 3;
        pass &= valid;
        std::cout << "Stretch x" << (j ? 5 : 2) << " mistaken for physical-clock match: "
                  << clock_lookalikes[j] << '/' << seeds << (valid ? " PASS\n" : " FAIL\n");
    }
    std::cout << "Stage 0: " << (pass ? "PASS" : "FAIL; do not generate candidate outputs") << '\n';
    return pass ? 0 : 2;
}
