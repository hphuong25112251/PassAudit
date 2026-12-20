"""Kiểm thử đột biến tối giản (AST, thư viện chuẩn). Mỗi đột biến sửa MỘT toán tử/hằng số, chạy bộ test;
đột biến 'sống sót' = test không phát hiện. Chạy: python3 mutate.py counting.py pins.py bloom.py"""
import ast, sys, os, shutil, subprocess, tempfile, copy

SWAP = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.FloorDiv: ast.Mult, ast.Pow: ast.Mult,
        ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
        ast.And: ast.Or, ast.Or: ast.And}

def sites(tree):
    out = []
    for n in ast.walk(tree):
        if isinstance(n, (ast.BinOp, ast.UnaryOp)) and type(getattr(n, "op", None)) in SWAP: out.append((n, "op"))
        elif isinstance(n, ast.BoolOp): out.append((n, "bool"))
        elif isinstance(n, ast.Compare) and type(n.ops[0]) in SWAP: out.append((n, "cmp"))
        elif isinstance(n, ast.Constant) and type(n.value) is int and not isinstance(n.value, bool): out.append((n, "const"))
    return out

def mutate(tree, idx):
    t = copy.deepcopy(tree); n, k = sites(t)[idx]
    if k == "op": n.op = SWAP[type(n.op)]()
    elif k == "bool": n.op = SWAP[type(n.op)]()
    elif k == "cmp": n.ops[0] = SWAP[type(n.ops[0])]()
    else: n.value += 1
    return ast.unparse(ast.fix_missing_locations(t)), (n.lineno, k)

def main(files):
    tot = kill = 0; survivors = []
    for fn in files:
        src = open(os.path.join("passaudit", fn)).read(); tree = ast.parse(src)
        for i in range(len(sites(tree))):
            code, where = mutate(tree, i)
            with tempfile.TemporaryDirectory() as d:
                shutil.copytree("passaudit", os.path.join(d, "passaudit")); shutil.copytree("tests", os.path.join(d, "tests"))
                open(os.path.join(d, "passaudit", fn), "w").write(code)
                try:
                    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "tests"], cwd=d,
                                       capture_output=True, timeout=120)
                    dead = r.returncode != 0
                except subprocess.TimeoutExpired: dead = True
            tot += 1; kill += dead
            if not dead: survivors.append((fn, *where))
    print(f"đột biến: {tot}, bị phát hiện: {kill}, điểm = {100*kill/max(1,tot):.1f}%")
    for s in survivors: print("sống sót:", s)

if __name__ == "__main__": main(sys.argv[1:])
