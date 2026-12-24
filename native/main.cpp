// One request per process. Run with cwd set to the model directory.
// No HTTP listener, transcript files or text in command-line arguments.
#include "llama.h"
#include <cstdio>
#include <iostream>
#include <iterator>
#include <string>
#include <vector>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
int main() {
#ifdef _WIN32
    _setmode(_fileno(stdin), _O_BINARY);
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    const std::string input(std::istreambuf_iterator<char>(std::cin), {});
    if(input.empty() || input.size()>16384) return 2;
    llama_backend_init();
    auto mp=llama_model_default_params();
    mp.n_gpu_layers=0;
    auto *model=llama_model_load_from_file("q.gguf",mp);
    if(!model) return 3;
    const auto *v=llama_model_get_vocab(model);
    std::vector<llama_token> ids(2048);
    int n=llama_tokenize(v,input.data(),(int)input.size(),ids.data(),(int)ids.size(),true,true);
    if(n<=0) return 4;
    auto cp=llama_context_default_params();
    cp.n_threads=4; cp.n_threads_batch=4;
    cp.n_ctx=3072; cp.n_batch=2048;
    auto *ctx=llama_init_from_model(model,cp);
    if(!ctx) return 5;
    auto *s=llama_sampler_init_greedy();
    auto batch=llama_batch_get_one(ids.data(),n);
    std::string result;
    int rc=6;
    llama_token tok=0;
    for(int step=0;step<1000;++step){
        if(llama_decode(ctx,batch))break;
        tok=llama_sampler_sample(s,ctx,-1);
        if(llama_vocab_is_eog(v,tok)){
            std::cout<<result;
            rc=0;
            break;
        }
        char buf[512];
        int k=llama_token_to_piece(v,tok,buf,sizeof(buf),0,false);
        if(k<0)break;
        result.append(buf,k);
        batch=llama_batch_get_one(&tok,1);
    }
    llama_sampler_free(s); llama_free(ctx); llama_model_free(model); llama_backend_free();
    return rc;
}
