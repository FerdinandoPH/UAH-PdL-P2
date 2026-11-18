/* Evaluación en cortocircuito */
int llamadas;

int avisa(void)
{
    llamadas = llamadas + 1;
    output(99);
    return 1;
}

void main(void)
{
    int x;
    llamadas = 0;
    x = 0;
    if ((x > 0) && (avisa() == 1)) output(1);
    if ((x == 0) || (avisa() == 1)) output(2);
    if ((x == 0) && (avisa() == 1)) output(3);
    output(llamadas);
}
