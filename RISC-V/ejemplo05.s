# C-: void main(void) { output(3 > 5); output((10 > 5) && (4 == 4)); } -> 0 y 1
.text
    call main
    li a7, 10
    ecall

main:
    # 1) 3 > 5 equivale a 5 < 3
    li t0, 5
    li t1, 3
    slt a0, t0, t1    # a0 = 1 si 5 < 3 (aquí, 0)
    li a7, 1
    ecall
    li a0, 10         # '\n'
    li a7, 11
    ecall

    # 2) (10 > 5) && (4 == 4), en cortocircuito
    li t0, 5
    li t1, 10
    slt t2, t0, t1    # t2 = 1 si 5 < 10
    beqz t2, falso    # si es 0, no se evalúa la segunda
    li t0, 4
    li t1, 4
    sub t0, t0, t1    # t0 = 4 - 4
    seqz t2, t0       # t2 = 1 si t0 == 0
    beqz t2, falso
    li a0, 1          # las dos son ciertas
    j fin_and
falso:
    li a0, 0
fin_and:
    li a7, 1
    ecall
    li a0, 10         # '\n'
    li a7, 11
    ecall
    ret
