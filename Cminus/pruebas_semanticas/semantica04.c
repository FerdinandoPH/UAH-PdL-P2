/* Máximo de dos valores */
int maximo(int a, int b)
{
    if (a > b) return a;
    return b;
}

void main(void)
{
    output(maximo(3, 8));
    output(maximo(5));
}
