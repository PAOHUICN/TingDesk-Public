#include <fcitx/addonfactory.h>
#include <fcitx/addonmanager.h>
#include <fcitx/addoninstance.h>
#include <fcitx/instance.h>
#include <fcitx/inputpanel.h>
#include <fcitx/event.h>
#include <fcitx/inputcontext.h>
#include <fcitx-utils/event.h>
#include <fcitx-utils/utf8.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>
#include <cstring>
using namespace fcitx;
class Voice final: public AddonInstance {
    int fd=-1;
    std::string path;
    std::unique_ptr<EventSourceIO> watch;
    Instance *instance;
    std::unique_ptr<HandlerTableEntry<EventHandler>> blur;
    std::string last;
    uint64_t generation=0;
    void clear(InputContext *ic) {
        if(!last.empty() && ic->inputPanel().clientPreedit().toString()==last) {
            ic->inputPanel().setClientPreedit(Text());
            ic->updatePreedit();
        }
        last.clear();
    }
    std::string receive(std::string s){
        auto *ic=instance->lastFocusedInputContext();
        if(!ic||!ic->hasFocus())return "none";
        if(ic->capabilityFlags().testAny(CapabilityFlag::PasswordOrSensitive))return "private";
        auto &uuid=ic->uuid();
        std::string id(reinterpret_cast<const char*>(uuid.data()),uuid.size());
        id.append(reinterpret_cast<const char*>(&generation),sizeof(generation));
        if(s=="focus")return "id"+id;
        bool live=s.compare(0,2,"pv")==0;
        if(live)s.replace(0,2,"id");
        if(live && s=="id"+id){clear(ic);return "ok";}
        if(s.size()<=id.size()+2 || s.substr(0,id.size()+2)!="id"+id)return "changed";
        auto text=s.substr(id.size()+2);
        if (!utf8::validate(text) || text.find_first_of("\r\n\t")!=std::string::npos)return "invalid";
        const auto &existing=ic->inputPanel().clientPreedit();
        if(!existing.empty() && existing.toString()!=last)return "busy";
        if(live){
            if(!ic->isPreeditEnabled())return "disabled";
            Text preview(text, TextFormatFlags(TextFormatFlag::Underline)|TextFormatFlag::DontCommit);
            preview.setCursor(text.size());
            last=text;
            ic->inputPanel().setClientPreedit(preview);
            ic->updatePreedit();
            return "ok";
        }
        clear(ic);
        ic->commitString(text);
        return "ok";
    }
public:
    Voice(Instance *i):instance(i) {
        const char* dir=getenv("XDG_RUNTIME_DIR"); if(!dir)return;
        path=std::string(dir)+"/local-voice-fcitx.sock";
        sockaddr_un addr{};addr.sun_family=AF_UNIX;
        if(path.size()>=sizeof(addr.sun_path))return;
        strcpy(addr.sun_path,path.c_str());
        fd=socket(AF_UNIX,SOCK_DGRAM|SOCK_CLOEXEC|SOCK_NONBLOCK,0);
        if(fd<0)return;
        unlink(path.c_str());
        if(bind(fd,(sockaddr*)&addr,sizeof(addr))<0){close(fd);fd=-1;return;}
        blur=i->watchEvent(EventType::InputContextFocusOut,EventWatcherPhase::PreInputMethod,[this](Event &event){
            auto *ic=static_cast<InputContextEvent &>(event).inputContext();
            if(!last.empty())clear(ic);
            ++generation;
        });
        watch=i->eventLoop().addIOEvent(fd,IOEventFlag::In,[this](EventSourceIO*,int f,IOEventFlags){
            char buf[8192];sockaddr_un src{};socklen_t len=sizeof(src);
            auto n=recvfrom(f,buf,sizeof(buf),0,(sockaddr*)&src,&len);
            if(n>0 && n<8192 && len>2){
                auto reply=receive(std::string(buf,n));
                sendto(f,reply.data(),reply.size(),MSG_NOSIGNAL,(sockaddr*)&src,len);
            }return true;
        });
    }
    ~Voice(){watch.reset();if(fd>=0){close(fd);unlink(path.c_str());}}
};
class Factory:public AddonFactory {public: AddonInstance *create(AddonManager *m) override{return new Voice(m->instance());}};
FCITX_ADDON_FACTORY_V2(tingdesk,Factory)
