// Independent half-edge audit of the voxel shell prior to miniature export.
#include <pmp/surface_mesh.h>
#include <iostream>
#include <vector>
#include <cstdint>
#include <fstream>
#include <stdexcept>

static uint32_t number(std::ifstream &stream){
    uint32_t n;
    stream.read(reinterpret_cast<char*>(&n),4);
    return n;
}
int main(int argc,char **argv) try{
    if(argc!=2) return 2;
    std::ifstream stream(argv[1],std::ios::binary);
    stream.exceptions(std::ios::badbit | std::ios::failbit);
    pmp::SurfaceMesh mesh;
    auto nv=number(stream), nf=number(stream);
    if(nv>1500000||nf>3000000||nf<4)return 3;
    std::vector<pmp::Vertex> vertices;
    for(uint32_t i=0;i<nv;++i){
        float p[3];
        stream.read(reinterpret_cast<char*>(p),12);
        vertices.push_back(mesh.add_vertex(pmp::Point(p[0],p[1],p[2])));
    }
    for(uint32_t i=0;i<nf;++i){
        auto a=number(stream),b=number(stream),c=number(stream);
        mesh.add_triangle(vertices.at(a),vertices.at(b),vertices.at(c));
    }
    size_t seam=0,border=0,degree=0;
    for(auto v:mesh.vertices()){
        if(!mesh.is_manifold(v)||mesh.is_isolated(v))++seam;
        degree=std::max(degree,size_t(mesh.valence(v)));
    }
    for(auto e:mesh.edges())if(mesh.is_boundary(e))++border;
    std::cout<<"{\"vertices\":"<<mesh.n_vertices()<<",\"triangles\":"<<mesh.n_faces()
             <<",\"edges\":"<<mesh.n_edges()<<",\"boundaries\":"<<border
             <<",\"nonmanifold\":"<<seam<<",\"max_valence\":"<<degree<<"}\n";
    return border||seam||mesh.n_faces()!=nf?4:0;
}catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 5;}
