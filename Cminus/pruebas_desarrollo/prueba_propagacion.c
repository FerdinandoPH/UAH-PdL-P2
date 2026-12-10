int g;
void cambia(void) { g = 99; }
void main(void) {
    int x; int y; int i; int v[2];
    g = 1; x = g; cambia(); output(x);        /* 1: tras el call no vale "x es g" */
    y = 5; x = y; y = 6; output(x);           /* 5: al cambiar y no vale "x es y" */
    g = 2; cambia(); output(g);               /* 99: tras el call no vale "g es 2" */
    i = 0; x = 0;
    while (i < 3) { x = x + i; i = i + 1; }   /* la etiqueta del while hace olvidar x = 0 */
    output(x);                                /* 3 */
    x = 1; if (i > 10) x = 2; output(x);      /* 1: tras el if, x puede ser 1 o 2 */
    output(i > 0 && x == 1);                  /* 1 */
    v[0] = 7; y = v[0]; v[0] = 8; output(y);  /* 7: un store no cambia y */
}
