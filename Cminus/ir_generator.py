# El runtime de ANTLR declara que todo hijo del árbol puede ser None y que visit() no devuelve nada.
# En un árbol ya parseado sin errores no es así, de modo que se desactivan esos avisos en este fichero.
# pyright: reportOptionalMemberAccess=false, reportOptionalSubscript=false, reportOptionalIterable=false
# pyright: reportAttributeAccessIssue=false, reportArgumentType=false, reportReturnType=false
# pyright: reportGeneralTypeIssues=false
"""Primera etapa de la generación: del árbol sintáctico a código intermedio.

Visitor que recorre el árbol ya comprobado por el semántico y produce un programa en cuádruplas (ir.py):
las variables globales y, por cada función, su lista de cuádruplas. Lee los símbolos de las anotaciones
del semántico (sem.annotations). No sabe nada de RISC-V.
"""
from typing import Any, Dict, Optional, Tuple, Union

from antlr_output.Cminus_extraParser import Cminus_extraParser
from antlr_output.Cminus_extraVisitor import Cminus_extraVisitor
from ir import Const, IRFunction, IRProgram, Operand, Quad, Temp, Var
from symbol_table import Symbol, SymType


# Código ASCII de las secuencias de escape que admite la gramática en un CHARACTER ('\n', '\0'...)
ESCAPES = {"0": 0, "a": 7, "b": 8, "f": 12, "n": 10, "r": 13, "t": 9, "v": 11,
           "'": 39, '"': 34, "?": 63, "\\": 92}


def char_value(text: str) -> int:
    r"""Código ASCII de un literal char tal como viene del lexer, con sus comillas: 'a' -> 97, '\n' -> 10."""
    inner = text[1:-1]
    return ESCAPES[inner[1]] if inner[0] == "\\" else ord(inner)


