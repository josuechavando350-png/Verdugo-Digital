// CPU-only ray test on the same triangular prisms as the web view.
#include <iostream>
#include <vector>
#include "builtin.h"

int main() {
    size_t faces, sites, samples;
    if (!(std::cin >> faces >> sites >> samples) || faces > 500000 ||
        sites > 50000 || samples > 1000 || faces == 0 || !sites || !samples) return 1;
    std::vector<wp::vec3> tri(faces * 3), sites_xyz(sites), light(samples);
    for (auto batch : {&tri, &sites_xyz, &light})
        for (auto &p : *batch)
            if (!(std::cin >> p[0] >> p[1] >> p[2])) return 2;
    for (const auto &p : sites_xyz) {
        for (const auto &sun : light) {
            bool clear = sun[2] > 0;
            for (size_t i = 0; clear && i < tri.size(); i += 3) {
                float t, u, v, w, s;
                if (wp::intersect_ray_tri_moller(p, sun, tri[i], tri[i+1], tri[i+2],
                        t, u, v, w, s, nullptr) && std::isfinite(t) && std::isfinite(u)
                        && std::isfinite(v) && std::isfinite(w) && t > 0.001f) clear = false;
            }
            std::cout << (clear ? '1' : '0');
        }
        std::cout << '\n';
    }
}
