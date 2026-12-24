#include "../firmware/presence_lite_234.h"
#include <cassert>
#include <iostream>
using namespace plite;
void frame(Radar&r,uint32_t now,uint16_t a,uint16_t b=0,bool uart=false){
 uint8_t f[45]{};f[0]=0xf4;f[1]=0xf3;f[2]=0xf2;f[3]=0xf1;f[4]=35;f[6]=uart;
 f[13]=a&255;f[14]=a>>8;f[21]=b&255;f[22]=b>>8;f[41]=0xf8;f[42]=0xf7;f[43]=0xf6;f[44]=0xf5;
 for(auto x:f)r.byte(x,now);
}
int main(){const uint16_t bit=4;std::string p(128,'0');p.replace(16,8,"00c80032");Radar r;
 assert(r.configure(bit,50,50,500,2000,p,false));for(uint32_t t=0;t<=4000;t+=100)frame(r,t,80,9000);assert(!r.active&&r.evidence(2)==8&&r.evidence(6)==0);
 assert(r.configure(bit,50,50,500,2000,p,true));for(uint32_t t=4100;t<5500;t+=100)frame(r,t,80,9000);assert(!r.active);frame(r,5500,80,9000);frame(r,5600,80,9000);assert(r.active==bit&&r.micro_active==bit&&!r.uart_present);
 frame(r,5700,10);assert(r.low==bit&&r.grace_remaining(6000,bit)==1700);for(uint32_t t=5800;t<=7600;t+=100)frame(r,t,10);r.tick(7699);assert(r.active==bit);r.tick(7700);assert(!r.active&&!r.micro_active);
 // Isolated weak burst in one time bin cannot activate; high consecutive frames still can.
 for(uint32_t t=7800;t<=7900;t+=10){frame(r,t,80);}assert(!r.active);for(uint32_t t=8000;t<=8500;t+=100)frame(r,t,250,0,true);assert(r.active==bit&&!r.micro_active&&r.uart_present);
 // No fresh data: invalidate and erase evidence; no phantom confirmation across gaps.
 r.tick(10001);assert(!r.seen&&!r.active&&!r.evidence(2));frame(r,10100,250);frame(r,11200,250);assert(!r.active);
 // Disabling experimental acquisition clears weak-origin zones.
 r.invalidate();for(uint32_t t=12000;t<=13500;t+=100)frame(r,t,80);assert(r.micro_active==bit);r.configure(bit,50,50,500,2000,p,false);assert(!r.active);
 // Wraparound of milliseconds, independent output timer and zero delay.
 Radar w;w.configure(bit,50,50,500,0,p,true);for(uint32_t i=0;i<=1500;i+=100)frame(w,0xffffff00u+i,80);assert(w.micro_active==bit);frame(w,0xffffff00u+1600,10);assert(!w.active);
 Radar pulses;pulses.configure(bit,50,50,500,2000,p,true);for(uint32_t t=0;t<=1500;t+=100){frame(pulses,t,t%500==0?80:10);}assert(pulses.micro_active==bit);
 Output o;assert(o.step(0,true,true,true,5000));assert(o.step(100,true,false,true,5000));assert(o.remaining(1200,5000)==3900);assert(!o.step(5100,true,false,true,5000));assert(o.step(5200,true,true,true,0));assert(!o.step(5300,true,false,true,0));
 std::cout<<"PASS weak evidence off/on, bins, zone isolation, raw UART, exact grace, gap, stale, rollover, zero delay, countdown\n";
}
