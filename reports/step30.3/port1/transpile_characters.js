// Транспайлер reference/characters.ts -> port1/characters.py (детерминированный, по AST TypeScript).
// Зачем: characters.ts — 1013 строк однотипных g.part({mat, draw, details}) с координатами.
// Ручной перенос такого объёма даёт ошибки в координатах; здесь каждая координата идёт из AST,
// а правильность подтверждается побайтной сверкой с оракулом v1 (verify_characters.py).
//
// Запуск из корня репозитория:
//   node reports/step30.3/port1/transpile_characters.js
// Требуется пакет typescript: TS_MODULE_PATH=<путь> или npm install typescript@5.
const fs = require('fs');
const path = require('path');
// Путь к пакету typescript: переменная TS_MODULE_PATH (каталог или файл), иначе — fallback
// на каталог песочницы оракулов, иначе — обычный require('typescript') из node_modules проекта.
const TS_FALLBACK = '/tmp/tsx_oracle/node_modules/typescript';
const ts = (() => {
  const candidates = [process.env.TS_MODULE_PATH, TS_FALLBACK, 'typescript'].filter(Boolean);
  for (const c of candidates) {
    try {
      return require(c);
    } catch (e) {
      // пробуем следующий кандидат
    }
  }
  throw new Error('не найден пакет typescript: задайте TS_MODULE_PATH или npm install typescript@5');
})();

const HERE = __dirname;
const SRC = path.join(HERE, '..', 'reference', 'characters.ts');
const OUT = path.join(HERE, 'characters.py');

const src = fs.readFileSync(SRC, 'utf8');
const sf = ts.createSourceFile('characters.ts', src, ts.ScriptTarget.Latest, true);

let fnCounter = 0;

function fail(node, msg) {
  const { line } = sf.getLineAndCharacterOfPosition(node.getStart(sf));
  throw new Error(`characters.ts:${line + 1}: ${msg} (${ts.SyntaxKind[node.kind]})`);
}

function snake(name) {
  return name.replace(/([a-z0-9])([A-Z])/g, '$1_$2').toLowerCase();
}

