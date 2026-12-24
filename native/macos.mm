// Hotkeys only: no system-wide keystroke monitor.
#import <Cocoa/Cocoa.h>
#import <Carbon/Carbon.h>
#import <ApplicationServices/ApplicationServices.h>
static EventHotKeyRef keys[4]={};
static EventHandlerRef handler=nullptr;
static void (*callback)(int)=nullptr;
static const OSType signature=0x5444534b;
static OSStatus pressed(EventHandlerCallRef,EventRef e,void*){
    EventHotKeyID k;
    if(GetEventParameter(e,kEventParamDirectObject,typeEventHotKeyID,nullptr,sizeof(k),nullptr,&k)!=noErr ||
       k.signature!=signature || !callback)return eventNotHandledErr;
    callback((int)k.id);
    return noErr;
}
extern "C" int td_start(void (*cb)(int)){
    callback=cb;
    EventTypeSpec t={kEventClassKeyboard,kEventHotKeyPressed};
    if(InstallEventHandler(GetApplicationEventTarget(),NewEventHandlerUPP(pressed),1,&t,nullptr,&handler)!=noErr)return 15;
    int failed=0;
    for(UInt32 i=0;i<4;i++){
        EventHotKeyID id={signature,i};
        UInt32 flags=controlKey|optionKey|(i>=2?shiftKey:0);
        if(RegisterEventHotKey(i%2?kVK_ANSI_J:kVK_ANSI_H,flags,id,GetApplicationEventTarget(),0,&keys[i])!=noErr)
            failed|=(1<<i);
    }
    return failed;
}
static AXUIElementRef initial=nullptr;
extern "C" void td_stop(){
    if(initial){CFRelease(initial);initial=nullptr;}
    for(auto &k:keys)if(k){UnregisterEventHotKey(k);k=nullptr;}
    if(handler)RemoveEventHandler(handler);
    handler=nullptr;callback=nullptr;
}
static AXUIElementRef current(){
    if(!AXIsProcessTrusted())return nullptr;
    AXUIElementRef sys=AXUIElementCreateSystemWide();
    CFTypeRef value=nullptr;
    AXUIElementCopyAttributeValue(sys,kAXFocusedUIElementAttribute,&value);
    CFRelease(sys);
    return (AXUIElementRef)value;
}
static bool secure(AXUIElementRef el){
    CFTypeRef role=nullptr;
    AXUIElementCopyAttributeValue(el,kAXSubroleAttribute,&role);
    bool priv=role && CFEqual(role,kAXSecureTextFieldSubrole);
    if(role)CFRelease(role);
    return priv;
}
extern "C" int td_capture(){
    if(initial)CFRelease(initial);
    initial=current();
    if(!initial)return 0;
    return secure(initial)?-1:1;
}
extern "C" int td_insert(const char *utf8){
    AXUIElementRef el=current();
    if(!el)return 0;
    bool ok=initial && CFEqual(el,initial) && !secure(el);
    if(ok){
        CFStringRef s=CFStringCreateWithCString(nullptr,utf8,kCFStringEncodingUTF8);
        ok=s && AXUIElementSetAttributeValue(el,kAXSelectedTextAttribute,s)==kAXErrorSuccess;
        if(s)CFRelease(s);
    }
    CFRelease(el);
    return ok?1:0;
}
