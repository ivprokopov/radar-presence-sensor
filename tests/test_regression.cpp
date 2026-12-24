#include "../firmware/presence_lite_234.h"
#include <cassert>
#include <iostream>
using namespace plite;
void frame(Radar&r,uint32_t now,uint16_t a,uint16_t b,bool valid=true){
 uint8_t f[45]{};f[0]=0xf4;f[1]=0xf3;f[2]=0xf2;f[3]=0xf1;f[4]=35;f[6]=1;
 f[13]=a&255;f[14]=a>>8;f[19]=b&255;f[20]=b>>8;f[41]=0xf8;f[42]=0xf7;f[43]=0xf6;f[44]=valid?0xf5:0;
 for(auto x:f)r.byte(x,now);
}
int main(){
 std::string p(128,'0');assert(ordered_profile(p));assert(!ordered_profile("0"));assert(!ordered_profile(std::string(128,'z')));
 for(int g=0;g<16;g++)for(int x=0;x<=100;x++){assert(entry(g,x)>=1);assert(hold(g,x,x)<=entry(g,x));if(x>0)assert(entry(g,x)<=entry(g,x-1));}
 Radar r;uint16_t mask=(1<<2)|(1<<5);assert(r.configure(mask,50,50,500,1500,p));assert(r.entries[2]==2000&&r.holds[2]==75);
 frame(r,0,2100,260);assert(r.fresh(0)&&r.active==0);frame(r,500,2100,260);assert(r.active==mask);
 // Only edited zone resets; unrelated detection persists.
 p.replace(16,8,"00640032");assert(r.configure(mask,50,50,500,1500,p));assert(r.entries[2]==100&&r.holds[2]==50&&r.active==(1<<5));
 frame(r,600,110,260);frame(r,1100,110,260);assert(r.active==mask);
 assert(r.configure(mask,70,50,500,1500,p));assert(r.entries[2]==100&&r.holds[2]==50&&(r.active&(1<<2)));
 assert(r.configure(1<<2,70,50,500,1500,p));assert(r.active==(1<<2));
 frame(r,1200,10,260);frame(r,2600,10,260);assert(r.active==(1<<2));frame(r,2700,10,260);assert(r.active==0);
 frame(r,2800,110,260);frame(r,3300,110,260);assert(r.active==(1<<2));frame(r,3400,110,260,false);assert(r.last==3300);assert(!r.fresh(4801));
 p.replace(16,8,"00010002");assert(!ordered_profile(p));assert(!r.configure(mask,50,50,500,1500,p));assert(!r.seen&&!r.active);
 // Source truth table after confirmation; test each combination.
 for(int mode=0;mode<=6;mode++)for(int z=0;z<2;z++)for(int u=0;u<2;u++)for(int o=0;o<2;o++){
  Source s;s.step(0,true,mode,z,u,o,500,1500);bool actual=s.step(500,true,mode,z,u,o,500,1500);
  bool expected=mode==0?z:mode==1?u:mode==2?o:mode==3?(u||o):mode==4?(z&&u):mode==5?(z&&o):(z&&(u||o));assert(actual==expected);assert(!s.step(501,false,mode,z,u,o,500,1500));}
 Source s;assert(!s.step(0,true,1,false,true,false,500,1500));assert(s.step(500,true,1,false,true,false,500,1500));assert(s.step(600,true,1,false,false,false,500,1500));assert(!s.step(2100,true,1,false,false,false,500,1500));
 Output out;assert(!out.step(0,true,true,false,5000));assert(out.step(100,true,true,true,5000));assert(out.step(300,true,true,false,5000));assert(out.step(500,true,false,false,5000));assert(out.step(5499,true,false,false,5000));assert(!out.step(5500,true,false,false,5000));assert(!out.step(6100,false,true,true,5000));
 assert(local_url("http://192.168.0.50/rpc/Switch.Set?id=0&on=true"));assert(!local_url("http://8.8.8.8/a"));assert(!local_url("http://192.168.0.1@8.8.8.8/a"));
 Radar wrap;assert(wrap.configure(mask,50,50,500,1500,std::string(128,'0')));frame(wrap,0xffffff00,2100,260);frame(wrap,0x100,2100,260);assert(wrap.active==mask);
 std::cout<<"PASS 1616 threshold cases, 56 source truth-table cases, individual profile, per-zone reset, masks, timing, invalid frames, stale data, lux, URL, rollover\n";
}
