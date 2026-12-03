# C-: int suma3(int a, int b, int c) { return a + b + c; } void main(void) { output(suma3(10, 20, 12)); }
.text
    call main
    li a7, 10
    ecall

suma3:
    # Argumentos llegan en a0, a1, a2
    add t0, a0, a1
    add a0, t0, a2    # resultado en a0
    ret

main:
    addi sp, sp, -4
    sw ra, 0(sp)
    
    li a0, 10
    li a1, 20
    li a2, 12
    call suma3        # devuelve 42 en a0
    
    li a7, 1          # imprime 42
    ecall
    
    lw ra, 0(sp)
    addi sp, sp, 4
    ret
