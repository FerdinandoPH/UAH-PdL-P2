# Generated from Cminus_extra.g4 by ANTLR 4.13.2
from antlr4 import *
if "." in __name__:
    from .Cminus_extraParser import Cminus_extraParser
else:
    from Cminus_extraParser import Cminus_extraParser

# This class defines a complete generic visitor for a parse tree produced by Cminus_extraParser.

class Cminus_extraVisitor(ParseTreeVisitor):

    # Visit a parse tree produced by Cminus_extraParser#program.
    def visitProgram(self, ctx:Cminus_extraParser.ProgramContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#declaration_list.
    def visitDeclaration_list(self, ctx:Cminus_extraParser.Declaration_listContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#declaration.
    def visitDeclaration(self, ctx:Cminus_extraParser.DeclarationContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#var_declaration.
    def visitVar_declaration(self, ctx:Cminus_extraParser.Var_declarationContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#type_specifier.
    def visitType_specifier(self, ctx:Cminus_extraParser.Type_specifierContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#fun_declaration.
    def visitFun_declaration(self, ctx:Cminus_extraParser.Fun_declarationContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#params.
    def visitParams(self, ctx:Cminus_extraParser.ParamsContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#param_list.
    def visitParam_list(self, ctx:Cminus_extraParser.Param_listContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#param.
    def visitParam(self, ctx:Cminus_extraParser.ParamContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#compound_stmt.
    def visitCompound_stmt(self, ctx:Cminus_extraParser.Compound_stmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#local_declarations.
    def visitLocal_declarations(self, ctx:Cminus_extraParser.Local_declarationsContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#statement_list.
    def visitStatement_list(self, ctx:Cminus_extraParser.Statement_listContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#statement.
    def visitStatement(self, ctx:Cminus_extraParser.StatementContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#expression_stmt.
    def visitExpression_stmt(self, ctx:Cminus_extraParser.Expression_stmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#selection_stmt.
    def visitSelection_stmt(self, ctx:Cminus_extraParser.Selection_stmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#iteration_stmt.
    def visitIteration_stmt(self, ctx:Cminus_extraParser.Iteration_stmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#for_stmt.
    def visitFor_stmt(self, ctx:Cminus_extraParser.For_stmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#while_stmt.
    def visitWhile_stmt(self, ctx:Cminus_extraParser.While_stmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#return_stmt.
    def visitReturn_stmt(self, ctx:Cminus_extraParser.Return_stmtContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#expression.
    def visitExpression(self, ctx:Cminus_extraParser.ExpressionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#logical_or_expression.
    def visitLogical_or_expression(self, ctx:Cminus_extraParser.Logical_or_expressionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#logical_and_expression.
    def visitLogical_and_expression(self, ctx:Cminus_extraParser.Logical_and_expressionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#var.
    def visitVar(self, ctx:Cminus_extraParser.VarContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#simple_expression.
    def visitSimple_expression(self, ctx:Cminus_extraParser.Simple_expressionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#relop.
    def visitRelop(self, ctx:Cminus_extraParser.RelopContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#additive_expression.
    def visitAdditive_expression(self, ctx:Cminus_extraParser.Additive_expressionContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#addop.
    def visitAddop(self, ctx:Cminus_extraParser.AddopContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#term.
    def visitTerm(self, ctx:Cminus_extraParser.TermContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#mulop.
    def visitMulop(self, ctx:Cminus_extraParser.MulopContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#factor.
    def visitFactor(self, ctx:Cminus_extraParser.FactorContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#bool_literal.
    def visitBool_literal(self, ctx:Cminus_extraParser.Bool_literalContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#call.
    def visitCall(self, ctx:Cminus_extraParser.CallContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#args.
    def visitArgs(self, ctx:Cminus_extraParser.ArgsContext):
        return self.visitChildren(ctx)


    # Visit a parse tree produced by Cminus_extraParser#arg_list.
    def visitArg_list(self, ctx:Cminus_extraParser.Arg_listContext):
        return self.visitChildren(ctx)



del Cminus_extraParser