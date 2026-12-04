int x;

void main(void) {
    x = 15;
    if (x < 10)
        output(1);
    else {
        if (x < 20)
            output(2);
        else
            output(3);
    }
}