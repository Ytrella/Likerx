/* A small ABI-narrow ORT C smoke test. Inputs are public golden tensors only. */
#include "onnxruntime_c_api.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <dlfcn.h>
static const OrtApi *a;
#define ORT(x) do { OrtStatus *e=(x); if(e){fprintf(stderr,"ORT: %s\n",a->GetErrorMessage(e));a->ReleaseStatus(e);exit(3);} } while(0)
static void require(int yes,const char* msg){if(!yes){fprintf(stderr,"%s\n",msg);exit(2);}}
int main(int argc,char**argv){
#ifndef __aarch64__
 fprintf(stderr,"This functional probe must be compiled for aarch64.\n");return 1;
#endif
 require(argc==5,"usage: runner ORT_SO MODEL INPUT_BIN OUTPUT_BIN");
 void* lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);if(!lib){fprintf(stderr,"loader: %s\n",dlerror());return 2;}
 const OrtApiBase* (*getbase)(void)=(const OrtApiBase*(*)(void))dlsym(lib,"OrtGetApiBase");require(getbase!=NULL,"missing ORT C API");
 const OrtApiBase *base=getbase();a=base->GetApi(ORT_API_VERSION);require(a!=NULL,"wrong ORT ABI");
 FILE *input=fopen(argv[3],"rb");require(input!=NULL,"missing input");int64_t sh[2];
 require(fread(sh,8,2,input)==2&&sh[0]>=1&&sh[0]<=8&&sh[1]>=1&&sh[1]<=128,"invalid dimensions");
 size_t n=(size_t)(sh[0]*sh[1]);int64_t *v[3];for(int j=0;j<3;++j){v[j]=malloc(8*n);require(v[j]&&fread(v[j],8,n,input)==n,"missing values");}require(fgetc(input)==EOF,"extra values");fclose(input);
 OrtEnv *env=NULL;OrtSessionOptions *o=NULL;OrtSession *s=NULL;OrtMemoryInfo*mi=NULL;OrtAllocator *alloc=NULL;
 ORT(a->CreateEnv(ORT_LOGGING_LEVEL_ERROR,"e5-lab",&env));ORT(a->CreateSessionOptions(&o));
 ORT(a->SetIntraOpNumThreads(o,1));ORT(a->SetInterOpNumThreads(o,1));ORT(a->SetSessionExecutionMode(o,ORT_SEQUENTIAL));
 ORT(a->SetSessionGraphOptimizationLevel(o,ORT_ENABLE_ALL));ORT(a->CreateSession(env,argv[2],o,&s));
 ORT(a->CreateCpuMemoryInfo(OrtArenaAllocator,OrtMemTypeDefault,&mi));ORT(a->GetAllocatorWithDefaultOptions(&alloc));
 size_t count=0;ORT(a->SessionGetInputCount(s,&count));require(count>=2&&count<=3,"unexpected input count");
 char* names[3]={0};OrtValue* vals[3]={0};const char* expect[]={"input_ids","attention_mask","token_type_ids"};
 for(size_t i=0;i<count;i++){ORT(a->SessionGetInputName(s,i,alloc,&names[i]));int j=0;while(j<3&&strcmp(expect[j],names[i]))j++;require(j<3,"unknown input");
 ORT(a->CreateTensorWithDataAsOrtValue(mi,v[j],n*8,sh,2,ONNX_TENSOR_ELEMENT_DATA_TYPE_INT64,&vals[i]));}
 char* outname=NULL;ORT(a->SessionGetOutputName(s,0,alloc,&outname));OrtValue* out=NULL;
 ORT(a->Run(s,NULL,(const char*const*)names,(const OrtValue*const*)vals,count,(const char*const*)&outname,1,&out));
 OrtTensorTypeAndShapeInfo* ti=NULL;size_t ndim=0;int64_t dims[3]={0};
 ORT(a->GetTensorTypeAndShape(out,&ti));ORT(a->GetDimensionsCount(ti,&ndim));require(ndim==3,"output rank");ORT(a->GetDimensions(ti,dims,3));require(dims[0]==sh[0]&&dims[1]==sh[1]&&dims[2]==384,"output shape");
 float* raw=NULL;ORT(a->GetTensorMutableData(out,(void**)&raw));FILE* dst=fopen(argv[4],"wb");require(dst!=NULL,"missing destination");
 for(int64_t b=0;b<sh[0];b++){double p[384]={0},norm=0;size_t tok=0;for(int64_t t=0;t<sh[1];t++){if(v[1][b*sh[1]+t]==0)continue;tok++;for(int j=0;j<384;j++)p[j]+=raw[(b*sh[1]+t)*384+j];}require(tok>0,"no mask");
 for(int j=0;j<384;j++){p[j]/=(double)tok;norm+=p[j]*p[j];}norm=sqrt(norm);require(isfinite(norm)&&norm>0,"nonfinite norm");
 float emb[384];for(int j=0;j<384;j++)emb[j]=(float)(p[j]/norm);require(fwrite(emb,4,384,dst)==384,"write failed");}fclose(dst);
 printf("ELF aarch64 ORT %s CPU EP success: [%lld,%lld,384], output %s\n",base->GetVersionString(),(long long)dims[0],(long long)dims[1],outname);
 alloc->Free(alloc,outname);a->ReleaseTensorTypeAndShapeInfo(ti);a->ReleaseValue(out);
 for(size_t i=0;i<count;i++){alloc->Free(alloc,names[i]);a->ReleaseValue(vals[i]);}for(int j=0;j<3;j++)free(v[j]);
 a->ReleaseMemoryInfo(mi);a->ReleaseSession(s);a->ReleaseSessionOptions(o);a->ReleaseEnv(env);return 0;
}
