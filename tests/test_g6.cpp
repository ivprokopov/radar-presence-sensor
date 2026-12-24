#include "../firmware/presence_lite_234.h"
#include <cassert>
#include <iostream>
using namespace plite;
void frame(Radar&r,uint32_t now,uint16_t near,uint16_t far){
 uint8_t f[45]{};f[0]=0xf4;f[1]=0xf3;f[2]=0xf2;f[3]=0xf1;f[4]=35;f[6]=1;
 f[13]=near&255;f[14]=near>>8;f[21]=far&255;f[22]=far>>8;
 f[41]=0xf8;f[42]=0xf7;f[43]=0xf6;f[44]=0xf5;for(auto x:f)r.byte(x,now);
}
int main(){const uint16_t lm=64,rm=60;std::string p(128,'0');p.replace(48,8,"00140032");assert(!ordered_profile(p));p.replace(48,8,"00960064");Radar r;assert(r.configure(lm|rm,70,79,1000,4000,p));assert(r.entries[6]==150&&r.holds[6]==100);Source s;Output o;
 frame(r,0,25000,53);frame(r,1000,25000,53);assert(r.active&4);assert(!(r.active&lm));assert(!s.step(1000,true,0,bool(r.active&lm),true,true,1000,4000));assert(!o.step(1000,true,false,true,5000));
 frame(r,1100,25000,160);frame(r,2100,25000,160);assert(r.active&lm);assert(o.step(2100,true,true,true,5000));
 // G6 held by valid hysteresis, then grace and relay delay, near G2 stays active only for webhook.
 frame(r,2200,25000,120);assert(r.active&lm);for(uint32_t t=2300;t<=6300;t+=1000)frame(r,t,25000,53);assert(!(r.active&lm));assert(r.active&4);assert(o.step(6300,true,false,true,5000));assert(o.step(11299,true,false,true,5000));assert(!o.step(11300,true,false,true,5000));
 std::cout<<"PASS G6 mask vs near energy, invalid profile, entry/hold/grace and relay delay\n";}
