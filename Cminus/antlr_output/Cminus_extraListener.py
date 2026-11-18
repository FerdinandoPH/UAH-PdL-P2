# Generated from Cminus_extra.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .Cminus_extraParser import Cminus_extraParser
else:
    from Cminus_extraParser import Cminus_extraParser

# This class defines a complete listener for a parse tree produced by Cminus_extraParser.
class Cminus_extraListener(ParseTreeListener):

    # Enter a parse tree produced by Cminus_extraParser#program.
    def enterProgram(self, ctx:Cminus_extraParser.ProgramContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#program.
    def exitProgram(self, ctx:Cminus_extraParser.ProgramContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#declaration_list.
    def enterDeclaration_list(self, ctx:Cminus_extraParser.Declaration_listContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#declaration_list.
    def exitDeclaration_list(self, ctx:Cminus_extraParser.Declaration_listContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#declaration.
    def enterDeclaration(self, ctx:Cminus_extraParser.DeclarationContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#declaration.
    def exitDeclaration(self, ctx:Cminus_extraParser.DeclarationContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#var_declaration.
    def enterVar_declaration(self, ctx:Cminus_extraParser.Var_declarationContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#var_declaration.
    def exitVar_declaration(self, ctx:Cminus_extraParser.Var_declarationContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#type_specifier.
    def enterType_specifier(self, ctx:Cminus_extraParser.Type_specifierContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#type_specifier.
    def exitType_specifier(self, ctx:Cminus_extraParser.Type_specifierContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#fun_declaration.
    def enterFun_declaration(self, ctx:Cminus_extraParser.Fun_declarationContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#fun_declaration.
    def exitFun_declaration(self, ctx:Cminus_extraParser.Fun_declarationContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#params.
    def enterParams(self, ctx:Cminus_extraParser.ParamsContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#params.
    def exitParams(self, ctx:Cminus_extraParser.ParamsContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#param_list.
    def enterParam_list(self, ctx:Cminus_extraParser.Param_listContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#param_list.
    def exitParam_list(self, ctx:Cminus_extraParser.Param_listContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#param.
    def enterParam(self, ctx:Cminus_extraParser.ParamContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#param.
    def exitParam(self, ctx:Cminus_extraParser.ParamContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#compound_stmt.
    def enterCompound_stmt(self, ctx:Cminus_extraParser.Compound_stmtContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#compound_stmt.
    def exitCompound_stmt(self, ctx:Cminus_extraParser.Compound_stmtContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#local_declarations.
    def enterLocal_declarations(self, ctx:Cminus_extraParser.Local_declarationsContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#local_declarations.
    def exitLocal_declarations(self, ctx:Cminus_extraParser.Local_declarationsContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#statement_list.
    def enterStatement_list(self, ctx:Cminus_extraParser.Statement_listContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#statement_list.
    def exitStatement_list(self, ctx:Cminus_extraParser.Statement_listContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#statement.
    def enterStatement(self, ctx:Cminus_extraParser.StatementContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#statement.
    def exitStatement(self, ctx:Cminus_extraParser.StatementContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#expression_stmt.
    def enterExpression_stmt(self, ctx:Cminus_extraParser.Expression_stmtContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#expression_stmt.
    def exitExpression_stmt(self, ctx:Cminus_extraParser.Expression_stmtContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#selection_stmt.
    def enterSelection_stmt(self, ctx:Cminus_extraParser.Selection_stmtContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#selection_stmt.
    def exitSelection_stmt(self, ctx:Cminus_extraParser.Selection_stmtContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#iteration_stmt.
    def enterIteration_stmt(self, ctx:Cminus_extraParser.Iteration_stmtContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#iteration_stmt.
    def exitIteration_stmt(self, ctx:Cminus_extraParser.Iteration_stmtContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#for_stmt.
    def enterFor_stmt(self, ctx:Cminus_extraParser.For_stmtContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#for_stmt.
    def exitFor_stmt(self, ctx:Cminus_extraParser.For_stmtContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#while_stmt.
    def enterWhile_stmt(self, ctx:Cminus_extraParser.While_stmtContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#while_stmt.
    def exitWhile_stmt(self, ctx:Cminus_extraParser.While_stmtContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#return_stmt.
    def enterReturn_stmt(self, ctx:Cminus_extraParser.Return_stmtContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#return_stmt.
    def exitReturn_stmt(self, ctx:Cminus_extraParser.Return_stmtContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#expression.
    def enterExpression(self, ctx:Cminus_extraParser.ExpressionContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#expression.
    def exitExpression(self, ctx:Cminus_extraParser.ExpressionContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#logical_or_expression.
    def enterLogical_or_expression(self, ctx:Cminus_extraParser.Logical_or_expressionContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#logical_or_expression.
    def exitLogical_or_expression(self, ctx:Cminus_extraParser.Logical_or_expressionContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#logical_and_expression.
    def enterLogical_and_expression(self, ctx:Cminus_extraParser.Logical_and_expressionContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#logical_and_expression.
    def exitLogical_and_expression(self, ctx:Cminus_extraParser.Logical_and_expressionContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#var.
    def enterVar(self, ctx:Cminus_extraParser.VarContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#var.
    def exitVar(self, ctx:Cminus_extraParser.VarContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#simple_expression.
    def enterSimple_expression(self, ctx:Cminus_extraParser.Simple_expressionContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#simple_expression.
    def exitSimple_expression(self, ctx:Cminus_extraParser.Simple_expressionContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#relop.
    def enterRelop(self, ctx:Cminus_extraParser.RelopContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#relop.
    def exitRelop(self, ctx:Cminus_extraParser.RelopContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#additive_expression.
    def enterAdditive_expression(self, ctx:Cminus_extraParser.Additive_expressionContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#additive_expression.
    def exitAdditive_expression(self, ctx:Cminus_extraParser.Additive_expressionContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#addop.
    def enterAddop(self, ctx:Cminus_extraParser.AddopContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#addop.
    def exitAddop(self, ctx:Cminus_extraParser.AddopContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#term.
    def enterTerm(self, ctx:Cminus_extraParser.TermContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#term.
    def exitTerm(self, ctx:Cminus_extraParser.TermContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#mulop.
    def enterMulop(self, ctx:Cminus_extraParser.MulopContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#mulop.
    def exitMulop(self, ctx:Cminus_extraParser.MulopContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#factor.
    def enterFactor(self, ctx:Cminus_extraParser.FactorContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#factor.
    def exitFactor(self, ctx:Cminus_extraParser.FactorContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#bool_literal.
    def enterBool_literal(self, ctx:Cminus_extraParser.Bool_literalContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#bool_literal.
    def exitBool_literal(self, ctx:Cminus_extraParser.Bool_literalContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#call.
    def enterCall(self, ctx:Cminus_extraParser.CallContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#call.
    def exitCall(self, ctx:Cminus_extraParser.CallContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#args.
    def enterArgs(self, ctx:Cminus_extraParser.ArgsContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#args.
    def exitArgs(self, ctx:Cminus_extraParser.ArgsContext):
        pass


    # Enter a parse tree produced by Cminus_extraParser#arg_list.
    def enterArg_list(self, ctx:Cminus_extraParser.Arg_listContext):
        pass

    # Exit a parse tree produced by Cminus_extraParser#arg_list.
    def exitArg_list(self, ctx:Cminus_extraParser.Arg_listContext):
        pass



del Cminus_extraParser