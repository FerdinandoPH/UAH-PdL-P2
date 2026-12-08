# pyright: reportOptionalMemberAccess=false, reportOptionalSubscript=false, reportOptionalIterable=false
# pyright: reportAttributeAccessIssue=false, reportArgumentType=false, reportReturnType=false
# pyright: reportGeneralTypeIssues=false
"""Generador de código intermedio: recorre el árbol ya validado por el semántico y produce cuádruplas."""
from typing import Any, Dict, Optional, Tuple, Union

from antlr_output.Cminus_extraParser import Cminus_extraParser
from antlr_output.Cminus_extraVisitor import Cminus_extraVisitor
from ir import Const, IRFunction, IRProgram, Operand, Quad, Temp, Var
from symbol_table import Symbol, SymType


ESCAPES = {"0": 0, "a": 7, "b": 8, "f": 12, "n": 10, "r": 13, "t": 9, "v": 11,
           "'": 39, '"': 34, "?": 63, "\\": 92}


def char_value(text: str) -> int:
    r"""'a' -> 97, '\n' -> 10"""
    inner = text[1:-1]
    return ESCAPES[inner[1]] if inner[0] == "\\" else ord(inner)


class IRGenerator(Cminus_extraVisitor):

    def __init__(self, annotations: Dict[Any, Dict[str, Any]]) -> None:
        self.annotations = annotations             # anotaciones del semántico
        self.program = IRProgram()
        self.func: Optional[IRFunction] = None     # función actual (None en el ámbito global)
        self.label_count = 0

    # ---------- ayudas ----------

    def sym(self, ctx) -> Symbol:
        return self.annotations[ctx]["symbol"]

    def new_temp(self) -> Temp:
        assert self.func is not None
        self.func.temp_count += 1
        return Temp(self.func.temp_count)

    def new_labels(self, *names: str) -> Tuple[str, ...]:
        """Etiquetas de una misma sentencia, con el mismo número: ("else", "endif") -> ("_else3", "_endif3")."""
        self.label_count += 1
        return tuple(f"_{name}{self.label_count}" for name in names)

    def emit(self, op: str, arg1: Optional[Union[Operand, Symbol]] = None, arg2: Optional[Operand] = None,
             result: Optional[Union[Operand, str]] = None) -> None:
        assert self.func is not None
        self.func.quads.append(Quad(op, arg1, arg2, result))

    # ---------- programa y declaraciones ----------

    def visitProgram(self, ctx: Cminus_extraParser.ProgramContext) -> IRProgram:
        self.visitChildren(ctx)
        return self.program

    def visitVar_declaration(self, ctx: Cminus_extraParser.Var_declarationContext) -> None:
        if self.func is None:
            self.program.globals.append(self.sym(ctx))
        else:
            self.func.locals.append(self.sym(ctx))

    def visitFun_declaration(self, ctx: Cminus_extraParser.Fun_declarationContext) -> None:
        f = self.sym(ctx)
        self.func = IRFunction(f, f.params)
        self.program.functions.append(self.func)
        self.visit(ctx.compound_stmt())
        self.func = None

    # ---------- sentencias ----------

    def visitSelection_stmt(self, ctx: Cminus_extraParser.Selection_stmtContext) -> None:
        cond = self.visit(ctx.expression())
        if ctx.ELSE() is None:
            (end,) = self.new_labels("endif")
            self.emit("iffalse", cond, result=end)
            self.visit(ctx.statement(0))
        else:
            else_, end = self.new_labels("else", "endif")
            self.emit("iffalse", cond, result=else_)
            self.visit(ctx.statement(0))
            self.emit("goto", result=end)
            self.emit("label", result=else_)
            self.visit(ctx.statement(1))
        self.emit("label", result=end)

    def visitWhile_stmt(self, ctx: Cminus_extraParser.While_stmtContext) -> None:
        start, end = self.new_labels("while", "endwhile")
        self.emit("label", result=start)
        cond = self.visit(ctx.expression())
        self.emit("iffalse", cond, result=end)
        self.visit(ctx.statement())
        self.emit("goto", result=start)
        self.emit("label", result=end)

    def visitFor_stmt(self, ctx: Cminus_extraParser.For_stmtContext) -> None:
        # Las tres partes son opcionales; sin condición es un bucle infinito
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
        value = self.visit(ctx.expression()) if ctx.expression() else None
        self.emit("return", value)

    # ---------- expresiones ----------

    def gen_binary_op(self, left, op: str, right) -> Temp:
        a = self.visit(left)
        b = self.visit(right)
        t = self.new_temp()
        self.emit(op, a, b, t)
        return t

    def visitExpression(self, ctx: Cminus_extraParser.ExpressionContext) -> Operand:
        if ctx.ASSIGN() is None:
            return self.visit(ctx.logical_or_expression())
        value = self.visit(ctx.expression())
        target = ctx.var()
        if target.expression() is not None:          # v[i] = valor
            index = self.visit(target.expression())
            self.emit("store", value, index, Var(self.sym(target)))
            return value
        v = Var(self.sym(target))
        self.emit("copy", value, result=v)
        return v                                     # para encadenar: a = b = 3

    def gen_short_circuit(self, left, op: str, right) -> Temp:
        """&& y || en cortocircuito:
            a && b                       a || b
                ifFalse a goto _false        ifTrue a goto _true
                ifFalse b goto _false        ifTrue b goto _true
                t = 1                        t = 0
                goto _endand                 goto _endor
            _false:                      _true:
                t = 0                        t = 1
            _endand:                     _endor:
        """
        if op == "&&":
            branch_op, decided, undecided = "iffalse", 0, 1
            short, end = self.new_labels("false", "endand")
        else:
            branch_op, decided, undecided = "iftrue", 1, 0
            short, end = self.new_labels("true", "endor")
        a = self.visit(left)
        self.emit(branch_op, a, result=short)
        b = self.visit(right)
        self.emit(branch_op, b, result=short)
        t = self.new_temp()
        self.emit("copy", Const(undecided), result=t)
        self.emit("goto", result=end)
        self.emit("label", result=short)
        self.emit("copy", Const(decided), result=t)
        self.emit("label", result=end)
        return t

    def visitLogical_or_expression(self, ctx: Cminus_extraParser.Logical_or_expressionContext) -> Operand:
        if ctx.LOGICAL_OR() is None:
            return self.visit(ctx.logical_and_expression())
        return self.gen_short_circuit(ctx.logical_or_expression(), "||", ctx.logical_and_expression())

    def visitLogical_and_expression(self, ctx: Cminus_extraParser.Logical_and_expressionContext) -> Operand:
        if ctx.LOGICAL_AND() is None:
            return self.visit(ctx.simple_expression())
        return self.gen_short_circuit(ctx.logical_and_expression(), "&&", ctx.simple_expression())

    def visitSimple_expression(self, ctx: Cminus_extraParser.Simple_expressionContext) -> Operand:
        if ctx.relop() is None:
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
        if ctx.expression() is not None:
            return self.visit(ctx.expression())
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
        # - factor  o  ! factor
        operand = self.visit(ctx.factor())
        result = self.new_temp()
        self.emit("neg" if ctx.MINUS() is not None else "not", operand, result=result)
        return result

    def visitVar(self, ctx: Cminus_extraParser.VarContext) -> Operand:
        if ctx.expression() is None:                 # variable simple o array completo (como argumento)
            return Var(self.sym(ctx))
        index = self.visit(ctx.expression())
        result = self.new_temp()
        self.emit("load", Var(self.sym(ctx)), index, result)
        return result

    def visitCall(self, ctx: Cminus_extraParser.CallContext) -> Optional[Temp]:
        # Se evalúan todos los argumentos antes de emitir los param, para que los de una llamada
        # anidada no se mezclen con los de esta
        exprs = []
        node = ctx.args().arg_list()                 # arg_list es recursiva por la izquierda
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
