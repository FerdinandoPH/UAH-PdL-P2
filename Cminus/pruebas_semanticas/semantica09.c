/* Paridad por recursión */
int esPar(int n)
{
    if (n == 0) return 1;
    return esImpar(n - 1);
}

int esImpar(int n)
{
    if (n == 0) return 0;
    return esPar(n - 1);
}

void main(void)
{
    output(esPar(10));
}
