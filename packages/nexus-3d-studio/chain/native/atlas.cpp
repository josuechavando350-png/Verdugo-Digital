// Input consists of unindexed triangles with face normals. UV seams and tangent
// handedness are kept per corner, never averaged across coincident CAD edges.
#include "xatlas.h"
extern "C" {
#include "mikktspace.h"
}
#include <vector>
#include <fstream>
#include <iostream>
#include <algorithm>
#include <cmath>
#include <cstdint>
struct Corner { float p[3],n[3],uv[2],t[4]; };
using Rows=std::vector<Corner>;
static Rows& rows(const SMikkTSpaceContext *c){return *static_cast<Rows*>(c->m_pUserData);}
static Corner& at(const SMikkTSpaceContext *c,int f,int i){return rows(c).at(3*f+i);}
static int faces(const SMikkTSpaceContext*c){return int(rows(c).size()/3);}
static int size(const SMikkTSpaceContext*,int){return 3;}
static void point(const SMikkTSpaceContext*c,float*v,int f,int i){std::copy_n(at(c,f,i).p,3,v);}
static void normal(const SMikkTSpaceContext*c,float*v,int f,int i){std::copy_n(at(c,f,i).n,3,v);}
static void uv(const SMikkTSpaceContext*c,float*v,int f,int i){std::copy_n(at(c,f,i).uv,2,v);}
static void tangent(const SMikkTSpaceContext*c,const float*v,float s,int f,int i){
    auto& a=at(c,f,i); std::copy_n(v,3,a.t); a.t[3]=s;
}
int main(int argc,char**argv){
    if(argc!=3)return 1;
    std::ifstream in(argv[1],std::ios::binary);
    uint32_t count=0;
    if(!in.read((char*)&count,4)||!count||count%3||count>1500000)return 2;
    Rows vertices(count),out(count);
    for(auto &v:vertices)if(!in.read((char*)v.p,12)||!in.read((char*)v.n,12))return 3;
    auto* atlas=xatlas::Create();
    xatlas::MeshDecl mesh;
    mesh.vertexCount=count;
    mesh.vertexPositionData=&vertices[0].p;
    mesh.vertexNormalData=&vertices[0].n;
    mesh.vertexPositionStride=mesh.vertexNormalStride=sizeof(Corner);
    if(xatlas::AddMesh(atlas,mesh)!=xatlas::AddMeshError::Success)return 4;
    xatlas::PackOptions pack;
    pack.padding=2;pack.resolution=1024;pack.bilinear=true;
    xatlas::Generate(atlas,{},pack);
    if(atlas->meshCount!=1||atlas->atlasCount!=1||!atlas->width||!atlas->height)return 5;
    auto& m=atlas->meshes[0];
    if(m.indexCount!=count)return 6;
    for(uint32_t i=0;i<count;i++){
        auto& v=m.vertexArray[m.indexArray[i]];
        if(v.atlasIndex!=0||v.xref!=i)return 7;
        out[i]=vertices[v.xref];out[i].uv[0]=v.uv[0]/atlas->width;out[i].uv[1]=v.uv[1]/atlas->height;
    }
    SMikkTSpaceInterface api={faces,size,point,normal,uv,tangent,nullptr};
    SMikkTSpaceContext ctx={&api,&out};
    if(!genTangSpaceDefault(&ctx))return 8;
    std::ofstream target(argv[2],std::ios::binary);
    for(auto &a:out){target.write((char*)a.uv,8);target.write((char*)a.t,16);}
    std::cout<<atlas->width<<" "<<atlas->height<<" "<<atlas->chartCount<<std::endl;
    xatlas::Destroy(atlas);
    return target?0:9;
}
