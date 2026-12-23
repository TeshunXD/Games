"""Writes Scratch blocks from ordinary looking code, for the parts of the game that are mostly arithmetic.

    define(st, "roll", ["d"], code('''
        CarX += d * sin(CarH)
        if Speed > TOP: Speed = TOP
        for I in range(1, N + 1): Sum += Wait[I]
        bump(3)
    ''', "d"))

Names are stage or sprite variables (declare them with var()), the names listed after the code are the block's own inputs, names in CAPITALS are
constants of the generator, L[i] is an item of a list. foo_bar(...) runs the custom block "foo bar"; the words in TOOLS are built in.
min and max do not exist as blocks: use low(v, a) (v at most a), high(v, a) (v at least a) and ease(v, to, share) as statements."""
import ast, textwrap
from lib import *

MATH = ("sin", "cos", "atan", "sqrt", "abs", "floor")
CMP = {ast.Eq: eq, ast.Lt: lt, ast.Gt: gt, ast.LtE: le, ast.GtE: ge, ast.NotEq: lambda a, b: not_(eq(a, b))}
OPS = {ast.Add: (add, lambda a, b: a + b), ast.Sub: (sub, lambda a, b: a - b), ast.Mult: (mul, lambda a, b: a * b), ast.Div: (div, lambda a, b: a / b), ast.Mod: (mod, lambda a, b: a % b)}
def num(x): return isinstance(x, (int, float)) and not isinstance(x, bool)
def fold(f, first, *rest):
    for x in rest: first = f(first, x)
    return first

class Coder:
    def __init__(s, env, tools): s.env, s.tools, s.args = env, tools, ()
    # ---- expressions
    def x(s, n):
        if isinstance(n, ast.Constant): return n.value
        if isinstance(n, ast.Name):
            if n.id in s.args: return Arg(n.id)
            v = s.env.get(n.id) if n.id.isupper() else None
            if num(v) or isinstance(v, str): return round(v, 5) if isinstance(v, float) else v
            return V(n.id)
        if isinstance(n, ast.BinOp):
            a, b = s.x(n.left), s.x(n.right); blk, py = OPS[type(n.op)]
            return round(py(a, b), 6) if num(a) and num(b) else blk(a, b)
        if isinstance(n, ast.UnaryOp):
            v = s.x(n.operand)
            return not_(v) if isinstance(n.op, ast.Not) else -v if num(v) else sub(0, v)
        if isinstance(n, ast.BoolOp): return fold(and_ if isinstance(n.op, ast.And) else or_, *map(s.x, n.values))
        if isinstance(n, ast.Compare):
            parts, l = [], n.left
            for op, r in zip(n.ops, n.comparators): parts.append(CMP[type(op)](s.x(l), s.x(r))); l = r
            return fold(and_, *parts)
        if isinstance(n, ast.Subscript): return item(n.value.id, s.x(n.slice))
        if isinstance(n, ast.Call):
            f, a = n.func.id, [s.x(q) for q in n.args]
            if f in MATH: return mathop(f, a[0])
            if f == "round": return rround(a[0])
            if f == "join": return fold(join, *a)
            if f == "sq": return mul(a[0], s.x(n.args[0]))
            return s.tools[f](*a)
        raise SyntaxError("not in blocks: " + ast.dump(n))
    # ---- statements
    def block(s, body): return [b for n in body for b in s.stmt(n)]
    def put(s, t, v): return [replace(t.value.id, s.x(t.slice), v)] if isinstance(t, ast.Subscript) else [setv(t.id, v)]
    def stmt(s, n):
        if isinstance(n, ast.Pass): return []
        if isinstance(n, ast.Assign): return s.put(n.targets[0], s.x(n.value))
        if isinstance(n, ast.AugAssign):
            t, v = n.target, s.x(n.value)
            if isinstance(t, ast.Name) and isinstance(n.op, (ast.Add, ast.Sub)): return [chv(t.id, v if isinstance(n.op, ast.Add) else -v if num(v) else sub(0, v))]
            return s.put(t, OPS[type(n.op)][0](s.x(t), v))
        if isinstance(n, ast.If): c = s.x(n.test); return [ifelse(c, s.block(n.body), s.block(n.orelse))] if n.orelse else [if_(c, s.block(n.body))]
        if isinstance(n, ast.For):                       # for I in range(first, last + 1): the count is taken once, I is an ordinary variable and ends one past the last
            a = [s.x(q) for q in n.iter.args]; a = a if len(a) > 1 else [0] + a
            times = a[1] - a[0] if num(a[0]) and num(a[1]) else a[1] if a[0] == 0 else sub(a[1], a[0])
            return [repeat(times, s.block(n.body))] if n.target.id == "_" else [setv(n.target.id, a[0]), repeat(times, s.block(n.body) + [chv(n.target.id, 1)])]
        if isinstance(n, ast.While): c = n.test; return [until(s.x(c.operand) if isinstance(c, ast.UnaryOp) and isinstance(c.op, ast.Not) else not_(s.x(c)), s.block(n.body))]
        if isinstance(n, ast.Return): return [stop_script()]
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call):
            f, q = n.value.func.id, n.value.args
            if f in ("low", "high"): return [if_((gt if f == "low" else lt)(s.x(q[0]), s.x(q[1])), s.put(q[0], s.x(q[1])))]
            if f == "ease": return s.put(q[0], add(s.x(q[0]), mul(sub(s.x(q[1]), s.x(q[0])), s.x(q[2]))))
            if f in s.tools: r = s.tools[f](*map(s.x, q)); return r if isinstance(r, list) else [r]
            return [call(f.replace("_", " "), *map(s.x, q))]
        raise SyntaxError("not in blocks: " + ast.dump(n))
    def __call__(s, text, args=""): s.args = args.split(); return s.block(ast.parse(textwrap.dedent(text)).body)
    def value(s, text, args=""): s.args = args.split(); return s.x(ast.parse(text, mode="eval").body)
