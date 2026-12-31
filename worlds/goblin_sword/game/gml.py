"""Compiles a small part of GML to bytecode 17: enough for the mod's own scripts.

Every value is converted to a variant as soon as it is pushed, so all operators work on variants."""
import re
import struct

from .gmdata import END, Ins, PatchError

TOKEN = re.compile(r'\s+|//[^\n]*|(?P<num>\d+(?:\.\d+)?)|(?P<str>"[^"]*")|(?P<id>[A-Za-z_]\w*)'
                   r'|(?P<op>&&|\|\||[=!<>]=|\+=|[-+*/%<>=!(){};,.])')
CMP = {"<": 1, "<=": 2, "==": 3, "!=": 4, ">=": 5, ">": 6}
ARITH = {"+": 0x0C, "-": 0x0D, "*": 0x08, "/": 0x09, "%": 0x0B}
BUILTIN = {f"argument{n}" for n in range(8)} | {"async_load", "room", "x", "y"}
FAST_BUILTIN = {f"argument{n}" for n in range(8)} | {"async_load", "room"}


class Compiler:
    def __init__(self, data, locals_=None):
        self.g, self.free = data, dict(locals_ or {})
        self.names, self.out = {}, []

    def compile(self, source):
        self.t, p = [], 0
        while p < len(source):
            m = TOKEN.match(source, p)
            if not m:
                raise PatchError(f"Cannot read script at: {source[p:p + 30]}")
            if m.lastgroup:
                self.t.append((m.lastgroup, m[m.lastgroup]))
            p = m.end()
        self.t.append(("end", ""))
        self.p = 0
        while self.t[self.p][0] != "end":
            self.statement()
        marks = [k for k, i in enumerate(self.out) if i is not None and i.word == -1]
        # labels are placeholder instructions: point branches at what follows them
        real = {}
        nxt = END
        for ins in reversed(self.out):
            if ins.word == -1:
                real[id(ins)] = nxt
            else:
                nxt = ins
        code = [i for i in self.out if i.word != -1]
        for ins in code:
            if ins.target is not None:
                ins.target = real.get(id(ins.target), ins.target)
        del marks
        return code

    # helpers
    def peek(self, v):
        return self.t[self.p][0] in ("op", "id") and self.t[self.p][1] == v

    def take(self, v):
        if self.peek(v):
            self.p += 1
            return True
        return False

    def need(self, v):
        if not self.take(v):
            raise PatchError(f"Script error: expected {v} near {self.t[self.p - 2:self.p + 3]}")

    def emit(self, word, extra=b"", ref=None, target=None):
        ins = Ins(word, extra, ref, target)
        self.out.append(ins)
        return ins

    def label(self):
        return Ins(-1)

    def variable(self, name, scope):
        if scope == "global":
            return self.g.find_var(name, -5), -5
        if name in self.names:
            return self.names[name], -7
        return self.g.find_var(name, -1), -1

    def pop_to(self, scope, name):
        k, inst = self.variable(name, scope)
        self.emit(0x45550000 | (inst & 0xFFFF), struct.pack("<I", 0xA0000000), ("v", k))

    def statement(self):
        if self.take("{"):
            while not self.take("}"):
                self.statement()
        elif self.take("var"):
            name = self.t[self.p][1]
            self.p += 1
            if name not in self.names:
                if not self.free:
                    raise PatchError("Too many locals.")
                key = name if name in self.free else next(iter(self.free))
                self.names[name] = self.free.pop(key)
            self.need("=")
            self.expr()
            self.pop_to("", name)
            self.need(";")
        elif self.take("if"):
            other, done = self.label(), self.label()
            self.expr()
            self.emit(0x07450000)
            self.emit(0xB8000000, target=other)
            self.statement()
            if self.take("else"):
                self.emit(0xB6000000, target=done)
                self.out.append(other)
                self.statement()
                self.out.append(done)
            else:
                self.out.append(other)
        elif self.take("while"):
            top, done = self.label(), self.label()
            self.out.append(top)
            self.expr()
            self.emit(0x07450000)
            self.emit(0xB8000000, target=done)
            self.statement()
            self.emit(0xB6000000, target=top)
            self.out.append(done)
        elif self.take("return"):
            self.expr()
            self.emit(0x9C050000)
            self.need(";")
        elif self.take("exit"):
            self.emit(0x9D020000)
            self.need(";")
        else:
            start = self.p
            scope, name = "", self.t[self.p][1]
            self.p += 1
            if name in ("global", "self") and self.take("."):
                scope, name = name, self.t[self.p][1]
                self.p += 1
            if self.take("="):
                self.expr()
                self.pop_to(scope, name)
            elif self.take("+="):
                self.load(scope, name)
                self.expr()
                self.emit(0x0C550000)
                self.pop_to(scope, name)
            else:
                self.p = start
                self.expr()
                self.emit(0x9E050000)
            self.need(";")

    def load(self, scope, name):
        k, inst = self.variable(name, scope)
        op = {-5: 0xC2, -7: 0xC1}.get(inst, 0xC3 if name in FAST_BUILTIN else 0xC0)
        self.emit(op << 24 | 0x050000 | (inst & 0xFFFF), struct.pack("<I", 0xA0000000), ("v", k))

    def expr(self, level=0):
        table = (("||",), ("&&",), tuple(CMP), ("+", "-"), ("*", "/", "%"))
        if level == len(table):
            return self.unary()
        self.expr(level + 1)
        while self.t[self.p][0] == "op" and self.t[self.p][1] in table[level]:
            op = self.t[self.p][1]
            self.p += 1
            if op in ("&&", "||"):
                short, done = self.label(), self.label()
                self.emit(0x07450000)
                self.emit((0xB8 if op == "&&" else 0xB7) << 24, target=short)
                self.expr(level + 1)
                self.emit(0xB6000000, target=done)
                self.out.append(short)
                self.number(0 if op == "&&" else 1)
                self.out.append(done)
                continue
            self.expr(level + 1)
            if op in CMP:
                self.emit(0x15550000 | CMP[op] << 8)
                self.emit(0x07540000)
            else:
                self.emit(ARITH[op] << 24 | 0x550000)

    def number(self, v):
        if isinstance(v, float):
            self.emit(0xC0000000, struct.pack("<d", v))
            self.emit(0x07500000)
        elif -32768 <= v < 32768:
            self.emit(0x840F0000 | (v & 0xFFFF))
            self.emit(0x07520000)
        else:
            self.emit(0xC0020000, struct.pack("<i", v))
            self.emit(0x07520000)

    def unary(self):
        if self.take("!"):
            self.unary()
            self.emit(0x07450000)
            self.emit(0x12040000)
            self.emit(0x07540000)
            return
        if self.take("-"):
            kind, v = self.t[self.p]
            if kind == "num":
                self.p += 1
                return self.number(-(float(v) if "." in v else int(v)))
            self.unary()
            self.emit(0x11050000)
            return
        if self.take("("):
            self.expr()
            self.need(")")
            return
        kind, v = self.t[self.p]
        self.p += 1
        if kind == "num":
            self.number(float(v) if "." in v else int(v))
        elif kind == "str":
            self.emit(0xC0060000, struct.pack("<I", self.g.string(v[1:-1])))
            self.emit(0x07560000)
        elif kind == "id":
            if v in ("global", "self") and self.take("."):
                name = self.t[self.p][1]
                self.p += 1
                self.load(v, name)
            elif self.take("("):
                args = []
                keep = self.out
                while not self.take(")"):
                    self.out = []
                    self.expr()
                    args.append(self.out)
                    self.take(",")
                self.out = keep
                for a in reversed(args):
                    self.out += a
                self.emit(0xD9020000 | len(args), b"\0\0\0\0", ("f", self.g.func(v)))
            else:
                self.load("", v)
        else:
            raise PatchError(f"Script error near {self.t[self.p - 3:self.p + 2]}")


def compile_gml(data, source, locals_=None, known=None):
    """`locals_` are locals that the script may use as its own, `known` ones that it means by name."""
    compiler = Compiler(data, locals_)
    compiler.names.update(known or {})
    return compiler.compile(source)
