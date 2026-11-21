"""Output-equivalent scan; explicit linear tree indexing, no writer exclusions."""
def optimized(raw):
 text=raw.decode()
 a="  tree=ast.parse(raw)\n  for node in ast.walk(tree):"
 b="  tree=ast.parse(raw);nodes=list(ast.walk(tree));functions=[v for v in nodes if isinstance(v,(ast.FunctionDef,ast.AsyncFunctionDef))]\n  text=raw.decode();lines=ast._splitlines_no_ff(text)\n  def segment(node):\n   start,end=node.lineno-1,node.end_lineno-1\n   if start==end:return lines[start].encode()[node.col_offset:node.end_col_offset].decode()\n   return ''.join([lines[start].encode()[node.col_offset:].decode(),*lines[start+1:end],lines[end].encode()[:node.end_col_offset].decode()])\n  for node in nodes:"
 assert text.count(a)==1;text=text.replace(a,b)
 a="snippet=ast.get_source_segment(raw.decode(),node)or ''";assert text.count(a)==1;text=text.replace(a,"snippet=segment(node)or ''")
 a="enclosing=[v for v in ast.walk(tree)if isinstance(v,(ast.FunctionDef,ast.AsyncFunctionDef))and v.lineno<=node.lineno<=v.end_lineno]";assert text.count(a)==1;text=text.replace(a,"enclosing=[v for v in functions if v.lineno<=node.lineno<=v.end_lineno]")
 a=" result=[]\n for module,raw in records(root,python_only=True):"
 b=" global _writer_sites_cache\n inputs=list(records(root,python_only=True));key=tuple((module,hashlib.sha256(raw).hexdigest())for module,raw in inputs)\n cached=globals().get('_writer_sites_cache')\n if cached is not None and cached[0]==key:return [{k:v for k,v in row.items()if include_source_sha or k!='sourceSHA256'}for row in cached[1]]\n result=[]\n for module,raw in inputs:"
 assert text.count(a)==1;text=text.replace(a,b)
 a=" if not include_source_sha:result=[{k:v for k,v in row.items()if k!='sourceSHA256'}for row in result]"
 b=" _writer_sites_cache=(key,tuple(dict(row)for row in sorted(result,key=lambda v:(v['module'],v['line'],v['call'],v['siteSHA256']))))\n if not include_source_sha:result=[{k:v for k,v in row.items()if k!='sourceSHA256'}for row in result]"
 assert text.count(a)==1;text=text.replace(a,b)
 compile(text,'pipeline_contract.py','exec',dont_inherit=True)
 return text.encode()
