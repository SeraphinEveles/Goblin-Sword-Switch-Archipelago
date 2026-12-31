"""Reads and patches a GameMaker data file (bytecode 17) without shifting its existing contents.

New bytecode and strings go in a block at the start of the AUDO chunk, the only
place where the data behind it is reached through one short pointer table.
"""
import struct

OPS = {0x07: "conv", 0x08: "mul", 0x09: "div", 0x0A: "rem", 0x0B: "mod", 0x0C: "add", 0x0D: "sub", 0x0E: "and",
       0x0F: "or", 0x10: "xor", 0x11: "neg", 0x12: "not", 0x13: "shl", 0x14: "shr", 0x15: "cmp", 0x45: "pop",
       0x84: "pushi", 0x86: "dup", 0x9C: "ret", 0x9D: "exit", 0x9E: "popz", 0xB6: "b", 0xB7: "bt", 0xB8: "bf",
       0xBA: "pushenv", 0xBB: "popenv", 0xC0: "push", 0xC1: "pushl", 0xC2: "pushg", 0xC3: "pushb", 0xD9: "call",
       0xFF: "break"}
PUSHES = (0xC0, 0xC1, 0xC2, 0xC3)
BRANCHES = (0xB6, 0xB7, 0xB8, 0xBA, 0xBB)
CODE_ALIGN = 16


class PatchError(Exception):
    pass


class Ins:
    """One instruction. `ref` is ("v"|"f", entry index); `target` is another Ins or None for the end."""
    __slots__ = ("word", "extra", "ref", "target", "pos")

    def __init__(self, word, extra=b"", ref=None, target=None):
        self.word, self.extra, self.ref, self.target, self.pos = word, extra, ref, target, 0

    @property
    def op(self):
        return self.word >> 24

    @property
    def size(self):
        return 4 + len(self.extra)


END = Ins(0)


