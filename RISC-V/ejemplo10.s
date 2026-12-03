# C-: void saluda(void) { output(999); } void main(void) { saluda(); }
.text
    call main
    li a7, 10
    ecall

saluda:
    li a0, 999
    li a7, 1
    ecall
    ret

main:
    addi sp, sp, -4   # reservar espacio en pila
    sw ra, 0(sp)      # guardar dirección de retorno de main
    call saluda
    lw ra, 0(sp)      # restaurar ra
    addi sp, sp, 4    # liberar pila
    ret