// Выражение -> строка Python. pre — массив определений (def), которые надо вывести до оператора.
function expr(n, pre) {
  switch (n.kind) {
    case ts.SyntaxKind.Identifier:
      return n.text;
    case ts.SyntaxKind.NumericLiteral:
      return n.text;
    case ts.SyntaxKind.StringLiteral:
      return JSON.stringify(n.text);
    case ts.SyntaxKind.TrueKeyword:
      return 'True';
    case ts.SyntaxKind.FalseKeyword:
      return 'False';
    case ts.SyntaxKind.ParenthesizedExpression:
      return '(' + expr(n.expression, pre) + ')';
    case ts.SyntaxKind.PrefixUnaryExpression: {
      const op = n.operator === ts.SyntaxKind.ExclamationToken ? 'not ' : ts.tokenToString(n.operator);
      return '(' + op + expr(n.operand, pre) + ')';
    }
    case ts.SyntaxKind.BinaryExpression: {
      const opk = n.operatorToken.kind;
      const map = {
        [ts.SyntaxKind.AmpersandAmpersandToken]: 'and',
        [ts.SyntaxKind.BarBarToken]: 'or',
        [ts.SyntaxKind.EqualsEqualsEqualsToken]: '==',
        [ts.SyntaxKind.ExclamationEqualsEqualsToken]: '!=',
      };
      const op = map[opk] || ts.tokenToString(opk);
      return '(' + expr(n.left, pre) + ' ' + op + ' ' + expr(n.right, pre) + ')';
    }
    case ts.SyntaxKind.ConditionalExpression:
      return '(' + expr(n.whenTrue, pre) + ' if ' + expr(n.condition, pre) + ' else ' + expr(n.whenFalse, pre) + ')';
    case ts.SyntaxKind.PropertyAccessExpression: {
      const obj = n.expression;
      if (obj.kind === ts.SyntaxKind.Identifier && obj.text === 'C') return `C[${JSON.stringify(n.name.text)}]`;
      return expr(obj, pre) + '.' + n.name.text;
    }
    case ts.SyntaxKind.ArrayLiteralExpression:
      return '[' + n.elements.map((e) => expr(e, pre)).join(', ') + ']';
    case ts.SyntaxKind.ObjectLiteralExpression: {
      const parts = n.properties.map((p) => {
        if (p.kind === ts.SyntaxKind.ShorthandPropertyAssignment) return `${JSON.stringify(p.name.text)}: ${p.name.text}`;
        if (p.kind !== ts.SyntaxKind.PropertyAssignment) fail(p, 'неизвестное свойство объекта');
        const key = p.name.kind === ts.SyntaxKind.Identifier ? p.name.text : JSON.parse(p.name.getText(sf));
        return `${JSON.stringify(key)}: ${expr(p.initializer, pre)}`;
      });
      return '{' + parts.join(', ') + '}';
    }
    case ts.SyntaxKind.CallExpression: {
      if (n.typeArguments) fail(n, 'type args');
      return expr(n.expression, pre) + '(' + n.arguments.map((a) => expr(a, pre)).join(', ') + ')';
    }
    case ts.SyntaxKind.ArrowFunction: {
      // Стрелочная функция -> именованный def, выводится перед оператором.
      const name = `_f${++fnCounter}`;
      const params = n.parameters.map((p) => {
        if (p.name.kind !== ts.SyntaxKind.Identifier) fail(p, 'деструктуризация параметра стрелки');
        return p.name.text;
      });
      // JS игнорирует лишние аргументы; в Python добавляем *_args, чтобы details(dp, lp) не падал.
      const sig = params.concat(['*_args']).join(', ');
      const lines = [`def ${name}(${sig}):`];
      if (n.body.kind === ts.SyntaxKind.Block) {
        const body = [];
        for (const st of n.body.statements) stmt(st, body, 1);
        if (body.length === 0) body.push('    pass');
        lines.push(...body);
      } else {
        const inner = [];
        const e = expr(n.body, inner);
        lines.push(...inner.map((l) => '    ' + l));
        lines.push(`    return ${e}`);
      }
      pre.push(lines.join('\n'));
      return name;
    }
    default:
      fail(n, 'неподдерживаемое выражение');
  }
  return '';
}

function indent(lines, depth) {
  const pad = '    '.repeat(depth);
  return lines.map((l) => (l.length ? pad + l : l));
}

// Оператор -> строки (с отступом depth относительно текущего блока).
function stmt(n, out, depth) {
  const pad = '    '.repeat(depth);
  const push = (s) => out.push(pad + s);
  switch (n.kind) {
    case ts.SyntaxKind.ExpressionStatement: {
      const pre = [];
      const e = expr(n.expression, pre);
      for (const block of pre) {
        for (const l of block.split('\n')) out.push(pad + l);
      }
      push(e);
      return;
    }
    case ts.SyntaxKind.Block:
      if (n.statements.length === 0) push('pass');
      for (const st of n.statements) stmt(st, out, depth);
      return;
    case ts.SyntaxKind.IfStatement: {
      const pre = [];
      const c = expr(n.expression, pre);
      for (const block of pre) for (const l of block.split('\n')) out.push(pad + l);
      push(`if ${c}:`);
      bodyOf(n.thenStatement, out, depth + 1);
      if (n.elseStatement) {
        if (n.elseStatement.kind === ts.SyntaxKind.IfStatement) {
          const sub = [];
          stmt(n.elseStatement, sub, depth);
          // sub[0] начинается с if -> переписываем в elif
          sub[0] = sub[0].replace(/^(\s*)if /, '$1elif ');
          out.push(...sub);
        } else {
          push('else:');
          bodyOf(n.elseStatement, out, depth + 1);
        }
      }
      return;
    }
    case ts.SyntaxKind.ForOfStatement: {
      const decl = n.initializer;
      if (decl.kind !== ts.SyntaxKind.VariableDeclarationList || decl.declarations.length !== 1) fail(n, 'for-of');
      const bind = decl.declarations[0].name;
      let name;
      if (bind.kind === ts.SyntaxKind.Identifier) name = bind.text;
      else if (bind.kind === ts.SyntaxKind.ArrayBindingPattern) name = bind.elements.map((e) => e.name.text).join(', ');
      else fail(n, 'for-of: неизвестная привязка');
      const pre = [];
      const it = expr(n.expression, pre);
      for (const block of pre) for (const l of block.split('\n')) out.push(pad + l);
      push(`for ${name} in ${it}:`);
      bodyOf(n.statement, out, depth + 1);
      return;
    }
    case ts.SyntaxKind.VariableStatement: {
      const list = n.declarationList;
      if (list.declarations.length !== 1) fail(n, 'несколько объявлений');
      const d = list.declarations[0];
      if (d.name.kind !== ts.SyntaxKind.Identifier) fail(n, 'деструктуризация const');
      const pre = [];
      const e = expr(d.initializer, pre);
      for (const block of pre) for (const l of block.split('\n')) out.push(pad + l);
      push(`${d.name.text} = ${e}`);
      return;
    }
    case ts.SyntaxKind.ReturnStatement: {
      const pre = [];
      const e = n.expression ? expr(n.expression, pre) : 'None';
      for (const block of pre) for (const l of block.split('\n')) out.push(pad + l);
      push(`return ${e}`);
      return;
    }
    default:
      fail(n, 'неподдерживаемый оператор');
  }
}

