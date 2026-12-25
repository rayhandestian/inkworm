#include <immintrin.h>
#include <math.h>
#include <stdlib.h>
#include <string.h>
#define TAIL(c) (__mmask16)((c)>=16?0xffff:(1u<<(c))-1)
typedef long I;
/* depthwise convolution, N x H x W x C, float32 */
void dw_f(const float*x,const float*w,float*y,I N,I H,I W,I C,I kh,I kw,I sh,I sw,I ph,I pw){
  I oh=(H+2*ph-kh)/sh+1,ow=(W+2*pw-kw)/sw+1;
  #pragma omp parallel for
  for(I n=0;n<N;n++)for(I i=0;i<oh;i++){I u0=ph-i*sh>0?ph-i*sh:0,u1=H-(i*sh-ph)<kh?H-(i*sh-ph):kh;
    for(I j=0;j<ow;j++){I v0=pw-j*sw>0?pw-j*sw:0,v1=W-(j*sw-pw)<kw?W-(j*sw-pw):kw;
      const float*s=x+((n*H+i*sh-ph)*W+j*sw-pw)*C;float*t=y+((n*oh+i)*ow+j)*C;
      for(I o=0;o<C;o+=16){__mmask16 m=TAIL(C-o);__m512 a=_mm512_setzero_ps();
        for(I u=u0;u<u1;u++)for(I v=v0;v<v1;v++)a=_mm512_fmadd_ps(_mm512_maskz_loadu_ps(m,s+(u*W+v)*C+o),_mm512_maskz_loadu_ps(m,w+(u*kw+v)*C+o),a);
        _mm512_mask_storeu_ps(t+o,m,a);}}}
}
void dw_b(const float*x,const float*w,const float*g,float*gx,float*gw,I N,I H,I W,I C,I kh,I kw,I sh,I sw,I ph,I pw,I need){
  I oh=(H+2*ph-kh)/sh+1,ow=(W+2*pw-kw)/sw+1; memset(gw,0,kh*kw*C*4);
  if(need)memset(gx,0,N*H*W*C*4);
  #pragma omp parallel
  { float*G=aligned_alloc(64,(kh*kw*C*4+63)/64*64);memset(G,0,kh*kw*C*4);
    #pragma omp for
    for(I n=0;n<N;n++)for(I i=0;i<oh;i++){I u0=ph-i*sh>0?ph-i*sh:0,u1=H-(i*sh-ph)<kh?H-(i*sh-ph):kh;
      for(I j=0;j<ow;j++){I v0=pw-j*sw>0?pw-j*sw:0,v1=W-(j*sw-pw)<kw?W-(j*sw-pw):kw;
        I b=((n*H+i*sh-ph)*W+j*sw-pw)*C;const float*t=g+((n*oh+i)*ow+j)*C;
        for(I o=0;o<C;o+=16){__mmask16 m=TAIL(C-o);__m512 a=_mm512_maskz_loadu_ps(m,t+o);
          for(I u=u0;u<u1;u++)for(I v=v0;v<v1;v++){I k=b+(u*W+v)*C+o,q=(u*kw+v)*C+o;
            _mm512_mask_storeu_ps(G+q,m,_mm512_fmadd_ps(a,_mm512_maskz_loadu_ps(m,x+k),_mm512_maskz_loadu_ps(m,G+q)));
            if(need)_mm512_mask_storeu_ps(gx+k,m,_mm512_fmadd_ps(a,_mm512_maskz_loadu_ps(m,w+q),_mm512_maskz_loadu_ps(m,gx+k)));}}}}
    #pragma omp critical
    for(I k=0;k<kh*kw*C;k++)gw[k]+=G[k];
    free(G);}
}
/* batch norm over n rows of C, optionally followed by relu. mean/var out for the running averages */
void bn_f(const float*x,float*y,const float*ga,const float*be,float*mu,float*va,I n,I C,I relu,I train){
  if(train){ double*S=calloc(2*C,8);
    #pragma omp parallel
    { float*s=aligned_alloc(64,(2*C*4+63)/64*64);double*d=calloc(2*C,8);
      #pragma omp for
      for(I b=0;b<n;b+=512){I e=b+512<n?b+512:n;memset(s,0,2*C*4);
        for(I i=b;i<e;i++){const float*p=x+i*C;for(I o=0;o<C;o++){s[o]+=p[o];s[C+o]+=p[o]*p[o];}}
        for(I o=0;o<2*C;o++)d[o]+=s[o];}
      #pragma omp critical
      for(I o=0;o<2*C;o++)S[o]+=d[o];
      free(s);free(d);}
    for(I o=0;o<C;o++){mu[o]=S[o]/n;double v=S[C+o]/n-(S[o]/n)*(S[o]/n);va[o]=v>0?v:0;}free(S);}
  float*a=malloc(C*4),*c=malloc(C*4);for(I o=0;o<C;o++){a[o]=ga[o]/sqrtf(va[o]+1e-5f);c[o]=be[o]-mu[o]*a[o];}
  float lo=relu?0:-1e30f;
  #pragma omp parallel for
  for(I i=0;i<n;i++){const float*p=x+i*C;float*q=y+i*C;for(I o=0;o<C;o++){float v=p[o]*a[o]+c[o];q[o]=v>lo?v:lo;}}
  free(a);free(c);
}
void bn_b(const float*x,const float*y,const float*g,float*gx,float*gg,float*gb,const float*ga,const float*mu,const float*va,I n,I C,I relu){
  float*is=malloc(C*4);for(I o=0;o<C;o++)is[o]=1/sqrtf(va[o]+1e-5f);double*S=calloc(2*C,8);
  #pragma omp parallel
  { float*s=aligned_alloc(64,(2*C*4+63)/64*64);double*d=calloc(2*C,8);
    #pragma omp for
    for(I b=0;b<n;b+=512){I e=b+512<n?b+512:n;memset(s,0,2*C*4);
      for(I i=b;i<e;i++){const float*p=x+i*C,*r=y+i*C,*t=g+i*C;float*u=gx+i*C;
        for(I o=0;o<C;o++){float v=relu&&!(r[o]>0)?0:t[o];float h=(p[o]-mu[o])*is[o];u[o]=v;s[o]+=v;s[C+o]+=v*h;}}
      for(I o=0;o<2*C;o++)d[o]+=s[o];}
    #pragma omp critical
    for(I o=0;o<2*C;o++)S[o]+=d[o];
    free(s);free(d);}
  float*m=malloc(C*4),*k=malloc(C*4),*a=malloc(C*4);
  for(I o=0;o<C;o++){gb[o]=S[o];gg[o]=S[C+o];m[o]=S[o]/n;k[o]=S[C+o]/n*is[o];a[o]=ga[o]*is[o];}
  #pragma omp parallel for
  for(I i=0;i<n;i++){const float*p=x+i*C;float*u=gx+i*C;for(I o=0;o<C;o++)u[o]=a[o]*(u[o]-m[o]-(p[o]-mu[o])*k[o]);}
  free(is);free(S);free(m);free(k);free(a);
}
static inline __m512 vexp(__m512 x){x=_mm512_max_ps(x,_mm512_set1_ps(-87));__m512 t=_mm512_mul_ps(x,_mm512_set1_ps(1.44269504f)),r=_mm512_roundscale_ps(t,0),f=_mm512_sub_ps(t,r);
  __m512 p=_mm512_set1_ps(1.54035304e-4f);p=_mm512_fmadd_ps(p,f,_mm512_set1_ps(1.33335581e-3f));p=_mm512_fmadd_ps(p,f,_mm512_set1_ps(9.61812911e-3f));p=_mm512_fmadd_ps(p,f,_mm512_set1_ps(5.55041087e-2f));p=_mm512_fmadd_ps(p,f,_mm512_set1_ps(2.40226507e-1f));p=_mm512_fmadd_ps(p,f,_mm512_set1_ps(6.93147181e-1f));p=_mm512_fmadd_ps(p,f,_mm512_set1_ps(1));
  return _mm512_scalef_ps(p,r);}
