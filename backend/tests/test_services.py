from services import vector,retrieve,risk,generic_findings

def test_vector():
 assert vector('hello')==vector('hello')
 assert abs(sum(x*x for x in vector('hello'))-1)<1e-8

def test_retrieval(tmp_path):
 (tmp_path/'a.py').write_text('def calculate_total(): pass')
 (tmp_path/'b.py').write_text('def banana(): pass')
 assert retrieve(tmp_path,'calculate_total',1)[0]['path']=='a.py'

def test_markers(tmp_path):
 p=tmp_path/'a.js';p.write_text('// TODO fix\nlet a=1;')
 assert generic_findings(p,tmp_path)[0]['line']==1

def test_risk():
 assert risk({'pushed_at':'2000-01-01T00:00:00Z','archived':True})['score']==100
