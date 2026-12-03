# C-: void main(void) { int i; i = 5; while (i > 0) { output(i); i = i - 1; } }
.text
    call main
    li a7, 10
    ecall

main:
    li s0, 5          # usamos s0 para que sobreviva a las llamadas ecall
while_loop:
    ble s0, zero, fin_while # si s0 <= 0, salir del bucle
    
    mv a0, s0
    li a7, 1
    ecall
    li a0, 10         # salto de línea
    li a7, 11
    ecall
    
    addi s0, s0, -1   # i = i - 1
    j while_loop

fin_while:
    ret
