# C-: int a; int b; void main(void) { a = 6; b = 7; output(a * b); }
.data
a: .word 0            # int a;
b: .word 0            # int b;

.text
    call main
    li a7, 10
    ecall

main:
    la t0, a          # t0 = dirección de a
    li t1, 6
    sw t1, 0(t0)      # a = 6
    la t0, b          # t0 = dirección de b
    li t2, 7
    sw t2, 0(t0)      # b = 7

    la t0, a
    lw t1, 0(t0)      # t1 = valor de a (6)
    la t0, b
    lw t2, 0(t0)      # t2 = valor de b (7)
    mul a0, t1, t2    # a0 = 6 * 7 = 42
    li a7, 1          # syscall 1: print int
    ecall
    li a0, 10         # '\n'
    li a7, 11         # syscall 11: print char
    ecall
    ret
