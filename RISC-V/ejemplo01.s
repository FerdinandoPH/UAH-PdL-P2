.text
    call main         # arranque: llamar a main...
    li a7, 10         # ...y terminar cuando vuelva
    ecall

main:
    ret               # main no hace nada y vuelve
