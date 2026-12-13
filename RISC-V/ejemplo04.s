# C-: void main(void) { output(((25 + 5) * 3) / 4 + (17 % 5)); } -> 90/4 + 2 = 22 + 2 = 24
.text
    call main
    li a7, 10
    ecall

main:
    li t0, 25
    li t1, 5
    add t0, t0, t1    # t0 = 30
    li t1, 3
    mul t0, t0, t1    # t0 = 90
    li t1, 4
    div t0, t0, t1    # t0 = 22

    li t1, 17
    li t2, 5
    rem t1, t1, t2    # t1 = 17 % 5 = 2

    add a0, t0, t1    # a0 = 22 + 2 = 24
    li a7, 1
    ecall
    li a0, 10         # '\n'
    li a7, 11
    ecall
    ret
