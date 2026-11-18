/* Múltiplos de tres y una suma */
void main(void)
{
    int i;
    int cuenta;
    int total;
    cuenta = 0;
    for (i = 1; i <= 10; i = i + 1) {
        if (i % 3 == 0) {
            output(i);
            cuenta = cuenta + 1;
        }
    }
    output(cuenta);
    total = 0;
    for (i = 5; i > 0; i = i - 1)
        total = total + i;
    output(total);
    output(17 % 5);
}
