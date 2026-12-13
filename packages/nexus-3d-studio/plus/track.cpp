// Bake Hermite position and shortest-path quaternion samples for the web player.
#include <iostream>
#include <vector>
#include <iomanip>
#include "ozz/base/maths/quaternion.h"
using namespace ozz::math;
int main() {
    int count, steps;
    if (!(std::cin >> count >> steps) || count < 1 || count > 2000 || steps < 1 || steps > 120) return 1;
    std::vector<Float3> p(count);
    std::vector<Quaternion> q(count);
    for (int i=0; i<count; ++i) {
        auto &v=p[i]; auto &r=q[i];
        if (!(std::cin >> v.x >> v.y >> v.z >> r.x >> r.y >> r.z >> r.w) || !IsNormalized(r)) return 2;
        if (i && Dot(q[i-1], r) < 0) r = -r;
    }
    std::cout << std::setprecision(9);
    for (int k = 0; k <= (count-1)*steps; ++k) {
        int i=k/steps, j=std::min(i+1, count-1);
        float t=float(k%steps)/steps, s=t*t;
        auto a=(p[j]-p[std::max(i-1,0)])*.5f, b=(p[std::min(j+1,count-1)]-p[i])*.5f;
        Float3 v = Lerp(p[i],p[j],s*(3-2*t)) + a*(t-2*s+s*t) + b*(s*t-s);
        auto r=Dot(q[i],q[j])>.998f ? NLerp(q[i],q[j],t) : SLerp(q[i],q[j],t);
        std::cout<<v.x<<' '<<v.y<<' '<<v.z<<' '<<r.x<<' '<<r.y<<' '<<r.z<<' '<<r.w<<'\n';
    }
}
