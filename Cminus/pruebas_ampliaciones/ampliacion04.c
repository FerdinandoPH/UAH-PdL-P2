/* Años bisiestos y valores lógicos */
int bisiesto(int a)
{
    if (((a % 4 == 0) && (a % 100 != 0)) || (a % 400 == 0))
        return 1;
    return 0;
}

void main(void)
{
    bool fin;
    bool par;
    int a;
    output(bisiesto(1900));
    output(bisiesto(2000));
    output(bisiesto(2023));
    output(bisiesto(2024));
    fin = false;
    par = true;
    a = 0;
    while (!fin) {
        a = a + 1;
        par = !par;
        if (a == 3) fin = true;
    }
    output(a);
    if (par || fin) output(7);
    if (!(par && fin)) output(8);
    if (!par) output(9);
}
