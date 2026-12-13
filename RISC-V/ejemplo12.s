# C-: int fact(int n) { if (n <= 1) return 1; else return n * fact(n - 1); }
.text
    call main
    li a7, 10
    ecall

fact:
    addi sp, sp, -16  # marco para ra y n
    sw ra, 12(sp)
    sw a0, 8(sp)

    li t0, 1
    ble a0, t0, caso_base

    addi a0, a0, -1   # n - 1
    call fact         # resultado de fact(n-1) vuelve en a0

    lw t1, 8(sp)      # recuperar n original de la pila
    mul a0, t1, a0    # a0 = n * fact(n-1)
    j fin_fact

caso_base:
    li a0, 1

fin_fact:
    lw ra, 12(sp)     # restaurar dirección de retorno
    addi sp, sp, 16   # liberar marco de pila
    ret

main:
    addi sp, sp, -16
    sw ra, 12(sp)

    li a0, 5          # calcular 5!
    call fact

    li a7, 1          # imprime 120
    ecall
    li a0, 10         # '\n'
    li a7, 11
    ecall

    lw ra, 12(sp)
    addi sp, sp, 16
    ret
