# C-: void saluda(void) { output(999); } void main(void) { saluda(); }
.text
    call main
    li a7, 10
    ecall

saluda:
    li a0, 999
    li a7, 1
    ecall
    li a0, 10         # '\n'
    li a7, 11
    ecall
    ret

main:
    addi sp, sp, -16  # reservar 16 bytes
    sw ra, 12(sp)     # guardar ra
    call saluda
    lw ra, 12(sp)     # restaurar ra
    addi sp, sp, 16   # liberar pila
    ret
