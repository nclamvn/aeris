// Owned stdio request/response reader; no file, shell, cache or test mode.
#include <CoreFoundation/CoreFoundation.h>
#include <IOKit/ps/IOPowerSources.h>
#include <IOKit/ps/IOPSKeys.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <time.h>

int main(void) {
  char nonce[66]; unsigned long sequence=0;
  while (fgets(nonce,sizeof(nonce),stdin)) {
    if(strlen(nonce)!=33||nonce[32]!='\n'||strspn(nonce,"0123456789abcdef")!=32)return 64;
    nonce[32]=0;
    CFTypeRef info=IOPSCopyPowerSourcesInfo();
    CFStringRef source=info?IOPSGetProvidingPowerSourceType(info):NULL;
    int known=source&&(CFEqual(source,CFSTR(kIOPSACPowerValue))||CFEqual(source,CFSTR(kIOPSBatteryPowerValue)));
    int ac=source&&CFEqual(source,CFSTR(kIOPSACPowerValue)),percent=-1;
    CFArrayRef list=info?IOPSCopyPowerSourcesList(info):NULL;
    if(list)for(CFIndex i=0;i<CFArrayGetCount(list);i++) {
      CFDictionaryRef d=IOPSGetPowerSourceDescription(info,CFArrayGetValueAtIndex(list,i));
      if(!d)continue;
      CFTypeRef type=CFDictionaryGetValue(d,CFSTR(kIOPSTypeKey));
      if(!type||!CFEqual(type,CFSTR(kIOPSInternalBatteryType)))continue;
      CFNumberRef a=CFDictionaryGetValue(d,CFSTR(kIOPSCurrentCapacityKey));
      CFNumberRef b=CFDictionaryGetValue(d,CFSTR(kIOPSMaxCapacityKey));
      int current=0,maximum=0;
      if(a&&b&&CFGetTypeID(a)==CFNumberGetTypeID()&&CFGetTypeID(b)==CFNumberGetTypeID()
         &&CFNumberGetValue(a,kCFNumberIntType,&current)&&CFNumberGetValue(b,kCFNumberIntType,&maximum)
         &&maximum>0&&current>=0&&current<=maximum)percent=(100*current)/maximum;
    }
    struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return 70;
    printf("{\"sequence\":%lu,\"nonce\":\"%s\",\"pid\":%d,\"nativeNs\":\"%llu\",\"known\":%s,\"AC\":%s,\"batteryPercent\":%d}\n",
      ++sequence,nonce,getpid(),(unsigned long long)t.tv_sec*1000000000ULL+t.tv_nsec,
      known?"true":"false",ac?"true":"false",percent);
    if(list)CFRelease(list);if(info)CFRelease(info);
    if(fflush(stdout))return 74;
  }
  return ferror(stdin)?74:0;
}
