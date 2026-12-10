// Link the ISO9660 writer from the base checkout. Order fixes the page extent.
#include "iso9660.hpp"
#include <iostream>
int main(int argc,char** argv){
    if(argc!=5)return 2;
    std::vector<iso9660::PlacedFile> files;
    auto msg=iso9660::write(argv[1],"TYRAX_H2_06",{{argv[2],"SYSTEM.CNF"},{argv[3],"HMAP_006.06"},{argv[4],"PAGES.BIN"}},&files);
    if(!msg.empty()){std::cerr<<msg;return 1;}
    for(auto& f:files)std::cout<<f.isoPath<<" "<<f.lba<<" "<<f.size<<"\n";
}
