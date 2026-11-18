/* Ámbitos anidados y ocultación de nombres */
int x;

int doble(int x)
{
    return x + x;
}

void main(void)
{
    int y;
    x = 1;
    y = 2;
    {
        int x;
        x = 10;
        output(x + y);
    }
    output(x + y);
    output(doble(y));
}
