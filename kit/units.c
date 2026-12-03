/* units.c — norm-1 elements of a maximal order with q(z) = z^T Gz z <= X.
   Fincke–Pohst over z3, z2, z1; the innermost coordinate z0 is not enumerated but solved
   from the norm equation nrd = 1, which is quadratic in z0 (H451).
   Input (stdin): a b X K / Q (4x4, upper part used) / E2 (4x4 integers = K*E, K = lcm of denominators); N(K x) = K^2
   Output (stdout): one line per unit: z0 z1 z2 z3 q            Build: gcc -O2 -o units units.c -lm */
#include <stdio.h>
#include <math.h>
#include <stdlib.h>
typedef __int128 i128;
static double Q[4][4]; static long long E2[4][4]; static long long A_, B_; static double X;
static long long z[4]; static long long KS=2; static long long cnt=0, nodes=0;
static double Gz[4][4];
static i128 w[4];
static void emit(void){
  double q=0; for(int i=0;i<4;i++)for(int j=0;j<4;j++) q+=z[i]*Gz[i][j]*(double)z[j];
  printf("%lld %lld %lld %lld %.10f\n",z[0],z[1],z[2],z[3],q); cnt++;
}
static i128 isqrt128(i128 n){ if(n<0) return -1; i128 r=(i128)sqrtl((long double)n); while(r*r>n) r--; while((r+1)*(r+1)<=n) r++; return r; }
static void solve0(double rem){
  /* x'_r = c_r z0 + d_r with c_r = E2[0][r], d_r = sum_{m>=1} z_m E2[m][r]; N = sum w_r x'_r^2 = 4 */
  i128 Aq=0,Bq=0,Cq=0;
  for(int r=0;r<4;r++){ i128 c=E2[0][r], d=0; for(int m=1;m<4;m++) d+=(i128)z[m]*E2[m][r];
    Aq+=w[r]*c*c; Bq+=2*w[r]*c*d; Cq+=w[r]*d*d; }
  Cq-=(i128)KS*KS;
  double cen=0; for(int j=1;j<4;j++) cen-=Q[0][j]*z[j];
  double rad=sqrt(rem>0?rem/Q[0][0]:0);
  long long lo=(long long)ceil(cen-rad-1e-9), hi=(long long)floor(cen+rad+1e-9);
  long long cand[2]; int nc=0;
  if(Aq==0){ if(Bq!=0 && (-Cq)%Bq==0) cand[nc++]=(long long)(-Cq/Bq); else if(Bq==0 && Cq==0){ for(long long t=lo;t<=hi;t++){ z[0]=t; emit(); } return; } }
  else { i128 D=Bq*Bq-4*Aq*Cq; if(D<0) return; i128 s=isqrt128(D); if(s*s!=D) return;
    i128 n1=-Bq+s, n2=-Bq-s, den=2*Aq;
    if(n1%den==0) cand[nc++]=(long long)(n1/den);
    if(s!=0 && n2%den==0) cand[nc++]=(long long)(n2/den); }
  for(int k=0;k<nc;k++){ long long t=cand[k]; if(t<lo||t>hi) continue;
    double u=t-cen; if(rem-Q[0][0]*u*u < -1e-9) continue; z[0]=t; emit(); }
  z[0]=0;
}
static void rec(int i,double rem){
  nodes++;
  if(i==0){ solve0(rem); return; }
  double c=0; for(int j=i+1;j<4;j++) c-=Q[i][j]*z[j];
  double r=sqrt(rem>0?rem/Q[i][i]:0);
  for(long long t=(long long)ceil(c-r);t<=(long long)floor(c+r);t++){
    double u=t-c, nr=rem-Q[i][i]*u*u; if(nr<-1e-9) continue; z[i]=t; rec(i-1,nr); }
  z[i]=0;
}
int main(void){
  if(scanf("%lld %lld %lf %lld",&A_,&B_,&X,&KS)!=4) return 1;
  for(int i=0;i<4;i++)for(int j=0;j<4;j++) if(scanf("%lf",&Q[i][j])!=1) return 1;
  for(int i=0;i<4;i++)for(int j=0;j<4;j++) if(scanf("%lf",&Gz[i][j])!=1) return 1;
  for(int i=0;i<4;i++)for(int j=0;j<4;j++) if(scanf("%lld",&E2[i][j])!=1) return 1;
  w[0]=1; w[1]=-(i128)A_; w[2]=-(i128)B_; w[3]=(i128)A_*B_;
  rec(3,X);
  fprintf(stderr,"units %lld nodes %lld\n",cnt,nodes);
  return 0;
}