/* CTC on logits N x T x K. g receives d(sum of losses)/d(logits). returns the summed loss; blank = 0 */
double ctc(const float*z,float*g,I N,I T,I K,const I*Y,const I*yl,const I*tl,float*per){
  double tot=0; I*off=malloc(N*8);off[0]=0;for(I n=1;n<N;n++)off[n]=off[n-1]+yl[n-1];
  #pragma omp parallel for reduction(+:tot)
  for(I n=0;n<N;n++){I L=yl[n],t1=tl[n],S=2*L+1;const I*l=Y+off[n];float*G=g+n*T*K;const float*Z=z+n*T*K;memset(G,0,T*K*4);per[n]=0;
    double*al=malloc(t1*S*8),*be=malloc(2*S*8),*c=malloc(t1*8);double loss=0;int bad=0;
    for(I t=0;t<t1;t++){const float*q=Z+t*K;float*p=G+t*K;float mx=q[0];for(I k=1;k<K;k++)mx=q[k]>mx?q[k]:mx;__m512 s=_mm512_setzero_ps(),M=_mm512_set1_ps(mx);
      for(I k=0;k<K;k+=16){__mmask16 m=TAIL(K-k);__m512 e=vexp(_mm512_sub_ps(_mm512_maskz_loadu_ps(m,q+k),M));e=_mm512_maskz_mov_ps(m,e);s=_mm512_add_ps(s,e);_mm512_mask_storeu_ps(p+k,m,e);}
      float r=1/_mm512_reduce_add_ps(s);for(I k=0;k<K;k++)p[k]*=r;
      double*a=al+t*S,*b=a-S,sum=0;
      for(I s=0;s<S;s++){double v;if(!t)v=s<2;else{v=b[s];if(s)v+=b[s-1];if(s>1&&(s&1)&&l[s/2]!=l[s/2-1])v+=b[s-2];}
        v*=p[s&1?l[s/2]:0]+1e-30;a[s]=v;sum+=v;}
      if(!(sum>0)){bad=1;break;}c[t]=1/sum;loss-=log(sum);for(I s=0;s<S;s++)a[s]*=c[t];}
    double e=bad?0:al[(t1-1)*S+S-1]+(S>1?al[(t1-1)*S+S-2]:0);
    if(bad||e<1e-250){memset(G,0,T*K*4);}
    else{loss-=log(e);tot+=loss;per[n]=loss;double*b=be,*d=be+S;for(I s=0;s<S;s++)b[s]=s>=S-2;
      for(I t=t1-1;t>=0;t--){const double*a=al+t*S;float*p=G+t*K;double q=0;for(I s=0;s<S;s++)q+=a[s]*b[s];q=1/q;
        float P0=p[0];double sb=0;
        if(t){for(I s=0;s<S;s++)d[s]=b[s]*(p[s&1?l[s/2]:0]+1e-30)*c[t];}
        for(I s=0;s<S;s++){double o=a[s]*b[s]*q;if(s&1)p[l[s/2]]-=o;else sb+=o;}p[0]=P0-sb;
        if(t){for(I s=0;s<S;s++){double v=d[s];if(s+1<S)v+=d[s+1];if(s+2<S&&(s&1)&&l[s/2]!=l[s/2+1])v+=d[s+2];b[s]=v;}}}}
    free(al);free(be);free(c);}
  free(off);return tot;
}
void im2col(const float*x,float*y,I N,I H,I W,I C,I kh,I kw,I sh,I sw,I ph,I pw){
  I oh=(H+2*ph-kh)/sh+1,ow=(W+2*pw-kw)/sw+1;
  #pragma omp parallel for
  for(I n=0;n<N;n++)for(I i=0;i<oh;i++)for(I j=0;j<ow;j++){float*t=y+((n*oh+i)*ow+j)*kh*kw*C;
    for(I u=0;u<kh;u++)for(I v=0;v<kw;v++,t+=C){I a=i*sh-ph+u,b=j*sw-pw+v;if(a<0||a>=H||b<0||b>=W)memset(t,0,C*4);else memcpy(t,x+((n*H+a)*W+b)*C,C*4);}}
}
