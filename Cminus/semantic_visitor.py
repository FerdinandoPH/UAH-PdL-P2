# El runtime de ANTLR declara que todo hijo del árbol puede ser None y que visit() no devuelve nada.
# En un árbol ya parseado sin errores no es así, de modo que se desactivan esos avisos en este fichero.
# pyright: reportOptionalMemberAccess=false, reportOptionalSubscript=false, reportOptionalIterable=false
# pyright: reportAttributeAccessIssue=false, reportArgumentType=false, reportReturnType=false
# pyright: reportGeneralTypeIssues=false
from typing import Any, Dict, List, Optional, Tuple
from antlr_output.Cminus_extraParser import Cminus_extraParser
from antlr_output.Cminus_extraVisitor import Cminus_extraVisitor
from symbol_table import Symbol, SymbolTable, SymKind, SymType


class SemanticVisitor(Cminus_extraVisitor):
    """
    Visitor de análisis semántico para C- (y sus ampliaciones en Cminus_extra).
    - Construye y valida la tabla de símbolos con ámbitos (global, función, bloque).
    - Recolecta todos los errores semánticos sin detenerse en el primero.
    - Anota cada nodo relevante del AST en `self.annotations` para el generador de código.
    """

    def __init__(self):
        super().__init__()
        self.symtab = SymbolTable()
        self.errors: List[str] = []
        # Mapa nodo_AST -> dict con metadatos ('symbol', 'type', 'is_array', 'is_lvalue', etc.)
        self.annotations: Dict[Any, Dict[str, Any]] = {}

        # Estado contextual durante el recorrido
        self.current_function: Optional[Symbol] = None
        self._pending_func_params: List[Symbol] = []
        self._local_offset_counter: int = 0

    def error(self, line: int, message: str) -> None:
        self.errors.append(f"Error semántico (línea {line}): {message}")

    def annotate(self, ctx: Any, **kwargs) -> None:
        if ctx not in self.annotations:
            self.annotations[ctx] = {}
        self.annotations[ctx].update(kwargs)

    def _is_numeric(self, t: Optional[SymType]) -> bool:
        # Como en C, char y bool son enteros (bool vale 0 o 1): en C- una comparación es un int (Louden, A.2)
        return t in (SymType.INT, SymType.CHAR, SymType.BOOL)

    def _is_condition_valid(self, t: Optional[SymType]) -> bool:
        # En C- las condiciones pueden ser int (0/no-0) o bool (ampliación)
        return t in (SymType.INT, SymType.CHAR, SymType.BOOL)

    def _are_types_compatible(self, target: Optional[SymType], source: Optional[SymType]) -> bool:
        if target is None or source is None or target == SymType.ERROR or source == SymType.ERROR:
            return True  # Evitar cascada de errores
        if target == source:
            return True
        # int, char y bool son compatibles entre sí (todos son enteros, como en C)
        if self._is_numeric(target) and self._is_numeric(source):
            return True
        return False

    # -------------------------------------------------------------------------
    # PROGRAMA Y DECLARACIONES GLOBALES
    # -------------------------------------------------------------------------
    def visitProgram(self, ctx: Cminus_extraParser.ProgramContext):
        declarations = self._flatten_declaration_list(ctx.declaration_list())

        for decl in declarations:
            self.visit(decl)

        # Comprobación obligatoria: la última declaración debe ser void main(void)
        if not declarations:
            self.error(1, "el programa está vacío; debe terminar con 'void main(void)'.")
        else:
            last_decl = declarations[-1]
            fun_decl = last_decl.fun_declaration()
            if fun_decl is None:
                line = last_decl.start.line
                self.error(line, "la última declaración del programa debe ser 'void main(void)'.")
            else:
                fn_name = fun_decl.ID().getText()
                fn_type = SymType(fun_decl.type_specifier().getText())
                has_void_params = fun_decl.params().VOID() is not None
                line = fun_decl.start.line
                if fn_name != "main" or fn_type != SymType.VOID or not has_void_params:
                    self.error(
                        line,
                        f"la última declaración del programa debe ser 'void main(void)', "
                        f"pero se encontró '{fn_type} {fn_name}(...)'."
                    )

        return None

    def _flatten_declaration_list(self, ctx) -> List[Cminus_extraParser.DeclarationContext]:
        items = []
        while ctx is not None:
            items.append(ctx.declaration())
            ctx = ctx.declaration_list()
        items.reverse()
        return items

    def visitDeclaration(self, ctx: Cminus_extraParser.DeclarationContext):
        if ctx.var_declaration():
            return self.visit(ctx.var_declaration())
        if ctx.fun_declaration():
            return self.visit(ctx.fun_declaration())
        return None

    def visitVar_declaration(self, ctx: Cminus_extraParser.Var_declarationContext):
        var_type = SymType(ctx.type_specifier().getText())
        var_name = ctx.ID().getText()
        line = ctx.ID().getSymbol().line
        is_array = ctx.LBRACKET() is not None
        array_size = int(ctx.NUM().getText()) if is_array else None

        if var_type == SymType.VOID:
            self.error(line, f"la variable '{var_name}' no puede declararse de tipo 'void'.")
            return None

        if is_array and array_size is not None and array_size <= 0:
            self.error(line, f"el tamaño del array '{var_name}' debe ser mayor que 0.")

        kind = SymKind.ARRAY if is_array else SymKind.VAR
        sym = Symbol(
            name=var_name,
            sym_type=var_type,
            kind=kind,
            line=line,
            array_size=array_size
        )

        # Cálculo de offset local en pila (4 bytes por palabra en RV32)
        if not self.symtab.is_global:
            words = 1
            if is_array:
                assert array_size is not None  # un array siempre se declara con su NUM
                words = array_size
            self._local_offset_counter -= 4 * words
            sym.offset = self._local_offset_counter

        if not self.symtab.define(sym):
            self.error(line, f"identificador '{var_name}' ya declarado en este ámbito.")
        else:
            self.annotate(ctx, symbol=sym, type=var_type, is_array=is_array)

        return sym

    def visitFun_declaration(self, ctx: Cminus_extraParser.Fun_declarationContext):
        ret_type = SymType(ctx.type_specifier().getText())
        fn_name = ctx.ID().getText()
        line = ctx.ID().getSymbol().line

        # Construir lista de parámetros antes de registrar la función en el ámbito global
        params: List[Symbol] = []
        seen_param_names = set()
        if ctx.params().param_list() is not None:
            param_nodes = self._flatten_param_list(ctx.params().param_list())
            for idx, p_ctx in enumerate(param_nodes):
                p_type = SymType(p_ctx.type_specifier().getText())
                p_name = p_ctx.ID().getText()
                p_line = p_ctx.ID().getSymbol().line
                p_is_array = p_ctx.LBRACKET() is not None

                if p_type == SymType.VOID:
                    self.error(p_line, f"el parámetro '{p_name}' no puede ser de tipo 'void'.")
                if p_name in seen_param_names:
                    self.error(p_line, f"parámetro duplicado '{p_name}' en la función '{fn_name}'.")
                seen_param_names.add(p_name)

                p_sym = Symbol(
                    name=p_name,
                    sym_type=p_type,
                    kind=SymKind.PARAM_ARRAY if p_is_array else SymKind.PARAM,
                    line=p_line,
                    offset=idx  # Índice de argumento (a0..a7 o pila)
                )
                params.append(p_sym)
                self.annotate(p_ctx, symbol=p_sym, type=p_type, is_array=p_is_array)

        fn_sym = Symbol(
            name=fn_name,
            sym_type=ret_type,
            kind=SymKind.FUNC,
            line=line,
            params=params
        )

        if not self.symtab.define(fn_sym):
            if fn_name in ("input", "output"):
                self.error(line, f"no se puede redeclarar la función predefinida '{fn_name}'.")
            else:
                self.error(line, f"la función '{fn_name}' ya está declarada.")

        self.annotate(ctx, symbol=fn_sym, type=ret_type)

        # Entrar en el cuerpo de la función: los parámetros comparten ámbito con las
        # declaraciones locales iniciales del compound_stmt de la función.
        prev_func = self.current_function
        self.current_function = fn_sym
        self._pending_func_params = params
        self._local_offset_counter = 0

        self.visit(ctx.compound_stmt())

        self.annotate(ctx, local_bytes=abs(self._local_offset_counter))
        self.current_function = prev_func
        return fn_sym

    def _flatten_param_list(self, ctx) -> List[Cminus_extraParser.ParamContext]:
        items = []
        while ctx is not None:
            items.append(ctx.param())
            ctx = ctx.param_list()
        items.reverse()
        return items

    # -------------------------------------------------------------------------
    # BLOQUES Y SENTENCIAS
    # -------------------------------------------------------------------------
    def visitCompound_stmt(self, ctx: Cminus_extraParser.Compound_stmtContext):
        if self.symtab.is_global:  # bloque principal de una función: lo abre visitFun_declaration
            assert self.current_function is not None
            scope_name = f"func:{self.current_function.name}"
        else:
            scope_name = "block"
        self.symtab.enter_scope(scope_name)

        # Si es el bloque principal de una función, insertar sus parámetros en este mismo ámbito
        if self._pending_func_params:
            for p_sym in self._pending_func_params:
                self.symtab.define(p_sym)
        self._pending_func_params = []

        # Declaraciones locales del bloque
        local_decls = self._flatten_local_declarations(ctx.local_declarations())
        for decl in local_decls:
            self.visit(decl)

        # Sentencias del bloque
        stmts = self._flatten_statement_list(ctx.statement_list())
        for stmt in stmts:
            self.visit(stmt)

        self.symtab.exit_scope()
        return None

    def _flatten_local_declarations(self, ctx) -> List[Cminus_extraParser.Var_declarationContext]:
        items = []
        while ctx is not None and ctx.var_declaration() is not None:
            items.append(ctx.var_declaration())
            ctx = ctx.local_declarations()
        items.reverse()
        return items

    def _flatten_statement_list(self, ctx) -> List[Cminus_extraParser.StatementContext]:
        items = []
        while ctx is not None and ctx.statement() is not None:
            items.append(ctx.statement())
            ctx = ctx.statement_list()
        items.reverse()
        return items

    def visitStatement(self, ctx: Cminus_extraParser.StatementContext):
        if ctx.expression_stmt():
            return self.visit(ctx.expression_stmt())
        if ctx.compound_stmt():
            return self.visit(ctx.compound_stmt())
        if ctx.selection_stmt():
            return self.visit(ctx.selection_stmt())
        if ctx.iteration_stmt():
            return self.visit(ctx.iteration_stmt())
        if ctx.return_stmt():
            return self.visit(ctx.return_stmt())
        return None

    def visitExpression_stmt(self, ctx: Cminus_extraParser.Expression_stmtContext):
        if ctx.expression():
            return self.visit(ctx.expression())
        return None

    def visitSelection_stmt(self, ctx: Cminus_extraParser.Selection_stmtContext):
        cond_type, cond_is_arr = self.visit(ctx.expression())
        line = ctx.IF().getSymbol().line
        if cond_is_arr or not self._is_condition_valid(cond_type):
            if cond_type != SymType.ERROR:
                self.error(line, "la condición del 'if' debe ser una expresión escalar válida.")

        for stmt in ctx.statement():
            self.visit(stmt)
        return None

    def visitIteration_stmt(self, ctx: Cminus_extraParser.Iteration_stmtContext):
        if ctx.while_stmt():
            return self.visit(ctx.while_stmt())
        if ctx.for_stmt():
            return self.visit(ctx.for_stmt())
        return None

    def visitWhile_stmt(self, ctx: Cminus_extraParser.While_stmtContext):
        cond_type, cond_is_arr = self.visit(ctx.expression())
        line = ctx.WHILE().getSymbol().line
        if cond_is_arr or not self._is_condition_valid(cond_type):
            if cond_type != SymType.ERROR:
                self.error(line, "la condición del 'while' debe ser una expresión escalar válida.")
        self.visit(ctx.statement())
        return None

    def visitFor_stmt(self, ctx: Cminus_extraParser.For_stmtContext):
        # for ( init? ; cond? ; step? ) statement
        # En ANTLR, cada expression() opcional se consulta mediante los hijos entre ';'
        line = ctx.FOR().getSymbol().line
        children = list(ctx.getChildren())
        semi_indices = [i for i, ch in enumerate(children) if ch.getText() == ";"]

        init_expr = None
        cond_expr = None
        step_expr = None

        for i, ch in enumerate(children):
            if isinstance(ch, Cminus_extraParser.ExpressionContext):
                if i < semi_indices[0]:
                    init_expr = ch
                elif i < semi_indices[1]:
                    cond_expr = ch
                else:
                    step_expr = ch

        if init_expr is not None:
            self.visit(init_expr)
        if cond_expr is not None:
            cond_type, cond_is_arr = self.visit(cond_expr)
            if cond_is_arr or not self._is_condition_valid(cond_type):
                if cond_type != SymType.ERROR:
                    self.error(line, "la condición del bucle 'for' debe ser una expresión escalar válida.")
        if step_expr is not None:
            self.visit(step_expr)

        self.visit(ctx.statement())
        return None

    def visitReturn_stmt(self, ctx: Cminus_extraParser.Return_stmtContext):
        line = ctx.RETURN().getSymbol().line
        if self.current_function is None:
            self.error(line, "sentencia 'return' fuera de una función.")
            return None

        expected_ret = self.current_function.sym_type
        has_expr = ctx.expression() is not None

        if expected_ret == SymType.VOID and has_expr:
            self.error(
                line,
                f"la función '{self.current_function.name}' es de tipo 'void' y no puede devolver un valor."
            )
            self.visit(ctx.expression())
        elif expected_ret != SymType.VOID and not has_expr:
            self.error(
                line,
                f"la función '{self.current_function.name}' debe devolver un valor de tipo '{expected_ret}'."
            )
        elif has_expr:
            expr_type, expr_is_arr = self.visit(ctx.expression())
            if expr_is_arr:
                self.error(line, "no se puede devolver un array completo en 'return'.")
            elif not self._are_types_compatible(expected_ret, expr_type):
                self.error(
                    line,
                    f"tipo de retorno incompatible: se esperaba '{expected_ret}' pero se encontró '{expr_type}'."
                )

        return None

    # -------------------------------------------------------------------------
    # EXPRESIONES (devuelven tupla: (tipo: str, es_array: bool))
    # -------------------------------------------------------------------------
    def visitExpression(self, ctx: Cminus_extraParser.ExpressionContext) -> Tuple[SymType, bool]:
        if ctx.ASSIGN() is not None:
            line = ctx.ASSIGN().getSymbol().line
            lhs_type, lhs_is_arr = self.visit(ctx.var())
            rhs_type, rhs_is_arr = self.visit(ctx.expression())

            if lhs_type == SymType.ERROR or rhs_type == SymType.ERROR:
                self.annotate(ctx, type=SymType.ERROR, is_array=False)
                return (SymType.ERROR, False)

            if lhs_is_arr:
                self.error(line, "no se puede asignar un valor directamente a un array sin indexar.")
                self.annotate(ctx, type=SymType.ERROR, is_array=False)
                return (SymType.ERROR, False)

            if rhs_is_arr:
                self.error(line, "no se puede asignar un array a una variable escalar.")
                self.annotate(ctx, type=SymType.ERROR, is_array=False)
                return (SymType.ERROR, False)

            if rhs_type == SymType.VOID:
                self.error(line, "no se puede asignar el resultado de una función 'void'.")
                self.annotate(ctx, type=SymType.ERROR, is_array=False)
                return (SymType.ERROR, False)

            if not self._are_types_compatible(lhs_type, rhs_type):
                self.error(
                    line,
                    f"asignación incompatible: no se puede asignar '{rhs_type}' a '{lhs_type}'."
                )
                self.annotate(ctx, type=SymType.ERROR, is_array=False)
                return (SymType.ERROR, False)

            self.annotate(ctx, type=lhs_type, is_array=False)
            return (lhs_type, False)

        res = self.visit(ctx.logical_or_expression())
        self.annotate(ctx, type=res[0], is_array=res[1])
        return res

    def visitLogical_or_expression(self, ctx: Cminus_extraParser.Logical_or_expressionContext) -> Tuple[SymType, bool]:
        if ctx.LOGICAL_OR() is not None:
            line = ctx.LOGICAL_OR().getSymbol().line
            t1, arr1 = self.visit(ctx.logical_or_expression())
            t2, arr2 = self.visit(ctx.logical_and_expression())
            if t1 == SymType.ERROR or t2 == SymType.ERROR:
                return (SymType.ERROR, False)
            if arr1 or arr2 or not self._is_condition_valid(t1) or not self._is_condition_valid(t2):
                self.error(line, "los operandos de '||' deben ser expresiones escalares válidas.")
                return (SymType.ERROR, False)
            self.annotate(ctx, type=SymType.BOOL, is_array=False)
            return (SymType.BOOL, False)

        return self.visit(ctx.logical_and_expression())

    def visitLogical_and_expression(self, ctx: Cminus_extraParser.Logical_and_expressionContext) -> Tuple[SymType, bool]:
        if ctx.LOGICAL_AND() is not None:
            line = ctx.LOGICAL_AND().getSymbol().line
            t1, arr1 = self.visit(ctx.logical_and_expression())
            t2, arr2 = self.visit(ctx.simple_expression())
            if t1 == SymType.ERROR or t2 == SymType.ERROR:
                return (SymType.ERROR, False)
            if arr1 or arr2 or not self._is_condition_valid(t1) or not self._is_condition_valid(t2):
                self.error(line, "los operandos de '&&' deben ser expresiones escalares válidas.")
                return (SymType.ERROR, False)
            self.annotate(ctx, type=SymType.BOOL, is_array=False)
            return (SymType.BOOL, False)

        return self.visit(ctx.simple_expression())

    def visitSimple_expression(self, ctx: Cminus_extraParser.Simple_expressionContext) -> Tuple[SymType, bool]:
        if ctx.relop() is not None:
            line = ctx.relop().start.line
            t1, arr1 = self.visit(ctx.additive_expression(0))
            t2, arr2 = self.visit(ctx.additive_expression(1))
            if t1 == SymType.ERROR or t2 == SymType.ERROR:
                return (SymType.ERROR, False)
            if arr1 or arr2:
                self.error(line, "no se pueden comparar arrays directamente sin indexar.")
                return (SymType.ERROR, False)
            if t1 == SymType.VOID or t2 == SymType.VOID:
                self.error(line, "no se puede usar una expresión 'void' en una comparación.")
                return (SymType.ERROR, False)
            if not self._are_types_compatible(t1, t2):
                self.error(line, f"comparación incompatible entre '{t1}' y '{t2}'.")
                return (SymType.ERROR, False)
            self.annotate(ctx, type=SymType.BOOL, is_array=False)
            return (SymType.BOOL, False)

        return self.visit(ctx.additive_expression(0))

    def visitAdditive_expression(self, ctx: Cminus_extraParser.Additive_expressionContext) -> Tuple[SymType, bool]:
        if ctx.addop() is not None:
            line = ctx.addop().start.line
            t1, arr1 = self.visit(ctx.additive_expression())
            t2, arr2 = self.visit(ctx.term())
            if t1 == SymType.ERROR or t2 == SymType.ERROR:
                return (SymType.ERROR, False)
            if arr1 or arr2:
                self.error(line, "no se puede operar aritméticamente con un array sin indexar.")
                return (SymType.ERROR, False)
            if not self._is_numeric(t1) or not self._is_numeric(t2):
                self.error(line, f"operación aritmética inválida entre '{t1}' y '{t2}'.")
                return (SymType.ERROR, False)
            self.annotate(ctx, type=SymType.INT, is_array=False)
            return (SymType.INT, False)

        return self.visit(ctx.term())

    def visitTerm(self, ctx: Cminus_extraParser.TermContext) -> Tuple[SymType, bool]:
        if ctx.mulop() is not None:
            line = ctx.mulop().start.line
            t1, arr1 = self.visit(ctx.term())
            t2, arr2 = self.visit(ctx.factor())
            if t1 == SymType.ERROR or t2 == SymType.ERROR:
                return (SymType.ERROR, False)
            if arr1 or arr2:
                self.error(line, "no se puede operar aritméticamente con un array sin indexar.")
                return (SymType.ERROR, False)
            if not self._is_numeric(t1) or not self._is_numeric(t2):
                self.error(line, f"operación aritmética inválida entre '{t1}' y '{t2}'.")
                return (SymType.ERROR, False)
            self.annotate(ctx, type=SymType.INT, is_array=False)
            return (SymType.INT, False)

        return self.visit(ctx.factor())

    def visitFactor(self, ctx: Cminus_extraParser.FactorContext) -> Tuple[SymType, bool]:
        if ctx.expression() is not None:
            res = self.visit(ctx.expression())
            self.annotate(ctx, type=res[0], is_array=res[1])
            return res

        if ctx.MINUS() is not None:
            line = ctx.MINUS().getSymbol().line
            t, is_arr = self.visit(ctx.factor())
            if t == SymType.ERROR:
                return (SymType.ERROR, False)
            if is_arr or not self._is_numeric(t):
                self.error(line, f"el operador menos unario '-' requiere un operando numérico, no '{t}'.")
                return (SymType.ERROR, False)
            self.annotate(ctx, type=SymType.INT, is_array=False)
            return (SymType.INT, False)

        if ctx.NOT() is not None:
            line = ctx.NOT().getSymbol().line
            t, is_arr = self.visit(ctx.factor())
            if t == SymType.ERROR:
                return (SymType.ERROR, False)
            if is_arr or not self._is_condition_valid(t):
                self.error(line, f"el operador '!' requiere un operando escalar válido, no '{t}'.")
                return (SymType.ERROR, False)
            self.annotate(ctx, type=SymType.BOOL, is_array=False)
            return (SymType.BOOL, False)

        if ctx.var() is not None:
            return self.visit(ctx.var())

        if ctx.call() is not None:
            return self.visit(ctx.call())

        if ctx.NUM() is not None:
            self.annotate(ctx, type=SymType.INT, is_array=False)
            return (SymType.INT, False)

        if ctx.CHARACTER() is not None:
            self.annotate(ctx, type=SymType.CHAR, is_array=False)
            return (SymType.CHAR, False)

        if ctx.bool_literal() is not None:
            self.annotate(ctx, type=SymType.BOOL, is_array=False)
            return (SymType.BOOL, False)

        return (SymType.ERROR, False)

    def visitVar(self, ctx: Cminus_extraParser.VarContext) -> Tuple[SymType, bool]:
        var_name = ctx.ID().getText()
        line = ctx.ID().getSymbol().line
        is_indexed = ctx.LBRACKET() is not None

        sym = self.symtab.resolve(var_name)
        if sym is None:
            self.error(line, f"la variable '{var_name}' no está declarada.")
            self.annotate(ctx, type=SymType.ERROR, is_array=False)
            return (SymType.ERROR, False)

        if sym.kind == SymKind.FUNC:
            self.error(line, f"'{var_name}' es una función y no puede usarse como variable.")
            self.annotate(ctx, symbol=sym, type=SymType.ERROR, is_array=False)
            return (SymType.ERROR, False)

        sym_is_array = sym.kind.is_array

        if is_indexed:
            idx_type, idx_is_arr = self.visit(ctx.expression())
            if not sym_is_array:
                self.error(line, f"la variable '{var_name}' no es un array y no puede indexarse.")
                self.annotate(ctx, symbol=sym, type=SymType.ERROR, is_array=False)
                return (SymType.ERROR, False)
            if idx_type != SymType.ERROR and (idx_is_arr or not self._is_numeric(idx_type)):
                self.error(line, f"el índice del array '{var_name}' debe ser entero, no '{idx_type}'.")
            self.annotate(ctx, symbol=sym, type=sym.sym_type, is_array=False, is_indexed=True)
            return (sym.sym_type, False)
        else:
            # Si no está indexado, devolvemos is_array=True si el símbolo es un array.
            # Si se usa fuera de un argumento de llamada (ej. v + 1), el padre dará error.
            self.annotate(ctx, symbol=sym, type=sym.sym_type, is_array=sym_is_array, is_indexed=False)
            return (sym.sym_type, sym_is_array)

    def visitCall(self, ctx: Cminus_extraParser.CallContext) -> Tuple[SymType, bool]:
        fn_name = ctx.ID().getText()
        line = ctx.ID().getSymbol().line

        sym = self.symtab.resolve(fn_name)
        if sym is None:
            self.error(line, f"la función '{fn_name}' no está declarada.")
            # Visitar argumentos igualmente para detectar errores dentro de ellos
            for arg_ctx in self._extract_args(ctx.args()):
                self.visit(arg_ctx)
            self.annotate(ctx, type=SymType.ERROR, is_array=False)
            return (SymType.ERROR, False)

        if sym.kind != SymKind.FUNC:
            self.error(line, f"'{fn_name}' no es una función y no puede ser llamada.")
            for arg_ctx in self._extract_args(ctx.args()):
                self.visit(arg_ctx)
            self.annotate(ctx, symbol=sym, type=SymType.ERROR, is_array=False)
            return (SymType.ERROR, False)

        arg_exprs = self._extract_args(ctx.args())
        expected_params = sym.params

        if len(arg_exprs) != len(expected_params):
            self.error(
                line,
                f"llamada a '{fn_name}' con {len(arg_exprs)} argumento(s), "
                f"pero se esperaban {len(expected_params)}."
            )

        for idx, arg_ctx in enumerate(arg_exprs):
            arg_type, arg_is_arr = self.visit(arg_ctx)
            if idx >= len(expected_params) or arg_type == SymType.ERROR:
                continue

            param_sym = expected_params[idx]
            param_expects_array = (param_sym.kind == SymKind.PARAM_ARRAY)

            if param_expects_array and not arg_is_arr:
                self.error(
                    line,
                    f"el argumento {idx + 1} ('{param_sym.name}') de '{fn_name}' "
                    f"espera un array, pero recibió un valor escalar."
                )
            elif not param_expects_array and arg_is_arr:
                self.error(
                    line,
                    f"el argumento {idx + 1} ('{param_sym.name}') de '{fn_name}' "
                    f"espera un valor escalar, pero recibió un array sin indexar."
                )
            elif not self._are_types_compatible(param_sym.sym_type, arg_type):
                self.error(
                    line,
                    f"tipo incompatible en el argumento {idx + 1} ('{param_sym.name}') de '{fn_name}': "
                    f"se esperaba '{param_sym.sym_type}' y se recibió '{arg_type}'."
                )

        self.annotate(ctx, symbol=sym, type=sym.sym_type, is_array=False)
        return (sym.sym_type, False)

    def _extract_args(self, ctx: Cminus_extraParser.ArgsContext) -> List[Cminus_extraParser.ExpressionContext]:
        if ctx is None or ctx.arg_list() is None:
            return []
        items = []
        curr = ctx.arg_list()
        while curr is not None:
            items.append(curr.expression())
            curr = curr.arg_list()
        items.reverse()
        return items