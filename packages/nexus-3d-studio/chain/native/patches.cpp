// Measure slopes on both terrain triangles per cell. Pack their ortho patches.
#include <iostream>
#include <iomanip>
#include <vector>
#include <cmath>
#include <geogram/basic/geometry.h>
#include <rectangular_bin.h>

int main(){
    using namespace GEO;
    unsigned count;
    if(!(std::cin>>count)||count<1||count>24)return 1;
    RectangularBin atlas(1024,1024);
    for(unsigned i=0;i<count;i++){
        int width,height,n;
        if(!(std::cin>>width>>height>>n)||width<1||height<1||n<1||n>50000)return 2;
        Rect<int> patch(0,0,width+4,height+4);
        if(!atlas.insert(&patch))return 3;
        double weighted=0,area=0,peak=0;
        for(int t=0;t<n;t++){
            vec3 p[3];
            for(auto &a:p)if(!(std::cin>>a.x>>a.y>>a.z))return 4;
            const auto normal=Geom::triangle_normal(p[0],p[1],p[2]);
            if(normal.z<=0)return 5;
            double angle=Geom::angle(normal,vec3(0,0,1))*180.0/std::acos(-1.);
            auto size=Geom::triangle_area(p[0],p[1],p[2]);
            weighted+=angle*size;
            peak=std::max(peak,angle);
            area+=size;
        }
        std::cout<<std::setprecision(12)<<patch.min_x+2<<" "<<patch.min_y+2<<" "
                 <<weighted/area<<" "<<peak<<" "<<area<<"\n";
    }
}
