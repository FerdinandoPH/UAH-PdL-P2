# C-: int x; void main(void) { x = 15; if (x < 10) output(1); else { if (x < 20) output(2); else output(3); } }
.data
x: .word 0            # int x;

.text
    call main
    li a7, 10
    ecall

main:
    la t0, x
    li t1, 15
    sw t1, 0(t0)      # x = 15

    lw t1, 0(t0)      # t1 = x
    li t2, 10
    bge t1, t2, else1 # si x >= 10, salta a else1
    li a0, 1
    j fin_if

else1:
    li t2, 20
    bge t1, t2, else2 # si x >= 20, salta a else2
    li a0, 2
    j fin_if

else2:
    li a0, 3

fin_if:
    li a7, 1
    ecall
    li a0, 10         # '\n'
    li a7, 11
    ecall
    ret
