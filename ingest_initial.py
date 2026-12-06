"""Import the bounded native-agent research artifacts; never performs research or contact.

This records retrospective ingestion of the initial three native streams as 15
topic deliverables. Execution timestamps are validation/import times, not claimed
agent wall-clock measurements. Original JSON and independent reviews are retained.
"""
import json
from pathlib import Path
from platform_core import Platform, ROOT, digest
from seed import seed, TOPICS

def run(p, *, write_artifacts=True):
    seed(p, write_artifacts=write_artifacts)
    artifacts={a:json.loads((ROOT/'research'/file).read_text(encoding='utf-8-sig')) for a,file in
      [('market','market.json'),('regulatory','regulatory.json'),('systems','engineering.json')]}
    requirements={r['title']:r['id'] for r in p.rows('requirements')}
    all_reviews=json.loads((ROOT/'research'/'independent_review.json').read_text(encoding='utf-8-sig'))
    eng_review=json.loads((ROOT/'research'/'engineering_review.json').read_text(encoding='utf-8-sig'))
    # Retain the independent review artifacts rather than synthesizing endorsements.
    with p.db:
        p.audit('initial_native_artifact_ingestion',{'streams':3,'topics':15,'source_files':['market.json','regulatory.json','engineering.json'],
          'review_artifacts':['independent_review.json','engineering_review.json'],
          'note':'Native session specialists already performed research. Execution rows below timestamp validated topic ingestion, not actual research start/end.'})
    tasks={t['title']:t for t in p.rows('tasks')}
    topic_by_id={tasks[title]['id']:(title,agent,indices) for title,agent,_,indices in TOPICS}
    pending=[ident for ident in topic_by_id if p.get_task(ident)['status']=='Ready']
    for start in range(0,len(pending),3):
        packets=p.dispatch(max_tasks=3,max_sources=8,minutes=20,task_ids=pending[start:start+3])
        for packet in packets:
            title,agent,indices=topic_by_id[packet['task']['id']]
            findings=[]
            for index in indices:
                finding=dict(artifacts[agent]['findings'][index])
                if finding['url'].startswith('internal:'): finding['url']='document:'+finding['url'][9:]
                target='Regulatory gate' if agent=='regulatory' else 'Commercial validation' if agent=='market' else 'Mechanical safety'
                related=[requirements[target]]
                content=' '.join(finding.get('topics',[])).lower()
                for keyword,req in [('material','Material compatibility'),('patent','IP professional review'),('downstream','Downstream acceptance gate'),('risk','Safety gate')]:
                    if keyword in content: related.append(requirements[req])
                finding['related_ids']=list(dict.fromkeys(related))
                findings.append(finding)
            result={'execution_id':packet['execution_id'],'agent':agent,'status':'Under review',
              'summary':'Bounded preliminary desk research: '+title+'. Unresolved applicability, quotations and validation are explicitly retained.',
              'findings':findings,'unresolved':artifacts[agent]['unresolved']}
            p.import_result(result)
            review=eng_review if agent=='systems' else next(r for r in all_reviews['reviews'] if Path(r['file']).name==agent+'.json')
            accepted=review['accepted']
            p.review(packet['task']['id'],review.get('reviewer',all_reviews.get('reviewer','independent-systems-review')),
              {c:accepted for c in json.loads(packet['task']['criteria'])},review.get('rationale',all_reviews['overall_recommendation'])+' Caveats: '+'; '.join(review.get('caveats',[])))
    with p.db:
        for agent,data in artifacts.items():
            for inquiry in data['inquiries']:
                title='Approve inquiry: '+inquiry['organization']
                task=p.task(title,agent,criteria=['Human approved exact draft','Actual response or explicit no-response recorded'],priority=5,action='communication',scope=inquiry['purpose']+' Recipient: '+inquiry['organization']+' Draft SHA256: '+digest(inquiry['draft']))
                p.request_approval(task,inquiry['draft'])
        for e in p.rows('evidence'):
            source=p.db.execute('SELECT * FROM sources WHERE id=?',(e['source_id'],)).fetchone()
            url=source['url']
            if 'patents.google.com/patent/' in url:
                patent=p.record('patents',source['title'],{'publication_url':url,'publication_date':source['publication_date'],'summary':e['evidence'],
                  'legal_status':'Not verified in official registers','FTO':'No conclusion','next':'Counsel-led family/claim mapping'},owner='ip',status='Discovery lead')
                p.link(e['id'],patent,'supports')
            for table,term in [('materials','glass'),('suppliers','cellblock'),('suppliers','denios'),('suppliers','redwood')]:
                if term in (source['title']+' '+e['evidence']).lower():
                    for r in p.rows(table):
                        if term in r['title'].lower(): p.link(e['id'],r['id'],'informs')
            for r in p.rows('risks'):
                if e['agent']=='regulatory' or e['kind']=='engineering judgment': p.link(e['id'],r['id'],'informs')
        # Follow-on work is deliberately left for a separately authorized bounded cycle.
        p.audit('initial_cycle_stopped',{'reason':'15 requested preliminary topics imported and independently reviewed; no follow-on dispatch or external action','spending':0})
    if write_artifacts:
        (ROOT/'PRELIMINARY_REPORT.md').write_text(p.report(),encoding='utf-8')

if __name__=='__main__': run(Platform())
