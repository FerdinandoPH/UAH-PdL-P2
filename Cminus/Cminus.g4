grammar Cminus;
//PARSER (reglas del apéndice A de la especificación de C-, adaptadas a la sintaxis de ANTLR)
program: declaration_list EOF;
declaration_list: declaration_list declaration | declaration;
declaration: var_declaration | fun_declaration;
var_declaration: type_specifier ID SEMI | type_specifier ID LBRACKET NUM RBRACKET SEMI;
type_specifier: INT | VOID;
fun_declaration: type_specifier ID LPAREN params RPAREN compound_stmt;
params: param_list | VOID;
param_list: param_list COMMA param | param;
param: type_specifier ID | type_specifier ID LBRACKET RBRACKET;
compound_stmt: LBRACE local_declarations statement_list RBRACE;
local_declarations: local_declarations var_declaration | ;
statement_list: statement_list statement | ;
statement: expression_stmt | compound_stmt | selection_stmt | iteration_stmt | return_stmt;
expression_stmt: expression SEMI | SEMI;
selection_stmt: IF LPAREN expression RPAREN statement | IF LPAREN expression RPAREN statement ELSE statement;
iteration_stmt: WHILE LPAREN expression RPAREN statement;
return_stmt: RETURN SEMI | RETURN expression SEMI;
expression: var ASSIGN expression | simple_expression;
var: ID | ID LBRACKET expression RBRACKET;
simple_expression: additive_expression relop additive_expression | additive_expression;
relop: LE | LT | GT | GE | EQ | NE;
additive_expression: additive_expression addop term | term;
addop: PLUS | MINUS;
term: term mulop factor | factor;
mulop: TIMES | DIVIDE;
factor: LPAREN expression RPAREN | var | call | NUM;
call: ID LPAREN args RPAREN;
args: arg_list | ;
arg_list: arg_list COMMA expression | expression;

//LEXER
ELSE: 'else';
IF: 'if';
INT: 'int';
RETURN: 'return';
VOID: 'void';
WHILE: 'while';

PLUS: '+';
MINUS: '-';
TIMES: '*';
DIVIDE: '/';
LT: '<';
LE: '<=';
GT: '>';
GE: '>=';
EQ: '==';
NE: '!=';
ASSIGN: '=';
SEMI: ';';
COMMA: ',';
LPAREN: '(';
RPAREN: ')';
LBRACKET: '[';
RBRACKET: ']';
LBRACE: '{';
RBRACE: '}';

COMMENT: '/*' .*? '*/' -> skip;
UNCLOSED_COMMENT: '/*' (~'*' | '*'+ ~[*/])* '*'* EOF;
SPACE: [ \t\r\n]+ -> skip;

ID: LETRA LETRA*;
NUM: DIGITO DIGITO*;
fragment LETRA: [a-zA-Z];
fragment DIGITO: [0-9];