// Small CPU adapters. Inputs are arrays from the local validated mesh builder.
#include <iostream>
#include <vector>
#include <cstdint>
#include <algorithm>
#include <numeric>
#include <cmath>
#include <iomanip>
#include <cstring>
#include <cassert>
#include "UVAtlas.h"
#include "xr_linear.h"
#include "radiance.inc"
#include "rank.inc"
using namespace DirectX;

int main(int argc, char **argv) {
    if (argc != 2) return 1;
    std::string command(argv[1]);
    std::cout << std::setprecision(10);
    if (command=="temperature") {
        float temp;
        if (!(std::cin>>temp) || temp<1000 || temp>12000) return 2;
        for (int i=360;i<=830;i++) std::cout << Blackbody(i,temp) << '\n';
    } else if (command=="stereo") {
        float aspect, fovy, distance, ipd;
        if (!(std::cin>>aspect>>fovy>>distance>>ipd) || aspect<=0 || distance<=0 || ipd<=0) return 3;
        for (float x : {-ipd/2,ipd/2}) {
            const float half=std::tan(fovy*.5f)*aspect;
            XrFovf fov{std::atan(-half-x/distance), std::atan(half-x/distance),fovy*.5f,-fovy*.5f};
            XrMatrix4x4f matrix;
            XrMatrix4x4f_CreateProjectionFov(&matrix,GRAPHICS_OPENGL,fov,.01f,500.f);
            for(auto e:matrix.m) std::cout<<e<<' ';
            std::cout<<'\n';
        }
    } else if (command=="rank") {
        std::vector<float> scores;
        float x;
        while(std::cin >> x) scores.push_back(x);
        if (scores.empty()||scores.size()>4096) return 4;
        for (auto &s:classify(scores)) std::cout<<s<<'\n';
    } else if(command=="atlas") {
        uint32_t n,faces;
        if (!(std::cin>>n>>faces)||n<3||faces==0||faces>50000||n>50000) return 5;
        std::vector<XMFLOAT3> positions(n);
        std::vector<uint32_t> indices(3*faces),adj(3*faces);
        for(auto &p:positions) if (!(std::cin>>p.x>>p.y>>p.z)) return 6;
        for(auto &v:indices) if (!(std::cin>>v)||v>=n) return 7;
        for(auto &v:adj) if (!(std::cin>>v)||(v>=faces && v!=UINT32_MAX)) return 8;
        std::vector<UVAtlasVertex> vertices;
        std::vector<uint8_t> bytes;
        float stretch=0;
        size_t charts=0;
        auto hr=UVAtlasCreate(positions.data(),n,indices.data(),DXGI_FORMAT_R32_UINT,
            faces,0,.18f,1024,1024,3,adj.data(),nullptr,nullptr,nullptr,
            UVATLAS_DEFAULT_CALLBACK_FREQUENCY,UVATLAS_GEODESIC_FAST,vertices,bytes,
            nullptr,nullptr,&stretch,&charts);
        if (FAILED(hr)||!charts||bytes.size()!=12*faces) return 9;
        std::cout<<vertices.size()<<' '<<faces<<' '<<charts<<' '<<stretch<<'\n';
        for (auto &v:vertices)
            std::cout<<v.pos.x<<' '<<v.pos.y<<' '<<v.pos.z<<' '<<v.uv.x<<' '<<v.uv.y<<'\n';
        std::memcpy(indices.data(),bytes.data(),bytes.size());
        for(auto v:indices) std::cout<<v<<' ';
    } else return 11;
}
