#include "clipper2/clipper.h"
#include <iostream>
#include <iomanip>
using namespace Clipper2Lib;
int main(){
    int count;
    if(!(std::cin>>count)||count<1||count>64)return 1;
    Paths64 parts;
    Path64 site;
    for(int j=0;j<=count;j++){
        int n;if(!(std::cin>>n)||n<3||n>128)return 2;
        Path64 ring;
        while(n--){long long x,y;if(!(std::cin>>x>>y))return 3;ring.emplace_back(x,y);}
        if(j)parts.push_back(ring);else site=ring;
    }
    auto cut=Difference(Paths64{site},Union(parts,FillRule::NonZero),FillRule::NonZero);
    std::cout<<std::fixed<<std::setprecision(6)<<Area(cut)/1e6<<" "<<cut.size()<<"\n";
    for(auto& p:cut){std::cout<<p.size();for(auto& v:p)std::cout<<" "<<v.x<<" "<<v.y;std::cout<<"\n";}
}
