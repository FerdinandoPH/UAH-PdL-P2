# C-: int v[4]; v[0..3] = 10, 20, 30, 40; suma de v -> 100
.data
v: .zero 16           # int v[4];

.text
    call main
    li a7, 10
    ecall

main:
    la t0, v          # dirección base del array
    li t1, 10
    sw t1, 0(t0)      # v[0] = 10
    li t1, 20
    sw t1, 4(t0)      # v[1] = 20
    li t1, 30
    sw t1, 8(t0)      # v[2] = 30
    li t1, 40
    sw t1, 12(t0)     # v[3] = 40

    li t1, 0          # índice i = 0
    li t2, 4          # tamaño N = 4
    li a0, 0          # acumulador suma = 0

bucle_array:
    bge t1, t2, fin_array
    slli t3, t1, 2    # desplazamiento en bytes: i * 4
    add t4, t0, t3    # dirección de v[i] = base + i*4
    lw t5, 0(t4)      # t5 = v[i]
    add a0, a0, t5    # suma += v[i]
    addi t1, t1, 1    # i++
    j bucle_array

fin_array:
    li a7, 1          # imprime 100
    ecall
    li a0, 10         # '\n'
    li a7, 11
    ecall
    ret
