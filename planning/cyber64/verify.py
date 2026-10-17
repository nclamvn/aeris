"""Validate the planning artifacts and demonstrate that false acceptance is rejected."""
import copy, datetime, hashlib, json, pathlib, shutil
R=pathlib.Path(__file__).resolve().parents[2];P=R/'planning/cyber64'
def validate(m,r,check_files=True):
 errors=[]
 def need(value,label):
  if not value:errors.append(label)
 need(m.get('formalRequirementsReceived') is False,'FORMAL_REQUIREMENTS_INVENTED')
 need(all(m.get(k) is None for k in ['customerSignoff','meetingDate','demoDate','rolloutYear']),'DATES_OR_SIGNOFF_INVENTED')
 need(m.get('customerAcceptanceSummary')=='NOT_CHECKED','SUMMARY_FALSE_ACCEPTANCE')
 sources=m.get('sources',{});unknown=m.get('unknowns',{});criteria=m.get('criteria',[])
 ids=[q.get('id') for q in criteria];need(len(ids)==len(set(ids)) and len(ids)>0,'DUPLICATE_OR_EMPTY_CRITERIA')
 for key,source in sources.items():
  need(source.get('scope') and source.get('sha256') and source.get('path'),'SOURCE_PROVENANCE:'+key)
  if check_files:
   p=R/source['path'];need(p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==source['sha256'],'SOURCE_HASH:'+key)
 for q in criteria:
  label=q['id'];need(q.get('customerAcceptance')=='NOT_CHECKED','FALSE_PRODUCT_PASS:'+label)
  need(q.get('criteriaState')=='PROPOSED_PENDING_AGREEMENT','UNAGREED_CRITERIA:'+label)
  for f in ['configurationAndData','procedure','independentComparison','passCriteria','failCriteria','notCheckedRule','gap','requiredGate','proposedOwnerRole','reportedDemand']:
   need(isinstance(q.get(f),str) and bool(q[f].strip()),'MISSING_'+f+':'+label)
  need(q.get('source') in sources,'MISSING_MEETING_SOURCE:'+label)
  need(q.get('existingEvidenceRefs') and all(ref in sources for ref in q['existingEvidenceRefs']),'EVIDENCE_SCOPE:'+label)
  need(q.get('unknownIds') and all(ref in unknown for ref in q['unknownIds']),'UNKNOWN_REFERENCE:'+label)
  need(q.get('namedOwnerAssigned') is None,'OWNER_INVENTED:'+label)
 items=r.get('items',[]);rids=[q['id'] for q in items];need(len(rids)==len(set(rids)),'DUPLICATE_ROADMAP_ID')
 need(r.get('historicalStatusesUnchanged') is True and r.get('datesCommitted') is False,'HISTORICAL_REWRITE_OR_DATES')
 covered=set()
 graph={q['id']:q.get('dependsOn',[]) for q in items}
 for q in items:
  need(q.get('owner') and q.get('exit') and q.get('previous') and q.get('needBy'),'ROADMAP_DETAIL:'+q['id'])
  need(all(i in graph and i!=q['id'] for i in q['dependsOn']),'DETACHED_DEPENDENCY:'+q['id'])
  need(all(i in ids for i in q['covers']),'DETACHED_COVERAGE:'+q['id']);covered.update(q['covers'])
 need(set(ids)<=covered,'MISSING_ROADMAP_COVERAGE')
 def visit(n,stack):
  if n in stack:return True
  return any(visit(k,stack|{n}) for k in graph.get(n,[]) if k in graph)
 need(not any(visit(n,set()) for n in graph),'ROADMAP_CYCLE')
 for qid in ['CH02','CH03','CH08','CH09','CH10','CH12','CH13','CH20','CH30']:
  need(any(q['id']==qid and q['priority']=='P0' for q in criteria),'PRIORITY_REGRESSION:'+qid)
 warning=m.get('preservationWarning',{});need(warning.get('fullPreservationGate')=='FAIL_PREEXISTING_MISSING_PATHS' and warning.get('restorationPerformed') is False,'PRESERVATION_FAILURE_HIDDEN')
 return errors

def main():
 m=json.loads((P/'acceptance-matrix.json').read_text());r=json.loads((P/'roadmap.json').read_text());errors=validate(m,r)
 bites=[]
 def bite(name,change,expected):
  a,b=copy.deepcopy(m),copy.deepcopy(r);change(a,b);e=validate(a,b,False);bites.append({'name':name,'rejected':any(expected in k for k in e),'errors':e})
 bite('Mock promoted to customer PASS',lambda a,b:a['criteria'][2].update(customerAcceptance='PASS'),'FALSE_PRODUCT_PASS')
 bite('Physical gate removed',lambda a,b:a['criteria'][2].update(requiredGate=''),'MISSING_requiredGate')
 bite('Unknown model reference lost',lambda a,b:a['criteria'][1].update(unknownIds=['NO_SUCH_MODEL']),'UNKNOWN_REFERENCE')
 bite('Evidence reference fabricated',lambda a,b:a['criteria'][3].update(existingEvidenceRefs=['NO_SUCH_REPORT']),'EVIDENCE_SCOPE')
 bite('Historical authority bypassed with missing dependency',lambda a,b:b['items'][6].update(dependsOn=['FAKE_READY_GATE']),'DETACHED_DEPENDENCY')
 bite('Calendar promise invented from next year',lambda a,b:a.update(rolloutYear=2027),'DATES_OR_SIGNOFF_INVENTED')
 bite('Roadmap dependency cycle',lambda a,b:b['items'][0].update(dependsOn=['CY-RM08']),'ROADMAP_CYCLE')
 bite('Missing protected files hidden',lambda a,b:a['preservationWarning'].update(fullPreservationGate='PASS'),'PRESERVATION_FAILURE_HIDDEN')
 result={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'PASS_PLANNING_SCHEMA' if not errors and all(x['rejected'] for x in bites) else 'FAIL_PLANNING_SCHEMA','criteria':len(m['criteria']),'roadmapItems':len(r['items']),'unknowns':len(m['unknowns']),'sourceReportsHashed':len(m['sources']),'errors':errors,'adversarialChecks':bites,'customerAcceptance':'NOT_CHECKED','physicalTestsExecuted':0,'runtimeTestsExecuted':0,'fullPreservationGate':'FAIL_PREEXISTING_MISSING_PATHS','singleAgentSequentialReview':True,'freeBytes':shutil.disk_usage(R).free}
 out=R/'evidence/cyber64/planning-verification.json'
 with out.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
 print(json.dumps(result,ensure_ascii=False));return bool(errors or not all(x['rejected'] for x in bites))
if __name__=='__main__':raise SystemExit(main())
