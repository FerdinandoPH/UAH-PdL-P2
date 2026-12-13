# C-: void main(void) { int i; i = 5; while (i > 0) { output(i); i = i - 1; } }
.text
    call main
    li a7, 10
    ecall

main:
    addi sp, sp, -16  # marco de 16 bytes
    sw s0, 12(sp)     # s0 lo conserva el llamado
    li s0, 5          # i = 5
while_loop:
    ble s0, zero, fin_while # si i <= 0, salir del bucle

    mv a0, s0
    li a7, 1
    ecall
    li a0, 10         # salto de línea
    li a7, 11
    ecall

    addi s0, s0, -1   # i = i - 1
    j while_loop

fin_while:
    lw s0, 12(sp)     # restaurar s0
    addi sp, sp, 16   # liberar el marco
    ret
