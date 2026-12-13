int v[4];

void main(void) {
    int i;
    int suma;
    v[0] = 10;
    v[1] = 20;
    v[2] = 30;
    v[3] = 40;
    i = 0;
    suma = 0;
    while (i < 4) {
        suma = suma + v[i];
        i = i + 1;
    }
    output(suma);
}
