#include "../firmware/presence_lite_234.h"
#include <cassert>
#include <iostream>
using namespace plite;
void sample(Radar&r,uint32_t now,uint16_t v){
 uint8_t f[45]{};f[0]=0xf4;f[1]=0xf3;f[2]=0xf2;f[3]=0xf1;f[4]=35;f[13]=v&255;f[14]=v>>8;f[41]=0xf8;f[42]=0xf7;f[43]=0xf6;f[44]=0xf5;for(auto b:f)r.byte(b,now);
}
int main(){Radar r;std::string p(128,'0');p.replace(16,8,"07300075");assert(r.configure(4,53,49,1000,2000,p,false));sample(r,100,4770);assert(r.pending==4&&r.active==0);sample(r,500,4770);assert(r.pending==4&&r.active==0);sample(r,600,1839);assert(r.pending==0&&r.active==0);for(uint32_t t=700;t<=1600;t+=100){sample(r,t,4770);assert(r.active==0&&r.pending==4);}sample(r,1700,4770);assert(r.active==4&&r.pending==0);std::cout<<"PASS G2 4770/1840: pending, interruption, continuous 1000ms, activation\n";}
