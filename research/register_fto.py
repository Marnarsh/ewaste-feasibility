"""Register this dated, bounded assessment using the single-writer platform API.

No network activity, external communication, legal engagement or spending.
Only a supplied independent review can complete the analytical deliverable.
"""
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from platform_core import Platform

CRITERIA=['Both architectures scoped and assumptions explicit',
          'Claim-specific screening and sources documented',
          'Official-status gaps and no-clearance limits recorded']
SOURCES=[
 ('US20250065162A1','2025-02-27','U.S. application 18/809,874; published claims 1, 8 and 15 screened.',
  'Current official status unverified. Published claims are not treated as issued rights.'),
 ('WO2025043120A1','2025-02-27','PCT family lead links U.S. application 18/809,874.',
  'PCT status label does not establish termination of U.S. rights.'),
 ('US11581601B1','2023-02-14','Issued system publication; selected independent-claim limitations screened.',
  'Maintenance, ownership, complete prosecution and equivalents unverified.'),
 ('US12665244B2','2026-06-23','Additional Fike divisional grant publication; method claims 1 and 2 screened.',
  'Official current legal status and complete family unverified.'),
 ('US20260034566A1','2026-02-05','Published application claims screened; claim 5 dependency wording flagged.',
  'Pending label is secondary-source information; no current official prosecution record obtained.')]

def run(p=None, *, write_artifacts=True, quiet=False):
    owns_connection=p is None
    p=p or Platform()
    title='Preliminary U.S. FTO assessment of both collection architectures — 2026-12-05'
    with p.db:
        req=next(r['id'] for r in p.rows('requirements') if r['title']=='IP professional review')
        task=p.task(title,'ip',criteria=CRITERIA,priority=3)
        p.link(task,req,'investigates')
        a=p.record('assumptions','FTO scope A — unfrozen gated cassette and isolation media',
          {'basis':'Project concept and simulator architecture, not a manufactured design','unknown':['sleeves','lid','media placement','thermal release','vent/filter path'],'date':'2026-12-05'},owner='ip')
        b=p.record('assumptions','FTO scope B — undivided monitored container',
          {'basis':'Analyst-defined comparison; user requested both architectures','assumed_absent':['modular sleeves','thermal-release pillows','X-ray analysis','pressurized-water suppression'],'date':'2026-12-05'},owner='ip')
        p.link(a,task,'bounds'); p.link(b,task,'bounds')
        blocked=p.task('Verify official U.S. patent families status and prosecution for FTO', 'ip',priority=2,
          criteria=['Official records obtained for all identified U.S. applications and grants','Current claims and family changes reviewed'])
        if p.get_task(blocked)['status']=='Backlog': p.transition(blocked,'Blocked')
        p.link(blocked,task,'resolves_limitation')
        p.audit('official_status_blocked',{'task':blocked,'reason':'Patent Center and WIPO access failed; see research/fto_status.json. No absence-of-rights inference.'})
    if p.get_task(task)['status'] in ['Backlog','Ready']:
        packet=p.dispatch(task_ids=[task],max_tasks=1,max_sources=8,minutes=20)[0]
        findings=[]
        for publication,date,observation,limitations in SOURCES:
            findings.append({'title':publication+' — publication and claims','url':'https://patents.google.com/patent/'+publication+'/en',
              'publication_date':date,'retrieved_at':'2026-12-05','evidence':observation,
              'interpretation':'See FTO_ASSESSMENT.md for conditional architecture comparison; no clearance conclusion.',
              'confidence':'medium','limitations':limitations,'agent':'ip','kind':'verified finding','related_ids':[req,a,b]})
        findings.append({'title':'Both-architecture preliminary FTO assessment','url':'document:FTO_ASSESSMENT.md',
          'publication_date':'2026-12-05','retrieved_at':'2026-12-05','evidence':'Scoped technical claim screening and documented official-status access gaps.',
          'interpretation':'Neither architecture is cleared; A needs priority mapping and B depends on explicit assumed exclusions.',
          'confidence':'low','limitations':'Preliminary assessment only; not an attorney-issued opinion; no final product or exhaustive search.',
          'agent':'ip','kind':'engineering judgment','related_ids':[req,a,b]})
        result={'execution_id':packet['execution_id'],'agent':'ip','status':'Under review',
          'summary':'Both-architecture assessment completed for independent technical review; formal legal FTO determination remains unresolved.',
          'findings':findings,'unresolved':['Freeze both architecture specifications for full claim mapping',
          'Expand U.S. patent search and obtain counsel evaluation of final claims, equivalents and family rights']}
        if write_artifacts:
            (ROOT/'research'/'fto_result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
        p.import_result(result)
    review_path=ROOT/'research'/'fto_review.json'
    if review_path.exists() and p.get_task(task)['status']=='Under review':
        review=json.loads(review_path.read_text(encoding='utf-8-sig'))
        p.review(task,review['reviewer'],review['criteria_results'],review['rationale'])
    with p.db:
        for publication,date,observation,limitations in SOURCES:
            old=next((r for r in p.rows('patents') if publication in r['title']),None)
            ident=old['id'] if old else p.record('patents',publication+' — FTO follow-up lead',
              {'publication_date':date,'url':'https://patents.google.com/patent/'+publication+'/en','official_status':'Unverified',
               'FTO':'Not established','assessment':'FTO_ASSESSMENT.md','limitations':limitations},owner='ip',status='Under assessment')
            p.link(task,ident,'assesses')
            for evidence in p.rows('evidence'):
                if evidence['task_id']==task:
                    source=p.db.execute('SELECT url FROM sources WHERE id=?',(evidence['source_id'],)).fetchone()[0]
                    if publication in source or source=='document:FTO_ASSESSMENT.md': p.link(evidence['id'],ident,'informs')
                    else:
                        removed=p.db.execute("DELETE FROM links WHERE from_id=? AND to_id=? AND relation='informs'",(evidence['id'],ident)).rowcount
                        if removed: p.audit('traceability_narrowed',{'evidence':evidence['id'],'patent':ident,'reason':'Only link publication-specific evidence to its own patent; assessment links all screened records.'})
        decision=p.record('decisions','FTO remains unresolved for both architectures — 2026-12-05',
          {'conclusion':'No clearance established','assessment':'FTO_ASSESSMENT.md','counsel_opinion':'Not obtained',
           'reason':'Unfrozen specifications, incomplete search and unverified official status','next':'Priority mapping of A; preserve B assumptions and review both with counsel'},
          owner='ip',status='Preliminary assessment')
        p.link(req,decision,'gates'); p.link(task,decision,'informs'); p.link(blocked,decision,'blocks')
        p.audit('fto_assessment_registered',{'task':task,'scope':'Both architectures, United States','legal_clearance':False,'external_actions':0})
    if write_artifacts:
        (ROOT/'PRELIMINARY_REPORT.md').write_text(p.report(),encoding='utf-8')
    if not quiet:
        print(json.dumps({'task':task,'status':p.get_task(task)['status'],'official_status_task':blocked,'integrity':p.db.execute('PRAGMA integrity_check').fetchone()[0]}))
    if owns_connection:
        p.db.close()

if __name__=='__main__': run()
