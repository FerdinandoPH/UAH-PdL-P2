# Ejemplo 1: programa vacío
# Ripes empieza a ejecutar en la primera instrucción del segmento .text.
#
# Programa C-:  void main(void) { }
        .text
        call main            # arranque: llamar a main...
        li   a7, 10          # ...y terminar cuando vuelva
        ecall

main:
        ret                  # main no hace nada y vuelve
