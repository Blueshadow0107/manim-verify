"""Writes fib_squares.claims.json: one quantity per square, evaluated by Lean (`#eval fib k`), bound to what is on screen.
Run: python3 gen_claims.py   (the JSON is generated data; edit this file, not the JSON)"""
import json

N, U = 8, 0.27
quantities, bindings = [], []
for k in range(1, N + 1):
    quantities += [{"name": f"side_{k}", "unit": "units", "source": "eval", "expr": f"fib {k}"},
                   {"name": f"area_{k}", "unit": "units^2", "source": "eval", "expr": f"fib {k} * fib {k}"}]
    bindings += [
        {"id": f"fib.tiling.sq{k}", "quantity": f"side_{k}", "relation": "within",
         "plain_words": f"Square {k} is drawn with side F({k}) as Lean computes it (width measured on screen, in units of {U}).",
         "measure": {"kind": "size", "args": {"name": f"sq_{k}", "axis": "x", "unit": U}}},
        {"id": f"fib.tiling.side-label{k}", "quantity": f"side_{k}", "relation": "within",
         "plain_words": f"The number written inside square {k} is F({k}) as Lean computes it.",
         "measure": {"kind": "text_equals", "target": f"side_{k}"}},
        {"id": f"fib.tiling.area{k}", "quantity": f"area_{k}", "relation": "within",
         "plain_words": f"The area shown for square {k} is F({k})^2 as Lean computes it.",
         "measure": {"kind": "text_equals", "target": f"area_{k}"}},
    ]
quantities += [
    {"name": "rect_w", "unit": "units", "source": "eval", "expr": f"fib {N + 1}"},
    {"name": "rect_h", "unit": "units", "source": "eval", "expr": f"fib {N}"},
    {"name": "total_area", "unit": "units^2", "source": "eval", "expr": f"sumSq {N}"},
    {"name": "rect_area", "unit": "units^2", "source": "eval", "expr": f"fib {N} * fib {N + 1}"},
    {"name": "none", "unit": "units^2", "source": "scene", "value": 0},
]
bindings += [
    {"id": "fib.tiling.width", "quantity": "rect_w", "relation": "within",
     "plain_words": f"All the squares together are F({N + 1}) wide on screen.",
     "measure": {"kind": "group_size", "args": {"prefix": "sq_", "axis": "x", "unit": U}}},
    {"id": "fib.tiling.height", "quantity": "rect_h", "relation": "within",
     "plain_words": f"All the squares together are F({N}) tall on screen.",
     "measure": {"kind": "group_size", "args": {"prefix": "sq_", "axis": "y", "unit": U}}},
    {"id": "fib.tiling.no-overlap", "quantity": "none", "relation": "within",
     "plain_words": "No two squares overlap on screen (overlapping area is zero).",
     "measure": {"kind": "overlap_area", "args": {"prefix": "sq_"}}},
    {"id": "fib.tiling.no-gaps", "quantity": "none", "relation": "within",
     "plain_words": "The squares leave no gaps: the box around them has exactly the squares' total area.",
     "measure": {"kind": "coverage_gap", "args": {"prefix": "sq_"}}},
    {"id": "fib.tiling.label-w", "quantity": "rect_w", "relation": "within",
     "plain_words": "The width label on the rectangle is F(9) as Lean computes it.",
     "measure": {"kind": "text_equals", "target": "w_label"}},
    {"id": "fib.tiling.label-h", "quantity": "rect_h", "relation": "within",
     "plain_words": "The height label on the rectangle is F(8) as Lean computes it.",
     "measure": {"kind": "text_equals", "target": "h_label"}},
    {"id": "fib.tiling.total", "quantity": "total_area", "relation": "within",
     "plain_words": "The total of the squares' areas shown is what Lean computes for 1^2 + 1^2 + ... + F(8)^2.",
     "measure": {"kind": "text_equals", "target": "area_total"}},
    {"id": "fib.tiling.rect-area", "quantity": "rect_area", "relation": "within",
     "plain_words": "The rectangle's area shown is F(8) x F(9) as Lean computes it.",
     "measure": {"kind": "text_equals", "target": "rect_area"}},
]
claims = [
    {"id": "fib.tiling", "title": "Squares of F(1)..F(8) tile a 21 x 34 rectangle exactly",
     "informal": "Draw squares with sides 1, 1, 2, 3, 5, 8, 13, 21. They fit together with no gaps or overlaps into a 21 by 34 rectangle, and their areas add up to its area.",
     "lean": {"file": "Fib.lean", "decl": "sumSq_eq"}, "quantities": quantities, "bindings": bindings},
    {"id": "fib.formula", "title": "The sum of the first n Fibonacci squares is F(n) x F(n+1), for every n",
     "informal": "1^2 + 1^2 + 2^2 + ... + F(n)^2 = F(n) x F(n+1). For n = 20 that is 74049690.",
     "lean": {"file": "Fib.lean", "decl": "sumSq_eq"},
     "quantities": [{"name": "sum_20", "unit": "1", "source": "eval", "expr": "sumSq 20"}],
     "bindings": [
         {"id": "fib.formula.card", "quantity": "sum_20", "relation": "within",
          "plain_words": "The formula on the 'Lean' card is exactly the statement Lean printed (not retyped).",
          "measure": {"kind": "text_is_statement", "target": "lean_stmt"}},
         {"id": "fib.formula.payoff", "quantity": "sum_20", "relation": "within",
          "plain_words": "The payoff number for n = 20 is what Lean computes for the sum of the first 20 Fibonacci squares.",
          "measure": {"kind": "text_equals", "target": "payoff"}}]},
]
json.dump(claims, open("fib_squares.claims.json", "w"), indent=1, ensure_ascii=False)
print(f"wrote fib_squares.claims.json: {len(claims)} claims, {sum(len(c['bindings']) for c in claims)} bindings")
