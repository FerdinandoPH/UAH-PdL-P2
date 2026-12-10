int n;
int f(int x) { n = n + 1; return x; }
void main(void) { int a; a = 0; n = 0;
  output(a > 0 && f(1));
  output(n);
  output(a == 0 || f(1));
  output(n);
  output(a == 0 && f(1) || f(0));
  output(n);
}
