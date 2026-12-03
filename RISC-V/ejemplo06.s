# C: void main(void) { print("Resultado: "); output(100); }
.data
msg: .string "Resultado: "

.text
    call main
    li a7, 10
    ecall

main:
    la a0, msg        # dirección de la cadena
    li a7, 4          # syscall 4: print string
    ecall
    
    li a0, 100        # entero a imprimir
    li a7, 1          # syscall 1: print int
    ecall
    ret
