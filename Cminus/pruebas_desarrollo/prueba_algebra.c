int f(int x) { output(x); return x; }
void main(void) { int x; int y; x = 7; y = 3;
  output(x + 0); output(0 + x); output(x - 0); output(0 - x);
  output(x * 1); output(1 * x); output(x / 1); output(1 / x);
  output(x * 0); output(0 * f(5)); output(x % 1); output(x * y);
}
