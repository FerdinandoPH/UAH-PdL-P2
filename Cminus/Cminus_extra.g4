grammar Cminus_extra;
//PARSER (reglas de C- con las ampliaciones: char, bool, for, operadores lógicos, menos unario y módulo)
program: declaration_list EOF;
declaration_list: declaration_list declaration | declaration;
declaration: var_declaration | fun_declaration;
var_declaration: type_specifier ID SEMI | type_specifier ID LBRACKET NUM RBRACKET SEMI;
type_specifier: INT | VOID | CHAR | BOOL;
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
iteration_stmt: while_stmt | for_stmt;
for_stmt: FOR LPAREN init=expression? SEMI cond=expression? SEMI step=expression? RPAREN statement;
while_stmt: WHILE LPAREN expression RPAREN statement;
return_stmt: RETURN SEMI | RETURN expression SEMI;
expression: var ASSIGN expression | logical_or_expression;
logical_or_expression: logical_or_expression LOGICAL_OR logical_and_expression | logical_and_expression;
logical_and_expression: logical_and_expression LOGICAL_AND simple_expression | simple_expression;
// Alternativa descartada: separar igualdad y comparación en dos niveles, como en C. Permitiría a < b < c, que C- rechaza
//logical_and_expression: logical_and_expression LOGICAL_AND equality_expression | equality_expression;
//equality_expression: equality_expression (EQ | NE) relational_expression | relational_expression;
//relational_expression: relational_expression (LT | LE | GT | GE) additive_expression | additive_expression;
var: ID | ID LBRACKET expression RBRACKET;
simple_expression: additive_expression relop additive_expression | additive_expression;
relop: LE | LT | GT | GE | EQ | NE;
additive_expression: additive_expression addop term | term;
addop: PLUS | MINUS;
term: term mulop factor | factor;
mulop: TIMES | DIVIDE | MOD;
factor: LPAREN expression RPAREN | MINUS factor | NOT factor | var | call | NUM | CHARACTER | bool_literal;
bool_literal: TRUE | FALSE;
call: ID LPAREN args RPAREN;
args: arg_list | ;
arg_list: arg_list COMMA expression | expression;

//LEXER
ELSE: 'else';
IF: 'if';
INT: 'int';
VOID: 'void';
CHAR: 'char';
BOOL: 'bool';
RETURN: 'return';
FOR: 'for';
WHILE: 'while';

TRUE: 'true';
FALSE: 'false';

PLUS: '+';
MINUS: '-';
TIMES: '*';
DIVIDE: '/';
MOD: '%';
NOT: '!';
LT: '<';
LE: '<=';
GT: '>';
GE: '>=';
EQ: '==';
NE: '!=';
ASSIGN: '=';
LOGICAL_AND: '&&';
LOGICAL_OR: '||';
SEMI: ';';
COMMA: ',';
LPAREN: '(';
RPAREN: ')';
LBRACKET: '[';
RBRACKET: ']';
LBRACE: '{';
RBRACE: '}';
fragment QUOTE: '\'';

COMMENT: '/*' .*? '*/' -> skip;
UNCLOSED_COMMENT: '/*' (~'*' | '*'+ ~[*/])* '*'* EOF;
SPACE: [ \t\r\n]+ -> skip;


ID: LETRA LETRA*;
NUM: DIGITO DIGITO*;
CHARACTER: QUOTE ( ~['\\\r\n] | '\\' [0abfnrtv'"?\\] ) QUOTE;

fragment LETRA: [a-zA-Z];
fragment DIGITO: [0-9];