class GameData:
    def __init__(self, head: bytes, total: int):
        """`head` must reach past the AUDO pointer table; the audio itself is not needed."""
        self.d = bytearray(head)
        self.total = total
        if self.d[:4] != b"FORM":
            raise PatchError("This is not a GameMaker data file.")
        self.chunks = {}
        p = 8
        while p + 8 <= len(self.d):
            size = self.u(p + 4)
            self.chunks[bytes(self.d[p:p + 4]).decode("latin1")] = (p + 8, size)
            p += 8 + size
        if "CODE" not in self.chunks or "AUDO" not in self.chunks:
            raise PatchError("The data file has no bytecode.")
        self.code = {}
        self.code_name = []
        for k, o in enumerate(self.ptrs(self.chunks["CODE"][0])):
            self.code_name.append(self.string_at(self.u(o)))
            self.code[self.code_name[-1]] = k
        self.code_ptr = self.ptrs(self.chunks["CODE"][0])
        o, size = self.chunks["VARI"]
        self.vars = [o + 12 + 20 * k for k in range((size - 12) // 20)]
        o = self.chunks["FUNC"][0]
        self.funcs = [o + 4 + 12 * k for k in range(self.u(o))]
        self.func_name = [self.string_at(self.u(p)) for p in self.funcs]
        self.var_name = [self.string_at(self.u(p)) for p in self.vars]
        self.refs = {}  # address -> (kind, entry)
        for k, p in enumerate(self.vars):
            self._walk("v", k, self.i(p + 16), self.i(p + 12))
        for k, p in enumerate(self.funcs):
            self._walk("f", k, self.i(p + 8), self.i(p + 4))
        so = self.chunks["STRG"][0]
        self.strings = {}
        self.str_ptr = {}
        code_strings = {self.u(o) for o in self.code_ptr}
        self.free_strings = []
        for k in range(self.u(so)):
            a = self.u(so + 4 + 4 * k)
            text = self.string_at(a + 4)
            self.strings.setdefault(text, k)
            self.str_ptr.setdefault(text, a + 4)
            if a + 4 in code_strings and text.startswith("gml_Object_"):
                self.free_strings.append(k)
        self.new_code = {}
        self.blob = bytearray()
        ao, _ = self.chunks["AUDO"]
        self.base = ao + 4 + 4 * self.u(ao)
        self.touched = set()

    def u(self, o):
        return struct.unpack_from("<I", self.d, o)[0]

    def i(self, o):
        return struct.unpack_from("<i", self.d, o)[0]

    def peek(self, o):
        """Like u, but also reads what was put in the new block."""
        return struct.unpack_from("<I", self.blob, o - self.base)[0] if o >= self.base else self.u(o)

    def w32(self, o, v):
        struct.pack_into("<I", self.d, o, v & 0xFFFFFFFF)

    def ptrs(self, o):
        return [self.u(o + 4 + 4 * k) for k in range(self.u(o))]

    def string_at(self, o):
        return bytes(self.d[o:o + self.u(o - 4)]).decode("utf8", "replace")

    def _walk(self, kind, k, a, count):
        for _ in range(max(count, 0)):
            self.refs[a] = (kind, k)
            a += self.u(a + 4) & 0x07FFFFFF

    # strings -------------------------------------------------------------
    def _add_blob(self, data, align=4):
        while len(self.blob) % align:
            self.blob.append(0)
        a = self.base + len(self.blob)
        self.blob += data
        return a

    def string(self, text):
        """Index of a string, added if the game does not have it. Bytecode refers to strings by index.

        The names of code entries are in the string list too, but the game reaches those by
        address, never by index, so their list slots can point at new strings."""
        if text in self.strings:
            k = self.strings[text]
            if k not in self.free_strings:
                return k
        if not self.free_strings:
            raise PatchError("Out of string slots.")
        k = self.free_strings.pop()
        raw = text.encode("utf8")
        a = self._add_blob(struct.pack("<I", len(raw)) + raw + b"\0")
        self.w32(self.chunks["STRG"][0] + 4 + 4 * k, a)
        self.strings[text] = k
        self.str_ptr[text] = a + 4
        return k

    # code ----------------------------------------------------------------
    def span(self, k):
        o = self.code_ptr[k]
        start = o + 12 + self.i(o + 12)
        return start, start + self.u(o + 4)

    def decode(self, name):
        k = self.code[name]
        if k in self.new_code:
            return self.new_code[k]
        p, end = self.span(k)
        start, out, at, br = p, [], {}, []
        while p < end:
            w = self.u(p)
            op, t1 = w >> 24, (w >> 16) & 15
            n = 0
            if op in PUSHES:
                n = {0: 8, 3: 8, 15: 0}.get(t1, 4)
            elif op in (0x45, 0xD9) or (op == 0xFF and t1 == 2):
                n = 4
            ins = Ins(w, bytes(self.d[p + 4:p + 4 + n]), self.refs.get(p))
            ins.pos = p - start
            if op in BRANCHES and (w >> 16) & 0xFF != 0xF0:
                v = w & 0x7FFFFF
                br.append((ins, p - start + 4 * (v - 0x800000 if v & 0x400000 else v)))
            at[p - start] = ins
            out.append(ins)
            p += 4 + n
        for ins, t in br:
            ins.target = at.get(t, END)
            if ins.target is END and t != end - start:
                raise PatchError(f"Bad branch in {name}.")
        return out

    def replace_code(self, name, ins):
        self.new_code[self.code[name]] = ins

    def local_vars(self, name):
        """The VARI entries of the locals that a code entry already uses, by name."""
        p, end = self.span(self.code[name])
        out = {}
        for a, (kind, k) in self.refs.items():
            if p <= a < end and kind == "v" and self.i(self.vars[k] + 4) == -7:
                out[self.var_name[k]] = k
        return out

    def find_var(self, name, inst):
        for k, p in enumerate(self.vars):
            if self.var_name[k] == name and self.i(p + 4) == inst:
                return k
        raise PatchError(f"The game has no variable {name}.")

    def func(self, name):
        if name in self.func_name:
            return self.func_name.index(name)
        for k in range(len(self.funcs)):
            if k not in self.busy_funcs():
                self.string(name)
                self.w32(self.funcs[k], self.str_ptr[name])
                self.func_name[k] = name
                self.touched.add(("f", k))
                self._claimed.add(k)
                return k
        raise PatchError("Out of function slots.")

    _claimed: set

    def retire(self, names):
        """Mark code that nothing in the game runs. It is emptied, which frees the functions only it calls."""
        for name in names:
            self.new_code[self.code[name]] = [Ins(0x9D020000)]
        self._claimed = set()
        gone = [self.span(self.code[n]) for n in names]
        self._busy = {k for a, (kind, k) in self.refs.items() if kind == "f"
                      and not any(s <= a < e for s, e in gone)}

    def busy_funcs(self):
        return self._busy | self._claimed

    def add_event(self, obj, kind, subtype, code_name):
        """Give an object an event it lacks, running a code entry."""
        for o in self.ptrs(self.chunks["OBJT"][0]):
            if self.string_at(self.u(o)) == obj:
                break
        else:
            raise PatchError(f"No object {obj}.")
        q = o + 80
        if not 12 <= self.u(q) <= 15:
            raise PatchError(f"Object {obj} has an unexpected layout.")
        slot = q + 4 + 4 * kind
        # The table may already be in the new block, from an earlier call.
        at = self.u(slot)
        old = [self.peek(at + 4 + 4 * k) for k in range(self.peek(at))]
        if len(old) > 200:
            raise PatchError(f"{obj} has an unexpected event table.")
        if any(self.peek(e) == subtype for e in old):
            raise PatchError(f"{obj} already has event {kind}:{subtype}.")
        action = self._add_blob(struct.pack("<14i", 1, 603, 7, 0, 0, 0, 2, 0, self.code[code_name], 0, -1, 0, 0, 0))
        event = self._add_blob(struct.pack("<3I", subtype, 1, action))
        table = sorted(old + [event], key=self.peek)
        self.w32(slot, self._add_blob(struct.pack(f"<{len(table) + 1}I", len(table), *table)))

    # output --------------------------------------------------------------
    def build(self):
        """Returns (new head, bytes to skip in the original, block to insert)."""
        placed = []
        for k, code in self.new_code.items():
            pos = 0
            for ins in code:
                ins.pos = pos
                pos += ins.size
            END.pos = pos
            out = bytearray()
            for ins in code:
                w = ins.word
                if ins.target is not None:
                    w = (w & 0xFF800000) | (((ins.target.pos - ins.pos) // 4) & 0x7FFFFF)
                out += struct.pack("<I", w) + ins.extra
            a = self._add_blob(bytes(out), CODE_ALIGN)
            old = self.span(k)
            o = self.code_ptr[k]
            self.w32(o + 4, len(out))
            self.w32(o + 12, a - (o + 12))
            placed.append((old, a, code))
        gone = [old for old, _, _ in placed]
        dead = [a for a in self.refs if any(s <= a < e for s, e in gone)]
        for a in dead:
            self.touched.add(self.refs.pop(a))
        for _, a, code in placed:
            for ins in code:
                if ins.ref:
                    self.refs[a + ins.pos] = ins.ref
                    self.touched.add(ins.ref)
        while len(self.blob) % 16:
            self.blob.append(0)
        chains = {}
        for a in sorted(self.refs):
            chains.setdefault(self.refs[a], []).append(a)

        def rw(a, fn):
            buf, o = (self.blob, a - self.base) if a >= self.base else (self.d, a)
            struct.pack_into("<I", buf, o, fn(struct.unpack_from("<I", buf, o)[0]))

        for kind, k in self.touched:
            chain = chains.get((kind, k), [])
            p = self.vars[k] if kind == "v" else self.funcs[k]
            name = self.var_name[k] if kind == "v" else self.func_name[k]
            self.w32(p + (12 if kind == "v" else 4), len(chain))
            self.w32(p + (16 if kind == "v" else 8), chain[0] if chain else -1)
            for j, a in enumerate(chain):
                step = chain[j + 1] - a if j + 1 < len(chain) else self.strings[name]
                if not 0 <= step < 0x08000000:
                    raise PatchError("Reference out of range.")
                rw(a + 4, lambda v, step=step: (v & 0xF8000000) | step)
        n = len(self.blob)
        ao, size = self.chunks["AUDO"]
        for j in range(self.u(ao)):
            self.w32(ao + 4 + 4 * j, self.u(ao + 4 + 4 * j) + n)
        self.w32(ao - 4, size + n)
        self.w32(4, self.u(4) + n)
        return bytes(self.d[:self.base]), self.base, bytes(self.blob)
