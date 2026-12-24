#pragma once
#include <cstdint>
#include <cstring>
#include <cmath>
#include <cstdio>
#include <string>
namespace plite {
constexpr uint16_t ENTRY[16]={60000,30000,2000,300,250,250,250,250,250,250,250,250,250,250,250,250};
constexpr uint16_t HOLD[16]={50000,20000,75,80,90,50,150,150,150,150,150,150,150,150,150,150};
inline uint16_t threshold(uint16_t base,int p){ if(p<0)p=0;if(p>100)p=100; double v=base*std::pow(4.0,(50-p)/50.0); if(v>65535)return 65535; if(v<1)return 1;return (uint16_t)std::lround(v); }
inline uint16_t entry(int g,int p){return threshold(ENTRY[g],p);}
inline uint16_t hold(int g,int e,int h){auto a=entry(g,e),b=threshold(HOLD[g],h);return b<a?b:a;}
inline bool valid_profile(const std::string &s){
 if(s.size()!=128)return false;
 for(char c:s)if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return false;
 return true;
}
inline uint16_t hex4(const std::string &s,size_t pos){uint16_t v=0;for(size_t i=pos;i<pos+4;++i){char c=s[i];v=uint16_t((v<<4)|(c<='9'?c-'0':c-'a'+10));}return v;}
inline bool ordered_profile(const std::string &s){if(!valid_profile(s))return false;for(int g=0;g<16;++g){auto a=hex4(s,g*8),b=hex4(s,g*8+4);if(a&&b&&b>a)return false;}return true;}
inline uint32_t profile_hash(const std::string &s){uint32_t h=2166136261u;for(unsigned char c:s){h^=c;h*=16777619u;}return h;}
struct Radar {
 uint8_t frame[45]{}; unsigned n=0; uint16_t energy[16]{}; uint32_t last=0; bool seen=false; uint16_t active=0, pending=0, low=0, micro_active=0; bool uart_present=false, micro_enabled=false, bins_started=false; uint32_t bin_start=0; uint8_t weak_bins[16]{}; uint32_t since[16]{}, below[16]{};
 uint16_t mask_old=0, entries[16]{}, holds[16]{}; int e_old=-1,h_old=-1; uint32_t c_old=0,g_old=0; std::string profile_old;
 bool fresh(uint32_t now) const {return seen && uint32_t(now-last)<=1500;}
 void reset(){active=pending=low=micro_active=0; bins_started=false; memset(weak_bins,0,sizeof(weak_bins));}
 unsigned evidence(int g) const {return __builtin_popcount((unsigned)weak_bins[g]);}
 void advance_bins(uint32_t now){if(!bins_started){bin_start=now;bins_started=true;return;} uint32_t steps=uint32_t(now-bin_start)/500; if(!steps)return; for(auto &b:weak_bins)b=steps>=8?0:uint8_t(unsigned(b)<<steps);bin_start+=steps*500;}
 void tick(uint32_t now){if(!fresh(now)){invalidate();return;}for(int g=0;g<16;++g){uint16_t bit=uint16_t(1u<<g);if((low&bit)&&uint32_t(now-below[g])>=g_old)clear(bit);}}
 uint32_t grace_remaining(uint32_t now,uint16_t mask) const {uint32_t result=0;for(int g=0;g<16;++g)if(low&mask&(1u<<g)){uint32_t elapsed=now-below[g];if(elapsed<g_old&&g_old-elapsed>result)result=g_old-elapsed;}return result;}
 void clear(uint16_t bits){active&=~bits;pending&=~bits;low&=~bits;micro_active&=~bits;while(bits){unsigned g=__builtin_ctz((unsigned)bits);weak_bins[g]=0;bits=uint16_t(bits&(bits-1));}}
 void invalidate(){seen=false;n=0;reset();}
 bool configure(uint16_t mask,int e,int h,uint32_t confirm,uint32_t grace,const std::string &profile,bool micro=false){
  if(e<0||e>100||h<0||h>100){invalidate();return false;}
  if(e!=e_old||h!=h_old||profile!=profile_old){
   if(!ordered_profile(profile)){invalidate();return false;}
   for(int g=0;g<16;++g){uint16_t a=hex4(profile,g*8),b=hex4(profile,g*8+4);if(!a)a=entry(g,e);if(!b)b=threshold(HOLD[g],h);if(b>a)b=a;
    if(entries[g]!=a||holds[g]!=b){clear(uint16_t(1u<<g));}
    entries[g]=a;holds[g]=b;}
   e_old=e;h_old=h;profile_old=profile;
  }
  if(micro!=micro_enabled){clear(micro_active);memset(weak_bins,0,sizeof(weak_bins));micro_enabled=micro;}
  if(mask!=mask_old){clear(mask^mask_old);mask_old=mask;}
  if(confirm!=c_old){pending=0;c_old=confirm;}
  if(grace!=g_old){g_old=grace;}
  return true;
 }
 void byte(uint8_t b,uint32_t now){
  static constexpr uint8_t head[]={0xf4,0xf3,0xf2,0xf1};
  if(n<4){if(b==head[n])frame[n++]=b;else{n=0;if(b==head[0])frame[n++]=b;}return;}
  frame[n++]=b;
  if(n==6 && (frame[4]!=35 || frame[5]!=0)){n=0;return;}
  if(n!=45)return;
  n=0;
  if(frame[6]>1 || frame[41]!=0xf8 || frame[42]!=0xf7 || frame[43]!=0xf6 || frame[44]!=0xf5)return;
  if(!fresh(now))reset();
  else if(uint32_t(now-last)>1000){pending=0;memset(weak_bins,0,sizeof(weak_bins));bins_started=false;}
  // Expire a low-energy hold before processing a newly arrived sample.
  if(seen&&fresh(now))tick(now);
  seen=true;last=now;uart_present=frame[6]!=0;advance_bins(now);
  for(int g=0;g<16;++g){uint16_t bit=uint16_t(1u<<g),v=uint16_t(frame[9+2*g]|(uint16_t(frame[10+2*g])<<8));energy[g]=v;
   if(!(mask_old&bit)){clear(bit);continue;}
   if(v>=holds[g]&&v<entries[g])weak_bins[g]|=1;
   if(active&bit){if(v>=holds[g])low&=~bit;else{if(!(low&bit)){low|=bit;below[g]=now;}if(uint32_t(now-below[g])>=g_old){clear(bit);}}pending&=~bit;}
   else if(v>=entries[g]){if(!(pending&bit)){pending|=bit;since[g]=now;}if(uint32_t(now-since[g])>=c_old){active|=bit;pending&=~bit;}}
   else pending&=~bit;
   // Optional weak-energy acquisition: at least 4 separate 500 ms bins, current weak sample required.
   // This is energy evidence, NOT a breathing classifier. Never bypass enabled-zone masks.
   if(micro_enabled&&!(active&bit)&&v>=holds[g]&&v<entries[g]&&evidence(g)>=4){active|=bit;micro_active|=bit;pending&=~bit;low&=~bit;}
  }
 }
};
// 0 zones; 1 UART; 2 OT2; 3 UART OR OT2; 4 zones AND UART; 5 zones AND OT2; 6 zones AND (UART OR OT2).
struct Source {
 int old=-1;bool active=false,pending=false,low=false;uint32_t since=0,below=0;
 bool step(uint32_t now,bool fresh,int mode,bool zones,bool uart,bool ot2,uint32_t confirm,uint32_t grace){
  if(!fresh||mode<0||mode>6){*this=Source{};return false;}
  if(mode!=old){*this=Source{};old=mode;}
  if(mode==0)return zones;
  bool signal=mode==1||mode==4?uart:mode==2||mode==5?ot2:uart||ot2;
  if(active&&low&&uint32_t(now-below)>=grace){active=false;low=false;}
  if(active){if(signal)low=false;else{if(!low){low=true;below=now;}if(uint32_t(now-below)>=grace){active=false;low=false;}}}
  else if(signal){if(!pending){pending=true;since=now;}if(uint32_t(now-since)>=confirm){active=true;pending=false;}}
  else pending=false;
  return active&&(mode<4||zones);
 }
};
inline Source &source(){static Source s;return s;}
struct Output {bool desired=false,timing=false;uint32_t since=0;
 uint32_t remaining(uint32_t now,uint32_t delay) const {if(!desired||!timing)return 0;uint32_t elapsed=now-since;return elapsed>=delay?0:delay-elapsed;}
 bool step(uint32_t now,bool valid,bool present,bool dark,uint32_t delay){
  if(!valid){desired=timing=false;return false;}
  if(present){timing=false;if(dark)desired=true;}
  else if(desired){if(!timing){since=now;timing=true;}if(uint32_t(now-since)>=delay){desired=timing=false;}}
  else timing=false;
  return desired;
 }
};
// Only direct, unencrypted private IPv4 HTTP endpoints; no credentials, redirects or DNS.
inline bool local_url(const std::string &s){
 if(s.size()>200||s.compare(0,7,"http://")!=0)return false;
 unsigned a,b,c,d;int n=0;if(std::sscanf(s.c_str()+7,"%u.%u.%u.%u%n",&a,&b,&c,&d,&n)!=4||n<=0||a>255||b>255||c>255||d>255)return false;
 if(!(a==10||(a==192&&b==168)||(a==172&&b>=16&&b<=31)))return false;
 size_t pos=7+n;if(pos<s.size()&&s[pos]==':'){size_t start=++pos;unsigned port=0;while(pos<s.size()&&s[pos]>='0'&&s[pos]<='9'){port=port*10+s[pos++]-'0';if(port>65535)return false;}if(pos==start||port==0)return false;}
 if(pos>=s.size()||s[pos]!='/')return false;
 for(char ch:s)if((unsigned char)ch<=32||ch=='#'||ch=='@'||ch=='\\')return false;
 return true;
}
inline Radar &radar(){static Radar x;return x;}
inline Output &local(){static Output x;return x;}
inline Output &remote(){static Output x;return x;}
}
