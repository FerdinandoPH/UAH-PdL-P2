/* Clasifica caracteres */
char ultimo;

int tipo(char c)
{
    if (c == '\n') return 0;
    if (c == 'a') return 1;
    if (c == 'e') return 1;
    if (c == 'i') return 1;
    if (c == 'o') return 1;
    if (c == 'u') return 1;
    return 2;
}

void main(void)
{
    char c;
    c = 'p';
    output(tipo(c));
    c = 'e';
    output(tipo(c));
    ultimo = '\n';
    output(tipo(ultimo));
    if (c != ultimo) output(3);
    ultimo = c;
    if (c == ultimo) output(4);
}
