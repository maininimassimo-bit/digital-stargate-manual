"""Repeat the pinned GMOS extraction using the shared narrow background stencil."""
import ast
import hashlib
from pathlib import Path
import sys

file=Path(sys.argv[1])/"misura-fondo-spaziale-halfa.py"
data=file.read_bytes()
if hashlib.sha256(data).hexdigest()!="682b864d0a41cd0369402f47897d6d8a71d11d2e6a586ca2edbcf298f76aa16f":
    raise ValueError("Unexpected extraction bytes")
tree=ast.parse(data,filename=str(file))
run=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=="run")
modes=next(node for node in run.body if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id=="modes")
modes.value=ast.parse('[("bothClose",(1.28-1e-8,1.60+1e-8),1)]',mode="eval").body
ast.fix_missing_locations(tree)
exec(compile(tree,str(file),"exec"),{"__name__":"__main__","__file__":str(file)})
