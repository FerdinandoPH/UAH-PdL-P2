/* Valor absoluto */
int absoluto(int x)
{
    if (x < 0) return -x;
    return x;
}

void main(void)
{
    int a;
    a = -8;
    output(a);
    output(absoluto(a));
    output(-(a + 3));
    output(absoluto(-(2 * 6)));
}
