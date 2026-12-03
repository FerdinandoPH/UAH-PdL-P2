# C-: int a; int b; void main(void) { a = 6; b = 7; output(a * b); }
.data
a: .word 6
b: .word 7

.text
    call main
    li a7, 10
    ecall

main:
    la t0, a          # t0 = dirección de a
    lw t1, 0(t0)      # t1 = valor de a (6)
    la t0, b          # t0 = dirección de b
    lw t2, 0(t0)      # t2 = valor de b (7)
    mul a0, t1, t2    # a0 = 6 * 7 = 42
    li a7, 1          # syscall 1: print int
    ecall
    li a0, 10         # '\n'
    li a7, 11         # syscall 11: print char
    ecall
    ret