class IRGenerator(Cminus_extraVisitor):

    def __init__(self, annotations: Dict[Any, Dict[str, Any]]) -> None:
        self.annotations = annotations             # nodo del árbol -> {"symbol", "type", ...} del semántico
        self.program = IRProgram()                 # lo que se va llenando y se devuelve al final
        self.func: Optional[IRFunction] = None     # la función que se está generando; None fuera de ellas
        self.label_count = 0                       # para etiquetas únicas en todo el programa

    # ---------- ayudas ----------

    def sym(self, ctx) -> Symbol:
        """La ficha que el semántico anotó en este nodo (declaración, var o call)."""
        return self.annotations[ctx]["symbol"]

    def new_temp(self) -> Temp:
        """El siguiente temporal de la función actual: t1, t2..."""
        assert self.func is not None                # solo se generan cuádruplas dentro de una función
        self.func.temp_count += 1
        return Temp(self.func.temp_count)

    def new_labels(self, *names: str) -> Tuple[str, ...]:
        """Etiquetas con un mismo número, para que las de una misma sentencia se reconozcan:
        new_labels("else", "endif") -> ("_else3", "_endif3")."""
        self.label_count += 1
        return tuple(f"_{name}{self.label_count}" for name in names)

    def emit(self, op: str, arg1: Optional[Union[Operand, Symbol]] = None, arg2: Optional[Operand] = None,
             result: Optional[Union[Operand, str]] = None) -> None:
        """Añade una cuádrupla al final de la función actual."""
        assert self.func is not None
        self.func.quads.append(Quad(op, arg1, arg2, result))

    # ---------- programa y declaraciones ----------

    def visitProgram(self, ctx: Cminus_extraParser.ProgramContext) -> IRProgram:
        """Punto de entrada: recorre las declaraciones en orden y devuelve el programa en cuádruplas."""
        self.visitChildren(ctx)
        return self.program

    def visitVar_declaration(self, ctx: Cminus_extraParser.Var_declarationContext) -> None:
        """Solo se apunta la variable para que el backend le reserve sitio: en C- no hay inicialización,
        así que no se emite nada."""
        if self.func is None:                        # fuera de toda función: global, irá a .data
            self.program.globals.append(self.sym(ctx))
        else:                                        # local (también en bloques internos): irá al marco
            self.func.locals.append(self.sym(ctx))

    def visitFun_declaration(self, ctx: Cminus_extraParser.Fun_declarationContext) -> None:
        """Una IRFunction por función. Mientras se recorre su cuerpo, self.func apunta a ella: ahí van
        sus locales, sus temporales y sus cuádruplas."""
        f = self.sym(ctx)
        self.func = IRFunction(f, f.params)          # las mismas fichas que usa el cuerpo: los Var coinciden
        self.program.functions.append(self.func)
        self.visit(ctx.compound_stmt())
        self.func = None                             # lo que venga después vuelve a ser global

    # ---------- sentencias ----------

    def visitSelection_stmt(self, ctx: Cminus_extraParser.Selection_stmtContext) -> None:
        """if sin else:                   if con else:
               ifFalse c goto _endif          ifFalse c goto _else
               <then>                         <then>
           _endif:                            goto _endif
                                          _else:
                                              <else>
                                          _endif:
        """
        cond = self.visit(ctx.expression())
        if ctx.ELSE() is None:
            (end,) = self.new_labels("endif")
            self.emit("iffalse", cond, result=end)
            self.visit(ctx.statement(0))
        else:
            else_, end = self.new_labels("else", "endif")
            self.emit("iffalse", cond, result=else_)
            self.visit(ctx.statement(0))
            self.emit("goto", result=end)            # el then no debe seguir por el else
            self.emit("label", result=else_)
            self.visit(ctx.statement(1))
        self.emit("label", result=end)

    def visitWhile_stmt(self, ctx: Cminus_extraParser.While_stmtContext) -> None:
        """_while:
               <cond> -> c                   (dentro del bucle: se vuelve a calcular en cada vuelta)
               ifFalse c goto _endwhile
               <cuerpo>
               goto _while
           _endwhile:
        """
        start, end = self.new_labels("while", "endwhile")
        self.emit("label", result=start)
        cond = self.visit(ctx.expression())          # después de la etiqueta, para que el goto la repita
        self.emit("iffalse", cond, result=end)
        self.visit(ctx.statement())
        self.emit("goto", result=start)
        self.emit("label", result=end)

    def visitFor_stmt(self, ctx: Cminus_extraParser.For_stmtContext) -> None:
        """for (init; cond; step) cuerpo  es un while con la inicialización delante y el paso al final del cuerpo:
               <init>                        (una sola vez, antes de entrar)
           _for:
               <cond> -> c                   (sin cond: bucle infinito, no se emite el ifFalse)
               ifFalse c goto _endfor
               <cuerpo>
               <step>
               goto _for
           _endfor:
        Las tres partes son opcionales; init, cond y step son etiquetas de la gramática (None si faltan)."""
        start, end = self.new_labels("for", "endfor")
        if ctx.init is not None:
            self.visit(ctx.init)
        self.emit("label", result=start)
        if ctx.cond is not None:
            cond = self.visit(ctx.cond)
            self.emit("iffalse", cond, result=end)
        self.visit(ctx.statement())
        if ctx.step is not None:
            self.visit(ctx.step)
        self.emit("goto", result=start)
        self.emit("label", result=end)

    def visitReturn_stmt(self, ctx: Cminus_extraParser.Return_stmtContext) -> None:
        """return;    ->  return
           return e;  ->  <e> -> v
                          return v
        Salir de la función lo hace el backend (salto a _end_<f>); aquí solo se dice con qué valor."""
        value = self.visit(ctx.expression()) if ctx.expression() else None
        self.emit("return", value)

    # ---------- expresiones ----------

    def gen_binary_op(self, left, op: str, right) -> Temp:
        """left op right, común a sumas, productos y comparaciones: calcula el lado izquierdo, luego el
        derecho, y deja el resultado en un temporal nuevo."""
        a = self.visit(left)
        b = self.visit(right)
        t = self.new_temp()                          # después de los hijos: los temporales salen en orden
        self.emit(op, a, b, t)
        return t

    def visitExpression(self, ctx: Cminus_extraParser.ExpressionContext) -> Operand:
        if ctx.ASSIGN() is None:                     # no es asignación: la expresión lógica de dentro
            return self.visit(ctx.logical_or_expression())
        value = self.visit(ctx.expression())         # primero el lado derecho (puede ser otra asignación)
        target = ctx.var()
        if target.expression() is not None:          # v[e] = valor
            index = self.visit(target.expression())
            self.emit("store", value, index, Var(self.sym(target)))
            return value                             # a = v[i] = 3: a recibe el valor, sin volver a leer v[i]
        v = Var(self.sym(target))
        self.emit("copy", value, result=v)
        return v                                     # a = b = 3: el valor de (b = 3) es b ya asignada

    def gen_short_circuit(self, left, op: str, right) -> Temp:
        """left && right  y  left || right, en cortocircuito: el derecho solo se evalúa si hace falta.
            a && b                              a || b
                <a> -> x                            <a> -> x
                ifFalse x goto _false               ifTrue x goto _true
                <b> -> y                            <b> -> y
                ifFalse y goto _false               ifTrue y goto _true
                t = 1                               t = 0
                goto _endand                        goto _endor
            _false:                             _true:
                t = 0                               t = 1
            _endand:                            _endor:
        Es la única construcción en la que un temporal se asigna dos veces (una por camino)."""
        if op == "&&":   # en cuanto uno es falso, el resultado es 0
            branch_op, decided, undecided = "iffalse", 0, 1
            short, end = self.new_labels("false", "endand")
        else:            # en cuanto uno es cierto, el resultado es 1
            branch_op, decided, undecided = "iftrue", 1, 0
            short, end = self.new_labels("true", "endor")
        a = self.visit(left)
        self.emit(branch_op, a, result=short)
        b = self.visit(right)
        self.emit(branch_op, b, result=short)
        t = self.new_temp()
        self.emit("copy", Const(undecided), result=t)   # ninguno decidió: el resultado es el otro valor
        self.emit("goto", result=end)
        self.emit("label", result=short)
        self.emit("copy", Const(decided), result=t)
        self.emit("label", result=end)
        return t

    def visitLogical_or_expression(self, ctx: Cminus_extraParser.Logical_or_expressionContext) -> Operand:
        if ctx.LOGICAL_OR() is None:                 # sin ||: solo el && de dentro
            return self.visit(ctx.logical_and_expression())
        return self.gen_short_circuit(ctx.logical_or_expression(), "||", ctx.logical_and_expression())

    def visitLogical_and_expression(self, ctx: Cminus_extraParser.Logical_and_expressionContext) -> Operand:
        if ctx.LOGICAL_AND() is None:                # sin &&: solo la comparación de dentro
            return self.visit(ctx.simple_expression())
        return self.gen_short_circuit(ctx.logical_and_expression(), "&&", ctx.simple_expression())

    def visitSimple_expression(self, ctx: Cminus_extraParser.Simple_expressionContext) -> Operand:
        if ctx.relop() is None:                      # sin comparación: solo la suma de dentro
            return self.visit(ctx.additive_expression(0))
        return self.gen_binary_op(ctx.additive_expression(0), ctx.relop().getText(), ctx.additive_expression(1))

    def visitAdditive_expression(self, ctx: Cminus_extraParser.Additive_expressionContext) -> Operand:
        if ctx.addop() is None:
            return self.visit(ctx.term())
        return self.gen_binary_op(ctx.additive_expression(), ctx.addop().getText(), ctx.term())

    def visitTerm(self, ctx: Cminus_extraParser.TermContext) -> Operand:
        if ctx.mulop() is None:
            return self.visit(ctx.factor())
        return self.gen_binary_op(ctx.term(), ctx.mulop().getText(), ctx.factor())

    def visitFactor(self, ctx: Cminus_extraParser.FactorContext) -> Operand:
        if ctx.expression() is not None:             # ( expr ): los paréntesis solo agrupan, no generan nada
            return self.visit(ctx.expression())
        # En estas alternativas el factor es un único token, así que su texto es el del literal
        if ctx.NUM() is not None:
            return Const(int(ctx.getText()))
        if ctx.CHARACTER() is not None:
            return Const(char_value(ctx.getText()))
        if ctx.bool_literal() is not None:
            return Const(1 if ctx.getText() == "true" else 0)
        if ctx.var() is not None:
            return self.visit(ctx.var())
        if ctx.call() is not None:
            return self.visit(ctx.call())
        # Solo quedan  - factor  o  ! factor
        operand = self.visit(ctx.factor())
        result = self.new_temp()
        self.emit("neg" if ctx.MINUS() is not None else "not", operand, result=result)
        return result

    def visitVar(self, ctx: Cminus_extraParser.VarContext) -> Operand:
        """Uso de una variable como valor. El semántico ya resolvió a qué declaración se refiere.
            x       ->  (nada: el valor ya está en x)
            v[e]    ->  <e> -> i
                        t = v[i]      (load; i va en elementos, el backend lo pasa a bytes)"""
        if ctx.expression() is None:                 # x (o un array entero pasado como argumento)
            return Var(self.sym(ctx))
        #si es un array:
        index = self.visit(ctx.expression())
        result = self.new_temp()
        self.emit("load", Var(self.sym(ctx)), index, result)
        return result

    def visitCall(self, ctx: Cminus_extraParser.CallContext) -> Optional[Temp]:
        """Primero se calculan todos los argumentos y solo después se emiten los param, todos seguidos
        justo antes del call: si un argumento es otra llamada, sus param no se mezclan con los de esta.
            <arg1> -> a1   <arg2> -> a2   param a1   param a2   r = call f, 2
        Devuelve el temporal con el resultado, o None si la función es void."""
        exprs = []                                   # arg_list es recursiva por la izquierda: se recoge
        node = ctx.args().arg_list()                 # del último al primero y luego se da la vuelta
        while node is not None:
            exprs.append(node.expression())
            node = node.arg_list()
        exprs.reverse()

        values = [self.visit(e) for e in exprs]
        for v in values:
            self.emit("param", v)
        f = self.sym(ctx)
        result = None if f.sym_type == SymType.VOID else self.new_temp()
        self.emit("call", f, Const(len(values)), result)
        return result
