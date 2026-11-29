"""Execute this project notebook sequentially in Python and save real text outputs.
This is a lightweight verifier, not a replacement for the Jupyter UI/kernel.
"""
import ast, contextlib, io, json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
p = ROOT / "Explore.ipynb"
nb = json.loads(p.read_text())
namespace = {"__name__": "__notebook__"}
count = 0
for cell in nb["cells"]:
    if cell["cell_type"] != "code":
        continue
    count += 1
    tree = ast.parse("".join(cell["source"]))
    expression = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream):
        exec(compile(tree, "Explore.ipynb", "exec"), namespace)
        value = eval(compile(ast.Expression(expression.value), "Explore.ipynb", "eval"), namespace) if expression else None
    outputs = []
    if stream.getvalue():
        outputs.append({"output_type": "stream", "name": "stdout", "text": stream.getvalue().splitlines(True)})
    if value is not None:
        outputs.append({"output_type": "execute_result", "execution_count": count, "data": {"text/plain": [repr(value)]}, "metadata": {}})
    cell["outputs"] = outputs
    cell["execution_count"] = count
nb["metadata"]["execution_method"] = "Sequential Python AST runner; not a Jupyter kernel"
p.write_text(json.dumps(nb, indent=1) + "\n")
print(f"Executed {count} notebook code cells successfully.")