function bodyOf(n, out, depth) {
  const before = out.length;
  if (n.kind === ts.SyntaxKind.Block) {
    for (const st of n.statements) stmt(st, out, depth);
  } else {
    stmt(n, out, depth);
  }
  if (out.length === before) out.push('    '.repeat(depth) + 'pass');
}

// function drawX({ g, P }: Ctx) { ... }
function emitFunction(fn) {
  const name = fn.name.text;
  const params = fn.parameters[0].name;
  if (params.kind !== ts.SyntaxKind.ObjectBindingPattern) fail(fn, 'ожидалась деструктуризация Ctx');
  const pnames = params.elements.map((e) => e.name.text);
  const out = [`def ${snake(name)}(${pnames.join(', ')}):`];
  for (const st of fn.body.statements) {
    // Вложенные def из стрелок выводятся перед своим оператором (см. ExpressionStatement).
    stmt(st, out, 1);
  }
  return out.join('\n');
}

const defs = [];
for (const st of sf.statements) {
  if (st.kind === ts.SyntaxKind.FunctionDeclaration && st.name.text.startsWith('draw')) {
    defs.push(emitFunction(st));
  }
}
if (defs.length !== 4) throw new Error(`ожидалось 4 функции класса, найдено ${defs.length}`);

const header = `"""Порт reference/characters.ts (v1): четыре класса героев на движке engine.py.

СГЕНЕРИРОВАНО транспайлером transpile_characters.js из AST reference/characters.ts.
Не править вручную: исправлять транспайлер или источник и пересоздавать.
Проверка: verify_characters.py — побайтная сверка с оракулом (dump_v1_battle.ts).
"""
from engine import C, PixelGrid


def dots(p, pts, c=C["INK"]):
    for x, y in pts:
        p.dline(x, y, x, y, c)

`;

const tail = `

def render_character(class_id, premium=False, portrait=False):
    """renderCharacter(classId, {premium, portrait}) из characters.ts (только battle, 64 px)."""
    g = PixelGrid(192 if portrait else 64, premium)
    P = premium
    if class_id == "vanguard":
        draw_vanguard(g, P)
    elif class_id == "recon":
        draw_recon(g, P)
    elif class_id == "cerberus":
        draw_cerberus(g, P)
    else:
        draw_specter(g, P)
    g.center_horizontally()
    return g
`;

fs.writeFileSync(OUT, header + defs.join('\n\n\n') + '\n' + tail);
console.log(`записано ${OUT}: функций ${defs.length}, arrow-def ${fnCounter}`);
