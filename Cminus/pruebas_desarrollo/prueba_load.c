int g[4];
int f(int a[], int i) { return a[i] + g[a[i - 1]]; }
void main(void) { int v[3]; int k; k = 2; output(v[k] * 2); output(f(g, 1)); }
