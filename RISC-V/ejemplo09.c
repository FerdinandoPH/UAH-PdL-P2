int v[4]; /* inicializado a {10, 20, 30, 40} */

void main(void) {
    int i;
    int suma;
    i = 0;
    suma = 0;
    while (i < 4) {
        suma = suma + v[i];
        i = i + 1;
    }
    output(suma);
}