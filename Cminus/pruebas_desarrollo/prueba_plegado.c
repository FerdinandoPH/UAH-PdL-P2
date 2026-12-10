void main(void) { int x; bool b;
  output(2 + 3 * 4);
  output(0 - 7 / 2);
  output((0 - 7) / 2);
  output((0 - 7) % 2);
  output(-7 / 2);
  output(7 / 0);
  output(7 % 0);
  output(2147483647 + 1);
  b = !(3 < 2);
  output(b);
  x = 5;
  output(x * (2 + 3));
}
