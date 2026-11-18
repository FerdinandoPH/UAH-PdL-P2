/* Registro de llamadas */
int llamadas;

void anota(void)
{
    llamadas = llamadas + 1;
}

void main(void)
{
    int r;
    llamadas = 0;
    anota();
    r = anota();
    output(r);
}
