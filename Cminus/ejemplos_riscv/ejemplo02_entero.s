# Ejemplo 2: mostrar un entero por pantalla, seguido de un salto de línea
#
# Programa C-:  void main(void) { output(42); }
        .text
        call main            # arranque: llamar a main...
        li   a7, 10          # ...y terminar cuando vuelva
        ecall

main:
        li   a0, 42          # valor que se va a mostrar
        li   a7, 1           # llamada 1: imprimir el entero de a0
        ecall
        li   a0, 10          # código ASCII de '\n'
        li   a7, 11          # llamada 11: imprimir el carácter de a0
        ecall
        ret                  # volver al arranque
