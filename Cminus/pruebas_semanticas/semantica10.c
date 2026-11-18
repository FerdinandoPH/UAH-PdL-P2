/* Suma de los elementos de un vector */
int suma(int v[], int n)
{
    int i; int total;
    i = 0;
    total = 0;
    while (i < n) {
        total = total + v[i];
        i = i + 1;
    }
    return total;
}

void main(void)
{
    int datos[4];
    int k;
    void basura;
    k = 0;
    while (k < 4) {
        datos[k] = k;
        k = k + 1;
    }
    output(suma(k, 4));
    output(suma(datos, 4) + cuenta);
}
