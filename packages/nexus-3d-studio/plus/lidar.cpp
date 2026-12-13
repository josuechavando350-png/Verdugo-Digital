// Minimal PDAL little-endian LAS 1.2 reader for the specific RGB output of Potree.
#include <iostream>
#include <iomanip>
#include <fstream>
#include <vector>
#include <cstdint>
#include "pdal/util/Extractor.hpp"

int main(int argc, char** argv) {
    if (argc!=2) return 1;
    std::ifstream f(argv[1], std::ios::binary|std::ios::ate);
    auto length=f.tellg();
    if (length<227 || length>300000000) return 2;
    std::vector<char> buf(length);
    f.seekg(0);
    if (!f.read(buf.data(), length) || memcmp(buf.data(),"LASF",4) || buf[24]!=1 || buf[25]!=2) return 3;
    pdal::LeExtractor input(buf.data(),buf.size());
    uint16_t header, stride;
    uint32_t start, n, records;
    uint8_t type;
    input.seek(94);
    input >> header >> start >> records >> type >> stride >> n;
    if (header!=227 || start!=227 || records!=0 || type!=2 || stride!=28 || !n ||
        start + uint64_t(n)*stride != buf.size()) return 4;
    double scale[3], offset[3];
    input.seek(131);
    for (auto &x : scale) {input >> x; if (x!=.001) return 5;}
    for (auto &x : offset) input >> x;
    std::cout << std::setprecision(15);
    for (size_t i=0; i<n; ++i) {
        input.seek(start+i*stride);
        for (size_t j=0; j<3; ++j) {
            int32_t v;
            input >> v;
            std::cout << offset[j]+scale[j]*v << ' ';
        }
        input.skip(8);
        uint16_t r,g,b;
        input >> r >> g >> b;
        std::cout << r << ' ' << g << ' ' << b << '\n';
    }
}
