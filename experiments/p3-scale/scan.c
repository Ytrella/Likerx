/* Synthetic retrieval benchmark only. ISO C11; one caller thread. */
#include <stdint.h>
#include <stddef.h>
void fscan(const float *restrict v,const float *restrict q,float *restrict out,size_t n,size_t d){
 for(size_t i=0;i<n;i++){float s=0;for(size_t j=0;j<d;j++)s+=v[i*d+j]*q[j];out[i]=s;}
}
void iscan(const int8_t *restrict v,const int8_t *restrict q,const float *restrict inv,float qinv,float *restrict out,size_t n,size_t d){
 for(size_t i=0;i<n;i++){int32_t s=0;for(size_t j=0;j<d;j++)s+=(int32_t)v[i*d+j]*q[j];out[i]=(s*inv[i])*qinv;}
}
