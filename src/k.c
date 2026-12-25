#include <wasm_simd128.h>
typedef v128_t V;
#define L wasm_v128_load
#define A wasm_f32x4_add
#define M wasm_f32x4_mul
#define X(i) wasm_v128_load32_splat(i)
// y[n][o] = act(b[o] + sum_i x[n][i] * w[i][o]);  w is packed in panels of 8 outputs: [bias 8][ci x 8]; co is a multiple of 8.
// Works four rows at a time and may write up to three rows past the end: callers leave room.
__attribute__((export_name("p"))) void p(const float*x,const float*w,float*y,int n,int ci,int co,int relu){
  V z=wasm_f32x4_splat(relu?0:-1e30f);
  for(int o=0;o<co;o+=8)
  { const float*W=w; w+=8;
    for(int j=0;j<n;j+=4){
      const float*q=W+8,*x0=x+j*ci;
      V a=L(W),b=L(W+4),c=a,d=b,e=a,f=b,g=a,h=b;
      for(int i=0;i<ci;i++,q+=8,x0++){V u=L(q),v=L(q+4),s;
        s=X(x0);a=A(a,M(s,u));b=A(b,M(s,v));
        s=X(x0+ci);c=A(c,M(s,u));d=A(d,M(s,v));
        s=X(x0+2*ci);e=A(e,M(s,u));f=A(f,M(s,v));
        s=X(x0+3*ci);g=A(g,M(s,u));h=A(h,M(s,v));}
      float*t=y+j*co+o;
#define S(a,b) wasm_v128_store(t,wasm_f32x4_max(a,z));wasm_v128_store(t+4,wasm_f32x4_max(b,z));t+=co;
      S(a,b)S(c,d)S(e,f)S(g,h)
    }
    w+=8*ci;
  }
}
// depthwise: out h x w, input row stride r (in floats), kernel kh x kw, stride sh,sw; c multiple of 4
__attribute__((export_name("d"))) void d(const float*x,const float*w,float*y,int h,int wd,int c,int r,int kh,int kw,int sh,int sw){
  for(int i=0;i<h;i++)for(int j=0;j<wd;j++)
    for(int o=0;o<c;o+=4,y+=4){V a=wasm_f32x4_splat(0);const float*q=w+o;for(int u=0;u<kh;u++)for(int v=0;v<kw;v++,q+=c)a=A(a,M(L(x+(i*sh+u)*r+(j*sw+v)*c+o),L(q)));wasm_v128_store(y,a);}
}
