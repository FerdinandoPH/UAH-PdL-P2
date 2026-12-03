# C: void main(void) { output((10 > 5) && (4 == 4)); } -> 1 && 1 = 1
.text
    call main
    li a7, 10
    ecall

main:
    # 1) 10 > 5 equivale a 5 < 10
    li t0, 5
    li t1, 10
    slt t2, t0, t1    # t2 = 1 si 5 < 10

    # 2) 4 == 4 equivale a (4 - 4) == 0
    li t0, 4
    li t1, 4
    sub t0, t0, t1    # t0 = 0
    seqz t3, t0       # t3 = 1 si t0 == 0

    # 3) AND lógico entre ambos booleanos (0 o 1)
    and a0, t2, t3    # a0 = 1 & 1 = 1
    li a7, 1
    ecall
    ret
